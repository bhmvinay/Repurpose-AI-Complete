"""
Device selection for GPU-accelerated inference, with a CPU-safe fallback.

Every pipeline in this package calls `resolve_device()` / `autocast_dtype()`
instead of hardcoding "cuda", so the exact same code path runs correctly on
a GPU inference box in production and on a CPU-only laptop in development
(just slower).
"""
from functools import lru_cache

from app.ai_engine.config import model_config
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def resolve_device() -> str:
    """
    Returns one of "cuda", "mps", or "cpu". Cached because torch's CUDA
    availability check is not free and never changes within a process.
    """
    pref = model_config.device_preference
    if pref in ("cuda", "mps", "cpu"):
        return pref

    try:
        import torch
    except ImportError:
        logger.warning("torch_not_installed_falling_back_to_cpu")
        return "cpu"

    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def autocast_dtype():
    """Returns the torch dtype to load models in: fp16 on GPU, fp32 on CPU."""
    import torch

    device = resolve_device()
    if device in ("cuda", "mps") and model_config.use_fp16:
        return torch.float16
    return torch.float32


def torch_device():
    import torch

    return torch.device(resolve_device())
