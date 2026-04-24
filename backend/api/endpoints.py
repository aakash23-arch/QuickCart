from fastapi import APIRouter, Query, Body, Header, HTTPException
from typing import List, Optional
import os
import json
import hashlib
from fastapi import Request
from .models import (
    SearchResponseModel, ProductResponseModel, PriceRecordModel, SummaryModel,
    TrendingResponseModel, TrendingProductModel, ProductHistoryResponseModel,
    HistoryPriceModel, SearchLogRequest, AlertRequest, CrowdsourceRequest
)
from cron.jobs import full_scrape_job
from database import get_supabase
from cache import cache_manager

router = APIRouter()

# Mock data for phase 1 development
MOCK_PRODUCTS = [
    ProductResponseModel(
        id="p1",
        name="Amul Toned Milk",
        category="Dairy",
        image_url="https://picsum.photos/seed/milk/300/300",
        prices=[
            PriceRecordModel(platform="Blinkit", price=32, original_price=35, delivery="8 min", in_stock=True, offer="₹3 off via Paytm", fetched_at="2026-04-24T10:00:00Z"),
            PriceRecordModel(platform="Zepto", price=34, original_price=35, delivery="12 min", in_stock=True, offer=None, fetched_at="2026-04-24T10:00:00Z"),
            PriceRecordModel(platform="Swiggy", price=30, original_price=35, delivery="15 min", in_stock=True, offer="Best Deal", fetched_at="2026-04-23T20:00:00Z"), # 14 hrs ago (red warning)
            PriceRecordModel(platform="BigBasket", price=35, original_price=35, delivery="45 min", in_stock=False, offer=None, fetched_at="2026-04-24T06:00:00Z"), # 6 hrs ago (amber warning)
        ]
    ),
    ProductResponseModel(
        id="p2",
        name="Farm Fresh Eggs (6 pcs)",
        category="Dairy",
        image_url="https://picsum.photos/seed/eggs/300/300",
        prices=[
            PriceRecordModel(platform="Blinkit", price=55, original_price=60, delivery="8 min", in_stock=True, offer=None, fetched_at="2026-04-24T10:00:00Z"),
            PriceRecordModel(platform="Zepto", price=58, original_price=60, delivery="12 min", in_stock=True, offer=None, fetched_at="2026-04-24T10:00:00Z"),
            PriceRecordModel(platform="Swiggy", price=50, original_price=60, delivery="15 min", in_stock=True, offer=None, fetched_at="2026-04-23T20:00:00Z"),
            PriceRecordModel(platform="BigBasket", price=52, original_price=60, delivery="45 min", in_stock=True, offer=None, fetched_at="2026-04-24T06:00:00Z"),
        ]
    )
]

@router.get("/products/search", response_model=SearchResponseModel)
async def search_products(q: str = Query(..., description="Comma separated queries"), pincode: str = Query(...)):
    cache_key = f"search:{hashlib.md5(q.encode()).hexdigest()}:{pincode}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    # Mock search logic
    queries = [x.strip().lower() for x in q.split(",")]
    
    products = MOCK_PRODUCTS # In real life, filter by query
    
    # Calculate mock summary
    lowest = 80 # mock total
    fastest = "8 min"
    max_saving = 15
    spread = 12
    
    response = SearchResponseModel(
        products=products,
        summary=SummaryModel(lowest=lowest, fastest=fastest, max_saving=max_saving, spread=spread)
    )
    
    await cache_manager.set(cache_key, response.model_dump(), ttl_seconds=300)
    return response

@router.get("/products/trending", response_model=TrendingResponseModel)
async def get_trending(pincode: str = Query(...)):
    cache_key = f"trending:{pincode}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    response = TrendingResponseModel(
        trending=[
            TrendingProductModel(id="p1", name="Amul Toned Milk", search_count=542, image_url="https://picsum.photos/seed/milk/300/300"),
            TrendingProductModel(id="p3", name="Aashirvaad Atta 5kg", search_count=430, image_url="https://picsum.photos/seed/atta/300/300"),
            TrendingProductModel(id="p4", name="Maggi 2-Minute Noodles", search_count=390, image_url="https://picsum.photos/seed/maggi/300/300"),
            TrendingProductModel(id="p5", name="Coca Cola 1.25L", search_count=310, image_url="https://picsum.photos/seed/cola/300/300"),
        ]
    )
    await cache_manager.set(cache_key, response.model_dump(), ttl_seconds=3600)
    return response

@router.get("/products/{canonical_name}/history", response_model=ProductHistoryResponseModel)
async def get_history(canonical_name: str, pincode: str = Query(...)):
    cache_key = f"history:{canonical_name}:{pincode}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    response = ProductHistoryResponseModel(
        product={"id": "p1", "name": "Amul Toned Milk", "category": "Dairy", "unit": "1L", "image_url": "https://picsum.photos/seed/milk/300/300", "description": "Fresh toned milk, homogenized and pasteurized."},
        price_history=[
            HistoryPriceModel(date="Mon", prices={"Blinkit": 32, "Zepto": 34, "Swiggy": 30, "BigBasket": 35}),
            HistoryPriceModel(date="Tue", prices={"Blinkit": 32, "Zepto": 33, "Swiggy": 30, "BigBasket": 35}),
            HistoryPriceModel(date="Wed", prices={"Blinkit": 34, "Zepto": 34, "Swiggy": 31, "BigBasket": 34}),
            HistoryPriceModel(date="Thu", prices={"Blinkit": 33, "Zepto": 35, "Swiggy": 31, "BigBasket": 34}),
            HistoryPriceModel(date="Fri", prices={"Blinkit": 32, "Zepto": 34, "Swiggy": 30, "BigBasket": 35}),
        ]
    )
    await cache_manager.set(cache_key, response.model_dump(), ttl_seconds=900)
    return response

