from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, HttpUrl


class ProductCreate(BaseModel):
    url: HttpUrl
    target_price: float


class PriceRecordOut(BaseModel):
    id: int
    price: float
    in_stock: bool
    scraped_at: datetime

    class Config:
        from_attributes = True


class ProductOut(BaseModel):
    id: int
    name: Optional[str]
    url: str
    target_price: float
    is_active: bool
    created_at: datetime
    history: List[PriceRecordOut] = []

    class Config:
        from_attributes = True