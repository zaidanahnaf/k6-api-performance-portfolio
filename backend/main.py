"""
main.py - E-Commerce API (VERSI AWAL / BOTTLENECK)

Endpoint:
    GET  /health
    POST /login
    GET  /products        (filter category, search q, sort, pagination)
    GET  /products/{id}
    POST /checkout        (butuh Bearer JWT)

    #1 /login     : hashing PBKDF2 (CPU-bound, sinkron) di dalam `async def`
                    -> memblokir event loop Uvicorn.
    #2 /products  : full table scan (tanpa index pada category/price),
                    LIKE '%q%' pada name+description, COUNT(*) terpisah,
                    SELECT * (over-fetching), ORDER BY tanpa index.
    #3 /checkout  : panggilan "payment gateway" sinkron (time.sleep) di dalam
                    `async def` + N+1 query untuk validasi item.
    #4 Koneksi SQLite baru dibuat & ditutup di setiap request (tanpa reuse/pragma tuning).


"""
import hashlib
import hmac
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# --------------------------------------------------------------------------
# Konfigurasi
# --------------------------------------------------------------------------
DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent / "ecommerce.db"))
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_TTL_MINUTES = 60
PBKDF2_ITERATIONS = 30_000          # harus sama dengan seed.py
PAYMENT_GATEWAY_LATENCY = 0.02      # 20 ms, simulasi latensi payment gateway eksternal

if not DB_PATH.exists():
    raise RuntimeError(f"Database tidak ditemukan di {DB_PATH}. Jalankan: python seed.py")

app = FastAPI(title="E-Commerce API (BOTTLENECK version)", version="1.0.0")
bearer_scheme = HTTPBearer(auto_error=False)

SORT_OPTIONS = {
    "price_asc": "price ASC",
    "price_desc": "price DESC",
    "newest": "id DESC",
}


# --------------------------------------------------------------------------
# Helper
# --------------------------------------------------------------------------
def get_conn() -> sqlite3.Connection:
    # BOTTLENECK #4: koneksi baru di setiap request
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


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
# Endpoints
# --------------------------------------------------------------------------
@app.get("/health")
async def health():
    return {"status": "ok", "version": "bottleneck"}


@app.post("/login")
async def login(body: LoginRequest):
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT id, username, password_hash, salt FROM users WHERE username = ?",
            (body.username,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # BOTTLENECK #1: operasi CPU-bound sinkron di dalam `async def`
    # -> event loop terblokir selama hashing berlangsung, semua request lain antre.
    candidate = hash_password(body.password, row["salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_TTL_MINUTES)
    token = jwt.encode(
        {"sub": str(row["id"]), "username": row["username"], "exp": expires},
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
    conditions, params = [], []
    if category:
        conditions.append("category = ?")           # tanpa index -> full scan
        params.append(category)
    if q:
        conditions.append("(name LIKE ? OR description LIKE ?)")  # leading wildcard -> full scan
        like = f"%{q}%"
        params += [like, like]
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    conn = get_conn()
    try:
        # BOTTLENECK #2a: COUNT(*) terpisah = scan tabel ke-1
        total = conn.execute(f"SELECT COUNT(*) FROM products {where}", params).fetchone()[0]

        # BOTTLENECK #2b: SELECT * (over-fetching kolom description) + ORDER BY tanpa index
        # = scan tabel ke-2 + sorting di memori. Dieksekusi sinkron di event loop.
        rows = conn.execute(
            f"SELECT * FROM products {where} ORDER BY {SORT_OPTIONS[sort]} LIMIT ? OFFSET ?",
            [*params, page_size, (page - 1) * page_size],
        ).fetchall()
    finally:
        conn.close()

    return {
        "items": [dict(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@app.get("/products/{product_id}")
async def get_product(product_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    finally:
        conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@app.post("/checkout", status_code=201)
async def checkout(body: CheckoutRequest, user_id: int = Depends(get_current_user_id)):
    conn = get_conn()
    try:
        # BOTTLENECK #3a: N+1 query, satu SELECT per item (seharusnya satu query `IN (...)`)
        priced = []
        total = 0.0
        for item in body.items:
            row = conn.execute(
                "SELECT id, price, stock FROM products WHERE id = ?", (item.product_id,)
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
            if row["stock"] < item.quantity:
                raise HTTPException(status_code=409, detail=f"Insufficient stock for product {item.product_id}")
            priced.append((item.product_id, item.quantity, row["price"]))
            total += row["price"] * item.quantity

        # BOTTLENECK #3b: panggilan payment gateway SINKRON di dalam `async def`
        # -> time.sleep() memblokir seluruh event loop (bukan hanya request ini).
        time.sleep(PAYMENT_GATEWAY_LATENCY)

        cur = conn.execute(
            "INSERT INTO orders (user_id, total, status, created_at) VALUES (?, ?, ?, ?)",
            (user_id, round(total, 2), "PAID", datetime.now(timezone.utc).isoformat()),
        )
        order_id = cur.lastrowid
        for product_id, qty, unit_price in priced:
            updated = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (qty, product_id, qty),
            )
            if updated.rowcount == 0:
                conn.rollback()
                raise HTTPException(status_code=409, detail=f"Insufficient stock for product {product_id}")
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, product_id, qty, unit_price),
            )
        conn.commit()
    finally:
        conn.close()

    return {"order_id": order_id, "total": round(total, 2), "status": "PAID", "items": len(priced)}