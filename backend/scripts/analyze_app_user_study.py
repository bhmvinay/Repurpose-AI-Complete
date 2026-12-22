"""Analyze the live-app human evaluation (manual vs. Repurpose AI web app).

Reads results/revision/app_user_study/APP_USER_STUDY_FORM.csv and writes
results/revision/app_user_study/app_user_study_results.json.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats


def paired_stats(manual: list[float], app: list[float], n_resamples: int = 10000, seed: int = 42) -> dict:
    m, a = np.array(manual, dtype=float), np.array(app, dtype=float)
    d = m - a  # positive = app faster / lower effort / fewer edits
    rng = np.random.default_rng(seed)
    boot = d[rng.integers(0, len(d), size=(n_resamples, len(d)))].mean(axis=1)
    nz = d[d != 0.0]
    w_p = float(stats.wilcoxon(nz).pvalue) if len(nz) > 0 else 1.0
    return {
        "n_pairs": int(len(d)),
        "manual_mean": round(float(m.mean()), 3),
        "manual_sd": round(float(m.std(ddof=1)), 3) if len(m) > 1 else 0.0,
        "app_mean": round(float(a.mean()), 3),
        "app_sd": round(float(a.std(ddof=1)), 3) if len(a) > 1 else 0.0,
        "diff_manual_minus_app": round(float(d.mean()), 3),
        "ci95_low": round(float(np.percentile(boot, 2.5)), 3),
        "ci95_high": round(float(np.percentile(boot, 97.5)), 3),
        "wilcoxon_p": float(f"{w_p:.6g}"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="results/revision/app_user_study/APP_USER_STUDY_FORM.csv")
    parser.add_argument("--out", default="results/revision/app_user_study/app_user_study_results.json")
    args = parser.parse_args()

    rows = list(csv.DictReader(open(args.input, encoding="utf-8")))
    by_pair: dict[tuple[str, str], dict[str, dict]] = {}
    app_fact, app_pub, app_tone = [], [], []
    for r in rows:
        t = r.get("time_minutes", "").strip()
        e = r.get("effort_1_to_5", "").strip()
        if not t or not e:
            continue
        cond = r["condition"].strip().lower()
        by_pair.setdefault((r["participant_id"], r["task_id"]), {})[cond] = {
            "time": float(t),
            "effort": float(e),
            "edits": float(r["edits_needed"]) if r.get("edits_needed", "").strip() else None,
        }
        if cond == "app":
            if r.get("factual_ok_yes_no", "").strip():
                app_fact.append(r["factual_ok_yes_no"].strip().lower() == "yes")
            if r.get("would_publish_yes_no", "").strip():
                app_pub.append(r["would_publish_yes_no"].strip().lower() == "yes")
            if r.get("tone_fit_1_to_5", "").strip():
                app_tone.append(float(r["tone_fit_1_to_5"]))

    pairs = [(k, v) for k, v in sorted(by_pair.items()) if "manual" in v and "app" in v]
    if not pairs:
        out = {
            "status": "EMPTY_NOT_COLLECTED",
            "n_complete_pairs": 0,
            "note": "Fill APP_USER_STUDY_FORM.csv with real participant sessions and rerun.",
        }
    else:
        edits_pairs = [(v["manual"]["edits"], v["app"]["edits"]) for _, v in pairs if v["manual"]["edits"] is not None and v["app"]["edits"] is not None]
        out = {
            "status": "ANALYZED",
            "n_complete_pairs": len(pairs),
            "n_unique_participants": len({k[0] for k, _ in pairs}),
            "pilot_note": "Interpret small-sample pilot results (e.g., n=5) as exploratory.",
            "time_minutes_manual_minus_app": paired_stats([v["manual"]["time"] for _, v in pairs], [v["app"]["time"] for _, v in pairs]),
            "effort_1_to_5_manual_minus_app": paired_stats([v["manual"]["effort"] for _, v in pairs], [v["app"]["effort"] for _, v in pairs]),
            "edits_manual_minus_app": paired_stats([x for x, _ in edits_pairs], [y for _, y in edits_pairs]) if edits_pairs else None,
            "app_factual_ok_pct": round(100.0 * sum(app_fact) / len(app_fact), 1) if app_fact else None,
            "app_would_publish_pct": round(100.0 * sum(app_pub) / len(app_pub), 1) if app_pub else None,
            "app_tone_fit_mean": round(float(np.mean(app_tone)), 2) if app_tone else None,
        }

    Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
