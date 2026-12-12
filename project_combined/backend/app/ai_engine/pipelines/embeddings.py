"""
Sentence-Transformers embeddings: the shared building block behind
similarity scoring, keyword extraction (KeyBERT-style), and content
quality scoring's "on-topic" signal.
"""
import numpy as np

from app.ai_engine.model_registry import load_sentence_transformer


def encode(texts: list[str]) -> "np.ndarray":
    model = load_sentence_transformer()
    return model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)


def cosine_similarity(text_a: str, text_b: str) -> float:
    vecs = encode([text_a, text_b])
    score = float(np.dot(vecs[0], vecs[1]))  # vectors are pre-normalized -> dot == cosine
    return round(score, 4)


def similarity_score(text_a: str, text_b: str) -> dict:
    score = cosine_similarity(text_a, text_b)
    return {"similarity": score, "similarity_percent": round(score * 100, 2)}
