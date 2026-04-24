import os
import json
import logging
from typing import Optional, Any
import redis.asyncio as redis

logger = logging.getLogger(__name__)

# Fallback in-memory cache if Redis is unavailable
_memory_cache = {}

class CacheManager:
    def __init__(self):
        self.redis_url = os.getenv("REDIS_URL")
        self.client = None
        if self.redis_url:
            try:
                self.client = redis.from_url(self.redis_url, decode_responses=True)
                logger.info("Redis cache initialized.")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                self.client = None
        else:
            logger.warning("REDIS_URL not set. Falling back to in-memory cache (not suitable for multi-worker production).")

    async def get(self, key: str) -> Optional[Any]:
        if self.client:
            try:
                val = await self.client.get(key)
                if val:
                    return json.loads(val)
            except Exception as e:
                logger.error(f"Redis get error: {e}")
        else:
            return _memory_cache.get(key)
        return None

    async def set(self, key: str, value: Any, ttl_seconds: int = 300):
        if self.client:
            try:
                await self.client.set(key, json.dumps(value), ex=ttl_seconds)
            except Exception as e:
                logger.error(f"Redis set error: {e}")
        else:
            _memory_cache[key] = value

    async def invalidate_pattern(self, pattern: str):
        if self.client:
            try:
                keys = []
                async for key in self.client.scan_iter(match=pattern):
                    keys.append(key)
                if keys:
                    await self.client.delete(*keys)
                    logger.info(f"Invalidated {len(keys)} keys matching pattern: {pattern}")
            except Exception as e:
                logger.error(f"Redis invalidate error: {e}")
        else:
            # Simple fallback memory cache invalidation (exact match or simple startswith for mock patterns)
            keys_to_del = [k for k in _memory_cache.keys() if k.startswith(pattern.replace("*", ""))]
            for k in keys_to_del:
                del _memory_cache[k]

cache_manager = CacheManager()
