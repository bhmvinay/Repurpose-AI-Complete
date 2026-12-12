"""
Two independent caching layers used across the AI engine:

1. `@singleton_model` -- an in-process, thread-safe memoizer for model
   *loaders*. Loading Whisper/Llama/SDXL/etc. is expensive (seconds to
   minutes and gigabytes of VRAM), so each loader function runs at most
   once per worker process, regardless of how many requests hit it.

2. `InferenceCache` -- a Redis-backed cache for *inference results*, keyed
   by a hash of (function name, input text/content hash, params). This
   turns "regenerate hashtags for the same transcript with the same
   platform/count" into a cache hit instead of a repeated GPU call, and
   is what actually saves cost/latency at the API layer (model-loading
   caching alone doesn't help repeat *requests*, only repeat *cold starts*).

Both layers degrade gracefully: if Redis is unreachable, `InferenceCache`
just misses (logs a warning) rather than failing the request.
"""
import hashlib
import json
import threading
from functools import wraps
from typing import Any, Callable

from app.ai_engine.config import model_config
from app.core.logging import get_logger

logger = get_logger(__name__)

_model_lock = threading.Lock()


def singleton_model(loader: Callable[[], Any]) -> Callable[[], Any]:
    """
    Decorator for zero-argument model loader functions. Thread-safe
    double-checked locking so concurrent first-requests (e.g. two Celery
    worker threads both need Whisper at once) don't load the model twice.
    """
    cache: dict[str, Any] = {}

    @wraps(loader)
    def wrapper():
        if "instance" in cache:
            return cache["instance"]
        with _model_lock:
            if "instance" not in cache:
                logger.info("loading_model", loader=loader.__name__)
                cache["instance"] = loader()
                logger.info("model_loaded", loader=loader.__name__)
        return cache["instance"]

    wrapper.is_loaded = lambda: "instance" in cache  # type: ignore[attr-defined]
    return wrapper


def _cache_key(namespace: str, payload: dict) -> str:
    blob = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    digest = hashlib.sha256(blob).hexdigest()
    return f"ai_engine:cache:{namespace}:{digest}"


class InferenceCache:
    """Thin async wrapper around the app's Redis instance for AI results."""

    def __init__(self):
        self._redis = None

    async def _client(self):
        if self._redis is None:
            import redis.asyncio as aioredis

            from app.core.config import settings

            self._redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return self._redis

    async def get(self, namespace: str, payload: dict) -> dict | None:
        try:
            client = await self._client()
            raw = await client.get(_cache_key(namespace, payload))
            return json.loads(raw) if raw else None
        except Exception as exc:  # noqa: BLE001
            logger.warning("inference_cache_get_failed", error=str(exc))
            return None

    async def set(self, namespace: str, payload: dict, result: dict) -> None:
        try:
            client = await self._client()
            await client.set(
                _cache_key(namespace, payload),
                json.dumps(result, default=str),
                ex=model_config.inference_cache_ttl_seconds,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("inference_cache_set_failed", error=str(exc))


inference_cache = InferenceCache()


def cached_inference(namespace: str):
    """
    Decorator for the *async* provider methods in `provider.py`. Wraps a
    coroutine function so that identical (namespace, kwargs) calls are
    served from Redis instead of re-running the model.
    """

    def decorator(fn: Callable):
        @wraps(fn)
        async def wrapper(*args, **kwargs):
            cache_payload = {k: v for k, v in kwargs.items()}
            hit = await inference_cache.get(namespace, cache_payload)
            if hit is not None:
                return {**hit, "cache_hit": True}
            result = await fn(*args, **kwargs)
            await inference_cache.set(namespace, cache_payload, result)
            return result

        return wrapper

    return decorator
