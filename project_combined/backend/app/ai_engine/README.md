# AI Engine (`app.ai_engine`)

Self-hosted implementation of every AI feature in the platform, selected
by setting `AI_PROVIDER_MODE=local` (alongside the existing `mock` and
`live` modes). It plugs into the existing `AIProvider` interface, so
`GenerationService` / Celery task code doesn't know or care which mode is
active.

## Models -> features

| Model                          | Features |
|---------------------------------|----------|
| Whisper large-v3 (faster-whisper)| Speech-to-Text |
| Llama 3 8B-Instruct (or GPT-4)   | Caption, Hashtags, SEO copy, Blog, Email, LinkedIn/Instagram/Twitter/Facebook posts, YouTube description, Video script |
| T5                               | Summarization, Grammar correction, Translation |
| BERT (DistilBERT-SST2)           | Sentiment analysis, one signal in Content Quality Score |
| Sentence-Transformers            | Similarity score, Keyword extraction (KeyBERT-style MMR), "on-topic" signal in Content Quality Score |
| Stable Diffusion XL              | Text-to-Image |
| Stable Video Diffusion           | Text-to-Video (SDXL keyframe -> SVD img2vid) |

## Architecture

```
app/ai_engine/
  config.py          model checkpoint ids, device prefs, cache TTLs (env-driven)
  device.py           CUDA/MPS/CPU resolution + fp16 autocast
  cache.py             model-loader singleton cache + Redis inference-result cache
  async_utils.py       thread-pool + GPU-concurrency semaphore for blocking inference
  model_registry.py    one lazy @singleton_model loader per model
  provider.py           LocalModelProvider(AIProvider) -- the integration point
  pipelines/            one module per capability, built on model_registry
  evaluation/
    metrics.py           ROUGE, BLEU, cosine similarity, latency, accuracy/precision/recall/F1
    benchmark.py          batch harness over the metrics above
```

## Execution model

- **Job-queued features** (everything derived from an uploaded `ContentItem`:
  transcript, summary, caption, hashtags, translation, blog, social posts,
  keywords, SEO, grammar, email, per-platform posts, video script,
  text-to-image, text-to-video) go through the existing `GenerationService`
  -> Celery `GenerationJob` path. `LocalModelProvider`'s methods are plain
  synchronous functions, matching `AIProvider`, since Celery tasks are sync.
- **Direct-response features** (quality score, similarity score, sentiment)
  don't need a ContentItem or job polling -- they're exposed at
  `POST /api/v1/scoring/{quality,similarity,sentiment}` and answer
  synchronously, with the blocking model call offloaded via
  `async_utils.run_inference` so the FastAPI event loop is never blocked.

## GPU / concurrency

- `AI_DEVICE=auto` picks CUDA > MPS > CPU. `AI_USE_FP16=true` loads models
  in fp16 on GPU.
- `AI_MAX_GPU_CONCURRENCY` (default 1) bounds how many inference calls run
  on the GPU at once, since most self-hosted GPUs can't hold multiple large
  forward passes without OOMing; requests beyond that queue behind an
  `asyncio.Semaphore` rather than failing.

## Caching

- Model *loading* is memoized per-process (`@singleton_model`): the first
  request pays the load cost, every later one reuses the same instance.
- Inference *results* are cached in Redis, keyed by a hash of
  `(pipeline, kwargs)`, with a configurable TTL (`AI_CACHE_TTL_SECONDS`,
  default 24h) -- regenerating hashtags for the same transcript with the
  same options is a cache hit, not a repeat GPU call.

## Evaluation

- `evaluation.metrics.generative_report(candidate, reference)` returns
  ROUGE-1/2/L, BLEU, and embedding cosine similarity in one call --
  used to regression-test prompt or checkpoint changes.
- `evaluation.metrics.classification_report(y_true, y_pred)` returns
  accuracy, macro precision/recall/F1, and a per-class breakdown -- used
  for sentiment-model evaluation against a labeled set.
- `evaluation.metrics.latency_tracker` records p50/p95/avg/max latency per
  pipeline on every call (via the `@measure_latency` decorator already
  applied to every `LocalModelProvider` method) and is exposed at
  `GET /api/v1/ai/metrics/latency` (admin/manager only).
- `evaluation.benchmark.evaluate_generative` / `evaluate_classifier` run a
  full labeled test set through a pipeline and aggregate the metrics above.

## Switching to local mode

```
AI_PROVIDER_MODE=local
AI_DEVICE=auto            # or "cuda" to force GPU
AI_LLM_BACKEND=llama3      # or "gpt4" to route text-generation through OpenAI's GPT-4
```

No other code changes are required -- `get_ai_provider()` in
`app/services/ai_provider.py` returns `LocalModelProvider()` and every
existing endpoint, Celery task, and schema keeps working unchanged.

## Note on this environment

This package was developed in a sandboxed container with no network access
and none of `torch`/`transformers`/`diffusers` installed, so every file was
verified with `python -m py_compile` (syntax) and the dependency-light
`evaluation/metrics.py` module was additionally exercised directly
(classification report + latency tracker). Model-loading and generation
code paths should be smoke-tested against a real GPU box with
`requirements.txt` installed before first production deploy.
