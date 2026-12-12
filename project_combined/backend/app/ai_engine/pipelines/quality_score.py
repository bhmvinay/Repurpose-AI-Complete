"""
Content Quality Score: a composite, explainable metric (not a single opaque
model output) combining four signals so the score can be reasoned about and
each component individually improved:

  1. Readability    -- Flesch Reading Ease on the generated text.
  2. Sentiment      -- confidence of the BERT sentiment classifier (a
                        confidently-toned piece reads as more polished than
                        one the model is unsure how to classify).
  3. On-topic       -- Sentence-Transformer cosine similarity between the
                        generated content and its source material.
  4. Length fitness -- how close the output is to the platform's ideal
                        length band (very short/very long content scores
                        lower).

Each is normalized to [0, 1] and combined with fixed weights into a 0-100
score.
"""
import re

from app.ai_engine.pipelines.embeddings import cosine_similarity
from app.ai_engine.pipelines.sentiment import analyze as sentiment_analyze

_WEIGHTS = {"readability": 0.3, "sentiment_confidence": 0.2, "on_topic": 0.35, "length_fitness": 0.15}


def _flesch_reading_ease(text: str) -> float:
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    words = re.findall(r"[A-Za-z']+", text)
    word_count = max(len(words), 1)
    syllables = sum(max(len(re.findall(r"[aeiouyAEIOUY]+", w)), 1) for w in words)
    score = 206.835 - 1.015 * (word_count / sentences) - 84.6 * (syllables / word_count)
    return max(0.0, min(100.0, score))


def _length_fitness(word_count: int, ideal_min: int, ideal_max: int) -> float:
    if ideal_min <= word_count <= ideal_max:
        return 1.0
    distance = min(abs(word_count - ideal_min), abs(word_count - ideal_max))
    band = max(ideal_max - ideal_min, 1)
    return max(0.0, 1 - distance / band)


def score_content(generated_text: str, source_text: str = "", ideal_min: int = 40, ideal_max: int = 300) -> dict:
    word_count = len(generated_text.split())

    readability = _flesch_reading_ease(generated_text) / 100.0
    sentiment = sentiment_analyze(generated_text)
    on_topic = cosine_similarity(generated_text, source_text) if source_text else 0.75
    length_fit = _length_fitness(word_count, ideal_min, ideal_max)

    components = {
        "readability": round(readability, 4),
        "sentiment_confidence": sentiment["confidence"],
        "on_topic": round(max(on_topic, 0.0), 4),
        "length_fitness": round(length_fit, 4),
    }
    overall = sum(components[k] * w for k, w in _WEIGHTS.items())
    return {
        "quality_score": round(overall * 100, 2),
        "components": components,
        "weights": _WEIGHTS,
        "word_count": word_count,
        "sentiment_label": sentiment["label"],
    }
