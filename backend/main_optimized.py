"""
main_optimized.py - E-Commerce API (VERSI SETELAH OPTIMASI)

Perbaikan terhadap main.py:
    FIX #1 /login     : PBKDF2 dipindah ke worker thread (asyncio.to_thread).
                        hashlib melepas GIL saat hashing, jadi event loop tetap
                        responsif dan hashing bisa berjalan paralel di banyak core.
    FIX #2 /products  : composite index (category, price) & (category, id) + index price,
                        ANALYZE, kolom `description` tidak lagi di-fetch pada list view,
                        query dijalankan di worker thread.
    FIX #3 /checkout  : N+1 diganti satu query `IN (...)`, payment gateway disimulasikan
                        NON-BLOCKING (await asyncio.sleep), penulisan dalam satu
                        transaksi atomik (BEGIN IMMEDIATE).
    FIX #4 koneksi    : satu koneksi per worker thread (thread-local, di-reuse),
                        WAL mode, synchronous=NORMAL, cache lebih besar.

Jalankan (dari folder backend/):
    uvicorn main_optimized:app --host 127.0.0.1 --port 8000 --workers 1
"""
import asyncio
import hashlib
import hmac
import os
import sqlite3
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# --------------------------------------------------------------------------
# Konfigurasi (harus identik dengan main.py agar perbandingan adil)
# --------------------------------------------------------------------------
DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent / "ecommerce.db"))
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_TTL_MINUTES = 60
PBKDF2_ITERATIONS = 30_000
PAYMENT_GATEWAY_LATENCY = 0.02  # 20 ms, sama dengan versi awal

if not DB_PATH.exists():
    raise RuntimeError(f"Database tidak ditemukan di {DB_PATH}. Jalankan: python seed.py")

SORT_OPTIONS = {
    "price_asc": "price ASC",
    "price_desc": "price DESC",
    "newest": "id DESC",
}

# FIX #2: tidak mengambil kolom `description` (teks panjang) pada list view
LIST_COLUMNS = "id, sku, name, category, price, stock, created_at"

INDEX_DDL = [
    "CREATE INDEX IF NOT EXISTS idx_products_category_price ON products(category, price)",
    "CREATE INDEX IF NOT EXISTS idx_products_category_id ON products(category, id)",
    "CREATE INDEX IF NOT EXISTS idx_products_price ON products(price)",
]


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
_local = threading.local()


def get_conn() -> sqlite3.Connection:
    """FIX #4: satu koneksi per worker thread, di-reuse antar request."""
    conn = getattr(_local, "conn", None)
    if conn is None:
        conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)  # autocommit; transaksi manual
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.execute("PRAGMA cache_size=-65536")  # ~64 MB
        _local.conn = conn
    return conn


def prepare_database() -> None:
    """Dijalankan sekali saat startup: WAL mode, index, statistik query planner."""
    conn = sqlite3.connect(DB_PATH, timeout=30)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        for ddl in INDEX_DDL:
            conn.execute(ddl)
        conn.execute("ANALYZE")
        conn.commit()
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.to_thread(prepare_database)
    yield


app = FastAPI(title="E-Commerce API (OPTIMIZED version)", version="2.0.0", lifespan=lifespan)
bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------------------------------
# Helper
# --------------------------------------------------------------------------
def hash_password(password: str, salt_hex: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), PBKDF2_ITERATIONS
    ).hex()


