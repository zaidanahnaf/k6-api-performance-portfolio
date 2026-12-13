"""
seed.py - Generate dummy data untuk E-Commerce API.

Output:
  - backend/ecommerce.db      (SQLite: 20.000 produk, 500 user)
  - k6/data/users.json        (kredensial user untuk k6 SharedArray)

Catatan: tabel `products` SENGAJA tidak memiliki index apapun (selain PK)
agar menjadi bottleneck yang bisa dibuktikan lewat load test.

Pemakaian:
    python backend/seed.py
    python backend/seed.py --products 20000 --users 500
"""
import argparse
import hashlib
import json
import random
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / "ecommerce.db"
DEFAULT_USERS_JSON = BASE_DIR.parent / "k6" / "data" / "users.json"

# HARUS sama dengan nilai di main.py & main_optimized.py
PBKDF2_ITERATIONS = 30_000

CATALOG = {
    "electronics": ["Wireless Earbuds", "Smartwatch", "Bluetooth Speaker", "Power Bank",
                    "Mechanical Keyboard", "Gaming Mouse", "USB-C Hub", "Webcam"],
    "fashion":     ["Denim Jacket", "Running Shoes", "Leather Belt", "Cotton T-Shirt",
                    "Canvas Backpack", "Sunglasses", "Wool Scarf", "Chino Pants"],
    "home":        ["Table Lamp", "Memory Foam Pillow", "Ceramic Vase", "Air Fryer",
                    "Bookshelf", "Curtain Set", "Rice Cooker", "Storage Box"],
    "beauty":      ["Face Serum", "Sunscreen SPF50", "Lip Balm", "Hair Dryer",
                    "Perfume", "Sheet Mask", "Body Lotion", "Makeup Brush Set"],
    "sports":      ["Yoga Mat", "Dumbbell Set", "Football", "Cycling Helmet",
                    "Jump Rope", "Water Bottle", "Tennis Racket", "Resistance Band"],
    "books":       ["Python Handbook", "Mystery Novel", "Cookbook", "History Atlas",
                    "Science Magazine", "Children Storybook", "Self-Help Guide", "Comic Volume"],
    "toys":        ["Building Blocks", "Remote Control Car", "Puzzle 1000pc", "Plush Bear",
                    "Board Game", "Action Figure", "Doll House", "Science Kit"],
    "grocery":     ["Arabica Coffee Beans", "Organic Honey", "Olive Oil", "Instant Noodles",
                    "Green Tea", "Dark Chocolate", "Almond Nuts", "Oat Cereal"],
    "automotive":  ["Car Vacuum Cleaner", "Dash Cam", "Phone Holder", "Seat Cover",
                    "Engine Oil 5W-30", "Tire Inflator", "Wiper Blade", "Jump Starter"],
    "health":      ["Vitamin C 1000mg", "Digital Thermometer", "Blood Pressure Monitor",
                    "First Aid Kit", "Face Mask Box", "Hand Sanitizer", "Massage Gun", "Pill Organizer"],
}
ADJECTIVES = ["Premium", "Ultra", "Eco", "Smart", "Classic", "Pro", "Compact",
              "Deluxe", "Essential", "Advanced", "Lite", "Max"]
DESC_WORDS = ("durable lightweight ergonomic portable reliable stylish modern affordable "
              "versatile high-quality long-lasting easy-to-use waterproof rechargeable "
              "comfortable elegant efficient innovative sturdy minimalist original "
              "certified bestseller authentic warranty included fast shipping available "
              "perfect gift everyday use indoor outdoor family professional beginner "
              "friendly premium material design performance").split()

SCHEMA = """
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL
);

-- BOTTLENECK (by design): tidak ada index pada category / name / price
CREATE TABLE products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sku         TEXT NOT NULL,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    description TEXT NOT NULL,
    price       REAL NOT NULL,
    stock       INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    total      REAL NOT NULL,
    status     TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE order_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity   INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
"""


def hash_password(password: str, salt_hex: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), PBKDF2_ITERATIONS
    ).hex()


def seed_products(conn: sqlite3.Connection, total: int) -> None:
    rng = random.Random(42)  # deterministik -> hasil tes reproducible
    categories = list(CATALOG.keys())
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for i in range(1, total + 1):
        category = categories[(i - 1) % len(categories)]  # merata: 2.000 produk/kategori
        noun = rng.choice(CATALOG[category])
        name = f"{rng.choice(ADJECTIVES)} {noun} {rng.choice('ABCDEFGH')}-{rng.randint(100, 999)}"
        description = " ".join(rng.choices(DESC_WORDS, k=rng.randint(30, 45))).capitalize() + "."
        price = round(rng.uniform(2, 1500), 2)
        stock = rng.randint(5_000, 20_000)  # besar, agar load test tidak kehabisan stok
        rows.append((f"SKU-{i:06d}", name, category, description, price, stock, now))
    conn.executemany(
        "INSERT INTO products (sku, name, category, description, price, stock, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def seed_users(conn: sqlite3.Connection, total: int, users_json: Path) -> None:
    creds, rows = [], []
    for i in range(1, total + 1):
        username, password = f"user{i:04d}", f"Pass@{i:04d}"
        salt = secrets.token_hex(16)
        rows.append((username, hash_password(password, salt), salt))
        creds.append({"username": username, "password": password})
        if i % 100 == 0:
            print(f"  ... {i}/{total} users hashed")
    conn.executemany(
        "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)", rows
    )
    users_json.parent.mkdir(parents=True, exist_ok=True)
    users_json.write_text(json.dumps(creds, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed E-Commerce SQLite database")
    parser.add_argument("--products", type=int, default=20_000)
    parser.add_argument("--users", type=int, default=500)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--users-json", type=Path, default=DEFAULT_USERS_JSON)
    args = parser.parse_args()

    start = time.perf_counter()
    # if args.db.exists():
    #     args.db.unlink()  # hentikan uvicorn dulu jika sedang berjalan (Windows mengunci file)

        # Hapus DB beserta file WAL/SHM sisa (hentikan uvicorn dulu; Windows mengunci file)
    for suffix in ("", "-wal", "-shm", "-journal"):
        leftover = Path(str(args.db) + suffix)
        if leftover.exists():
            leftover.unlink()

    conn = sqlite3.connect(args.db)
    try:
        conn.executescript(SCHEMA)
        print(f"Seeding {args.products} products ...")
        seed_products(conn, args.products)
        print(f"Seeding {args.users} users (PBKDF2 x{PBKDF2_ITERATIONS}) ...")
        seed_users(conn, args.users, args.users_json)
        conn.commit()

        n_p = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        n_u = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        idx = conn.execute("PRAGMA index_list(products)").fetchall()
    finally:
        conn.close()

    print("\n=== SEED SUMMARY ===")
    print(f"DB            : {args.db}")
    print(f"Products      : {n_p}")
    print(f"Users         : {n_u}")
    print(f"users.json    : {args.users_json}")
    print(f"Index products: {idx if idx else 'NONE (intentional bottleneck)'}")
    print(f"Elapsed       : {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()