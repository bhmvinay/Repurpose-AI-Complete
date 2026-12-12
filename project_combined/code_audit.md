# Code Audit

## 1. Pre-filter used before Whisper transcription

**Library and model:** The self-hosted path loads `openai/whisper-large-v3` through `faster-whisper`/CTranslate2. CUDA uses the configured `WHISPER_COMPUTE_TYPE` (default `float16`); CPU forces `int8`. See `load_whisper` in [backend/app/ai_engine/model_registry.py](backend/app/ai_engine/model_registry.py) and `transcribe` in [backend/app/ai_engine/pipelines/speech_to_text.py](backend/app/ai_engine/pipelines/speech_to_text.py).

**Pre-filter/transcription parameters:** The call is:

```python
model.transcribe(file_path, language=language, beam_size=5, vad_filter=True)
```

The only explicit pre-filter is faster-whisper's built-in `vad_filter=True`. The implementation does not configure custom VAD thresholds or custom VAD parameters. It does not explicitly apply a noise-reduction library, audio normalization, resampling, or ffmpeg preprocessing before Whisper. Segment text is only `.strip()`-processed after transcription.

A separate hosted path uses the OpenAI Whisper API with `model=settings.OPENAI_WHISPER_MODEL` and passes `language=language`; it has no explicit noise reduction, VAD, or normalization layer. See `OpenAIProvider.transcribe` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).

## 2. Video key-moment / 30-second summary

**Frontend clip selection:** Key moments are hard-coded timeline proportions, not selected by an LLM or content score. `generateClipsForDuration` in [frontend/components/video/video-shorts-clipper.tsx](frontend/components/video/video-shorts-clipper.tsx) produces three clips from the total duration:

- Clip 1: `0` to `min(25, round(total * 0.28))` seconds.
- Clip 2: start `min(round(total * 0.35), total - 25)`; end `min(start + 25, round(total * 0.65))`.
- Clip 3: start `min(round(total * 0.7), total - 20)`; end `total`.

Each clip receives fixed titles, hooks, captions, hashtags, and virality scores. The middle clip's displayed score is `94`, but this is a hard-coded frontend value, not an AI or transcript-derived score.

**30-second summary:** `generateSummaryMilestones` in the same file distributes four milestones across the chosen duration at:

- 0%: `The Hook & Problem`
- 33%: `The Methodology`
- 66%: `The Breakthrough`
- 88%: `Final Takeaway`

It uses hard-coded summary text and timestamps. No key-moment prompt, timestamp-selection prompt, or clip-cutting function is used for these values. The UI's “summary” mode is consequently a timeline/visual recap scaffold, not a generated 30-second video.

**Prompt used:** NOT FOUND.

**Clip cutting backend:** The video editor has real FFmpeg operations such as `trim_clip`, but no function here connects transcripts or key-moment timestamps to automatic clip cutting. See `trim_clip` in [backend/app/services/video_editor_service.py](backend/app/services/video_editor_service.py).

## 3. “Content quality” score (94/100) on the dashboard

If `94/100` is on the dashboard: NOT FOUND as a computed or persisted dashboard value.

The dashboard backend explicitly initializes `content_quality_score = None` and does not populate it. See `overview` in [backend/app/services/dashboard_service.py](backend/app/services/dashboard_service.py). The frontend displays `Not measured` unless the API supplies a value, in `DashboardPage` in [frontend/app/(dashboard)/dashboard/page.tsx](frontend/app/(dashboard)/dashboard/page.tsx).

There is a real content-quality implementation in `score_content` in [backend/app/ai_engine/pipelines/quality_score.py](backend/app/ai_engine/pipelines/quality_score.py). It computes four components:

- Readability: Flesch Reading Ease divided by 100; weight `0.30`.
- Sentiment confidence: from DistilBERT SST-2 sentiment classification; weight `0.20`. See `analyze` in [backend/app/ai_engine/pipelines/sentiment.py](backend/app/ai_engine/pipelines/sentiment.py).
- On-topic: cosine similarity to source text using normalized `all-MiniLM-L6-v2` embeddings; weight `0.35`. If no source text is supplied, it uses `0.75`.
- Length fitness: `1.0` inside an ideal word band, otherwise a normalized distance score; default band is 40-300 words; weight `0.15`.

