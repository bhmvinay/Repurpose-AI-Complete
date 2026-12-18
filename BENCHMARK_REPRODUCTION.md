# Benchmark Reproduction Guide

This guide documents how to reproduce the 50-sample summarization, semantic preservation, KeyBERT-MMR keyword/hashtag recommendation, and CPU latency benchmarks reported in `paper/FINAL_REVISED_PAPER.tex` (Section V).

## 1. Environment & Dependencies

- **Tested Python / OS:** Python 3.11+ on Windows (12-core CPU, 16.31 GB RAM, no GPU).
- **Verified Virtual Environment (`backend/.venv`):**
  - `numpy==2.5.5`
  - `torch==2.15.0+cpu`
  - `transformers==4.45.2`
  - `tiktoken==0.14.0`
  - `huggingface_hub==0.36.2`
  - `httpx==0.27.2` (required only if re-fetching the corpus via `fetch_eval_corpus.py`)

### Setup

```powershell
# From repository root
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Or minimal benchmark dependencies only:
pip install numpy==2.5.5 torch transformers==4.45.2 tiktoken>=0.7.0 huggingface-hub>=0.23.0 httpx==0.27.2
```

## 2. Dataset Preparation

The benchmark uses 50 public English samples (10 per category) from five HuggingFace datasets. See [DATASET_ATTRIBUTION.md](DATASET_ATTRIBUTION.md) for upstream sources, splits, and licensing/redistribution terms.

To deterministically reconstruct `backend/scripts/eval_corpus_50.jsonl` from the HuggingFace Datasets Server API:

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\fetch_eval_corpus.py
```

- Input: Public HuggingFace Datasets Server API (`offset=0&length=15`, deterministic filter: `>= 40` source words, `>= 8` reference words, first 10 per dataset).
- Output: `backend/scripts/eval_corpus_50.jsonl` (50 JSONL records).

## 3. Reproduction Commands

### A. Summarization, Semantic Similarity, and CPU Latency Benchmark

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\run_paper_benchmark.py
```

- **Models downloaded/cached on first run:** `t5-base`, `facebook/bart-large-cnn`, `sentence-transformers/all-MiniLM-L6-v2`.
- **Outputs:**
  - `backend/scripts/eval_out/paper_benchmark_raw.csv` (150 sample-system rows)
  - `backend/scripts/eval_out/paper_benchmark_summary.json` (overall, per-category, bootstrap 95% CIs, paired bootstrap $p$-values, mean CPU latencies)
- **Expected runtime:** ~15–20 minutes on a 12-core CPU.

### B. KeyBERT-MMR vs. Static TF Keyword/Hashtag Benchmark

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\eval_keywords_quality.py
```

- **Outputs:**
  - `backend/scripts/eval_out/keywords_quality_summary.json`
- **Expected runtime:** ~1.5–2 minutes on CPU.

## 4. Expected Benchmark Outputs

### Summarization & Semantic Preservation (`paper_benchmark_summary.json`)

| System | ROUGE-1 [95% CI] | ROUGE-2 [95% CI] | ROUGE-L [95% CI] | Cosine Sim [95% CI] | Flesch Ease | $p$ vs. T5 (R1 / RL) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Extractive TF-IDF | 0.2645 [0.2319, 0.2944] | 0.0807 [0.0582, 0.1050] | 0.1890 [0.1632, 0.2144] | 0.6248 [0.5626, 0.6829] | 48.26 | 0.240 / 0.474 |
| T5-base | 0.2843 [0.2561, 0.3119] | 0.0887 [0.0694, 0.1091] | 0.1986 [0.1784, 0.2209] | 0.7144 [0.6744, 0.7503] | 44.79 | --- |
| BART-large-CNN | 0.3413 [0.3085, 0.3733] | 0.1395 [0.1145, 0.1668] | 0.2353 [0.2089, 0.2640] | 0.7114 [0.6784, 0.7420] | 44.21 | <0.001 / 0.004 |
| Random-Pair Baseline | --- | --- | --- | 0.0854 [0.0497, 0.1237] | --- | --- |

### KeyBERT-MMR vs. Static TF (`keywords_quality_summary.json`)

| Method | Semantic Relevance [95% CI] | Intra-List Diversity [95% CI] |
| :--- | :--- | :--- |
| Static TF Baseline | 0.2081 [0.1950, 0.2209] | 0.7314 [0.7231, 0.7401] |
| KeyBERT-MMR ($\lambda=0.5$) | 0.2511 [0.2418, 0.2603] | 0.7870 [0.7803, 0.7942] |

*(Wall-clock latency values vary slightly with host CPU load and thermal state.)*