def get_current_user_id(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> int:
    if creds is None:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    try:
        payload = jwt.decode(creds.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# --------------------------------------------------------------------------
# Schemas
# --------------------------------------------------------------------------
class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=100)


class CartItem(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=10)


class CheckoutRequest(BaseModel):
    items: list[CartItem] = Field(min_length=1, max_length=10)


# --------------------------------------------------------------------------
# Logika sinkron (dijalankan di worker thread, BUKAN di event loop)
# --------------------------------------------------------------------------
def _login_sync(username: str, password: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT id, username, password_hash, salt FROM users WHERE username = ?", (username,)
    ).fetchone()
    if row is None:
        return None
    candidate = hash_password(password, row["salt"])  # CPU-bound, kini di luar event loop
    if not hmac.compare_digest(candidate, row["password_hash"]):
        return None
    return row["id"], row["username"]


def _list_products_sync(category, q, sort, page, page_size):
    conditions, params = [], []
    if category:
        conditions.append("category = ?")  # kini memakai index
        params.append(category)
    if q:
        conditions.append("(name LIKE ? OR description LIKE ?)")
        like = f"%{q}%"
        params += [like, like]
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    conn = get_conn()
    total = conn.execute(f"SELECT COUNT(*) FROM products {where}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT {LIST_COLUMNS} FROM products {where} ORDER BY {SORT_OPTIONS[sort]} LIMIT ? OFFSET ?",
        [*params, page_size, (page - 1) * page_size],
    ).fetchall()
    return total, [dict(r) for r in rows]


def _get_product_sync(product_id: int):
    row = get_conn().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def _checkout_validate_sync(items: list[tuple[int, int]]):
    """FIX #3a: satu query IN (...) menggantikan N+1 query."""
    ids = sorted({pid for pid, _ in items})
    placeholders = ",".join("?" * len(ids))
    rows = get_conn().execute(
        f"SELECT id, price, stock FROM products WHERE id IN ({placeholders})", ids
    ).fetchall()
    found = {r["id"]: r for r in rows}

    priced, total = [], 0.0
    for pid, qty in items:
        row = found.get(pid)
        if row is None:
            raise HTTPException(status_code=404, detail=f"Product {pid} not found")
        if row["stock"] < qty:
            raise HTTPException(status_code=409, detail=f"Insufficient stock for product {pid}")
        priced.append((pid, qty, row["price"]))
        total += row["price"] * qty
    return priced, round(total, 2)


def _checkout_commit_sync(user_id: int, priced, total: float) -> int:
    """Seluruh penulisan dalam satu transaksi atomik."""
    conn = get_conn()
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO orders (user_id, total, status, created_at) VALUES (?, ?, ?, ?)",
            (user_id, total, "PAID", datetime.now(timezone.utc).isoformat()),
        )
        order_id = cur.lastrowid
        for pid, qty, unit_price in priced:
            updated = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (qty, pid, qty),
            )
            if updated.rowcount == 0:
                raise HTTPException(status_code=409, detail=f"Insufficient stock for product {pid}")
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, pid, qty, unit_price),
            )
        conn.execute("COMMIT")
        return order_id
    except BaseException:
        conn.execute("ROLLBACK")
        raise


# --------------------------------------------------------------------------
# Endpoints
# --------------------------------------------------------------------------
@app.get("/health")
async def health():
    return {"status": "ok", "version": "optimized"}


@app.post("/login")
async def login(body: LoginRequest):
    # FIX #1: hashing dijalankan di worker thread -> event loop tidak terblokir
    result = await asyncio.to_thread(_login_sync, body.username, body.password)
    if result is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    user_id, username = result

    expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_TTL_MINUTES)
    token = jwt.encode(
        {"sub": str(user_id), "username": username, "exp": expires},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return {"access_token": token, "token_type": "bearer", "expires_in": JWT_TTL_MINUTES * 60}


@app.get("/products")
async def list_products(
    category: Optional[str] = Query(None, max_length=50),
    q: Optional[str] = Query(None, min_length=2, max_length=50),
    sort: str = Query("price_asc", pattern="^(price_asc|price_desc|newest)$"),
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(20, ge=1, le=100),
):
    total, items = await asyncio.to_thread(_list_products_sync, category, q, sort, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@app.get("/products/{product_id}")
async def get_product(product_id: int):
    product = await asyncio.to_thread(_get_product_sync, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/checkout", status_code=201)
async def checkout(body: CheckoutRequest, user_id: int = Depends(get_current_user_id)):
    items = [(i.product_id, i.quantity) for i in body.items]
    priced, total = await asyncio.to_thread(_checkout_validate_sync, items)

    # FIX #3b: payment gateway non-blocking; event loop melayani request lain selama menunggu
    await asyncio.sleep(PAYMENT_GATEWAY_LATENCY)

    order_id = await asyncio.to_thread(_checkout_commit_sync, user_id, priced, total)
    return {"order_id": order_id, "total": total, "status": "PAID", "items": len(priced)}