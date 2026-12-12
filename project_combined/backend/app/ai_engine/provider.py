"""
`LocalModelProvider`: the self-hosted implementation of `AIProvider`
(defined in `app.services.ai_provider`), backed entirely by the models in
this package. Selected via `AI_PROVIDER_MODE=local`.

Every method here is synchronous and blocking by design -- it matches the
existing `AIProvider` interface, which is called from `run_generation_job`,
a *sync* Celery task (see `app/tasks/generation_tasks.py`), never from
inside an asyncio event loop. Async safety for the handful of *fast, direct*
scoring features (quality/similarity/sentiment) that bypass the Celery job
queue is handled separately, at the FastAPI-endpoint layer, via
`app.ai_engine.async_utils.run_inference`.
"""
from typing import Any

from app.ai_engine.evaluation.metrics import measure_latency
from app.ai_engine.pipelines import (
    embeddings,
    generation_llm,
    grammar,
    image_generation,
    keyword_extraction,
    quality_score,
    sentiment,
    speech_to_text,
    summarization,
    translation,
    video_generation,
)
from app.services.ai_provider import AIProvider


class LocalModelProvider(AIProvider):
    """Self-hosted models: Whisper large-v3, Llama 3, BERT, T5, Sentence-Transformers, SDXL, SVD."""

    # --- Core AIProvider interface ---------------------------------------

    @measure_latency("transcribe")
    def transcribe(self, file_path: str, language: str | None = None) -> dict[str, Any]:
        return speech_to_text.transcribe(file_path, language)

    @measure_latency("summarize")
    def summarize(self, text: str, max_length: int, style: str) -> dict[str, Any]:
        return summarization.summarize(text, max_length, style)

    @measure_latency("caption")
    def generate_caption(self, text: str, platform: str, tone: str) -> dict[str, Any]:
        return generation_llm.caption(text, platform, tone)

    @measure_latency("hashtags")
    def generate_hashtags(self, text: str, platform: str, count: int) -> dict[str, Any]:
        return generation_llm.hashtags(text, platform, count)

    @measure_latency("translate")
    def translate(self, text: str, target_language: str) -> dict[str, Any]:
        return translation.translate(text, target_language)

    @measure_latency("blog")
    def generate_blog(self, text: str, tone: str, word_count: int, keywords: list[str]) -> dict[str, Any]:
        return generation_llm.blog(text, tone, word_count, keywords)

    @measure_latency("social_posts")
    def generate_social_posts(self, text: str, platforms: list[str], tone: str) -> dict[str, Any]:
        posts, total_tokens = {}, 0
        per_platform = {
            "linkedin": generation_llm.linkedin_post,
            "instagram": lambda t, tone: generation_llm.instagram_caption(t, tone),
            "twitter": lambda t, tone: generation_llm.twitter_thread(t, tone),
            "facebook": generation_llm.facebook_post,
        }
        for platform in platforms:
            fn = per_platform.get(platform)
            result = fn(text, tone) if fn else generation_llm.caption(text, platform, tone)
            posts[platform] = result.get("text") or "\n".join(result.get("tweets", []))
            total_tokens += result.get("tokens_used", 0)
        return {"posts": posts, "tokens_used": total_tokens}

    @measure_latency("text_to_video")
    def generate_video(self, prompt: str, duration_seconds: int, aspect_ratio: str) -> dict[str, Any]:
        return video_generation.generate_video(prompt, duration_seconds, aspect_ratio)

    # --- Extended feature set ---------------------------------------------

    @measure_latency("keyword_extraction")
    def generate_keywords(self, text: str, count: int = 10) -> dict[str, Any]:
        return keyword_extraction.extract_keywords(text, top_k=count)

    @measure_latency("seo")
    def generate_seo(self, text: str, target_keywords: list[str]) -> dict[str, Any]:
        return generation_llm.seo_generate(text, target_keywords)

    @measure_latency("grammar")
    def correct_grammar(self, text: str) -> dict[str, Any]:
        return grammar.correct(text)

    @measure_latency("email")
    def generate_email(self, text: str, purpose: str, tone: str) -> dict[str, Any]:
        return generation_llm.email(text, purpose, tone)

    @measure_latency("linkedin_post")
    def generate_linkedin_post(self, text: str, tone: str) -> dict[str, Any]:
        return generation_llm.linkedin_post(text, tone)

    @measure_latency("instagram_caption")
    def generate_instagram_caption(self, text: str, tone: str) -> dict[str, Any]:
        return generation_llm.instagram_caption(text, tone)

    @measure_latency("twitter_thread")
    def generate_twitter_thread(self, text: str, tone: str, tweet_count: int = 5) -> dict[str, Any]:
        return generation_llm.twitter_thread(text, tone, tweet_count)

    @measure_latency("facebook_post")
    def generate_facebook_post(self, text: str, tone: str) -> dict[str, Any]:
        return generation_llm.facebook_post(text, tone)

    @measure_latency("youtube_description")
    def generate_youtube_description(self, text: str, video_title: str) -> dict[str, Any]:
        return generation_llm.youtube_description(text, video_title)

    @measure_latency("video_script")
    def generate_video_script(self, text: str, duration_seconds: int, style: str) -> dict[str, Any]:
        return generation_llm.video_script(text, duration_seconds, style)

    @measure_latency("text_to_image")
    def generate_image(self, prompt: str, negative_prompt: str = "", aspect_ratio: str = "1:1") -> dict[str, Any]:
        aspect_dims = {"16:9": (1344, 768), "9:16": (768, 1344), "1:1": (1024, 1024)}
        width, height = aspect_dims.get(aspect_ratio, (1024, 1024))
        return image_generation.generate_image(prompt, negative_prompt, width, height)

    @measure_latency("quality_score")
    def score_quality(self, text: str, source_text: str = "") -> dict[str, Any]:
        return quality_score.score_content(text, source_text)

    @measure_latency("similarity_score")
    def score_similarity(self, text_a: str, text_b: str) -> dict[str, Any]:
        return embeddings.similarity_score(text_a, text_b)

    @measure_latency("sentiment")
    def analyze_sentiment(self, text: str) -> dict[str, Any]:
        return sentiment.analyze(text)
