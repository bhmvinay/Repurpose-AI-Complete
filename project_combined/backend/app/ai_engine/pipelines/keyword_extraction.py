"""
Keyword extraction, KeyBERT-style: candidate n-grams are ranked by cosine
similarity between their Sentence-Transformer embedding and the full
document's embedding, with Maximal Marginal Relevance (MMR) applied so the
top-k keywords aren't near-duplicates of each other.
"""
import re

import numpy as np

from app.ai_engine.pipelines.embeddings import encode

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "are", "was", "were", "be", "been", "to", "of",
    "in", "on", "for", "with", "as", "by", "at", "that", "this", "it", "its", "we", "our", "you",
    "your", "they", "their", "from", "into", "about", "so", "than", "then", "just", "not",
}


def _candidate_ngrams(text: str, max_ngram: int = 2) -> list[str]:
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-']+", text)]
    candidates = set()
    for n in range(1, max_ngram + 1):
        for i in range(len(words) - n + 1):
            gram = words[i:i + n]
            if any(w in _STOPWORDS for w in gram) or any(len(w) < 3 for w in gram):
                continue
            candidates.add(" ".join(gram))
    return list(candidates)


def _mmr(doc_vec: np.ndarray, cand_vecs: np.ndarray, candidates: list[str], top_k: int, diversity: float) -> list[str]:
    selected: list[int] = []
    doc_sims = cand_vecs @ doc_vec
    remaining = list(range(len(candidates)))

    first = int(np.argmax(doc_sims))
    selected.append(first)
    remaining.remove(first)

    while len(selected) < min(top_k, len(candidates)) and remaining:
        selected_vecs = cand_vecs[selected]
        redundancy = cand_vecs[remaining] @ selected_vecs.T
        redundancy = redundancy.max(axis=1) if redundancy.ndim == 2 else redundancy
        mmr_scores = (1 - diversity) * doc_sims[remaining] - diversity * redundancy
        next_idx = remaining[int(np.argmax(mmr_scores))]
        selected.append(next_idx)
        remaining.remove(next_idx)

    return [candidates[i] for i in selected]


def extract_keywords(text: str, top_k: int = 10, diversity: float = 0.5) -> dict:
    candidates = _candidate_ngrams(text)
    if not candidates:
        return {"keywords": [], "tokens_used": 0}

    doc_vec = encode([text])[0]
    cand_vecs = encode(candidates)
    keywords = _mmr(doc_vec, cand_vecs, candidates, top_k, diversity)
    return {"keywords": keywords, "tokens_used": len(text.split())}
