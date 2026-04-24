import asyncio
import time
import logging
from typing import List
from database import get_supabase
from normalizer import normalizer
from scrapers import BlinkitScraper, ZeptoScraper, SwiggyScraper, BigBasketScraper
from cron.alerts import process_price_alerts
from cache import cache_manager

logger = logging.getLogger(__name__)

# Maximum concurrent scrapers
MAX_CONCURRENT = 3

async def run_scrapers(scrapers: list, product_name: str, pincode: str):
    tasks = [scraper.fetch(product_name, pincode) for scraper in scrapers]
    # Limit concurrency via semaphore in a real app, but for now gather is fine
    # since we only have 4 scrapers total and we will batch products.
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results

async def _base_scrape_job(job_name: str, platforms_to_run: List[str]):
    supabase = get_supabase()
    start_time = time.time()
    errors = []
    total_fetched = 0
    
    # 1. Get all products
    products_resp = supabase.table("products").select("id, name, canonical_name").execute()
    products = products_resp.data if products_resp.data else []
    
    # 2. Get platforms
    platforms_resp = supabase.table("platforms").select("id, name").execute()
    platform_map = {p["name"]: p["id"] for p in platforms_resp.data} if platforms_resp.data else {}

    # 3. Setup scrapers
    scrapers = []
    if "Blinkit" in platforms_to_run: scrapers.append(BlinkitScraper())
    if "Zepto" in platforms_to_run: scrapers.append(ZeptoScraper())
    if "Swiggy" in platforms_to_run: scrapers.append(SwiggyScraper())
    if "BigBasket" in platforms_to_run: scrapers.append(BigBasketScraper())

    pincodes = ["411001", "400001"] # Top pincodes (mocked)

    # 4. Run scrapers
    for pincode in pincodes:
        for product in products:
            try:
                results = await run_scrapers(scrapers, product["name"], pincode)
                
                for idx, result in enumerate(results):
                    scraper_name = scrapers[idx].platform_name
                    
                    if isinstance(result, Exception):
                        errors.append(f"{scraper_name} failed for {product['name']}: {str(result)}")
                        continue
                    
                    for price_res in result:
                        canonical = normalizer.match_product(price_res.product_name, pincode, scraper_name)
                        if not canonical:
                            continue # Normalizer logged it
                            
                        # Find product ID
                        matched_product = next((p for p in products if p["canonical_name"] == canonical), None)
                        if not matched_product:
                            continue
                            
                        total_fetched += 1
                        
                        # Insert price record
                        supabase.table("price_records").insert({
                            "product_id": matched_product["id"],
                            "platform_id": platform_map.get(scraper_name),
                            "pincode": pincode,
                            "price": price_res.price,
                            "original_price": price_res.original_price,
                            "in_stock": price_res.in_stock,
                            "delivery_minutes": price_res.delivery_minutes,
                            "offer_text": price_res.offer_text,
                            "source": "cron"
                        }).execute()
            except Exception as e:
                errors.append(f"Batch failed: {str(e)}")

    duration_ms = int((time.time() - start_time) * 1000)
    status = "failed" if len(errors) > len(products) else ("partial" if errors else "success")
    
    # Log to cron_logs
    try:
        supabase.table("cron_logs").insert({
            "run_at": "now()",
            "platform": "Multiple",
            "products_fetched": total_fetched,
            "errors_count": len(errors),
            "error_details": str(errors)[:1000],
            "duration_ms": duration_ms,
            "status": status
        }).execute()
    except Exception as e:
        logger.error(f"Failed to save cron log: {e}")

    # Process Price Alerts
    try:
        await process_price_alerts()
    except Exception as e:
        logger.error(f"Failed to process alerts: {e}")

    # Invalidate Redis Caches
    try:
        await cache_manager.invalidate_pattern("search:*")
        await cache_manager.invalidate_pattern("trending:*")
        await cache_manager.invalidate_pattern("history:*")
    except Exception as e:
        logger.error(f"Failed to invalidate caches: {e}")

def full_scrape_job():
    logger.info("Starting full scrape job...")
    asyncio.run(_base_scrape_job("Full Scrape", ["Blinkit", "Zepto", "Swiggy", "BigBasket"]))
    logger.info("Finished full scrape job.")

def fast_update_job():
    logger.info("Starting fast update job...")
    asyncio.run(_base_scrape_job("Fast Update", ["Blinkit", "Zepto"]))
    logger.info("Finished fast update job.")

def cleanup_job():
    logger.info("Starting cleanup job...")
    try:
        supabase = get_supabase()
        # Note: supabase-py doesn't have a direct raw SQL executor that isn't RPC. 
        # For MVP we would use an RPC function `cleanup_old_records`. 
        # We will mock the python call assuming RPC exists.
        supabase.rpc("cleanup_old_records", {}).execute()
        
        supabase.table("cron_logs").insert({
            "run_at": "now()",
            "platform": "System",
            "products_fetched": 0,
            "errors_count": 0,
            "duration_ms": 0,
            "status": "success",
            "error_details": "Cleanup job executed via RPC"
        }).execute()
    except Exception as e:
        logger.error(f"Cleanup job failed: {str(e)}")
