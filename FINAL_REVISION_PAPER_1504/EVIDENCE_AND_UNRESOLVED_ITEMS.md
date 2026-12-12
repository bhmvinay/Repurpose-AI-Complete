# Evidence and Unresolved Items

## Missing Experimental Evidence

The following original evidence was not found in the workspace or accessible common machine locations:

- 50 evaluation transcripts.
- 50 human reference summaries.
- Ground-truth transcripts.
- Sample durations and language metadata.
- Five-category source file organization.
- WER raw results or category-wise result tables.
- ROUGE raw candidate/reference pairs.
- Extractive baseline implementation and raw results.
- BART, PEGASUS, and GPT-4o summary baselines.
- Caption rater count, rubric, raw ratings, or inter-rater agreement.
- Hashtag relevance judgments or Precision@10 raw queries.
- Static keyword-matching baseline implementation and raw rankings.
- Platform compliance data for Instagram, X, and LinkedIn.
- Human preference or tone-adherence ratings.
- Manual-workflow time comparison.
- Controlled CPU/GPU benchmark records.
- Per-stage processing timings.
- Input durations and concurrency levels for 18.4-second and 212-ms operational readings.
- GPT-4o token or API-cost records.
- GPU model and memory values from a controlled run.
- SummaC or factual-consistency records.
- Multilingual transcript/reference data.
- Text-to-video quality, time, and cost records.

## Experiments Not Conducted

- 50-sample summarization evaluation.
- T5 vs. extractive, BART, PEGASUS, or GPT-4o comparison.
- 95% bootstrap confidence intervals and paired significance tests.
- ROUGE-Lsum or SummaC score calculation.
- Caption conditioned vs. plain-prompt human evaluation.
- Instagram/X/LinkedIn compliance testing.
- Random-pair cosine-similarity baseline.
- Human hashtag relevance judging.
- Controlled end-to-end 1/5/10-minute benchmark.
- 5-concurrent-request benchmark.
- GPU peak-memory benchmark.
- API-cost measurement.

## Unsupported Claims Removed or Qualified

Removed or qualified in the final PDF:

- Claims of reproduced 50-sample WER.
- Claims of reproduced WER category values.
- Claims of reproduced ROUGE-1/2/L values.
- Claims of reproduced caption ratings or creativity values.
- Claims of reproduced Precision@10 values.
- Claims that the extractive baseline was documented and comparable.
- Claims of evaluated multilingual performance.
- Claims of reduced manual effort supported by a user study.
- Claims of controlled 18.4-second or 212-ms benchmark performance.
- Claims of a measured 94/100 dashboard quality score.
- Claims of trend-aware hashtag ranking.
- Claims of trend-data source terms or MongoDB trend storage.
- Claims of BERT-based hashtag embeddings when the implemented model is all-MiniLM-L6-v2.
- Claims that key-moment selection is transcript-aware or LLM-selected.
- Claims that text-to-video is a controlledly evaluated and costed feature.

## Implemented Features with No Numerical Evaluation

- Platform-conditioned caption generation.
- Static keyword-matching baseline in the evaluator.
- Sentence-Transformer cosine similarity.
- Factual-consistency evaluator requiring real transcripts/references.
- Mock/live/local provider switching.
- FFmpeg video editor.
- Replicate/Bytez text-to-video provider modes.
- SDXL/SVD local text-to-video source pipeline.

## Information Requiring Author Confirmation

The author should confirm or supply:

- Author names and institutional IDs exactly as they should appear.
- Final dataset availability and repository location, if code/data is to be shared.
- Whether any missing corpus exists outside the searched machine locations.
- Which real provider mode was used for any prior experiment.
- Which exact hardware, GPU, language, and duration values support the old operational readings.
- Whether the 50-sample data can be released without copyright or privacy restrictions.
- Whether any figure or screenshot may be published.
