"""
Upgrade 2: Redis + in-memory caching layer with auto-fallback.
"""
import os
import time
import json
import logging
from functools import wraps

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CACHE_TTL = int(os.getenv("CACHE_TTL_SECONDS", 15))

redis_client = None
try:
    import redis.asyncio as aioredis
    redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    logger.info("Redis cache connected")
except Exception:
    logger.info("Redis unavailable, using in-memory cache")

_memory_cache = {}
_memory_times = {}

async def get(key: str, default=None):
    if redis_client:
        try:
            val = await redis_client.get(key)
            if val is not None:
                return json.loads(val)
        except Exception:
            pass
    val = _memory_cache.get(key)
    if val is not None and time.time() - _memory_times.get(key, 0) < CACHE_TTL:
        return val
    return default

async def set(key: str, value, ttl=CACHE_TTL):
    if redis_client:
        try:
            await redis_client.setex(key, ttl, json.dumps(value))
        except Exception:
            pass
    _memory_cache[key] = value
    _memory_times[key] = time.time()

async def delete(key: str):
    if redis_client:
        try:
            await redis_client.delete(key)
        except Exception:
            pass
    _memory_cache.pop(key, None)
    _memory_times.pop(key, None)

def cached(ttl=CACHE_TTL):
    def decorator(f):
        @wraps(f)
        async def wrapper(*args, **kwargs):
            cache_key = f"{f.__name__}:{json.dumps(args)}:{json.dumps(kwargs, sort_keys=True)}"
            result = await get(cache_key)
            if result is not None:
                return result
            result = await f(*args, **kwargs)
            await set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator
