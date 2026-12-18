"""Run reproducible 50-sample benchmark for paper revision (T5-base, BART-large-CNN, Extractive, MiniLM)."""
import csv
import json
import math
import random
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import tiktoken
import torch
from huggingface_hub import hf_hub_download
from transformers import (
    AutoModel,
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    BartForConditionalGeneration,
    PreTrainedTokenizerFast,
)

CORPUS_PATH = Path(__file__).resolve().parent / "eval_corpus_50.jsonl"
OUT_DIR = Path(__file__).resolve().parent / "eval_out"
CHUNK_TOKENS = 1024
BOOTSTRAP_RESAMPLES = 1000
SEED = 42


def tokenize_words(text: str) -> list[str]:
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
            else:
                if dp[j] < dp[j - 1]:
                    dp[j] = dp[j - 1]
            prev = temp
    return dp[n]


def rouge_f1(candidate: str, reference: str) -> dict[str, float]:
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
    c_bi = Counter(zip(cand_toks, cand_toks[1:]))
    r_bi = Counter(zip(ref_toks, ref_toks[1:]))
    r2 = _f1_counts(c_bi, r_bi)

    lcs = lcs_length(cand_toks, ref_toks)
    if lcs == 0:
        rl = 0.0
    else:
        p = lcs / len(cand_toks)
        r = lcs / len(ref_toks)
        rl = 2 * p * r / (p + r)

    return {"rouge1": round(r1, 4), "rouge2": round(r2, 4), "rougeL": round(rl, 4)}


def extractive_tfidf(text: str, max_sentences: int = 3) -> str:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if len(s.split()) >= 5]
    if not sents:
        return " ".join(text.split()[:60])
    if len(sents) <= max_sentences:
        return " ".join(sents)
    tf = Counter(tokenize_words(text))
    total = max(sum(tf.values()), 1)
    scored = []
    for idx, sent in enumerate(sents):
        words = tokenize_words(sent)
        score = sum(tf[w] / total for w in words) / max(len(words), 1)
        if idx < 3:
            score *= 1.15  # mild lead bias
        scored.append((score, idx, sent))
    top = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
    return " ".join(x[2] for x in top)


def bootstrap_ci(values: list[float], n_resamples: int = BOOTSTRAP_RESAMPLES, seed: int = SEED):
    arr = np.array(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = [float(rng.choice(arr, size=len(arr), replace=True).mean()) for _ in range(n_resamples)]
    return (
        round(float(arr.mean()), 4),
        round(float(np.percentile(means, 2.5)), 4),
        round(float(np.percentile(means, 97.5)), 4),
    )


def paired_bootstrap_p(diffs: list[float], n_resamples: int = BOOTSTRAP_RESAMPLES, seed: int = SEED) -> float:
    arr = np.array(diffs, dtype=float)
    rng = np.random.default_rng(seed)
    boot_means = np.array([float(rng.choice(arr, size=len(arr), replace=True).mean()) for _ in range(n_resamples)])
    p_le = float(np.mean(boot_means <= 0))
    p_ge = float(np.mean(boot_means >= 0))
    return round(min(1.0, 2.0 * min(p_le, p_ge)), 4)


def encode_minilm(texts: list[str], tok, model) -> np.ndarray:
    encoded = tok(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
    with torch.no_grad():
        out = model(**encoded)
        mask = encoded["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
        summed = torch.sum(out.last_hidden_state * mask, 1)
        counts = torch.clamp(mask.sum(1), min=1e-9)
        emb = torch.nn.functional.normalize(summed / counts, p=2, dim=1)
    return emb.cpu().numpy()


def summarize_seq2seq(chunks: list[str], tok, model, prefix: str = "", max_new_tokens: int = 130) -> str:
    parts = []
    for chunk in chunks[:2]:  # cap at 2 chunks (2048 tokens) for CPU runtime tractability
        inp_text = f"{prefix}{chunk}"
        inputs = tok(inp_text, return_tensors="pt", truncation=True, max_length=512 if prefix else 1024)
        inputs.pop("token_type_ids", None)
        with torch.no_grad():
            out_ids = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                min_length=25,
                num_beams=2,
                no_repeat_ngram_size=3,
                early_stopping=True,
            )
        decoded = tok.decode(out_ids[0], skip_special_tokens=True).strip()
        if decoded:
            parts.append(decoded)
    return " ".join(parts).strip()


def flesch_reading_ease(text: str) -> float:
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    words = re.findall(r"[A-Za-z']+", text)
    wc = max(len(words), 1)
    syllables = sum(max(len(re.findall(r"[aeiouyAEIOUY]+", w)), 1) for w in words)
    return max(0.0, min(100.0, 206.835 - 1.015 * (wc / sentences) - 84.6 * (syllables / wc)))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    corpus = [json.loads(line) for line in open(CORPUS_PATH, encoding="utf-8") if line.strip()]
    enc = tiktoken.encoding_for_model("gpt-4o")

    print(f"Loaded {len(corpus)} samples across {len({c['category'] for c in corpus})} categories.")

    print("Loading T5-base...")
    t5_tok = AutoTokenizer.from_pretrained("t5-base")
    t5_mod = AutoModelForSeq2SeqLM.from_pretrained("t5-base")
    t5_mod.eval()

    print("Loading BART-large-CNN...")
    bart_tok_file = hf_hub_download("facebook/bart-large-cnn", "tokenizer.json")
    bart_tok = PreTrainedTokenizerFast(
        tokenizer_file=bart_tok_file,
        bos_token="<s>",
        eos_token="</s>",
        pad_token="<pad>",
        unk_token="<unk>",
    )
    bart_mod = BartForConditionalGeneration.from_pretrained("facebook/bart-large-cnn")
    bart_mod.eval()

    print("Loading all-MiniLM-L6-v2...")
    emb_tok = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    emb_mod = AutoModel.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    emb_mod.eval()

    rows = []
    latencies = {"chunk": [], "extractive": [], "t5_base": [], "bart_large_cnn": [], "embed": []}
    t5_embs = []
    src_embs = []

    for idx, rec in enumerate(corpus, 1):
        text = rec["transcript"]
        ref = rec["reference_summary"]

        t0 = time.perf_counter()
        toks = enc.encode(text)
        chunks = [enc.decode(toks[i:i + CHUNK_TOKENS]) for i in range(0, len(toks), CHUNK_TOKENS)]
        latencies["chunk"].append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        ext_sum = extractive_tfidf(text, 3)
        latencies["extractive"].append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        t5_sum = summarize_seq2seq(chunks, t5_tok, t5_mod, prefix="summarize: ")
        latencies["t5_base"].append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        bart_sum = summarize_seq2seq(chunks, bart_tok, bart_mod, prefix="")
        latencies["bart_large_cnn"].append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        vecs = encode_minilm([text[:2000], t5_sum, bart_sum, ext_sum], emb_tok, emb_mod)
        latencies["embed"].append(time.perf_counter() - t0)

        src_vec, t5_vec, bart_vec, ext_vec = vecs[0], vecs[1], vecs[2], vecs[3]
        src_embs.append(src_vec)
        t5_embs.append(t5_vec)

        for sys_name, cand, sim in [
            ("extractive_tfidf", ext_sum, float(src_vec @ ext_vec)),
            ("t5_base", t5_sum, float(src_vec @ t5_vec)),
            ("bart_large_cnn", bart_sum, float(src_vec @ bart_vec)),
        ]:
            r = rouge_f1(cand, ref)
            flesch = flesch_reading_ease(cand)
            rows.append({
                "sample_id": rec["sample_id"],
                "category": rec["category"],
                "source_tokens": len(toks),
                "system": sys_name,
                "rouge1": r["rouge1"],
                "rouge2": r["rouge2"],
                "rougeL": r["rougeL"],
                "cosine_sim": round(sim, 4),
                "flesch_ease": round(flesch, 2),
                "summary_words": len(cand.split()),
            })
        if idx % 10 == 0:
            print(f"Processed {idx}/{len(corpus)} samples...")

    # Random-pair cosine similarity baseline
    rng = random.Random(SEED)
    rand_sims = []
    for i in range(len(src_embs)):
        j = (i + rng.randint(1, len(src_embs) - 1)) % len(src_embs)
        rand_sims.append(float(src_embs[i] @ t5_embs[j]))

    # Aggregate results
    summary = {"n_samples": len(corpus), "systems": {}, "by_category": {}, "random_pair_cosine": bootstrap_ci(rand_sims), "latency_sec_mean": {}}
    for k, v in latencies.items():
        summary["latency_sec_mean"][k] = round(float(np.mean(v)), 4)

    for sys_name in ("extractive_tfidf", "t5_base", "bart_large_cnn"):
        sys_rows = [r for r in rows if r["system"] == sys_name]
        summary["systems"][sys_name] = {
            m: bootstrap_ci([r[m] for r in sys_rows])
            for m in ("rouge1", "rouge2", "rougeL", "cosine_sim", "flesch_ease")
        }
        if sys_name != "t5_base":
            t5_rows = [r for r in rows if r["system"] == "t5_base"]
            summary["systems"][sys_name]["p_vs_t5_rouge1"] = paired_bootstrap_p(
                [a["rouge1"] - b["rouge1"] for a, b in zip(sys_rows, t5_rows)]
            )
            summary["systems"][sys_name]["p_vs_t5_rougeL"] = paired_bootstrap_p(
                [a["rougeL"] - b["rougeL"] for a, b in zip(sys_rows, t5_rows)]
            )

    for cat in sorted({r["category"] for r in rows}):
        summary["by_category"][cat] = {}
        for sys_name in ("extractive_tfidf", "t5_base", "bart_large_cnn"):
            c_rows = [r for r in rows if r["category"] == cat and r["system"] == sys_name]
            summary["by_category"][cat][sys_name] = {
                "rouge1": round(float(np.mean([r["rouge1"] for r in c_rows])), 4),
                "rouge2": round(float(np.mean([r["rouge2"] for r in c_rows])), 4),
                "rougeL": round(float(np.mean([r["rougeL"] for r in c_rows])), 4),
                "cosine_sim": round(float(np.mean([r["cosine_sim"] for r in c_rows])), 4),
            }

    with open(OUT_DIR / "paper_benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    with open(OUT_DIR / "paper_benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Benchmark complete! Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