The formula is:

```text
quality_score = round(
    readability*0.30 +
    sentiment_confidence*0.20 +
    on_topic*0.35 +
    length_fitness*0.15
) * 100
```

This implementation is available through `LocalModelProvider.score_quality`, but the dashboard does not call or store it. The mock provider has a separate rough formula `50 + word_count * 0.2`, capped at 95, in `MockProvider.score_quality` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).

If `94/100` means the middle extracted clip's virality badge: it is simply the hard-coded `viralityScore: 94` in `generateClipsForDuration`, not a content-quality score.

## 4. Hashtag module

**Embedding model:** The configured embedding model is `sentence-transformers/all-MiniLM-L6-v2`, in `ModelConfig.sentence_transformer_model_id` in [backend/app/ai_engine/config.py](backend/app/ai_engine/config.py). It is loaded by `load_sentence_transformer` in [backend/app/ai_engine/model_registry.py](backend/app/ai_engine/model_registry.py). However, the production hashtag generator itself does not embed hashtags.

**Trend data source:** NOT FOUND. No trend API, social-platform trend feed, or hashtag search service is called.

**Trend index:** NOT FOUND. There is no trend-index formula in the implemented source.

**MongoDB storage:** NOT FOUND. The codebase has MongoDB JSON schemas, but no hashtag trend collection, trend index field, MongoDB client usage in the application, or hashtag trend write/read path.

**Ranking:**

- The LLM hashtag implementation asks the model to generate exactly `count` relevant hashtags and returns the model's comma-separated output. See `hashtags` in [backend/app/ai_engine/pipelines/generation_llm.py](backend/app/ai_engine/pipelines/generation_llm.py). It is not embedding-ranked or trend-ranked.
- The OpenAI-provider variant uses the prompt `Generate exactly {count} relevant hashtags for {platform}, comma separated, no explanation.` See `OpenAIProvider.generate_hashtags` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).
- The mock/provider fallback creates tags from a fixed topic-adjective list and joins them. See `MockProvider.generate_hashtags` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).
- The separate keyword-extraction pipeline embeds document and n-gram candidates with `all-MiniLM-L6-v2`, ranks them by cosine similarity, and applies Maximal Marginal Relevance; see `_mmr` and `extract_keywords` in [backend/app/ai_engine/pipelines/keyword_extraction.py](backend/app/ai_engine/pipelines/keyword_extraction.py). It is not the hashtag endpoint's trend-ranking implementation.

## 5. Summarization

**T5 model:** `google-t5/t5-base`, configurable through `T5_SUMMARIZATION_MODEL_ID`. See `ModelConfig.t5_summarization_model_id` in [backend/app/ai_engine/config.py](backend/app/ai_engine/config.py).

**Fine-tuned or off the shelf:** It is loaded as the off-the-shelf `google-t5/t5-base` checkpoint through `T5Tokenizer` and `T5ForConditionalGeneration`. No project fine-tuning, LoRA, dataset, or checkpoint-save code is implemented. See `load_t5_summarizer` in [backend/app/ai_engine/model_registry.py](backend/app/ai_engine/model_registry.py).

**Max input tokens:** The tokenizer call is `truncation=True, max_length=1024`. This is an encoder input limit of 1024 tokens. The implementation does not perform multiple chunks.

**Transcript chunking:** NOT FOUND. `summarize` in [backend/app/ai_engine/pipelines/summarization.py](backend/app/ai_engine/pipelines/summarization.py) passes the entire text, after adding `summarize: `, to one tokenizer call. It only truncates beyond 1024 tokens.

**Generation parameters:**

```python
model.generate(
    max_length=max_length,
    min_length=max(10, max_length // 4),
    num_beams=4,
    length_penalty=2.0,
    early_stopping=True,
)
```

