"""
Model registry configuration for the self-hosted AI engine.

Kept separate from `app.core.config.Settings` so that switching model
checkpoints, quantization, or cache directories never requires touching the
main application settings (which are validated at API-process start-up and
shared with non-AI code). This module is only imported when
`AI_PROVIDER_MODE=local`.
"""
import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class ModelConfig:
    # --- Speech-to-Text ---
    whisper_model_id: str = field(default_factory=lambda: _env("WHISPER_MODEL_ID", "openai/whisper-large-v3"))
    whisper_compute_type: str = field(default_factory=lambda: _env("WHISPER_COMPUTE_TYPE", "float16"))

    # --- LLM (chat/instruct) used for open-generation tasks: caption, blog,
    # email, social posts, video script, SEO copy. GPT-4 is included as an
    # optional API-backed fallback when a task needs the strongest available
    # model and OPENAI_API_KEY is configured; Llama 3 is the default
    # self-hosted engine. ---
    llm_backend: str = field(default_factory=lambda: _env("AI_LLM_BACKEND", "llama3"))  # "llama3" | "gpt4"
    llama_model_id: str = field(default_factory=lambda: _env("LLAMA_MODEL_ID", "meta-llama/Meta-Llama-3-8B-Instruct"))
    gpt4_model_id: str = field(default_factory=lambda: _env("GPT4_MODEL_ID", "gpt-4"))

    # --- Summarization / Grammar / Translation (encoder-decoder) ---
    t5_summarization_model_id: str = field(
        default_factory=lambda: _env("T5_SUMMARIZATION_MODEL_ID", "google-t5/t5-base")
    )
    t5_grammar_model_id: str = field(
        default_factory=lambda: _env("T5_GRAMMAR_MODEL_ID", "vennify/t5-base-grammar-correction")
    )
    t5_translation_model_id: str = field(
        default_factory=lambda: _env("T5_TRANSLATION_MODEL_ID", "google-t5/t5-base")
    )

    # --- BERT family: sentiment + keyword/relevance scoring ---
    bert_sentiment_model_id: str = field(
        default_factory=lambda: _env("BERT_SENTIMENT_MODEL_ID", "distilbert-base-uncased-finetuned-sst-2-english")
    )

    # --- Sentence Transformers: embeddings for similarity, keyword
    # extraction (KeyBERT-style), semantic hashtag ranking, quality scoring ---
    sentence_transformer_model_id: str = field(
        default_factory=lambda: _env("SENTENCE_TRANSFORMER_MODEL_ID", "sentence-transformers/all-MiniLM-L6-v2")
    )

    # --- Diffusion: text-to-image / text-to-video ---
    sdxl_model_id: str = field(
        default_factory=lambda: _env("SDXL_MODEL_ID", "stabilityai/stable-diffusion-xl-base-1.0")
    )
    svd_model_id: str = field(
        default_factory=lambda: _env("SVD_MODEL_ID", "stabilityai/stable-video-diffusion-img2vid-xt")
    )

    # --- Runtime ---
    device_preference: str = field(default_factory=lambda: _env("AI_DEVICE", "auto"))  # "auto"|"cuda"|"mps"|"cpu"
    use_fp16: bool = field(default_factory=lambda: _env_bool("AI_USE_FP16", True))
    hf_cache_dir: str = field(default_factory=lambda: _env("HF_HOME", "/app/.cache/huggingface"))
    max_gpu_concurrency: int = field(default_factory=lambda: int(_env("AI_MAX_GPU_CONCURRENCY", "1")))
    max_cpu_concurrency: int = field(default_factory=lambda: int(_env("AI_MAX_CPU_CONCURRENCY", "4")))
    inference_cache_ttl_seconds: int = field(default_factory=lambda: int(_env("AI_CACHE_TTL_SECONDS", "86400")))


model_config = ModelConfig()
