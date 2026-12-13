"""
explain_plan.py - Tampilkan index & query plan SQLite untuk query /products.
Pemakaian (dari root proyek):
    python scripts/explain_plan.py > reports/explain-plan-before.txt
"""
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "backend" / "ecommerce.db"
WHERE = "category = 'electronics' AND (name LIKE '%smart%' OR description LIKE '%smart%')"

QUERIES = {
    "COUNT(*)  (filter category + keyword)": f"SELECT COUNT(*) FROM products WHERE {WHERE}",
    "LIST sort=price_asc": f"SELECT * FROM products WHERE {WHERE} ORDER BY price ASC LIMIT 20 OFFSET 0",
    "LIST sort=newest": f"SELECT * FROM products WHERE {WHERE} ORDER BY id DESC LIMIT 20 OFFSET 0",
}

conn = sqlite3.connect(DB)
indexes = [r[1] for r in conn.execute("PRAGMA index_list(products)")]
print(f"DB      : {DB.name}")
print(f"Indexes : {indexes if indexes else 'NONE'}\n")
for title, sql in QUERIES.items():
    print(f"[{title}]")
    for row in conn.execute("EXPLAIN QUERY PLAN " + sql):
        print("   ", row[-1])
    print()
conn.close()