`max_length` comes from the API, defaulting to 150 and constrained to 30-1000 by `SummarizeRequest`. See [backend/app/schemas/generation.py](backend/app/schemas/generation.py). A bullet-points style is applied after T5 generation by splitting sentences and prefixing bullets.

There is also an LLM summarization alternative using Llama 3 or GPT-4. It is selected through `AI_LLM_BACKEND`; the prompt asks for a summary of at most roughly `max_length` words and `max_new_tokens=min(800, max_length * 3)`. See `summarize_llm` in [backend/app/ai_engine/pipelines/generation_llm.py](backend/app/ai_engine/pipelines/generation_llm.py).

## 6. Caption and post generation

**Actual hosted chat model:** The OpenAI provider uses `settings.OPENAI_CHAT_MODEL`, whose default is `gpt-4o-mini`, not GPT-4o. See [backend/app/core/config.py](backend/app/core/config.py) and `_chat` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).

The exact self-hosted/OpenAI-switchable generation prompts are in `generation_llm.py`:

```text
Caption:
Write one scroll-stopping {tone} caption for {platform} based on the source content. Return only the caption.
```

```text
Hashtags:
Generate exactly {count} relevant, non-generic hashtags for a {platform} post about the following content. Return them comma-separated, no explanation, no numbering.
```

```text
LinkedIn:
Write a {tone} LinkedIn post repurposing the source content: a strong hook line, 2-4 short paragraphs of value/insight, and a call-to-action question. No hashtags in-line; end with 3-5 relevant hashtags on the final line.
```

```text
Instagram:
Write a {tone} Instagram caption: a punchy first line (shown before 'more'), short body with line breaks and emoji where natural, and a call-to-action. End with 5-8 hashtags.
```

```text
Twitter/X:
Write a {tone} Twitter/X thread of exactly {tweet_count} tweets repurposing the source content. Each tweet must be <=280 characters. Number them '1/', '2/', etc., one per line.
```

```text
Facebook:
Write a {tone} Facebook post repurposing the source content: conversational, 2-4 sentences, ending with a question to drive comments.
```

```text
YouTube description:
Write a YouTube video description for a video titled '{video_title}', based on the source content: a 2-3 sentence hook, a timestamps placeholder section, and a keyword-rich closing paragraph for discoverability.
```

These values are interpolated directly into the system prompt; the source text is sent as the user prompt. Platform and tone injection is explicit in caption and platform-specific post templates. See `caption`, `hashtags`, `linkedin_post`, `instagram_caption`, `twitter_thread`, `facebook_post`, and `youtube_description` in [backend/app/ai_engine/pipelines/generation_llm.py](backend/app/ai_engine/pipelines/generation_llm.py).

The OpenAI chat provider has shorter equivalent prompts, including `Write a scroll-stopping {tone} caption for {platform} based on the source content.` and `Write a {tone} {platform} post repurposing the source content, respecting {platform}'s norms and length limits.` See `OpenAIProvider.generate_caption`, `OpenAIProvider.generate_social_posts`, and `_chat` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).

**GPT-4o prompt set:** NOT FOUND as a literal GPT-4o implementation. GPT-4o is not the configured default; `gpt-4o-mini` is used by `.env`/`settings`, while the switchable LLM engine's GPT model defaults to `gpt-4`.

## 7. Language handling

**Whisper:** A language hint is accepted by the API schema and passed to faster-whisper or OpenAI Whisper. Faster-whisper receives `language=None` when no hint is supplied and can detect language; `info.language` and `info.language_probability` are returned. See `TranscribeRequest` in [backend/app/schemas/generation.py](backend/app/schemas/generation.py) and `transcribe` in [backend/app/ai_engine/pipelines/speech_to_text.py](backend/app/ai_engine/pipelines/speech_to_text.py).

**Translation:** Implemented beyond English input. `translate` maps Spanish, French, German, Italian, Portuguese, Hindi, Japanese, Chinese, Arabic, Russian, Korean, Dutch, and NL to names, with arbitrary codes falling back to the supplied code. It generates `translate English to {lang_name}: {text}`. See `_LANG_NAMES` and `translate` in [backend/app/ai_engine/pipelines/translation.py](backend/app/ai_engine/pipelines/translation.py).

