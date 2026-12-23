"""Create a blind human hashtag rating sheet (20 unique stratified docs, both methods shuffled).

Outputs (NO pre-filled ratings):
  - results/revision/hashtag_eval_blind.csv                       (for human raters)
  - results/revision/hashtag_eval_answer_key_DO_NOT_DISTRIBUTE.csv (private mapping)

Reuses the exact candidate_ngrams, encode_minilm, mmr, and static_tf_topk functions from
backend/scripts/eval_keywords_quality.py.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

import eval_keywords_quality as ekq  # noqa: E402
from transformers import AutoModel, AutoTokenizer  # noqa: E402

CORPUS_PATH = SCRIPT_DIR / "eval_corpus_50.jsonl"
OUT_DIR = REPO_ROOT / "results" / "revision"
BLIND_CSV = OUT_DIR / "hashtag_eval_blind.csv"
KEY_CSV = OUT_DIR / "hashtag_eval_answer_key_DO_NOT_DISTRIBUTE.csv"
SEED = 42


def to_hashtags(phrases: list[str]) -> str:
    return " ".join("#" + "".join(w.capitalize() for w in p.split()) for p in phrases)


def main() -> None:
    rng = random.Random(SEED)
    corpus = [json.loads(line) for line in CORPUS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]

    # Deduplicate by source transcript so all 20 documents are unique sources.
    by_cat: dict[str, list[dict]] = defaultdict(list)
    seen_src: set[str] = set()
    for rec in corpus:
        src_hash = hashlib.sha256(rec["transcript"].encode("utf-8")).hexdigest()
        if src_hash in seen_src:
            continue
        seen_src.add(src_hash)
        by_cat[rec["category"]].append(rec)

    selected: list[dict] = []
    for cat in sorted(by_cat.keys()):
        pool = list(by_cat[cat])
        rng.shuffle(pool)
        selected.extend(pool[:4])
    rng.shuffle(selected)
    assert len(selected) == 20, f"Expected 20 unique docs, got {len(selected)}"

    tok = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    mod = AutoModel.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    mod.eval()

    blind_rows = []
    key_rows = []

    for i, rec in enumerate(selected, start=1):
        item_id = f"H{i:02d}"
        text = rec["transcript"][:2500]
        cands = ekq.candidate_ngrams(text)
        vecs = ekq.encode_minilm([text] + cands, tok, mod)
        doc_vec, cand_vecs = vecs[0], vecs[1:]
        mmr_phrases = [cands[j] for j in ekq.mmr(doc_vec, cand_vecs, cands, 10, 0.5)]
        tf_phrases = [cands[j] for j in ekq.static_tf_topk(text, cands, 10)]

        mmr_str = to_hashtags(mmr_phrases)
        tf_str = to_hashtags(tf_phrases)

        if rng.random() < 0.5:
            set_a, label_a = mmr_str, "KeyBERT-MMR"
            set_b, label_b = tf_str, "Static-TF"
        else:
            set_a, label_a = tf_str, "Static-TF"
            set_b, label_b = mmr_str, "KeyBERT-MMR"

        blind_rows.append({
            "item_id": item_id,
            "source_excerpt": text[:600].replace("\n", " ").strip(),
            "hashtags_set_A": set_a,
            "hashtags_set_B": set_b,
            "relevance_A_1to5": "",
            "relevance_B_1to5": "",
            "diversity_A_1to5": "",
            "diversity_B_1to5": "",
            "preferred_set_A_B_tie": "",
            "notes": "",
        })
        key_rows.append({
            "item_id": item_id,
            "sample_id": rec["sample_id"],
            "category": rec["category"],
            "set_A_method": label_a,
            "set_B_method": label_b,
            "mmr_raw_phrases": "; ".join(mmr_phrases),
            "tf_raw_phrases": "; ".join(tf_phrases),
        })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with BLIND_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(blind_rows[0].keys()))
        w.writeheader()
        w.writerows(blind_rows)
    with KEY_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
        w.writeheader()
        w.writerows(key_rows)

    print(f"Wrote {len(blind_rows)} rows to {BLIND_CSV} SHA256={hashlib.sha256(BLIND_CSV.read_bytes()).hexdigest().upper()}")
    print(f"Wrote {len(key_rows)} rows to {KEY_CSV} SHA256={hashlib.sha256(KEY_CSV.read_bytes()).hexdigest().upper()}")


if __name__ == "__main__":
    main()
