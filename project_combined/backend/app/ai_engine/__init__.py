"""
app.ai_engine
=============

Self-hosted AI module suite for the Content Repurposing Platform.

This package is the "real model" counterpart to `app.services.ai_provider`'s
Mock/OpenAI providers: every function here runs an actual open-source model
(Whisper large-v3, Llama 3, BERT, T5, Sentence-Transformers, SDXL, Stable
Video Diffusion) instead of calling a hosted API, and is wired into the rest
of the backend through `app.services.ai_provider.LocalModelProvider`.

Design goals
------------
1. Lazy, singleton model loading (`model_registry.py`) -- nothing heavy
   imports or loads at process start; the first call to a pipeline loads and
   caches the model, subsequent calls reuse it for the life of the worker.
2. GPU-first, CPU-safe (`device.py`) -- every pipeline auto-selects CUDA
   when available, falls back to CPU otherwise, and uses fp16/bf16 on GPU.
3. Async-safe (`async_utils.py`) -- inference is blocking, so every public
   entry point runs off the event loop via a bounded thread pool, which also
   caps GPU concurrency to avoid OOM under load.
4. Response caching (`cache.py`) -- identical (function, input, params)
   calls are served from Redis with a TTL.
5. Evaluation-first (`evaluation/`) -- generative pipelines are scored with
   ROUGE/BLEU/cosine-similarity; classification pipelines report
   accuracy/precision/recall/F1. Latency is measured on every call.

Nothing here imports torch/transformers/diffusers at module scope -- those
are imported lazily inside each loader function, so the rest of the FastAPI
app can boot even where the heavy ML deps aren't installed
(AI_PROVIDER_MODE=mock/live).
"""

from app.ai_engine.provider import LocalModelProvider  # noqa: F401

__all__ = ["LocalModelProvider"]