The OpenAI provider translation prompts are language-neutral: `Translate the following text into '{target_language}'. Return only the translation.` See `OpenAIProvider.translate` in [backend/app/services/ai_provider.py](backend/app/services/ai_provider.py).

**Important limitation:** The local default translation model is `google-t5/t5-base`, configurable to another T5 ID, despite the pipeline's support for multilingual target names. `google-t5/t5-base` is not inherently a general translation model; no dedicated mT5/NLLB implementation is active by default. The translated language is also inferred only from a task-prefix convention.

**Subtitle translation:** The video editor calls `provider.translate` per subtitle. See `translate_captions` in [backend/app/api/v1/endpoints/video_editor.py](backend/app/api/v1/endpoints/video_editor.py).

**Other language features:** No language-specific caption restrictions or translation-before-caption pipeline are implemented. Summarization and generation operate on supplied text and do not explicitly set a language response constraint.

## 8. Text-to-video

**Primary genuine text-to-video:** `generate_real_video` in [backend/app/services/media_generator.py](backend/app/services/media_generator.py) supports:

- Replicate `minimax/video-01` when `REPLICATE_API_TOKEN` is configured. It submits the prompt with `prompt_optimizer=True`, polls for up to 300 seconds, downloads the rendered MP4, and stores it under `uploads/generated`.
- Bytez video when `VIDEO_PROVIDER=bytez` and `BYTEZ_API_KEY` is configured. See `_generate_bytez_video` in [backend/app/services/media_generator.py](backend/app/services/media_generator.py).
- It returns `is_genuine_generative_video=True` only for provider-generated outputs.

Without credentials, text-to-video mode raises `ExternalServiceException` and does not silently fall back to an animated still.

**Image-motion mode:** `generation_mode="image_motion"` or `VIDEO_PROVIDER="ffmpeg_motion"` generates or accepts an AI keyframe and applies FFmpeg pan/zoom/camera motion. This is implemented by `_synthesize_ffmpeg_motion_video`, not by a generative video model, and is explicitly labeled as an image-motion video.

**Local two-stage pipeline:** [backend/app/ai_engine/pipelines/video_generation.py](backend/app/ai_engine/pipelines/video_generation.py) implements SDXL keyframe generation followed by Stable Video Diffusion `img2vid-xt`, 7 fps, with a frame ceiling of 25. It is not the strict credential-checked provider path used by `generate_real_video`; whether it is operational depends on SDXL/SVD model downloads and GPU/CPU runtime.

**Stable-Video-Diffusion output status:** Implemented in source, but it can require significant model downloads and compute. The primary public video service is provider-backed and strict about credentials.

## 9. 50-sample evaluation data, reference summaries, and scripts

**50-sample evaluation data:** NOT FOUND.

**Reference summaries:** NOT FOUND as a stored dataset or reference-summary file.

**Evaluation scripts:** A generic batch harness exists:

- `evaluate_generative` in [backend/app/ai_engine/evaluation/benchmark.py](backend/app/ai_engine/evaluation/benchmark.py) accepts caller-supplied `{"input", "reference"}` cases and aggregates ROUGE-L F1, BLEU, and embedding cosine similarity.
- `generative_report` in [backend/app/ai_engine/evaluation/metrics.py](backend/app/ai_engine/evaluation/metrics.py) calculates ROUGE-1/2/L, sentence BLEU, and Sentence-Transformer cosine similarity.
- `evaluate_generative_pair` in [backend/app/api/v1/endpoints/ai_metrics.py](backend/app/api/v1/endpoints/ai_metrics.py) exposes on-demand candidate/reference evaluation through `/api/v1/ai/metrics/evaluate`.

No script or file loads a 50-sample corpus. No reference-summary data was found in the backend, frontend, database, or scratch directories. The scratch directory contains API/video/E2E test scripts, but no 50-case summarization benchmark dataset.
