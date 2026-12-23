"""Tasks 3, 4 & 5: Compute 44-source-clustered paired bootstrap 95% CIs + blinded human-rater kit.

Outputs saved to results/revision/:
  - clustered_paired_comparisons.json  (ROUGE, Cosine, KeyBERT-MMR overall + per-category)
  - keybert_per_category_table.csv     (compact CSV backing the paper's Table)
  - human_eval_blinded.csv             (blank tone/accuracy/preference ratings for human raters)
  - human_eval_answer_key.csv          (separate hidden key — do NOT distribute to raters)
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path

import numpy as np
from scipy import stats

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
CORPUS_PATH = SCRIPT_DIR / "eval_corpus_50.jsonl"
BENCH_CSV = SCRIPT_DIR / "eval_out" / "paper_benchmark_raw.csv"
QWEN_JSONL = SCRIPT_DIR / "eval_out" / "colab_t4" / "local_llm_benchmark_raw.jsonl"
KW_JSON = REPO_ROOT / "PHASE11_CATEGORY_METRICS.json"
SUMMARIES_JSONL = SCRIPT_DIR / "eval_out" / "factuality_audit" / "factuality_outputs_50.jsonl"
OUT_DIR = REPO_ROOT / "results" / "revision"

B = 10000
SEED = 42


def cluster_paired_boot(a: list[float], b: list[float], cids: list[str], n_resamples: int = B, seed: int = SEED) -> dict:
    diffs = np.array(a, dtype=float) - np.array(b, dtype=float)
    groups: dict[str, list[float]] = {}
    for d, cid in zip(diffs.tolist(), cids):
        groups.setdefault(cid, []).append(d)
    keys = sorted(groups.keys())
    arrays = [np.array(groups[k], dtype=float) for k in keys]
    k = len(arrays)

    rng = np.random.default_rng(seed)
    boot_means = np.empty(n_resamples, dtype=float)
    for i in range(n_resamples):
        chosen = rng.integers(0, k, size=k)
        s = 0.0
        n = 0
        for ci in chosen:
            arr = arrays[ci]
            s += float(arr.sum())
            n += len(arr)
        boot_means[i] = s / n

    p_le = float(np.mean(boot_means <= 0.0))
    p_ge = float(np.mean(boot_means >= 0.0))
    p_raw = min(1.0, 2.0 * min(p_le, p_ge))
    p_floor = max(p_raw, 1.0 / (n_resamples + 1))

    c_means = np.array([float(arr.mean()) for arr in arrays], dtype=float)
    nz = c_means[c_means != 0.0]
    w_p = float(stats.wilcoxon(nz).pvalue) if len(nz) > 0 else 1.0

    return {
        "n_records": len(diffs),
        "n_clusters": k,
        "mean_diff": round(float(diffs.mean()), 4),
        "ci95_low": round(float(np.percentile(boot_means, 2.5)), 4),
        "ci95_high": round(float(np.percentile(boot_means, 97.5)), 4),
        "bootstrap_p": round(p_floor, 6),
        "wilcoxon_cluster_mean_p": float(f"{w_p:.6g}"),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Map sample_id -> canonical source cluster_id (44 unique transcripts)
    sid_to_cid: dict[str, str] = {}
    t_to_cid: dict[str, str] = {}
    corpus_map: dict[str, dict] = {}
    for line in CORPUS_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        t = item["transcript"]
        if t not in t_to_cid:
            t_to_cid[t] = f"SRC_{len(t_to_cid) + 1:02d}"
        sid_to_cid[item["sample_id"]] = t_to_cid[t]
        corpus_map[item["sample_id"]] = item

    # Load canonical benchmark CSV + Qwen2.5-7B-Instruct T4 JSONL
    by_sys: dict[str, dict[str, dict[str, float]]] = {}
    with BENCH_CSV.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            by_sys.setdefault(r["system"], {})[r["sample_id"]] = {
                "rouge1": float(r["rouge1"]),
                "rouge2": float(r["rouge2"]),
                "rougeL": float(r["rougeL"]),
                "cosine_sim": float(r["cosine_sim"]),
            }
    if QWEN_JSONL.exists():
        for line in QWEN_JSONL.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            qr = json.loads(line)
            by_sys.setdefault("qwen25_7b", {})[qr["sample_id"]] = {
                "rouge1": float(qr["rouge1"]),
                "rouge2": float(qr["rouge2"]),
                "rougeL": float(qr["rougeL"]),
            }
    sids = sorted(sid_to_cid.keys())
    cids = [sid_to_cid[s] for s in sids]

    summ_pairs = {}
    for sa, sb in (("bart_large_cnn", "t5_base"), ("t5_base", "extractive_tfidf"), ("bart_large_cnn", "extractive_tfidf")):
        summ_pairs[f"{sa}_minus_{sb}"] = {
            m: cluster_paired_boot([by_sys[sa][s][m] for s in sids], [by_sys[sb][s][m] for s in sids], cids)
            for m in ("rouge1", "rouge2", "rougeL", "cosine_sim")
        }
    if "qwen25_7b" in by_sys:
        for sa, sb in (("qwen25_7b", "t5_base"), ("qwen25_7b", "bart_large_cnn"), ("qwen25_7b", "extractive_tfidf")):
            summ_pairs[f"{sa}_minus_{sb}"] = {
                m: cluster_paired_boot([by_sys[sa][s][m] for s in sids], [by_sys[sb][s][m] for s in sids], cids)
                for m in ("rouge1", "rouge2", "rougeL")
            }

    # Neither-truncated subset (n=17 records across unique source-document clusters)
    trunc_map: dict[tuple[str, str], bool] = {}
    for line in SUMMARIES_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        trunc_map[(rec["system"], rec["sample_id"])] = bool(rec["input_truncated"])
    nt_sids = [s for s in sids if not trunc_map.get(("t5_base", s), True) and not trunc_map.get(("bart_large_cnn", s), True)]
    nt_cids = [sid_to_cid[s] for s in nt_sids]
    neither_truncated = {
        m: cluster_paired_boot([by_sys["bart_large_cnn"][s][m] for s in nt_sids], [by_sys["t5_base"][s][m] for s in nt_sids], nt_cids)
        for m in ("rouge1", "rouge2", "rougeL")
    }

    # Load KeyBERT-MMR per-sample metrics
    kw_data = json.loads(KW_JSON.read_text(encoding="utf-8"))
    kw_rows = kw_data["per_sample"]
    kw_cids = [sid_to_cid[r["sample_id"]] for r in kw_rows]
    kw_overall = {
        "relevance_mmr_minus_tf": cluster_paired_boot(
            [r["mmr_relevance"] for r in kw_rows], [r["tf_relevance"] for r in kw_rows], kw_cids
        ),
        "diversity_mmr_minus_tf": cluster_paired_boot(
            [r["mmr_diversity"] for r in kw_rows], [r["tf_diversity"] for r in kw_rows], kw_cids
        ),
    }

    # Per-category KeyBERT-MMR table CSV (exact verified PHASE11_CATEGORY_METRICS.json values)
    kw_cat_csv = OUT_DIR / "keybert_per_category_table.csv"
    with kw_cat_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "category", "n_records", "n_unique_sources",
            "mmr_rel_mean", "mmr_rel_sd", "tf_rel_mean", "tf_rel_sd", "delta_rel", "rel_p_cluster_boot",
            "mmr_div_mean", "mmr_div_sd", "tf_div_mean", "tf_div_sd", "delta_div", "div_p_cluster_boot",
        ])
        for cat in sorted(kw_data["by_category"].keys()):
            cobj = kw_data["by_category"][cat]
            sub = [r for r in kw_rows if r["category"] == cat]
            scids = [sid_to_cid[r["sample_id"]] for r in sub]
            rel_cb = cluster_paired_boot([r["mmr_relevance"] for r in sub], [r["tf_relevance"] for r in sub], scids)
            div_cb = cluster_paired_boot([r["mmr_diversity"] for r in sub], [r["tf_diversity"] for r in sub], scids)
            w.writerow([
                cat, cobj["n_records"], cobj["n_unique_sources"],
                cobj["keybert_mmr"]["relevance"]["mean"], cobj["keybert_mmr"]["relevance"]["sd"],
                cobj["static_tf"]["relevance"]["mean"], cobj["static_tf"]["relevance"]["sd"],
                rel_cb["mean_diff"], rel_cb["bootstrap_p"],
                cobj["keybert_mmr"]["diversity"]["mean"], cobj["keybert_mmr"]["diversity"]["sd"],
                cobj["static_tf"]["diversity"]["mean"], cobj["static_tf"]["diversity"]["sd"],
                div_cb["mean_diff"], div_cb["bootstrap_p"],
            ])

    out_stats = {
        "method": "44-source-document clustered paired bootstrap (10,000 resamples, seed=42) + cluster-mean Wilcoxon (n=44)",
        "summarization_paired_comparisons": summ_pairs,
        "neither_truncated_bart_minus_t5": neither_truncated,
        "keybert_mmr_overall_paired": kw_overall,
        "keybert_per_category_csv": str(kw_cat_csv.name),
    }
    stats_path = OUT_DIR / "clustered_paired_comparisons.json"
    stats_path.write_text(json.dumps(out_stats, indent=2), encoding="utf-8")

    # Task 4: Blinded CSV for human raters (tone, accuracy, preference) + separate answer key.
    # Uses the 44 unique source documents (one deterministic record per source) comparing paired
    # blinded outputs from the saved summarization systems (Model_A vs Model_B), ratings BLANK.
    summaries_map: dict[tuple[str, str], str] = {}
    for line in SUMMARIES_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        summaries_map[(rec["sample_id"], rec["system"])] = rec["summary_text"]

    seen_docs = set()
    unique_sids = []
    for s in sids:
        cid = sid_to_cid[s]
        if cid not in seen_docs:
            seen_docs.add(cid)
            unique_sids.append(s)

    rng = random.Random(SEED)
    rng.shuffle(unique_sids)
    blind_rows, key_rows = [], []
    for idx, sid in enumerate(unique_sids, start=1):
        bid = f"REV-{idx:02d}"
        pair = [("t5_base", summaries_map[(sid, "t5_base")]), ("bart_large_cnn", summaries_map[(sid, "bart_large_cnn")])]
        if rng.random() < 0.5:
            pair.reverse()
        blind_rows.append({
            "item_id": bid,
            "source_text": corpus_map[sid]["transcript"],
            "output_A": pair[0][1],
            "output_B": pair[1][1],
            "tone_score_A_1to5": "",
            "tone_score_B_1to5": "",
            "accuracy_score_A_1to5": "",
            "accuracy_score_B_1to5": "",
            "preference_A_B_tie": "",
            "notes": "",
        })
        key_rows.append({
            "item_id": bid,
            "sample_id": sid,
            "source_doc_id": sid_to_cid[sid],
            "category": corpus_map[sid]["category"],
            "output_A_system": pair[0][0],
            "output_B_system": pair[1][0],
        })

    blind_path = OUT_DIR / "human_eval_blinded.csv"
    key_path = OUT_DIR / "human_eval_answer_key.csv"
    with blind_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(blind_rows[0].keys()))
        w.writeheader(); w.writerows(blind_rows)
    with key_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
        w.writeheader(); w.writerows(key_rows)

    print("Saved outputs to", OUT_DIR)
    for p in (stats_path, kw_cat_csv, blind_path, key_path):
        print(f"  {p.name:36s}  SHA256={hashlib.sha256(p.read_bytes()).hexdigest().upper()}")
    print("\n--- Clustered Paired Summary (BART - T5) ---")
    print(json.dumps(summ_pairs["bart_large_cnn_minus_t5_base"], indent=2))
    print("\n--- Clustered Paired KeyBERT-MMR - Static TF ---")
    print(json.dumps(kw_overall, indent=2))


if __name__ == "__main__":
    main()
