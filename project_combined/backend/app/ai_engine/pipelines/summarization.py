"""
T5-based extractive/abstractive summarization -- the lightweight, low-latency
path. `generation_llm.summarize_llm` is the higher-quality Llama-3 alternative;
`app.ai_engine.provider.LocalModelProvider.summarize` picks between them based
on `style`/length via config, defaulting to this faster T5 path.
"""
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_t5_summarizer


def summarize(text: str, max_length: int, style: str) -> dict:
    import torch

    bundle = load_t5_summarizer()
    model, tokenizer = bundle["model"], bundle["tokenizer"]

    input_text = f"summarize: {text}"
    inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=1024).to(resolve_device())
    with torch.no_grad():
        output_ids = model.generate(
            **inputs, max_length=max_length, min_length=max(10, max_length // 4),
            num_beams=4, length_penalty=2.0, early_stopping=True,
        )
    summary = tokenizer.decode(output_ids[0], skip_special_tokens=True)
    if style == "bullet_points":
        sentences = [s.strip() for s in summary.replace("\n", " ").split(". ") if s.strip()]
        summary = "\n".join(f"• {s.rstrip('.')}." for s in sentences)
    return {"text": summary, "tokens_used": len(summary.split())}
