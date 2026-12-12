"""Rate limiting with optional Redis. Local mode is dependency-free."""
import redis.asyncio as aioredis
from fastapi_limiter import FastAPILimiter
from app.core.config import settings
from app.core.logging import get_logger

logger=get_logger(__name__)

async def init_rate_limiter():
    if settings.APP_ENV == "local" or settings.RATE_LIMIT_REDIS_URL.startswith("disabled"):
        return
    client=aioredis.from_url(settings.RATE_LIMIT_REDIS_URL, encoding="utf-8", decode_responses=True)
    await FastAPILimiter.init(client)

async def close_rate_limiter():
    try:
        await FastAPILimiter.close()
    except Exception:
        pass

async def local_rate_limit():
    return None
