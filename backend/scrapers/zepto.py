import os
import json
import httpx
from typing import List
from .base import BaseScraper, PriceResult, retry_decorator
import logging

logger = logging.getLogger(__name__)

class ZeptoScraper(BaseScraper):
    platform_name: str = "Zepto"

    def _validate_response(self, data: dict) -> bool:
        return "products" in data

    @retry_decorator(max_attempts=3, backoff_factor=2.0)
    async def fetch(self, product_query: str, pincode: str) -> List[PriceResult]:
        device_id = os.getenv("ZEPTO_DEVICE_ID")
        store_map_str = os.getenv("ZEPTO_STORE_MAP", "{}")
        
        try:
            store_map = json.loads(store_map_str)
        except Exception:
            store_map = {}
            
        store_id = store_map.get(pincode, "mock_store_id")

        if not device_id:
            logger.warning("ZEPTO_DEVICE_ID not set, using mock data mode.")
            # return [] # For actual implementation

        headers = {
            "User-Agent": self._user_agent_rotation(),
            "x-device-id": device_id or "mock_device",
            "x-store-id": store_id,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        payload = {
            "q": product_query,
            "store_id": store_id
        }
        
        await self._rate_limit(int(os.getenv("SCRAPER_RATE_LIMIT_MS", "400")))
        
        try:
            async with httpx.AsyncClient(timeout=float(os.getenv("SCRAPER_TIMEOUT_SECONDS", "10"))) as client:
                # Mocking the actual request for safety, but structure is here
                # response = await client.post("https://api.zeptonow.com/api/v3/search", json=payload, headers=headers)
                # response.raise_for_status()
                # data = response.json()
                
                # Mocking valid response parsing logic
                data = {
                    "products": [
                        {
                            "name": product_query,
                            "selling_price": 46.0,
                            "mrp": 50.0,
                            "in_stock": True,
                            "delivery_time": "12 mins",
                            "discount_text": "₹4 off"
                        }
                    ]
                }
                
                if not self._validate_response(data):
                    logger.error(f"Invalid response from Zepto for {product_query}")
                    return []
                
                results = []
                for item in data["products"]:
                    if not item.get("in_stock", False):
                        continue
                        
                    delivery_str = str(item.get("delivery_time", "0"))
                    delivery_mins = int(''.join(filter(str.isdigit, delivery_str))) if any(c.isdigit() for c in delivery_str) else None

                    results.append(PriceResult(
                        product_name=item.get("name", product_query),
                        platform_name=self.platform_name,
                        price=float(item.get("selling_price", 0)),
                        original_price=float(item.get("mrp", item.get("selling_price", 0))),
                        delivery_minutes=delivery_mins,
                        in_stock=True,
                        offer_text=item.get("discount_text")
                    ))
                    
                return results
                
        except Exception as e:
            logger.error(f"Zepto scraper failed for {product_query}: {str(e)}")
            raise e
