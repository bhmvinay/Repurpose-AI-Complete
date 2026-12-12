"""Summarization evaluation for 50 transcripts and reference summaries.

The script compares the existing T5-base pipeline, BART-large-CNN, PEGASUS-CNN/
Dailymail, GPT-4o, and TextRank. It requires a real corpus supplied with
--input; it never creates or fabricates evaluation records.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from pathlib import Path
from typing import Iterable

import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine.pipelines import summarization as t5_pipeline


GPT4O_MODEL = "gpt-4o"
GPT4O_PROMPT = (
    "Summarize the following transcript in 150 words or less. "
    "Preserve the main facts and conclusions. Return only the summary."
)
CHUNK_TOKENS = 1024
BOOTSTRAP_RESAMPLES = 1000
BASELINE_SYSTEM = "t5_base"

RAW_FIELDS = [
    "sample_id", "category", "system", "transcript", "reference_summary", "summary",
    "rouge1_f1", "rouge2_f1", "rougeL_f1", "rougeLsum_f1", "summac_score", "error",
]

SUMMARY_FIELDS = [
    "scope", "category", "system", "metric", "mean", "ci95_low", "ci95_high",
    "paired_vs_t5_mean_diff", "paired_vs_t5_ci95_low", "paired_vs_t5_ci95_high",
    "paired_vs_t5_p_value", "bootstrap_resamples",
]


def load_encoder():
    try:
        import tiktoken
        return tiktoken.encoding_for_model(GPT4O_MODEL)
    except Exception as exc:
        raise RuntimeError(
            "A GPT-4o-compatible tiktoken encoder is required for common 1024-token chunking: "
            f"{type(exc).__name__}: {exc}"
        ) from exc


def chunk_text(text: str, encoder) -> list[str]:
    tokens = encoder.encode(text)
    if not tokens:
        return []
    return [encoder.decode(tokens[start:start + CHUNK_TOKENS]) for start in range(0, len(tokens), CHUNK_TOKENS)]


def load_corpus(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Evaluation corpus not found: {path}")

    suffix = path.suffix.lower()
    records = []
    if suffix == ".csv":
        with open(path, "r", newline="", encoding="utf-8-sig") as handle:
            records = list(csv.DictReader(handle))
    elif suffix == ".jsonl":
        with open(path, "r", encoding="utf-8") as handle:
            records = [json.loads(line) for line in handle if line.strip()]
    elif suffix == ".json":
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
            if isinstance(data, list):
                records = data
            elif isinstance(data, dict):
                for key in ("samples", "evaluation", "data", "records"):
                    if isinstance(data.get(key), list):
                        records = data[key]
                        break
                if not records:
                    raise ValueError("JSON object did not contain a recognized samples/evaluation/data/records list")
    else:
        raise ValueError("Unsupported corpus format; use CSV, JSON, or JSONL")

    normalized = []
    transcript_keys = ("transcript", "text", "source", "input")
    reference_keys = ("reference_summary", "reference", "summary", "target")
    category_keys = ("category", "content_category", "category_name", "topic")
    id_keys = ("sample_id", "id", "name")

    for index, record in enumerate(records, 1):
        def first(keys):
            for key in keys:
                if key in record and record[key] is not None:
                    return str(record[key]).strip()
            return None

        transcript = first(transcript_keys)
        reference = first(reference_keys)
        category = first(category_keys)
        sample_id = first(id_keys) or f"sample_{index:03d}"
        if not transcript:
            raise ValueError(f"Record {index} has no transcript/text/source/input field")
        if not reference:
            raise ValueError(f"Record {index} has no reference_summary/reference/summary/target field")
        if not category:
            raise ValueError(f"Record {index} has no category/content_category/category_name/topic field")
        normalized.append({
            "sample_id": sample_id,
            "category": category,
            "transcript": transcript,
            "reference_summary": reference,
        })

    if len(normalized) != 50:
        raise ValueError(f"Expected exactly 50 evaluation records, found {len(normalized)}")

    categories = sorted({record["category"] for record in normalized})
    if len(categories) != 5:
        raise ValueError(f"Expected exactly 5 content categories, found {len(categories)}: {categories}")

    return normalized


def summarize_t5(chunks: list[str], max_words: int = 150) -> tuple[str, str | None]:
    try:
        summaries = []
        for chunk in chunks:
            result = t5_pipeline.summarize(chunk, max_length=max_words, style="concise")
            text = str(result.get("text", "")).strip()
            if text:
                summaries.append(text)
        combined = " ".join(summaries).strip()
        if len(combined.split()) > max_words:
            result = t5_pipeline.summarize(combined, max_length=max_words, style="concise")
            combined = str(result.get("text", "")).strip()
        return combined, None
    except Exception as exc:
        return "", f"{type(exc).__name__}: {exc}"


def load_huggingface_summarizer(model_name: str):
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    model.eval()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    return tokenizer, model, device


def summarize_transformer(model_name: str, bundle, chunks: list[str], max_words: int = 150) -> tuple[str, str | None]:
    try:
        import torch
        tokenizer, model, device = bundle
        summaries = []
        for chunk in chunks:
            inputs = tokenizer(chunk, return_tensors="pt", truncation=True, max_length=1024).to(device)
            with torch.no_grad():
                output = model.generate(
                    **inputs,
                    max_new_tokens=max_words,
                    min_length=min(30, max_words),
                    num_beams=4,
                    length_penalty=1.0,
                    no_repeat_ngram_size=3,
                    early_stopping=True,
                )
            summary = tokenizer.decode(output[0], skip_special_tokens=True).strip()
            if summary:
                summaries.append(summary)

        combined = " ".join(summaries).strip()
        if len(combined.split()) <= max_words:
            return combined, None

        inputs = tokenizer(combined, return_tensors="pt", truncation=True, max_length=1024).to(device)
        with torch.no_grad():
            output = model.generate(
                **inputs,
                max_new_tokens=max_words,
                min_length=min(30, max_words),
                num_beams=4,
                length_penalty=1.0,
                no_repeat_ngram_size=3,
                early_stopping=True,
            )
        return tokenizer.decode(output[0], skip_special_tokens=True).strip(), None
    except Exception as exc:
        return "", f"{type(exc).__name__}: {exc}"


def summarize_gpt4o(chunks: list[str], max_words: int = 150) -> tuple[str, str | None]:
    try:
        from openai import OpenAI
        from app.core.config import settings

        if not settings.OPENAI_API_KEY:
            return "", "ExternalServiceException: OPENAI_API_KEY is not configured"

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        summaries = []
        for chunk in chunks:
            response = client.chat.completions.create(
                model=GPT4O_MODEL,
                messages=[
                    {"role": "system", "content": GPT4O_PROMPT},
                    {"role": "user", "content": chunk},
                ],
                temperature=0,
                max_tokens=max_words * 2,
            )
            text = response.choices[0].message.content
            if text and text.strip():
                summaries.append(text.strip())

        combined = " ".join(summaries).strip()
        if len(combined.split()) <= max_words:
            return combined, None

        response = client.chat.completions.create(
            model=GPT4O_MODEL,
            messages=[
                {"role": "system", "content": GPT4O_PROMPT},
                {"role": "user", "content": combined},
            ],
            temperature=0,
            max_tokens=max_words * 2,
        )
        text = response.choices[0].message.content
        return (text.strip() if text else ""), None
    except Exception as exc:
        return "", f"{type(exc).__name__}: {exc}"


def summarize_textrank(chunks: list[str], max_words: int = 150) -> tuple[str, str | None]:
    try:
        from sumy.nlp.stemmers import Stemmer
        from sumy.nlp.tokenizers import Tokenizer
        from sumy.parsers.plaintext import PlaintextParser
        from sumy.summarizers.text_rank import TextRankSummarizer

        partial_summaries = []
        for chunk in chunks:
            parser = PlaintextParser.from_string(chunk, Tokenizer("english"))
            summarizer = TextRankSummarizer(Stemmer("english"))
            sentences = summarizer(parser.document, sentences_count=10)
            partial_summaries.extend(str(sentence) for sentence in sentences)

        combined = " ".join(partial_summaries).strip()
        if len(combined.split()) > max_words:
            parser = PlaintextParser.from_string(combined, Tokenizer("english"))
            summarizer = TextRankSummarizer(Stemmer("english"))
            combined = " ".join(str(sentence) for sentence in summarizer(parser.document, sentences_count=15)).strip()

        words = combined.split()
        if len(words) > max_words:
            combined = " ".join(words[:max_words]).rstrip(" ,;:")
        return combined, None
    except Exception as exc:
        return "", f"{type(exc).__name__}: {exc}"


def rouge_scores(reference: str, summary: str) -> dict:
    from rouge_score import rouge_scorer

    if not summary:
        return {"rouge1_f1": None, "rouge2_f1": None, "rougeL_f1": None, "rougeLsum_f1": None}

    scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL", "rougeLsum"], use_stemmer=True)
    scores = scorer.score(reference, summary)
    return {
        "rouge1_f1": round(float(scores["rouge1"].fmeasure), 6),
        "rouge2_f1": round(float(scores["rouge2"].fmeasure), 6),
        "rougeL_f1": round(float(scores["rougeL"].fmeasure), 6),
        "rougeLsum_f1": round(float(scores["rougeLsum"].fmeasure), 6),
    }


def summac_score(model, transcript: str, summary: str) -> tuple[float | None, str | None]:
    if not summary:
        return None, None
    try:
        result = model.model_score([transcript], [summary], batch_size=16)
        if isinstance(result, tuple) and len(result) == 2:
            scores = result[1]
        elif isinstance(result, dict):
            scores = result.get("scores")
        else:
            scores = result
        if scores is None:
            return None, "SummaCConv.model_score did not return scores"
        if hasattr(scores, "tolist"):
            scores = scores.tolist()
        if isinstance(scores, (list, tuple)):
            if len(scores) == 0:
                return None, "SummaCConv.model_score returned an empty score list"
            value = scores[0]
            if isinstance(value, (list, tuple, np.ndarray)):
                value = float(np.asarray(value).reshape(-1)[-1])
            else:
                value = float(value)
        else:
            value = float(scores)
        return round(value, 6), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def bootstrap_ci(values: list[float], resamples: int = BOOTSTRAP_RESAMPLES, seed: int = 1729) -> tuple[float, float, float]:
    values_array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.empty(resamples, dtype=float)
    for index in range(resamples):
        sample = rng.choice(values_array, size=len(values_array), replace=True)
        means[index] = np.mean(sample)
    return float(np.mean(values_array)), float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def paired_bootstrap(diff_values: list[float], resamples: int = BOOTSTRAP_RESAMPLES, seed: int = 2718) -> dict:
    diffs = np.asarray(diff_values, dtype=float)
    rng = np.random.default_rng(seed)
    boot = np.empty(resamples, dtype=float)
    for index in range(resamples):
        sample = rng.choice(diffs, size=len(diffs), replace=True)
        boot[index] = np.mean(sample)

    mean_diff = float(np.mean(diffs))
    ci_low = float(np.quantile(boot, 0.025))
    ci_high = float(np.quantile(boot, 0.975))

    less_or_equal = float(np.mean(boot <= 0.0))
    greater_or_equal = float(np.mean(boot >= 0.0))
    p_value = min(1.0, 2.0 * min(less_or_equal, greater_or_equal))
    p_value = max(p_value, 1.0 / (resamples + 1))

    return {
        "mean": mean_diff,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": p_value,
    }


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate 50 summarization transcripts against reference summaries")
    parser.add_argument("--input", type=Path, required=True, help="CSV, JSON, or JSONL containing 50 records")
    parser.add_argument("--output-dir", type=Path, default=BACKEND_DIR / "results")
    parser.add_argument("--seed", type=int, default=1729)
    return parser


def main() -> int:
    args = parse_args().parse_args()

    try:
        corpus = load_corpus(args.input)
        encoder = load_encoder()
    except Exception as exc:
        print(f"Evaluation aborted: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    system_names = ["t5_base", "bart_large_cnn", "pegasus_cnn_dailymail", "gpt4o", "textrank"]
    bundles = {}
    load_errors = {}

    try:
        bundles["bart_large_cnn"] = load_huggingface_summarizer("facebook/bart-large-cnn")
    except Exception as exc:
        load_errors["bart_large_cnn"] = f"{type(exc).__name__}: {exc}"

    try:
        bundles["pegasus_cnn_dailymail"] = load_huggingface_summarizer("google/pegasus-cnn_dailymail")
    except Exception as exc:
        load_errors["pegasus_cnn_dailymail"] = f"{type(exc).__name__}: {exc}"

    summac = None
    summac_error = None
    try:
        from summac.model_summac import SummaCConv
        summac = SummaCConv(
            granularity="sentence",
            model="vitc",
            bins="percentile",
            use_entailment_if_no_threshold=True,
            start_file="default",
        )
    except Exception as exc:
        summac_error = f"{type(exc).__name__}: {exc}"

    raw_rows = []
    for record in corpus:
        chunks = chunk_text(record["transcript"], encoder)
        if not chunks:
            summaries = {name: ("", "Empty transcript") for name in system_names}
        else:
            summaries = {
                "t5_base": summarize_t5(chunks),
                "bart_large_cnn": (
                    summarize_transformer("facebook/bart-large-cnn", bundles["bart_large_cnn"], chunks)
                    if "bart_large_cnn" in bundles
                    else ("", load_errors["bart_large_cnn"])
                ),
                "pegasus_cnn_dailymail": (
                    summarize_transformer("google/pegasus-cnn_dailymail", bundles["pegasus_cnn_dailymail"], chunks)
                    if "pegasus_cnn_dailymail" in bundles
                    else ("", load_errors["pegasus_cnn_dailymail"])
                ),
                "gpt4o": summarize_gpt4o(chunks),
                "textrank": summarize_textrank(chunks),
            }

        for system_name in system_names:
            summary, system_error = summaries[system_name]
            metric_values = rouge_scores(record["reference_summary"], summary)

            factual_value = None
            factual_error = None
            if summac_error:
                factual_error = summac_error
            elif summac is not None:
                factual_value, factual_error = summac_score(summac, record["transcript"], summary)

            errors = [error for error in (system_error, factual_error) if error]
            raw_rows.append({
                "sample_id": record["sample_id"],
                "category": record["category"],
                "system": system_name,
                "transcript": record["transcript"],
                "reference_summary": record["reference_summary"],
                "summary": summary,
                **metric_values,
                "summac_score": factual_value,
                "error": "; ".join(errors),
            })

    raw_path = args.output_dir / "summ_raw.csv"
    write_csv(raw_path, RAW_FIELDS, raw_rows)

    metric_names = ["rouge1_f1", "rouge2_f1", "rougeL_f1", "rougeLsum_f1", "summac_score"]
    summary_rows = []

    scopes = [("overall", None)] + [("category", category) for category in sorted({row["category"] for row in corpus})]
    for scope_name, category in scopes:
        for system_name in system_names:
            for metric_name in metric_names:
                matching = [
                    row for row in raw_rows
                    if row["system"] == system_name
                    and (category is None or row["category"] == category)
                    and row[metric_name] is not None
                ]
                if not matching:
                    mean = ci_low = ci_high = None
                else:
                    values = [float(row[metric_name]) for row in matching]
                    seed = args.seed + sum(ord(char) for char in f"{scope_name}:{category}:{system_name}:{metric_name}")
                    mean, ci_low, ci_high = bootstrap_ci(values, BOOTSTRAP_RESAMPLES, seed)

                paired_mean = paired_ci_low = paired_ci_high = paired_p = None
                if system_name != BASELINE_SYSTEM:
                    paired_diffs = []
                    by_id_metric = {}
                    for row in matching:
                        by_id_metric[row["sample_id"]] = float(row[metric_name])

                    t5_rows = [
                        row for row in raw_rows
                        if row["system"] == BASELINE_SYSTEM
                        and (category is None or row["category"] == category)
                        and row[metric_name] is not None
                    ]
                    t5_by_id = {row["sample_id"]: float(row[metric_name]) for row in t5_rows}
                    for sample_id, comparator_value in by_id_metric.items():
                        if sample_id in t5_by_id:
                            paired_diffs.append(comparator_value - t5_by_id[sample_id])

                    if paired_diffs:
                        seed = args.seed + sum(ord(char) for char in f"paired:{scope_name}:{category}:{system_name}:{metric_name}")
                        paired = paired_bootstrap(paired_diffs, BOOTSTRAP_RESAMPLES, seed)
                        paired_mean = paired["mean"]
                        paired_ci_low = paired["ci_low"]
                        paired_ci_high = paired["ci_high"]
                        paired_p = paired["p_value"]

                summary_rows.append({
                    "scope": scope_name,
                    "category": category or "ALL",
                    "system": system_name,
                    "metric": metric_name,
                    "mean": None if mean is None else round(mean, 6),
                    "ci95_low": None if ci_low is None else round(ci_low, 6),
                    "ci95_high": None if ci_high is None else round(ci_high, 6),
                    "paired_vs_t5_mean_diff": None if paired_mean is None else round(paired_mean, 6),
                    "paired_vs_t5_ci95_low": None if paired_ci_low is None else round(paired_ci_low, 6),
                    "paired_vs_t5_ci95_high": None if paired_ci_high is None else round(paired_ci_high, 6),
                    "paired_vs_t5_p_value": None if paired_p is None else round(paired_p, 6),
                    "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
                })

    summary_path = args.output_dir / "summ_summary.csv"
    write_csv(summary_path, SUMMARY_FIELDS, summary_rows)

    print("Chunking: GPT-4o tiktoken encoding, 1024 tokens per chunk, 0-token overlap")
    print(f"Raw rows: {raw_path}")
    print(f"Summary table: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
