# app/models.py
from pydantic import BaseModel

class OrderIn(BaseModel):
    product_id: int
    quantity: int
