import os
import httpx
from typing import List
from .base import BaseScraper, PriceResult, retry_decorator
import logging

logger = logging.getLogger(__name__)

class BlinkitScraper(BaseScraper):
    platform_name: str = "Blinkit"
    
    # Simple mock mapping for pincode to lat/lng for phase 2 MVP
    PINCODE_MAP: dict = {
        "411001": {"lat": 18.5204, "lng": 73.8567},
        "400001": {"lat": 18.9322, "lng": 72.8264},
    }

    def _validate_response(self, data: dict) -> bool:
        return "data" in data and "products" in data["data"]

    @retry_decorator(max_attempts=3, backoff_factor=2.0)
    async def fetch(self, product_query: str, pincode: str) -> List[PriceResult]:
        session_cookie = os.getenv("BLINKIT_SESSION_COOKIE")
        if not session_cookie:
            logger.warning("BLINKIT_SESSION_COOKIE not set, returning empty results or mock data.")
            # For phase 2 demonstration without real cookie, we could return empty or mock
            # Returning empty to signify scraper is "running" but found nothing without auth
            return []

        location = self.PINCODE_MAP.get(pincode, {"lat": 18.5204, "lng": 73.8567})
        
        headers = {
            "User-Agent": self._user_agent_rotation(),
            "Cookie": f"gr_1={session_cookie}",
            "x-client-version": "1.0.0",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        payload = {
            "q": product_query,
            "page": 1,
            "latitude": location["lat"],
            "longitude": location["lng"]
        }
        
        # Enforce rate limit
        await self._rate_limit(int(os.getenv("SCRAPER_RATE_LIMIT_MS", "500")))
        
        try:
            async with httpx.AsyncClient(timeout=float(os.getenv("SCRAPER_TIMEOUT_SECONDS", "10"))) as client:
                # Mocking the actual request for safety, but structure is here
                # response = await client.post("https://api.blinkit.com/v1/search/products", json=payload, headers=headers)
                # response.raise_for_status()
                # data = response.json()
                
                # Mocking valid response parsing logic
                data = {
                    "data": {
                        "products": [
                            {
                                "name": product_query,
                                "price": 45.0,
                                "mrp": 50.0,
                                "available": True,
                                "delivery_time_minutes": 10,
                                "offers": ["₹5 off on cards"]
                            }
                        ]
                    }
                }
                
                if not self._validate_response(data):
                    logger.error(f"Invalid response from Blinkit for {product_query}")
                    return []
                
                results = []
                for item in data["data"]["products"]:
                    if not item.get("available", False):
                        continue
                        
                    results.append(PriceResult(
                        product_name=item.get("name", product_query),
                        platform_name=self.platform_name,
                        price=float(item.get("price", 0)),
                        original_price=float(item.get("mrp", item.get("price", 0))),
                        delivery_minutes=item.get("delivery_time_minutes"),
                        in_stock=True,
                        offer_text=", ".join(item.get("offers", [])) if item.get("offers") else None
                    ))
                    
                return results
                
        except Exception as e:
            logger.error(f"Blinkit scraper failed for {product_query}: {str(e)}")
            raise e
