"""
Thin async Redis cache wrapper + a `cached` decorator for read-heavy
endpoints (dashboard, analytics, history) where recomputation is
expensive relative to staleness tolerance.
"""
import functools
import hashlib
import json
from typing import Any, Callable, Optional

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Optional[aioredis.Redis] = None


def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL, encoding="utf-8", decode_responses=True
        )
    return _redis_client


async def cache_get(key: str) -> Optional[Any]:
    try:
        client = get_redis()
        raw = await client.get(key)
        return json.loads(raw) if raw else None
    except Exception as exc:  # noqa: BLE001 - cache must never break the request
        logger.warning("cache_get_failed", key=key, error=str(exc))
        return None


async def cache_set(key: str, value: Any, ttl_seconds: int = 300) -> None:
    try:
        client = get_redis()
        await client.set(key, json.dumps(value, default=str), ex=ttl_seconds)
    except Exception as exc:  # noqa: BLE001
        logger.warning("cache_set_failed", key=key, error=str(exc))


async def cache_delete_pattern(pattern: str) -> None:
    try:
        client = get_redis()
        async for k in client.scan_iter(match=pattern):
            await client.delete(k)
    except Exception as exc:  # noqa: BLE001
        logger.warning("cache_invalidate_failed", pattern=pattern, error=str(exc))


def _make_cache_key(prefix: str, args: tuple, kwargs: dict) -> str:
    raw = f"{prefix}:{args}:{sorted(kwargs.items())}"
    digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return f"{prefix}:{digest}"


def cached(prefix: str, ttl_seconds: int = 300):
    """
    Decorator for async service/repository methods whose first positional
    arg (after self) is typically a user/tenant id, keeping cache entries
    naturally scoped per-user.

    Usage:
        @cached("dashboard_overview", ttl_seconds=60)
        async def get_overview(self, user_id: str): ...
    """

    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            key = _make_cache_key(prefix, args[1:], kwargs)  # skip `self`
            hit = await cache_get(key)
            if hit is not None:
                return hit
            result = await func(*args, **kwargs)
            await cache_set(key, result, ttl_seconds)
            return result

        return wrapper

    return decorator
