import asyncio
import random
from typing import List, Optional, Any, Callable, Awaitable
from pydantic import BaseModel
from functools import wraps
import httpx
import logging

logger = logging.getLogger(__name__)

class PriceResult(BaseModel):
    product_name: str
    platform_name: str
    price: float
    original_price: Optional[float] = None
    delivery_minutes: Optional[int] = None
    in_stock: bool = True
    offer_text: Optional[str] = None

class BaseScraper(BaseModel):
    platform_name: str
    
    # Common user agents to rotate
    user_agents: List[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (iPad; CPU OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Android 14; Mobile; rv:121.0) Gecko/121.0 Firefox/121.0",
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    ]

    def _user_agent_rotation(self) -> str:
        return random.choice(self.user_agents)

    async def _rate_limit(self, delay_ms: int):
        await asyncio.sleep(delay_ms / 1000.0)

    def _validate_response(self, data: dict) -> bool:
        # Override in child classes for specific validation
        return True

    async def fetch(self, product_query: str, pincode: str) -> List[PriceResult]:
        raise NotImplementedError("fetch method must be implemented by subclasses")

def retry_decorator(max_attempts: int = 3, backoff_factor: float = 2.0):
    def decorator(func: Callable[..., Awaitable[Any]]):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            delay = 2.0
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except httpx.HTTPStatusError as e:
                    if e.response.status_code in [429, 500, 502, 503]:
                        logger.warning(f"Attempt {attempt + 1}/{max_attempts} failed with {e.response.status_code} for {func.__name__}. Retrying in {delay}s...")
                        if attempt == max_attempts - 1:
                            raise
                        await asyncio.sleep(delay)
                        delay *= backoff_factor
                    else:
                        raise
                except Exception as e:
                    logger.warning(f"Attempt {attempt + 1}/{max_attempts} failed with error {str(e)} for {func.__name__}. Retrying in {delay}s...")
                    if attempt == max_attempts - 1:
                        raise
                    await asyncio.sleep(delay)
                    delay *= backoff_factor
        return wrapper
    return decorator
