# Dataset Attribution and Licensing

The 50-sample evaluation corpus (`backend/scripts/eval_corpus_50.jsonl`) is constructed deterministically from the `test` splits of five public HuggingFace summarization datasets (10 samples per dataset) via `backend/scripts/fetch_eval_corpus.py`.

## Upstream Datasets

| Category in Paper | HuggingFace Dataset | Config / Split | License on HuggingFace Hub | Redistribution Guidance |
| :--- | :--- | :--- | :--- | :--- |
| `News_Articles` | `abisee/cnn_dailymail` | `3.0.0` / `test` | `apache-2.0` | Permissive with attribution. |
| `Blog_Editorial` | `EdinburghNLP/xsum` | `default` / `test` | `unknown` (BBC news source text) | **Do not redistribute raw text** without verifying BBC/upstream terms; regenerate via `fetch_eval_corpus.py`. |
| `Conversational_Dialogue` | `knkarthick/dialogsum` | `default` / `test` | `cc-by-nc-sa-4.0` | Non-commercial, attribution, ShareAlike required if redistributed. |
| `Academic_Technical` | `ccdv/arxiv-summarization` | `section` / `test` | `unknown` (arXiv author papers) | **Do not redistribute raw text** without verifying per-paper licenses; regenerate via `fetch_eval_corpus.py`. |
| `Longform_Policy` | `FiscalNote/billsum` | `default` / `test` | `cc0-1.0` | Public Domain dedication (US legislative bills). |

## Recommended Publication Practice

Because `EdinburghNLP/xsum` and `ccdv/arxiv-summarization` carry `unknown` upstream licenses on the HuggingFace Hub (and `knkarthick/dialogsum` is `CC-BY-NC-SA-4.0`), **we recommend publishing `backend/scripts/fetch_eval_corpus.py` rather than redistributing `eval_corpus_50.jsonl` directly in a public GitHub repository**, unless upstream permissions are explicitly cleared. Running `fetch_eval_corpus.py` deterministically reconstructs the exact 50-sample corpus from the HuggingFace Datasets Server API.
