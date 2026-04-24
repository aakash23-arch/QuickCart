from pydantic import BaseModel
from typing import List, Optional, Dict

class PriceRecordModel(BaseModel):
    platform: str
    price: float
    original_price: Optional[float]
    delivery: Optional[str]
    in_stock: bool
    offer: Optional[str]
    fetched_at: Optional[str] = None

class ProductResponseModel(BaseModel):
    id: str
    name: str
    category: str
    image_url: Optional[str]
    prices: List[PriceRecordModel]

class SummaryModel(BaseModel):
    lowest: float
    fastest: Optional[str]
    max_saving: float
    spread: float

class SearchResponseModel(BaseModel):
    products: List[ProductResponseModel]
    summary: SummaryModel

class TrendingProductModel(BaseModel):
    id: str
    name: str
    search_count: int
    image_url: Optional[str]

class TrendingResponseModel(BaseModel):
    trending: List[TrendingProductModel]

class HistoryPriceModel(BaseModel):
    date: str
    prices: Dict[str, float]

class ProductHistoryResponseModel(BaseModel):
    product: dict
    price_history: List[HistoryPriceModel]

class SearchLogRequest(BaseModel):
    query: str
    pincode: str

class AlertRequest(BaseModel):
    email: str
    product_id: str
    platform_id: Optional[str] = None
    target_price: float
    pincode: str

class CrowdsourceRequest(BaseModel):
    product_id: str
    platform_id: str
    pincode: str
    price: float
    note: Optional[str] = None
    user_ip: Optional[str] = None
