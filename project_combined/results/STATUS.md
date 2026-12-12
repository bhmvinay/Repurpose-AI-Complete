# Evaluation Pipeline Status

## Environment

- Original default: `AI_PROVIDER_MODE=mock`.
- Changed [backend/.env](../backend/.env) to:
  - `AI_PROVIDER_MODE=local`
  - `AI_LLM_BACKEND=gpt4`
  - `GPT4_MODEL_ID=gpt-4o`
  - `WHISPER_MODEL_ID=openai/whisper-large-v3`
- Effective process probe: `AI_PROVIDER_MODE=local`, `AI_LLM_BACKEND=gpt4`, `GPT4_MODEL_ID=gpt-4o`, `WHISPER_MODEL_ID=openai/whisper-large-v3`.
- Whisper is configured as the local `openai/whisper-large-v3` faster-whisper pipeline.
- Execution runtime: Python 3.12.10.
- Whisper runtime: CPU in the Python 3.12 runtime. `torch=2.13.0+cpu`, `CUDA_AVAILABLE=False`.
- GPU model: NVIDIA GeForce RTX 3050 Laptop GPU was observed in a prior workspace-torch hardware probe. The active Python 3.12 torch build has no CUDA support, so it did not execute local Whisper on that GPU.
- CPU model: Intel64 Family 6 Model 154 Stepping 3, GenuineIntel.
- RAM: 15.71 GB was observed in the earlier workspace benchmark probe.

## Packages

Installed under Python 3.12:

- openpyxl 3.1.5
- sentence-transformers 3.0.1
- rouge-score 0.1.2
- summac 0.0.4
- sumy 0.14.0
- nltk 3.10.4
- transformers 4.35.2
- torch 2.13.0+cpu
- faster-whisper 1.2.1
- ctranslate2 4.9.2
- Backend dependencies from `backend/requirements.txt`

Final import probe: passed for openpyxl, sentence-transformers, rouge-score, summac, sumy, nltk, transformers, torch, and faster-whisper. Python emitted a requests/urllib3/charset-normalizer dependency warning and transformer deprecation warnings, but imports succeeded.

Package installation issue: the initial Python 3.13 workspace interpreter could not build NumPy 1.26.4 because no C compiler was available. Python 3.12 was used successfully for the evaluation stack.

## Original Evaluation Artifact Search

Git history search could not run because no `git.exe` was found/locatable on the machine.

Candidate files found outside package caches:

| Path | Size (bytes) | Modified |
|---|---:|---|
| C:\Users\bhmvi\Downloads\graph1_wer_by_category.png | 109807 | 2026-07-30 16:00:41 |
| C:\Users\bhmvi\Downloads\graph2_rouge_comparison.png | 102639 | 2026-07-30 16:00:41 |
| C:\Users\bhmvi\Downloads\graph3_caption_hashtag_scores.png | 88337 | 2026-07-30 16:00:37 |

These PNGs are result graphs, not source transcripts or reference summaries. No 50-sample transcripts, reference-summary table, WER result table, ROUGE result table, Precision@10 judgment sheet, or caption-rating source file was found in Downloads, Documents, Desktop, C:\Users, or common Colab/Drive roots.

No evaluation dataset was converted because no source data exists.

## Step 3: Data Setup

- [data/README.md](../data/README.md) was created with exact requirements for 5 categories and 10 samples per category.
- `data/` contains no media files.
- `results/eval_data.json` was not created.
- Reference summaries were not generated.
- Transcription was not run because no media is present under `data/`.

## Step 4: Execution Status

### Benchmark

SKIPPED: no real 1-minute, 5-minute, or 10-minute video inputs were found.

Existing measured media:

| Path | Duration | Audio | Size (bytes) |
|---|---:|---|---:|
| backend/uploads/samples/sample_video.mp4 | 30 seconds | Yes | 1323432 |
| backend/uploads/uploads/18be0a37_sample_video.mp4 | 30 seconds | Yes | 1323432 |
| backend/uploads/uploads/c36e5b79_WhatsApp_Video_2026-08-04_at_12.08.34_PM.mp4 | 17 seconds | Yes | 3013061 |
| scratch/test_video.mp4 | 5 seconds | No | 61538 |

The benchmark was not run so that it would not use synthetic loops or fabricate the required duration classes.

### Summarization evaluation

SKIPPED: no real 50-sample corpus exists and no reference summaries exist.

No `summ_raw.csv` or `summ_summary.csv` was created.

### Generation evaluation

SKIPPED: no real 50-sample corpus exists.

No caption CSV, compliance CSV, hashtag sheet, XLSX rating sheet, or answer-key CSV was created.

## Files Produced

- [data/README.md](../data/README.md)
- [results/STATUS.md](STATUS.md)
- [scratch/find_eval_artifacts.py](../scratch/find_eval_artifacts.py)
- [scratch/probe_env.py](../scratch/probe_env.py)
- [scratch/probe_media.py](../scratch/probe_media.py)
- [scratch/probe_packages.py](../scratch/probe_packages.py)

No evaluation result CSVs or XLSX files were fabricated.
