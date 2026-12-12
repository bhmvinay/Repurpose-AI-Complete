"""Sentiment analysis: DistilBERT fine-tuned on SST-2 (positive/negative + confidence)."""
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_bert_sentiment


def analyze(text: str) -> dict:
    import torch

    bundle = load_bert_sentiment()
    model, tokenizer = bundle["model"], bundle["tokenizer"]

    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512).to(resolve_device())
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1)[0]
    label_id = int(torch.argmax(probs))
    label = model.config.id2label[label_id].lower()
    return {
        "label": label,
        "confidence": round(float(probs[label_id]), 4),
        "scores": {model.config.id2label[i].lower(): round(float(p), 4) for i, p in enumerate(probs)},
    }
