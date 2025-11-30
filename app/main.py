# app/main.py
from fastapi import FastAPI, HTTPException
from app.db import get_conn
from app.models import OrderIn
import json
import lib   # IMPORTANT: this imports your legacy lib.py at repo root

app = FastAPI(title="Inventory API")

@app.get("/api/products")
def get_products():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.name, p.sku, p.price, p.stock, p.metadata, c.id as category_id, c.name as category_name
        FROM products p
        LEFT JOIN categories c ON p.category_id = c.id
    """)
    rows = cur.fetchall()
    conn.close()
    products = []
    for r in rows:
        metadata = json.loads(r["metadata"]) if r["metadata"] else {}
        products.append({
            "id": r["id"],
            "name": r["name"],
            "sku": r["sku"],
            "price": r["price"],
            "stock": r["stock"],
            "metadata": metadata,
            "category": {"id": r["category_id"], "name": r["category_name"]} if r["category_id"] else None
        })
    return products

@app.post("/api/order")
def post_order(order: OrderIn):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products WHERE id = ?", (order.product_id,))
    prod = cur.fetchone()
    if not prod:
        conn.close()
        raise HTTPException(status_code=404, detail="Product not found")
    stock = prod["stock"]
    if order.quantity <= 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Quantity must be > 0")
    if order.quantity > stock:
        conn.close()
        raise HTTPException(status_code=400, detail="Insufficient stock")

    # Build a product dict to feed into lib.calculate_price (adapt keys per lib.py)
    product_dict = {
        "id": prod["id"],
        "name": prod["name"],
        "sku": prod["sku"],
        "price": prod["price"],
        "stock": prod["stock"],
        "metadata": json.loads(prod["metadata"]) if prod["metadata"] else {}
    }

    # --- Use legacy pricing logic from lib.py ---
    # This assumes lib.py exposes a function `calculate_price(product, quantity)`.
    # If lib.py has a different function name, replace below accordingly.
    try:
        total = lib.calculate_price(product_dict, order.quantity)
    except AttributeError:
        # fallback: try differently named function (common variation)
        if hasattr(lib, "price_for_order"):
            total = lib.price_for_order(product_dict, order.quantity)
        else:
            # Last resort: if lib exposes a class or different API, raise a clear error
            conn.close()
            raise HTTPException(status_code=500, detail="lib.py pricing function not found; check function name")

    # Update stock
    new_stock = stock - order.quantity
    cur.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, order.product_id))
    conn.commit()
    conn.close()

    return {"product_id": order.product_id, "quantity": order.quantity, "total": total, "remaining_stock": new_stock}
