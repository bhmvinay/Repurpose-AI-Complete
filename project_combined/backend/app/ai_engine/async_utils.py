"""
Async execution helpers.

PyTorch/diffusers/transformers inference is synchronous, blocking Python
code. Running it directly inside an `async def` FastAPI/Celery coroutine
would freeze the event loop for the whole request duration (seconds for
text, tens of seconds for image/video). Every pipeline call is therefore
routed through `run_inference()`, which:

  1. Offloads the blocking call to a dedicated ThreadPoolExecutor (kept
     separate from FastAPI's default executor so AI workloads can't
     starve ordinary request handling).
  2. Bounds *GPU* concurrency with a semaphore sized to
     `AI_MAX_GPU_CONCURRENCY` (default 1) -- most self-hosted GPUs can only
     hold one large-model forward pass at a time without OOM'ing, so this
     serializes GPU work while still letting many requests queue safely.
  3. Measures wall-clock latency for every call and returns it alongside
     the result so callers (the evaluation module, logging, `X-Latency-Ms`
     response headers) can report it without re-instrumenting each pipeline.
"""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, TypeVar

from app.ai_engine.config import model_config
from app.ai_engine.device import resolve_device
from app.core.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")

_pool_size = max(model_config.max_gpu_concurrency, model_config.max_cpu_concurrency)
_executor = ThreadPoolExecutor(max_workers=_pool_size, thread_name_prefix="ai-engine")

_gpu_semaphore: asyncio.Semaphore | None = None


def _get_gpu_semaphore() -> asyncio.Semaphore:
    global _gpu_semaphore
    if _gpu_semaphore is None:
        _gpu_semaphore = asyncio.Semaphore(model_config.max_gpu_concurrency)
    return _gpu_semaphore


async def run_inference(fn: Callable[..., T], *args, **kwargs) -> tuple[T, int]:
    """
    Runs a blocking `fn(*args, **kwargs)` off the event loop and returns
    `(result, latency_ms)`. Serializes access when running on GPU.
    """
    loop = asyncio.get_running_loop()
    on_gpu = resolve_device() == "cuda"
    sem = _get_gpu_semaphore() if on_gpu else None

    async def _call():
        started = time.monotonic()
        result = await loop.run_in_executor(_executor, lambda: fn(*args, **kwargs))
        latency_ms = int((time.monotonic() - started) * 1000)
        return result, latency_ms

    if sem is not None:
        async with sem:
            return await _call()
    return await _call()


def run_batch_sync(fn: Callable[[Any], T], items: list) -> list[T]:
    """Simple sequential batch helper for pipelines without native batching."""
    return [fn(item) for item in items]