@router.post("/search-log")
async def log_search(data: SearchLogRequest):
    return {"logged": True}

@router.post("/alerts")
async def set_alert(data: AlertRequest):
    supabase = get_supabase()
    res = supabase.table("price_alerts").insert({
        "email": data.email,
        "product_id": data.product_id,
        "platform_id": data.platform_id,
        "target_price": data.target_price,
        "pincode": data.pincode
    }).execute()
    return {"alert_id": res.data[0]["id"] if res.data else "mock_id", "success": True}

@router.post("/crowdsource")
async def add_crowdsourced_price(request: Request, data: CrowdsourceRequest):
    client_ip = request.client.host if request.client else "unknown"
    user_ip = data.user_ip or client_ip
    
    # Simple IP check (in real app, use redis rate limit)
    # redis.get(f"rate_limit:{user_ip}")
    
    supabase = get_supabase()
    supabase.table("price_records").insert({
        "product_id": data.product_id,
        "platform_id": data.platform_id,
        "pincode": data.pincode,
        "price": data.price,
        "source": "crowdsource",
        "offer_text": data.note
    }).execute()
    
    return {"success": True, "message": "Thanks for updating the price!"}

# --- ADMIN ENDPOINTS ---

def verify_admin(admin_secret: str = Header(...)):
    expected_secret = os.getenv("ADMIN_SECRET", "supersecret")
    if admin_secret != expected_secret:
        raise HTTPException(status_code=403, detail="Invalid admin secret")
    return True

@router.post("/admin/cron/trigger")
async def trigger_cron(admin_secret: str = Header(...)):
    verify_admin(admin_secret)
    # Trigger as background task or directly run
    from threading import Thread
    Thread(target=full_scrape_job).start()
    return {"job_id": "manual_trigger", "status": "triggered"}

@router.get("/admin/cron/logs")
async def get_cron_logs(limit: int = 20, admin_secret: str = Header(...)):
    verify_admin(admin_secret)
    supabase = get_supabase()
    res = supabase.table("cron_logs").select("*").order("run_at", desc=True).limit(limit).execute()
    return {"logs": res.data if res.data else []}

@router.get("/admin/products/unmatched")
async def get_unmatched(limit: int = 50, admin_secret: str = Header(...)):
    verify_admin(admin_secret)
    supabase = get_supabase()
    res = supabase.table("unmatched_products").select("*").order("first_seen", desc=True).limit(limit).execute()
    return {"unmatched": res.data if res.data else []}

@router.get("/admin/scraper-health")
async def get_scraper_health(admin_secret: str = Header(...)):
    verify_admin(admin_secret)
    supabase = get_supabase()
    # Mocking health logic, would normally aggregate cron_logs
    return {
        "platforms": {
            "Blinkit": {"last_success": "2026-04-24T10:00:00Z", "is_healthy": True},
            "Zepto": {"last_success": "2026-04-24T10:00:00Z", "is_healthy": True},
            "Swiggy": {"last_success": "2026-04-24T10:00:00Z", "is_healthy": True},
            "BigBasket": {"last_success": "2026-04-24T10:00:00Z", "is_healthy": True}
        }
    }

@router.post("/admin/unmatched/{id}/add-product")
async def add_unmatched_product(id: str, data: dict = Body(...), admin_secret: str = Header(...)):
    verify_admin(admin_secret)
    supabase = get_supabase()
    # Get unmatched record
    res = supabase.table("unmatched_products").select("*").eq("id", id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Unmatched product not found")
        
    canonical_name = data.get("canonical_name")
    if not canonical_name:
        raise HTTPException(status_code=400, detail="canonical_name required")
        
    # Insert new product
    supabase.table("products").insert({
        "name": data.get("name", canonical_name.replace("-", " ")),
        "canonical_name": canonical_name,
        "category": data.get("category", "Uncategorized"),
        "unit": data.get("unit", "1 pc"),
        "image_url": data.get("image_url")
    }).execute()
    
    # Delete from unmatched
    supabase.table("unmatched_products").delete().eq("id", id).execute()
    
    return {"success": True, "product": canonical_name}

@router.get("/health")
async def health_check():
    supabase = get_supabase()
    db_status = "connected"
    try:
        supabase.table("platforms").select("id").limit(1).execute()
    except Exception:
        db_status = "disconnected"
        
    redis_status = "connected" if cache_manager.client else "disconnected"
    
    return {
        "status": "ok",
        "db": db_status,
        "redis": redis_status,
        "last_scrape": "unknown" # in real life fetch from cron_logs
    }
