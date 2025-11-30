# migration.py
import json
import sqlite3
from pathlib import Path

DB_PATH = Path("inventory.db")
INVENTORY_JSON = Path("inventory.json")
CATEGORIES_JSON = Path("categories.json")

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    sku TEXT,
    category_id INTEGER,
    price REAL NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    metadata TEXT,
    FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL
);
"""

def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def main():
    if DB_PATH.exists():
        print(f"{DB_PATH} exists — removing and recreating.")
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executescript(SCHEMA)

    categories = load_json(CATEGORIES_JSON)
    # Expect categories as list of dicts with id,name,description or adapt if different
    for cat in categories:
        cur.execute(
            "INSERT INTO categories (id, name, description) VALUES (?, ?, ?)",
            (cat.get("id"), cat.get("name"), cat.get("description"))
        )

    inventory = load_json(INVENTORY_JSON)
    # Expect inventory as list of product dicts. adjust keys if necessary
    for p in inventory:
        cur.execute(
            "INSERT INTO products (id, name, sku, category_id, price, stock, metadata) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                p.get("id"),
                p.get("name"),
                p.get("sku"),
                p.get("category_id"),
                p.get("price"),
                p.get("stock", 0),
                json.dumps(p.get("metadata", {}))
            )
        )

    conn.commit()
    conn.close()
    print("Migration completed. DB:", DB_PATH)

if __name__ == "__main__":
    main()
