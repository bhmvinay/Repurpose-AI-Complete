"""
Evaluation metrics shared by every pipeline in the AI engine.

- Generative text quality: ROUGE (1/2/L), BLEU, embedding cosine similarity.
- Classification quality (sentiment, quality-score thresholding): accuracy,
  precision, recall, F1.
- Operational: a `@measure_latency` decorator + a rolling latency tracker,
  used for the SLO/latency numbers surfaced on `/ai/metrics`.

Kept dependency-light: ROUGE/BLEU use `rouge-score` and `sacrebleu`
(both pure-Python/lightweight, no torch requirement), so evaluation can run
even in environments without the heavy generation dependencies installed.
"""
import time
from collections import deque
from functools import wraps
from typing import Callable

import numpy as np


# --- Generative quality -----------------------------------------------------

def rouge_scores(candidate: str, reference: str) -> dict:
    from rouge_score import rouge_scorer

    scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)
    scores = scorer.score(reference, candidate)
    return {
        name: {"precision": round(s.precision, 4), "recall": round(s.recall, 4), "f1": round(s.fmeasure, 4)}
        for name, s in scores.items()
    }


def bleu_score(candidate: str, reference: str) -> float:
    import sacrebleu

    result = sacrebleu.sentence_bleu(candidate, [reference])
    return round(result.score, 4)


def embedding_cosine_similarity(candidate: str, reference: str) -> float:
    from app.ai_engine.pipelines.embeddings import cosine_similarity

    return cosine_similarity(candidate, reference)


def generative_report(candidate: str, reference: str) -> dict:
    """One-call bundle of every generative metric, for regression testing prompts/models."""
    return {
        "rouge": rouge_scores(candidate, reference),
        "bleu": bleu_score(candidate, reference),
        "cosine_similarity": embedding_cosine_similarity(candidate, reference),
    }


# --- Classification quality --------------------------------------------------

def classification_report(y_true: list, y_pred: list, positive_label=None) -> dict:
    """
    Accuracy/precision/recall/F1 without requiring scikit-learn. Supports
    binary or multi-class labels; for multi-class, precision/recall/F1 are
    macro-averaged across classes.
    """
    labels = sorted(set(y_true) | set(y_pred))
    n = len(y_true)
    accuracy = sum(1 for t, p in zip(y_true, y_pred) if t == p) / n if n else 0.0

    per_class = {}
    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if p == label and t == label)
        fp = sum(1 for t, p in zip(y_true, y_pred) if p == label and t != label)
        fn = sum(1 for t, p in zip(y_true, y_pred) if p != label and t == label)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        per_class[str(label)] = {
            "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        }

    macro_precision = float(np.mean([v["precision"] for v in per_class.values()])) if per_class else 0.0
    macro_recall = float(np.mean([v["recall"] for v in per_class.values()])) if per_class else 0.0
    macro_f1 = float(np.mean([v["f1"] for v in per_class.values()])) if per_class else 0.0

    return {
        "accuracy": round(accuracy, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "support": n,
    }


# --- Operational: latency ----------------------------------------------------

class LatencyTracker:
    """Rolling per-pipeline latency window, used for p50/p95/avg reporting."""

    def __init__(self, window: int = 500):
        self._samples: dict[str, deque] = {}
        self._window = window

    def record(self, pipeline: str, latency_ms: float) -> None:
        self._samples.setdefault(pipeline, deque(maxlen=self._window)).append(latency_ms)

    def report(self, pipeline: str | None = None) -> dict:
        names = [pipeline] if pipeline else list(self._samples.keys())
        out = {}
        for name in names:
            samples = list(self._samples.get(name, []))
            if not samples:
                out[name] = {"count": 0}
                continue
            arr = np.array(samples)
            out[name] = {
                "count": len(arr),
                "avg_ms": round(float(arr.mean()), 2),
                "p50_ms": round(float(np.percentile(arr, 50)), 2),
                "p95_ms": round(float(np.percentile(arr, 95)), 2),
                "max_ms": round(float(arr.max()), 2),
            }
        return out


latency_tracker = LatencyTracker()


def measure_latency(pipeline_name: str):
    """Sync decorator: wraps a blocking pipeline call, records latency, and returns the result unchanged."""

    def decorator(fn: Callable):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            started = time.monotonic()
            result = fn(*args, **kwargs)
            latency_tracker.record(pipeline_name, (time.monotonic() - started) * 1000)
            return result

        return wrapper

    return decorator
