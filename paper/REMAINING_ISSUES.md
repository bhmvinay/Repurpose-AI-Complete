# Remaining Issues & Required Pre-Submission Actions

1. **Author Block:**
   - Author information intentionally left blank as requested (no placeholder text remains in `FINAL_REVISED_PAPER.tex` or `FINAL_REVISED_PAPER.pdf`).

2. **Experiments Still Required for Full Empirical Resolution (Marked `Partially Addressed` in `REVIEWER_RESPONSE_MATRIX.md`):**
   - **GPT-4o & Platform-Conditioned Caption Compliance (`eval_generation.py`):** Requires `OPENAI_API_KEY` in `backend/.env` to measure GPT-4o summarization, API token costs, platform character/hashtag compliance, and generic-vs-conditioned caption comparisons.
   - **Human Rater Study (Captions & Manual Effort Reduction):** Measuring caption relevance/creativity/tone adherence (with Fleiss'/Cohen's $\kappa$) and manual-effort time savings requires a controlled human study ($n \ge 10$ creators).
   - **SummaC Faithfulness Scoring:** `summac` / `rouge-score` require `_regex.pyd` / `sklearn` DLLs that were blocked by Windows Application Control on this machine.
   - **Whisper Audio WER, Multimedia End-to-End Timing, GPU/Memory Profiling, & Multilingual Evaluation:** Requires an audio test corpus, GPU/memory instrumentation, and mT5/NLLB-200 for non-English languages.
   - **Commercial Platform Empirical Comparison:** Table II is a qualitative feature-scope summary; no empirical benchmark was run against Opus Clip, Repurpose.io, or Descript.
