"""Correlate the 4-signal Quality Score with ROUGE and NLI entailment across all 150 saved summaries.

Reproduces the exact formulas and weights of backend/app/ai_engine/pipelines/quality_score.py:
  - readability          (weight 0.30): Flesch Reading Ease / 100
  - sentiment_confidence (weight 0.20): DistilBERT-SST2 softmax max probability
  - on_topic             (weight 0.35): all-MiniLM-L6-v2 cosine similarity (mean-pooled via transformers)
  - length_fitness       (weight 0.15): default band [40, 300] words

Note: Uses `transformers` directly for all-MiniLM-L6-v2 to avoid a Windows Application Control
DLL block on sklearn inside sentence_transformers; math is identical (mean pooling + L2 norm).

Saves:
  - backend/scripts/eval_out/quality_score_correlations_raw.csv
  - backend/scripts/eval_out/quality_score_correlations.json
"""
from __future__ import annotations

import csv
import json
import re
import time
from pathlib import Path

import numpy as np
import torch
from scipy import stats
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
CORPUS_PATH = SCRIPT_DIR / "eval_corpus_50.jsonl"
SUMMARIES_PATH = SCRIPT_DIR / "eval_out" / "factuality_audit" / "factuality_outputs_50.jsonl"
BENCHMARK_CSV = SCRIPT_DIR / "eval_out" / "paper_benchmark_raw.csv"
NLI_JSON = REPO_ROOT / "PHASE10B_FACTUALITY_RESULTS.json"
OUT_DIR = SCRIPT_DIR / "eval_out"

SENTIMENT_MODEL_ID = "distilbert-base-uncased-finetuned-sst-2-english"
EMBED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
WEIGHTS = {
    "readability": 0.30,
    "sentiment_confidence": 0.20,
    "on_topic": 0.35,
    "length_fitness": 0.15,
}
IDEAL_MIN = 40
IDEAL_MAX = 300
BOOTSTRAP_RESAMPLES = 10000
SEED = 42


def flesch_reading_ease(text: str) -> float:
    """Exact copy of quality_score._flesch_reading_ease."""
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    words = re.findall(r"[A-Za-z']+", text)
    word_count = max(len(words), 1)
    syllables = sum(max(len(re.findall(r"[aeiouyAEIOUY]+", w)), 1) for w in words)
    score = 206.835 - 1.015 * (word_count / sentences) - 84.6 * (syllables / word_count)
    return max(0.0, min(100.0, score))


def length_fitness(word_count: int, ideal_min: int = IDEAL_MIN, ideal_max: int = IDEAL_MAX) -> float:
    """Exact copy of quality_score._length_fitness."""
    if ideal_min <= word_count <= ideal_max:
        return 1.0
    distance = min(abs(word_count - ideal_min), abs(word_count - ideal_max))
    band = max(ideal_max - ideal_min, 1)
    return max(0.0, 1.0 - distance / band)


