"""
Batch evaluation harness: runs a list of (input, reference) pairs through a
pipeline function and aggregates the metrics from `metrics.py`. Used by the
`/api/v1/ai/evaluate` endpoint and by offline regression scripts when a
prompt template or model checkpoint changes.
"""
from typing import Callable

from app.ai_engine.evaluation.metrics import classification_report, generative_report


def evaluate_generative(pipeline_fn: Callable[[str], str], cases: list[dict]) -> dict:
    """
    `cases`: [{"input": ..., "reference": ...}, ...]
    Returns per-case metrics plus corpus-level averages.
    """
    per_case = []
    for case in cases:
        candidate = pipeline_fn(case["input"])
        report = generative_report(candidate, case["reference"])
        per_case.append({"input": case["input"], "candidate": candidate, **report})

    if per_case:
        avg_rouge_l_f1 = sum(c["rouge"]["rougeL"]["f1"] for c in per_case) / len(per_case)
        avg_bleu = sum(c["bleu"] for c in per_case) / len(per_case)
        avg_cosine = sum(c["cosine_similarity"] for c in per_case) / len(per_case)
    else:
        avg_rouge_l_f1 = avg_bleu = avg_cosine = 0.0

    return {
        "cases": per_case,
        "aggregate": {
            "avg_rougeL_f1": round(avg_rouge_l_f1, 4),
            "avg_bleu": round(avg_bleu, 4),
            "avg_cosine_similarity": round(avg_cosine, 4),
        },
    }


def evaluate_classifier(pipeline_fn: Callable[[str], str], cases: list[dict]) -> dict:
    """`cases`: [{"input": ..., "label": ...}, ...]"""
    y_true = [c["label"] for c in cases]
    y_pred = [pipeline_fn(c["input"]) for c in cases]
    return classification_report(y_true, y_pred)
