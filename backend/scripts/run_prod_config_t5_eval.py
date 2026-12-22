"""Phase 2A: Production-configuration T5-base summarization evaluation.

Matches backend/app/ai_engine/pipelines/summarization.py + backend/app/schemas/generation.py:
  - Single-pass input: "summarize: {text}" (no 2x1024 tiktoken chunking)
  - Tokenizer: truncation=True, max_length=1024
  - Generation: max_length=150, min_length=max(10, 150 // 4)=37,
                num_beams=4, length_penalty=2.0, early_stopping=True
  - ROUGE-1/2/L F1: exact unstemmed [a-z0-9]+ implementation from run_paper_benchmark.py

Statistical analysis:
  - Paired comparisons vs canonical t5_base (from paper_benchmark_raw.csv)
  - Document-clustered bootstrap resampling across 44 unique source documents
    (10,000 resamples, seed=42), keeping repeated DialogSum records together
  - Never overwrites canonical benchmark files.

Outputs written to backend/scripts/eval_out/production_t5/:
  1. t5_prod_config_raw.csv
  2. t5_prod_config_summary.json
  3. t5_prod_config_execution_log.txt
  4. t5_prod_config_comparison.json
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import transformers
from scipy import stats
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

SCRIPT_DIR = Path(__file__).resolve().parent
CORPUS_PATH = SCRIPT_DIR / "eval_corpus_50.jsonl"
CANONICAL_CSV = SCRIPT_DIR / "eval_out" / "paper_benchmark_raw.csv"
CANONICAL_JSON = SCRIPT_DIR / "eval_out" / "paper_benchmark_summary.json"
OUT_DIR = SCRIPT_DIR / "eval_out" / "production_t5"

MODEL_ID = "t5-base"
EXPECTED_CORPUS_SHA256 = "1740F42E1D367B60B33F75549F2CAF5B0BA81D479A208A07E4EB7B434D46E31A"

# Exact production settings from backend/app/ai_engine/pipelines/summarization.py
# and backend/app/schemas/generation.py (SummarizeRequest defaults).
PROD_MAX_INPUT_TOKENS = 1024
PROD_MAX_LENGTH = 150
PROD_MIN_LENGTH = max(10, PROD_MAX_LENGTH // 4)  # 37
PROD_NUM_BEAMS = 4
PROD_LENGTH_PENALTY = 2.0
PROD_EARLY_STOPPING = True
PROD_STYLE = "concise"

BOOTSTRAP_RESAMPLES = 10000
SEED = 42


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def tokenize_words(text: str) -> list[str]:
    """Exact tokenizer from run_paper_benchmark.py."""
    return re.findall(r"[a-z0-9]+", text.lower())


def lcs_length(a: list[str], b: list[str]) -> int:
    if not a or not b:
        return 0
    m, n = len(a), len(b)
    dp = [0] * (n + 1)
    for i in range(1, m + 1):
        prev = 0
        ai = a[i - 1]
        for j in range(1, n + 1):
            temp = dp[j]
            if ai == b[j - 1]:
                dp[j] = prev + 1
            elif dp[j] < dp[j - 1]:
                dp[j] = dp[j - 1]
            prev = temp
    return dp[n]


def rouge_f1(candidate: str, reference: str) -> dict[str, float]:
    """Exact ROUGE-1/2/L F1 implementation from run_paper_benchmark.py."""
    cand_toks = tokenize_words(candidate)
    ref_toks = tokenize_words(reference)
    if not cand_toks or not ref_toks:
        return {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0}

    def _f1_counts(c_counter: Counter, r_counter: Counter) -> float:
        overlap = sum((c_counter & r_counter).values())
        c_total = sum(c_counter.values())
        r_total = sum(r_counter.values())
        if overlap == 0 or c_total == 0 or r_total == 0:
            return 0.0
        p = overlap / c_total
        r = overlap / r_total
        return 2 * p * r / (p + r)

    r1 = _f1_counts(Counter(cand_toks), Counter(ref_toks))
    r2 = _f1_counts(Counter(zip(cand_toks, cand_toks[1:])), Counter(zip(ref_toks, ref_toks[1:])))
    lcs = lcs_length(cand_toks, ref_toks)
    if lcs == 0:
        rl = 0.0
    else:
        p = lcs / len(cand_toks)
        r = lcs / len(ref_toks)
        rl = 2 * p * r / (p + r)
    return {"rouge1": round(r1, 4), "rouge2": round(r2, 4), "rougeL": round(rl, 4)}


def cluster_bootstrap_mean_ci(
    values: list[float],
    cluster_ids: list[str],
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = SEED,
) -> dict:
    groups: dict[str, list[float]] = {}
    for v, cid in zip(values, cluster_ids):
        groups.setdefault(cid, []).append(float(v))
    keys = sorted(groups.keys())
    k = len(keys)
    cluster_arrays = [np.array(groups[key], dtype=float) for key in keys]

    rng = np.random.default_rng(seed)
    boot_means = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        chosen = rng.integers(0, k, size=k)
        total_sum = 0.0
        total_n = 0
        for ci in chosen:
            arr = cluster_arrays[ci]
            total_sum += float(arr.sum())
            total_n += len(arr)
        boot_means[b] = total_sum / total_n

    obs_mean = float(np.mean(values))
    return {
        "n_records": len(values),
        "n_clusters": k,
        "mean": round(obs_mean, 4),
        "std": round(float(np.std(values, ddof=1)), 4),
        "cluster_ci95_low": round(float(np.percentile(boot_means, 2.5)), 4),
        "cluster_ci95_high": round(float(np.percentile(boot_means, 97.5)), 4),
    }


def cluster_paired_bootstrap(
    prod_vals: list[float],
    canon_vals: list[float],
    cluster_ids: list[str],
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = SEED,
) -> dict:
    diffs = np.array(prod_vals, dtype=float) - np.array(canon_vals, dtype=float)
    groups: dict[str, list[float]] = {}
    for d, cid in zip(diffs.tolist(), cluster_ids):
        groups.setdefault(cid, []).append(d)
    keys = sorted(groups.keys())
    k = len(keys)
    cluster_arrays = [np.array(groups[key], dtype=float) for key in keys]

    rng = np.random.default_rng(seed)
    boot_means = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        chosen = rng.integers(0, k, size=k)
        total_sum = 0.0
        total_n = 0
        for ci in chosen:
            arr = cluster_arrays[ci]
            total_sum += float(arr.sum())
            total_n += len(arr)
        boot_means[b] = total_sum / total_n

    p_le = float(np.mean(boot_means <= 0.0))
    p_ge = float(np.mean(boot_means >= 0.0))
    p_raw = min(1.0, 2.0 * min(p_le, p_ge))
    p_floor = max(p_raw, 1.0 / (n_resamples + 1))

    # Deduplicated cluster-mean Wilcoxon (n=44 independent source units).
    cluster_means = np.array([float(arr.mean()) for arr in cluster_arrays], dtype=float)
    nz = cluster_means[cluster_means != 0.0]
    if len(nz) > 0:
        w_stat, w_p = stats.wilcoxon(nz)
        wilcoxon_stat = round(float(w_stat), 4)
        wilcoxon_p = float(f"{float(w_p):.6g}")
    else:
        wilcoxon_stat = 0.0
        wilcoxon_p = 1.0

    # Record-level mean diff for reference.
    return {
        "n_records": int(len(diffs)),
        "n_clusters": int(k),
        "prod_mean": round(float(np.mean(prod_vals)), 4),
        "canonical_mean": round(float(np.mean(canon_vals)), 4),
        "mean_diff_prod_minus_canonical": round(float(diffs.mean()), 4),
        "cluster_ci95_low": round(float(np.percentile(boot_means, 2.5)), 4),
        "cluster_ci95_high": round(float(np.percentile(boot_means, 97.5)), 4),
        "cluster_bootstrap_p": float(f"{p_floor:.6g}"),
        "cluster_bootstrap_p_raw": float(f"{p_raw:.6g}"),
        "cluster_mean_wilcoxon_n44_stat": wilcoxon_stat,
        "cluster_mean_wilcoxon_n44_p": wilcoxon_p,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_path = OUT_DIR / "t5_prod_config_execution_log.txt"
    log_lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = f"[{stamp}] {msg}"
        log_lines.append(line)
        print(line, flush=True)

    log("Phase 2A: Production-configuration T5-base evaluation started")
    log(f"Python={sys.version.split()[0]} torch={torch.__version__} transformers={transformers.__version__} threads={torch.get_num_threads()}")
    log(f"Platform={platform.platform()}")

    # Verify corpus hash & contents.
    corpus_sha = sha256_file(CORPUS_PATH)
    log(f"Corpus SHA-256: {corpus_sha}")
    if corpus_sha != EXPECTED_CORPUS_SHA256:
        raise RuntimeError(f"Corpus SHA-256 mismatch: expected {EXPECTED_CORPUS_SHA256}, got {corpus_sha}")

    corpus = [json.loads(line) for line in CORPUS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(corpus) == 50, f"Expected 50 records, got {len(corpus)}"

    transcript_to_cluster: dict[str, str] = {}
    for item in corpus:
        if not item.get("transcript", "").strip() or not item.get("reference_summary", "").strip():
            raise RuntimeError(f"Missing transcript or reference_summary for {item.get('sample_id')}")
        t = item["transcript"]
        if t not in transcript_to_cluster:
            transcript_to_cluster[t] = f"cluster_{len(transcript_to_cluster):02d}"
        item["cluster_id"] = transcript_to_cluster[t]
    assert len(transcript_to_cluster) == 44, f"Expected 44 unique transcripts, got {len(transcript_to_cluster)}"
    log("Corpus verified: 50 records, 44 unique source documents, all transcripts & references non-empty.")

    # Load canonical T5 results.
    canon_t5: dict[str, dict[str, float]] = {}
    with CANONICAL_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["system"] == "t5_base":
                canon_t5[row["sample_id"]] = {
                    "rouge1": float(row["rouge1"]),
                    "rouge2": float(row["rouge2"]),
                    "rougeL": float(row["rougeL"]),
                    "source_tokens_gpt4o": int(row["source_tokens"]),
                    "summary_words": int(row["summary_words"]),
                }
    assert len(canon_t5) == 50, f"Expected 50 canonical t5_base rows, got {len(canon_t5)}"
    canon_summary = json.loads(CANONICAL_JSON.read_text(encoding="utf-8"))
    log(f"Canonical CSV SHA-256: {sha256_file(CANONICAL_CSV)}")
    log(f"Canonical JSON SHA-256: {sha256_file(CANONICAL_JSON)}")

    # Detect local cache revision for t5-base.
    ref_file = Path.home() / ".cache" / "huggingface" / "hub" / "models--t5-base" / "refs" / "main"
    model_revision = ref_file.read_text(encoding="utf-8").strip() if ref_file.exists() else "unknown"
    log(f"Model={MODEL_ID} revision={model_revision} local_files_only=True")

    # Separate model loading time.
    t_load_0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, local_files_only=True)
    model.eval()
    model_load_seconds = time.perf_counter() - t_load_0
    log(f"Model loaded in {model_load_seconds:.3f}s")
    log(
        f"Production config: single-pass 'summarize: <text>', tokenizer max_length={PROD_MAX_INPUT_TOKENS}, "
        f"generate(max_length={PROD_MAX_LENGTH}, min_length={PROD_MIN_LENGTH}, "
        f"num_beams={PROD_NUM_BEAMS}, length_penalty={PROD_LENGTH_PENALTY}, early_stopping={PROD_EARLY_STOPPING})"
    )

    records = []
    for idx, item in enumerate(corpus, start=1):
        sid = item["sample_id"]
        input_text = f"summarize: {item['transcript']}"

        # Measure full untrimmed SentencePiece token count for exact truncation audit.
        full_ids = tokenizer(input_text, return_tensors=None, truncation=False)["input_ids"]
        input_tokens_untruncated = len(full_ids)
        input_truncated = input_tokens_untruncated > PROD_MAX_INPUT_TOKENS

        inputs = tokenizer(
            input_text,
            return_tensors="pt",
            truncation=True,
            max_length=PROD_MAX_INPUT_TOKENS,
        )
        input_tokens_used = int(inputs["input_ids"].shape[1])

        t0 = time.perf_counter()
        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_length=PROD_MAX_LENGTH,
                min_length=PROD_MIN_LENGTH,
                num_beams=PROD_NUM_BEAMS,
                length_penalty=PROD_LENGTH_PENALTY,
                early_stopping=PROD_EARLY_STOPPING,
            )
        latency_s = time.perf_counter() - t0
        summary_text = tokenizer.decode(output_ids[0], skip_special_tokens=True).strip()
        scores = rouge_f1(summary_text, item["reference_summary"])

        rec = {
            "sample_id": sid,
            "cluster_id": item["cluster_id"],
            "category": item["category"],
            "source_dataset": item["source_dataset"],
            "input_tokens_untruncated": input_tokens_untruncated,
            "input_tokens_used": input_tokens_used,
            "input_truncated": input_truncated,
            "summary_words": len(summary_text.split()),
            "rouge1": scores["rouge1"],
            "rouge2": scores["rouge2"],
            "rougeL": scores["rougeL"],
            "latency_seconds": round(latency_s, 4),
            "summary_text": summary_text,
        }
        records.append(rec)
        log(
            f"[{idx:02d}/50] {sid} ({item['category']}): tok={input_tokens_untruncated}"
            f"{'*' if input_truncated else ''} R1={scores['rouge1']:.4f} R2={scores['rouge2']:.4f} "
            f"RL={scores['rougeL']:.4f} lat={latency_s:.3f}s"
        )

    # Save raw CSV.
    raw_csv_path = OUT_DIR / "t5_prod_config_raw.csv"
    with raw_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    cluster_ids = [r["cluster_id"] for r in records]
    latencies = [r["latency_seconds"] for r in records]
    n_truncated = sum(1 for r in records if r["input_truncated"])

    # Per-category summary.
    by_cat = {}
    for cat in sorted({r["category"] for r in records}):
        sub = [r for r in records if r["category"] == cat]
        by_cat[cat] = {
            "n_records": len(sub),
            "n_truncated": sum(1 for r in sub if r["input_truncated"]),
            "rouge1_mean": round(float(np.mean([r["rouge1"] for r in sub])), 4),
            "rouge2_mean": round(float(np.mean([r["rouge2"] for r in sub])), 4),
            "rougeL_mean": round(float(np.mean([r["rougeL"] for r in sub])), 4),
            "mean_latency_seconds": round(float(np.mean([r["latency_seconds"] for r in sub])), 4),
            "mean_summary_words": round(float(np.mean([r["summary_words"] for r in sub])), 2),
        }

    summary = {
        "phase": "2A",
        "model_id": MODEL_ID,
        "model_revision": model_revision,
        "device": "cpu",
        "python_version": sys.version.split()[0],
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "torch_num_threads": torch.get_num_threads(),
        "corpus_sha256": corpus_sha,
        "n_records": len(records),
        "n_unique_source_clusters": len(transcript_to_cluster),
        "model_load_seconds": round(model_load_seconds, 3),
        "production_settings": {
            "prompt_prefix": "summarize: ",
            "chunking": "none (single-pass)",
            "tokenizer_truncation": True,
            "tokenizer_max_length": PROD_MAX_INPUT_TOKENS,
            "generate_max_length": PROD_MAX_LENGTH,
            "generate_min_length": PROD_MIN_LENGTH,
            "generate_num_beams": PROD_NUM_BEAMS,
            "generate_length_penalty": PROD_LENGTH_PENALTY,
            "generate_early_stopping": PROD_EARLY_STOPPING,
            "style": PROD_STYLE,
        },
        "truncation_summary": {
            "n_truncated_gt_1024_sp_tokens": n_truncated,
            "pct_truncated": round(100.0 * n_truncated / len(records), 2),
        },
        "overall_metrics_cluster_bootstrap": {
            "rouge1": cluster_bootstrap_mean_ci([r["rouge1"] for r in records], cluster_ids),
            "rouge2": cluster_bootstrap_mean_ci([r["rouge2"] for r in records], cluster_ids),
            "rougeL": cluster_bootstrap_mean_ci([r["rougeL"] for r in records], cluster_ids),
        },
        "latency_seconds": {
            "mean": round(float(np.mean(latencies)), 4),
            "median": round(float(np.median(latencies)), 4),
            "p90": round(float(np.percentile(latencies, 90)), 4),
            "p95": round(float(np.percentile(latencies, 95)), 4),
            "total_inference_seconds": round(float(np.sum(latencies)), 3),
        },
        "per_category": by_cat,
    }
    summary_path = OUT_DIR / "t5_prod_config_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Paired comparison against canonical T5-base (matched sample IDs, 44-cluster bootstrap).
    prod_r1 = [r["rouge1"] for r in records]
    prod_r2 = [r["rouge2"] for r in records]
    prod_rl = [r["rougeL"] for r in records]
    canon_r1 = [canon_t5[r["sample_id"]]["rouge1"] for r in records]
    canon_r2 = [canon_t5[r["sample_id"]]["rouge2"] for r in records]
    canon_rl = [canon_t5[r["sample_id"]]["rougeL"] for r in records]

    comparison = {
        "phase": "2A",
        "method": "Document-clustered paired bootstrap (44 unique source clusters, 10,000 resamples, seed=42) + cluster-mean Wilcoxon (n=44).",
        "config_differences": {
            "canonical_benchmark": "2 x 1024 tiktoken chunks, tokenizer max_length=512, max_new_tokens=130, min_length=25, num_beams=2, no_repeat_ngram_size=3",
            "production_pipeline": "single-pass, tokenizer max_length=1024, max_length=150, min_length=37, num_beams=4, length_penalty=2.0",
        },
        "canonical_benchmark_latency_mean_s": canon_summary.get("latency_seconds", {}).get("t5_base"),
        "production_latency_mean_s": summary["latency_seconds"]["mean"],
        "production_truncated_count": n_truncated,
        "paired_comparisons_prod_minus_canonical": {
            "rouge1": cluster_paired_bootstrap(prod_r1, canon_r1, cluster_ids),
            "rouge2": cluster_paired_bootstrap(prod_r2, canon_r2, cluster_ids),
            "rougeL": cluster_paired_bootstrap(prod_rl, canon_rl, cluster_ids),
        },
        "per_category_delta_prod_minus_canonical": {},
    }
    for cat in sorted(by_cat.keys()):
        sub = [r for r in records if r["category"] == cat]
        comparison["per_category_delta_prod_minus_canonical"][cat] = {
            "n_records": len(sub),
            "delta_rouge1": round(float(np.mean([r["rouge1"] - canon_t5[r["sample_id"]]["rouge1"] for r in sub])), 4),
            "delta_rouge2": round(float(np.mean([r["rouge2"] - canon_t5[r["sample_id"]]["rouge2"] for r in sub])), 4),
            "delta_rougeL": round(float(np.mean([r["rougeL"] - canon_t5[r["sample_id"]]["rougeL"] for r in sub])), 4),
        }

    comp_path = OUT_DIR / "t5_prod_config_comparison.json"
    comp_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    log(f"Saved raw CSV:        {raw_csv_path}")
    log(f"Saved summary JSON:   {summary_path}")
    log(f"Saved comparison JSON:{comp_path}")
    log(
        f"SUMMARY: prod R1={summary['overall_metrics_cluster_bootstrap']['rouge1']['mean']:.4f} "
        f"(delta={comparison['paired_comparisons_prod_minus_canonical']['rouge1']['mean_diff_prod_minus_canonical']:+.4f}, "
        f"p={comparison['paired_comparisons_prod_minus_canonical']['rouge1']['cluster_bootstrap_p']}), "
        f"R2={summary['overall_metrics_cluster_bootstrap']['rouge2']['mean']:.4f} "
        f"(delta={comparison['paired_comparisons_prod_minus_canonical']['rouge2']['mean_diff_prod_minus_canonical']:+.4f}, "
        f"p={comparison['paired_comparisons_prod_minus_canonical']['rouge2']['cluster_bootstrap_p']}), "
        f"RL={summary['overall_metrics_cluster_bootstrap']['rougeL']['mean']:.4f} "
        f"(delta={comparison['paired_comparisons_prod_minus_canonical']['rougeL']['mean_diff_prod_minus_canonical']:+.4f}, "
        f"p={comparison['paired_comparisons_prod_minus_canonical']['rougeL']['cluster_bootstrap_p']}), "
        f"truncated={n_truncated}/50, mean_lat={summary['latency_seconds']['mean']:.4f}s"
    )
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