def encode_minilm(texts: list[str], tok, model, batch_size: int = 32) -> np.ndarray:
    """Mean-pooling + L2-normalization matching sentence-transformers/all-MiniLM-L6-v2."""
    all_vecs = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        encoded = tok(batch, padding=True, truncation=True, max_length=256, return_tensors="pt")
        with torch.no_grad():
            out = model(**encoded)
            mask = encoded["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
            summed = torch.sum(out.last_hidden_state * mask, dim=1)
            counts = torch.clamp(mask.sum(dim=1), min=1e-9)
            emb = torch.nn.functional.normalize(summed / counts, p=2, dim=1)
        all_vecs.append(emb.cpu().numpy())
    return np.vstack(all_vecs)


def score_sentiment_batch(texts: list[str], tok, model, batch_size: int = 32) -> tuple[list[float], list[str]]:
    """Exact match to backend/app/ai_engine/pipelines/sentiment.py (max_length=512)."""
    confs: list[float] = []
    labels: list[str] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        inputs = tok(batch, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)
        top_probs, top_ids = torch.max(probs, dim=-1)
        for p, lid in zip(top_probs.tolist(), top_ids.tolist()):
            confs.append(round(float(p), 4))
            labels.append(model.config.id2label[int(lid)].lower())
    return confs, labels


def spearman_with_bootstrap_ci(
    x: np.ndarray,
    y: np.ndarray,
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = SEED,
) -> dict:
    res = stats.spearmanr(x, y)
    rho = float(res.statistic)
    pval = float(res.pvalue)
    n = len(x)
    rng = np.random.default_rng(seed)
    boot_rhos = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        xb, yb = x[idx], y[idx]
        if np.std(xb) == 0.0 or np.std(yb) == 0.0:
            boot_rhos[b] = np.nan
        else:
            boot_rhos[b] = float(stats.spearmanr(xb, yb).statistic)
    valid = boot_rhos[~np.isnan(boot_rhos)]
    return {
        "n": int(n),
        "spearman_rho": round(rho, 4),
        "p_value": float(f"{pval:.6g}"),
        "ci95_low": round(float(np.percentile(valid, 2.5)), 4),
        "ci95_high": round(float(np.percentile(valid, 97.5)), 4),
        "n_valid_resamples": int(len(valid)),
    }


def spearman_cluster_bootstrap_ci(
    x: np.ndarray,
    y: np.ndarray,
    cluster_ids: list[str],
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = SEED,
) -> dict:
    """Cluster bootstrap resampling unique source documents (44 clusters) to respect DialogSum duplication."""
    res = stats.spearmanr(x, y)
    rho = float(res.statistic)
    pval = float(res.pvalue)
    groups: dict[str, list[int]] = {}
    for idx, cid in enumerate(cluster_ids):
        groups.setdefault(cid, []).append(idx)
    keys = sorted(groups.keys())
    k = len(keys)
    rng = np.random.default_rng(seed)
    boot_rhos = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        chosen = rng.integers(0, k, size=k)
        indices = []
        for ci in chosen:
            indices.extend(groups[keys[ci]])
        idx_arr = np.array(indices, dtype=int)
        xb, yb = x[idx_arr], y[idx_arr]
        if np.std(xb) == 0.0 or np.std(yb) == 0.0:
            boot_rhos[b] = np.nan
        else:
            boot_rhos[b] = float(stats.spearmanr(xb, yb).statistic)
    valid = boot_rhos[~np.isnan(boot_rhos)]
    return {
        "n_obs": int(len(x)),
        "n_clusters": int(k),
        "spearman_rho": round(rho, 4),
        "p_value_naive": float(f"{pval:.6g}"),
        "cluster_ci95_low": round(float(np.percentile(valid, 2.5)), 4),
        "cluster_ci95_high": round(float(np.percentile(valid, 97.5)), 4),
        "n_valid_resamples": int(len(valid)),
    }


def main() -> None:
    t_start = time.perf_counter()

    # Load corpus (map sample_id -> transcript and cluster_id by exact transcript hash).
    corpus_map: dict[str, dict] = {}
    transcript_to_cluster: dict[str, str] = {}
    for line in CORPUS_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        t_text = item["transcript"]
        if t_text not in transcript_to_cluster:
            transcript_to_cluster[t_text] = f"cluster_{len(transcript_to_cluster):02d}"
        corpus_map[item["sample_id"]] = {
            "transcript": t_text,
            "cluster_id": transcript_to_cluster[t_text],
        }

    # Load canonical ROUGE scores.
    rouge_map: dict[tuple[str, str], dict[str, float]] = {}
    with BENCHMARK_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rouge_map[(row["sample_id"], row["system"])] = {
                "rouge1": float(row["rouge1"]),
                "rouge2": float(row["rouge2"]),
                "rougeL": float(row["rougeL"]),
                "canonical_cosine_sim": float(row["cosine_sim"]),
            }

    # Load Phase 10B NLI scores.
    nli_data = json.loads(NLI_JSON.read_text(encoding="utf-8"))
    nli_map: dict[tuple[str, str], dict[str, float]] = {}
    for ex in nli_data["example_level_predictions"]:
        agg = ex["aggregation"]
        nli_map[(ex["sample_id"], ex["system"])] = {
            "nli_mean_entailment": float(agg["mean_entailment"]),
            "nli_min_entailment": float(agg["min_entailment"]),
            "nli_mean_contradiction": float(agg["mean_contradiction"]),
            "nli_mean_neutral": float(agg["mean_neutral"]),
        }

    # Load the 150 saved summaries.
    summaries = [json.loads(line) for line in SUMMARIES_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(summaries) == 150, f"Expected 150 summaries, got {len(summaries)}"

    gen_texts = [s["summary_text"] for s in summaries]
    src_texts = [corpus_map[s["sample_id"]]["transcript"] for s in summaries]

    print(f"Loading sentiment model: {SENTIMENT_MODEL_ID}")
    sent_tok = AutoTokenizer.from_pretrained(SENTIMENT_MODEL_ID)
    sent_model = AutoModelForSequenceClassification.from_pretrained(SENTIMENT_MODEL_ID)
    sent_model.eval()
    sent_confs, sent_labels = score_sentiment_batch(gen_texts, sent_tok, sent_model)

    print(f"Loading embedding model: {EMBED_MODEL_ID}")
    emb_tok = AutoTokenizer.from_pretrained(EMBED_MODEL_ID)
    emb_model = AutoModel.from_pretrained(EMBED_MODEL_ID)
    emb_model.eval()
    gen_vecs = encode_minilm(gen_texts, emb_tok, emb_model)
    # Encode unique source documents once.
    unique_ids = sorted(corpus_map.keys())
    unique_src = [corpus_map[sid]["transcript"] for sid in unique_ids]
    src_vecs = encode_minilm(unique_src, emb_tok, emb_model)
    src_vec_map = {sid: vec for sid, vec in zip(unique_ids, src_vecs)}

    rows = []
    for i, s in enumerate(summaries):
        sid = s["sample_id"]
        sys_name = s["system"]
        g_text = s["summary_text"]
        wc = len(g_text.split())
        read_sig = round(flesch_reading_ease(g_text) / 100.0, 4)
        sent_sig = sent_confs[i]
        on_topic_raw = float(np.dot(gen_vecs[i], src_vec_map[sid]))
        on_topic_sig = round(max(on_topic_raw, 0.0), 4)
        len_sig = round(length_fitness(wc, IDEAL_MIN, IDEAL_MAX), 4)

        overall = (
            read_sig * WEIGHTS["readability"]
            + sent_sig * WEIGHTS["sentiment_confidence"]
            + on_topic_sig * WEIGHTS["on_topic"]
            + len_sig * WEIGHTS["length_fitness"]
        )
        qs = round(overall * 100.0, 2)

        rm = rouge_map[(sid, sys_name)]
        nm = nli_map[(sid, sys_name)]
        rows.append({
            "sample_id": sid,
            "cluster_id": corpus_map[sid]["cluster_id"],
            "category": s["category"],
            "system": sys_name,
            "word_count": wc,
            "sentiment_label": sent_labels[i],
            "readability": read_sig,
            "sentiment_confidence": sent_sig,
            "on_topic": on_topic_sig,
            "length_fitness": len_sig,
            "quality_score": qs,
            "rouge1": rm["rouge1"],
            "rouge2": rm["rouge2"],
            "rougeL": rm["rougeL"],
            "canonical_cosine_sim": rm["canonical_cosine_sim"],
            "nli_mean_entailment": nm["nli_mean_entailment"],
            "nli_min_entailment": nm["nli_min_entailment"],
            "nli_mean_contradiction": nm["nli_mean_contradiction"],
            "nli_mean_neutral": nm["nli_mean_neutral"],
        })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_csv = OUT_DIR / "quality_score_correlations_raw.csv"
    with raw_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    predictors = ["quality_score", "readability", "sentiment_confidence", "on_topic", "length_fitness"]
    targets = ["rouge1", "rouge2", "rougeL", "nli_mean_entailment", "nli_mean_contradiction"]

    overall_corrs: dict[str, dict[str, dict]] = {}
    cluster_corrs: dict[str, dict[str, dict]] = {}
    c_ids = [r["cluster_id"] for r in rows]
    for pred in predictors:
        x = np.array([r[pred] for r in rows], dtype=float)
        overall_corrs[pred] = {}
        cluster_corrs[pred] = {}
        for tgt in targets:
            y = np.array([r[tgt] for r in rows], dtype=float)
            overall_corrs[pred][tgt] = spearman_with_bootstrap_ci(x, y)
            if pred == "quality_score":
                cluster_corrs[pred][tgt] = spearman_cluster_bootstrap_ci(x, y, c_ids)

    per_system_corrs: dict[str, dict[str, dict[str, dict]]] = {}
    for sys_name in ("extractive_tfidf", "t5_base", "bart_large_cnn"):
        sub = [r for r in rows if r["system"] == sys_name]
        per_system_corrs[sys_name] = {}
        for pred in ("quality_score", "on_topic", "readability", "sentiment_confidence", "length_fitness"):
            x = np.array([r[pred] for r in sub], dtype=float)
            per_system_corrs[sys_name][pred] = {}
            for tgt in targets:
                y = np.array([r[tgt] for r in sub], dtype=float)
                if np.std(x) == 0.0 or np.std(y) == 0.0:
                    per_system_corrs[sys_name][pred][tgt] = {
                        "n": len(sub),
                        "spearman_rho": None,
                        "note": "constant predictor or target within system",
                    }
                else:
                    per_system_corrs[sys_name][pred][tgt] = spearman_with_bootstrap_ci(x, y)

    per_system_qs_summary = {}
    for sys_name in ("extractive_tfidf", "t5_base", "bart_large_cnn"):
        sub = [r for r in rows if r["system"] == sys_name]
        per_system_qs_summary[sys_name] = {
            "n": len(sub),
            "quality_score_mean": round(float(np.mean([r["quality_score"] for r in sub])), 2),
            "quality_score_std": round(float(np.std([r["quality_score"] for r in sub], ddof=1)), 2),
            "readability_mean": round(float(np.mean([r["readability"] for r in sub])), 4),
            "sentiment_confidence_mean": round(float(np.mean([r["sentiment_confidence"] for r in sub])), 4),
            "on_topic_mean": round(float(np.mean([r["on_topic"] for r in sub])), 4),
            "length_fitness_mean": round(float(np.mean([r["length_fitness"] for r in sub])), 4),
        }

    # Check on_topic max_length=256 vs canonical cosine_sim consistency.
    on_topic_arr = np.array([r["on_topic"] for r in rows])
    canon_cos_arr = np.array([r["canonical_cosine_sim"] for r in rows])
    on_topic_check = {
        "spearman_vs_canonical_cosine_sim": round(float(stats.spearmanr(on_topic_arr, canon_cos_arr).statistic), 4),
        "mean_abs_diff": round(float(np.mean(np.abs(on_topic_arr - canon_cos_arr))), 4),
        "note": "Canonical cosine_sim in paper_benchmark_raw.csv is summary-vs-reference; Quality Score on_topic is summary-vs-source.",
    }

    runtime_s = round(time.perf_counter() - t_start, 2)
    out = {
        "metadata": {
            "n_summaries": len(rows),
            "n_unique_source_clusters": len(transcript_to_cluster),
            "weights": WEIGHTS,
            "ideal_word_band": [IDEAL_MIN, IDEAL_MAX],
            "sentiment_model": SENTIMENT_MODEL_ID,
            "embedding_model": EMBED_MODEL_ID,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "seed": SEED,
            "runtime_seconds": runtime_s,
            "note": (
                "Correlations measure monotonic association (Spearman rho) between the heuristic "
                "4-signal Content Quality Score and ROUGE/NLI metrics. They do not establish causal "
                "validity or human-rated quality."
            ),
        },
        "per_system_quality_score_summary": per_system_qs_summary,
        "overall_spearman_n150": overall_corrs,
        "cluster_bootstrap_quality_score_44_clusters": cluster_corrs,
        "per_system_spearman_n50": per_system_corrs,
        "on_topic_vs_canonical_cosine_check": on_topic_check,
    }
    out_json = OUT_DIR / "quality_score_correlations.json"
    out_json.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Completed in {runtime_s}s")
    print(f"Saved raw CSV: {raw_csv}")
    print(f"Saved JSON:    {out_json}")
    print("\n--- Overall Spearman (N=150): Quality Score vs targets ---")
    for tgt, vals in overall_corrs["quality_score"].items():
        print(f"  {tgt:24s}: rho={vals['spearman_rho']:+.4f}  95% CI [{vals['ci95_low']:+.4f}, {vals['ci95_high']:+.4f}]  p={vals['p_value']}")


if __name__ == "__main__":
    main()
