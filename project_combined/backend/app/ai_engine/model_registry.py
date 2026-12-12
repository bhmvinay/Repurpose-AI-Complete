"""
Lazy singleton loaders for every model backing this platform's AI features.

Each function is decorated with `@singleton_model`: the first call imports
the heavy library (torch/transformers/diffusers), downloads/loads the
checkpoint onto the resolved device, and caches the instance for the life
of the process. Every subsequent call is a dict lookup.

Models
------
- Whisper large-v3            -> speech_to_text.py
- Llama 3 (8B-Instruct)        -> generation_llm.py (primary open text engine)
- GPT-4 (OpenAI API, optional) -> generation_llm.py (opt-in strongest-model path)
- BERT (DistilBERT-SST2)       -> sentiment.py
- T5 (base / grammar-tuned)    -> summarization.py, grammar.py, translation.py
- Sentence-Transformers        -> embeddings.py (similarity, keyword ranking)
- Stable Diffusion XL          -> image_generation.py
- Stable Video Diffusion       -> video_generation.py
"""
from app.ai_engine.cache import singleton_model
from app.ai_engine.config import model_config
from app.ai_engine.device import autocast_dtype, resolve_device


@singleton_model
def load_whisper():
    """Whisper large-v3 via faster-whisper (CTranslate2) for fast CPU/GPU inference."""
    from faster_whisper import WhisperModel

    device = resolve_device()
    compute_type = model_config.whisper_compute_type if device == "cuda" else "int8"
    return WhisperModel(
        model_config.whisper_model_id,
        device="cuda" if device == "cuda" else "cpu",
        compute_type=compute_type,
        download_root=model_config.hf_cache_dir,
    )


@singleton_model
def load_llama3():
    """Llama 3 8B-Instruct, the default self-hosted engine for open-ended generation."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_config.llama_model_id, cache_dir=model_config.hf_cache_dir)
    model = AutoModelForCausalLM.from_pretrained(
        model_config.llama_model_id,
        cache_dir=model_config.hf_cache_dir,
        torch_dtype=autocast_dtype(),
        device_map="auto" if resolve_device() == "cuda" else None,
    )
    if resolve_device() != "cuda":
        model.to(resolve_device())
    model.eval()
    return {"model": model, "tokenizer": tokenizer}


@singleton_model
def load_t5_summarizer():
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    tokenizer = T5Tokenizer.from_pretrained(model_config.t5_summarization_model_id, cache_dir=model_config.hf_cache_dir)
    model = T5ForConditionalGeneration.from_pretrained(
        model_config.t5_summarization_model_id, cache_dir=model_config.hf_cache_dir
    ).to(resolve_device())
    model.eval()
    return {"model": model, "tokenizer": tokenizer}


@singleton_model
def load_t5_grammar():
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    tokenizer = T5Tokenizer.from_pretrained(model_config.t5_grammar_model_id, cache_dir=model_config.hf_cache_dir)
    model = T5ForConditionalGeneration.from_pretrained(
        model_config.t5_grammar_model_id, cache_dir=model_config.hf_cache_dir
    ).to(resolve_device())
    model.eval()
    return {"model": model, "tokenizer": tokenizer}


@singleton_model
def load_t5_translator():
    """
    Uses a multilingual T5 checkpoint. In production this can be swapped
    for NLLB-200 / mT5 via T5_TRANSLATION_MODEL_ID without touching
    pipeline code, since both expose the same Seq2Seq generate() API.
    """
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    tokenizer = T5Tokenizer.from_pretrained(model_config.t5_translation_model_id, cache_dir=model_config.hf_cache_dir)
    model = T5ForConditionalGeneration.from_pretrained(
        model_config.t5_translation_model_id, cache_dir=model_config.hf_cache_dir
    ).to(resolve_device())
    model.eval()
    return {"model": model, "tokenizer": tokenizer}


@singleton_model
def load_bert_sentiment():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_config.bert_sentiment_model_id, cache_dir=model_config.hf_cache_dir)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_config.bert_sentiment_model_id, cache_dir=model_config.hf_cache_dir
    ).to(resolve_device())
    model.eval()
    return {"model": model, "tokenizer": tokenizer}


@singleton_model
def load_sentence_transformer():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        model_config.sentence_transformer_model_id, cache_folder=model_config.hf_cache_dir, device=resolve_device()
    )


@singleton_model
def load_sdxl():
    from diffusers import StableDiffusionXLPipeline

    pipe = StableDiffusionXLPipeline.from_pretrained(
        model_config.sdxl_model_id, torch_dtype=autocast_dtype(), cache_dir=model_config.hf_cache_dir
    )
    pipe = pipe.to(resolve_device())
    if resolve_device() == "cuda":
        pipe.enable_attention_slicing()
    return pipe


@singleton_model
def load_svd():
    from diffusers import StableVideoDiffusionPipeline

    pipe = StableVideoDiffusionPipeline.from_pretrained(
        model_config.svd_model_id, torch_dtype=autocast_dtype(), cache_dir=model_config.hf_cache_dir
    )
    pipe = pipe.to(resolve_device())
    if resolve_device() == "cuda":
        pipe.enable_model_cpu_offload()
    return pipe
