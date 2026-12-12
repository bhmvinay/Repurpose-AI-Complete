"""Grammar correction: T5 fine-tuned for grammatical-error-correction (GEC)."""
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_t5_grammar


def correct(text: str) -> dict:
    import torch

    bundle = load_t5_grammar()
    model, tokenizer = bundle["model"], bundle["tokenizer"]

    input_text = f"grammar: {text}"
    inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=512).to(resolve_device())
    with torch.no_grad():
        output_ids = model.generate(**inputs, max_length=512, num_beams=4)
    corrected = tokenizer.decode(output_ids[0], skip_special_tokens=True)
    return {"text": corrected, "original_text": text, "tokens_used": len(corrected.split())}
