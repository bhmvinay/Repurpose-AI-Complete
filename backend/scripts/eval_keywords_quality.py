"""Evaluate KeyBERT-MMR vs Static TF keyword/hashtag extraction & Quality Score on 50 samples."""
import json
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

CORPUS_PATH = Path(__file__).resolve().parent / "eval_corpus_50.jsonl"
OUT_PATH = Path(__file__).resolve().parent / "eval_out" / "keywords_quality_summary.json"

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "are", "was", "were", "be", "been", "to", "of",
    "in", "on", "for", "with", "as", "by", "at", "that", "this", "it", "its", "we", "our", "you",
    "your", "they", "their", "from", "into", "about", "so", "than", "then", "just", "not", "have",
    "has", "had", "will", "would", "can", "could", "all", "more", "also", "which", "who", "when",
}


def encode_minilm(texts: list[str], tok, model) -> np.ndarray:
    encoded = tok(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
    with torch.no_grad():
        out = model(**encoded)
        mask = encoded["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
        summed = torch.sum(out.last_hidden_state * mask, 1)
        counts = torch.clamp(mask.sum(1), min=1e-9)
        emb = torch.nn.functional.normalize(summed / counts, p=2, dim=1)
    return emb.cpu().numpy()


def candidate_ngrams(text: str, max_ngram: int = 2) -> list[str]:
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-']+", text)]
    cands = []
    seen = set()
    for n in range(1, max_ngram + 1):
        for i in range(len(words) - n + 1):
            gram = words[i:i + n]
            if any(w in _STOPWORDS for w in gram) or any(len(w) < 3 for w in gram):
                continue
            phrase = " ".join(gram)
            if phrase not in seen:
                seen.add(phrase)
                cands.append(phrase)
    return cands[:60]


def mmr(doc_vec: np.ndarray, cand_vecs: np.ndarray, candidates: list[str], top_k: int = 10, diversity: float = 0.5):
    selected = []
    doc_sims = cand_vecs @ doc_vec
    remaining = list(range(len(candidates)))
    first = int(np.argmax(doc_sims))
    selected.append(first)
    remaining.remove(first)
    while len(selected) < min(top_k, len(candidates)) and remaining:
        sel_vecs = cand_vecs[selected]
        red = cand_vecs[remaining] @ sel_vecs.T
        red = red.max(axis=1) if red.ndim == 2 else red
        scores = (1 - diversity) * doc_sims[remaining] - diversity * red
        nxt = remaining[int(np.argmax(scores))]
        selected.append(nxt)
        remaining.remove(nxt)
    return selected


def static_tf_topk(text: str, candidates: list[str], top_k: int = 10) -> list[int]:
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-']+", text)]
    counts = Counter(words)
    scored = []
    for idx, phrase in enumerate(candidates):
        score = sum(counts[w] for w in phrase.split())
        scored.append((score, -idx, idx))
    scored.sort(reverse=True)
    return [x[2] for x in scored[:top_k]]


def bootstrap_ci(values: list[float], n_resamples: int = 1000, seed: int = 42):
    arr = np.array(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = [float(rng.choice(arr, size=len(arr), replace=True).mean()) for _ in range(n_resamples)]
    return [round(float(arr.mean()), 4), round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4)]


def main():
    corpus = [json.loads(line) for line in open(CORPUS_PATH, encoding="utf-8") if line.strip()]
    tok = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    mod = AutoModel.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    mod.eval()

    mmr_rel, mmr_div, tf_rel, tf_div, times = [], [], [], [], []
    for rec in corpus:
        text = rec["transcript"][:2500]
        cands = candidate_ngrams(text)
        if len(cands) < 10:
            continue
        t0 = time.perf_counter()
        vecs = encode_minilm([text] + cands, tok, mod)
        doc_vec, cand_vecs = vecs[0], vecs[1:]
        mmr_idx = mmr(doc_vec, cand_vecs, cands, 10, 0.5)
        times.append(time.perf_counter() - t0)
        tf_idx = static_tf_topk(text, cands, 10)

        def _metrics(idxs):
            sel = cand_vecs[idxs]
            rel = float(np.mean(sel @ doc_vec))
            sim_mat = sel @ sel.T
            n = len(idxs)
            off_diag = (float(np.sum(sim_mat)) - n) / max(n * (n - 1), 1)
            return rel, 1.0 - off_diag

        r_m, d_m = _metrics(mmr_idx)
        r_t, d_t = _metrics(tf_idx)
        mmr_rel.append(r_m)
        mmr_div.append(d_m)
        tf_rel.append(r_t)
        tf_div.append(d_t)

    summary = {
        "n_evaluated": len(mmr_rel),
        "keybert_mmr": {"semantic_relevance": bootstrap_ci(mmr_rel), "intra_list_diversity": bootstrap_ci(mmr_div)},
        "static_tf_baseline": {"semantic_relevance": bootstrap_ci(tf_rel), "intra_list_diversity": bootstrap_ci(tf_div)},
        "mean_latency_sec": round(float(np.mean(times)), 4),
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
