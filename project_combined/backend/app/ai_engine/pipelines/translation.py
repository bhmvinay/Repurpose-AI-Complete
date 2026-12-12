"""Translation via a T5-family Seq2Seq model (swappable for NLLB-200/mT5)."""
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_t5_translator

_LANG_NAMES = {
    "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese",
    "hi": "Hindi", "ja": "Japanese", "zh": "Chinese", "ar": "Arabic", "ru": "Russian",
    "ko": "Korean", "nl": "Dutch",
}


def translate(text: str, target_language: str) -> dict:
    import torch

    bundle = load_t5_translator()
    model, tokenizer = bundle["model"], bundle["tokenizer"]

    lang_name = _LANG_NAMES.get(target_language.lower(), target_language)
    input_text = f"translate English to {lang_name}: {text}"
    inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=512).to(resolve_device())
    with torch.no_grad():
        output_ids = model.generate(**inputs, max_length=512, num_beams=4)
    translated = tokenizer.decode(output_ids[0], skip_special_tokens=True)
    return {
        "text": translated,
        "source_language": "en",
        "target_language": target_language,
        "tokens_used": len(translated.split()),
    }
