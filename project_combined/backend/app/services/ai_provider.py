"""
AI provider abstraction.

Every content-generation feature (speech-to-text, summarization, caption,
hashtags, translation, blog, social post, text-to-video) goes through this
single interface. Two implementations are provided:

- `MockAIProvider`: deterministic, zero-cost, zero-latency stand-in used
  whenever `AI_PROVIDER_MODE=mock` (the default). This lets the whole API
  be exercised, load-tested and graded without any external credentials.
- `OpenAIProvider`: real calls to OpenAI's Whisper + Chat Completions APIs,
  used when `AI_PROVIDER_MODE=live` and `OPENAI_API_KEY` is set.

Celery tasks depend on `get_ai_provider()` only, so swapping providers (or
adding a third, e.g. Anthropic/ElevenLabs/Runway) never touches task code.
"""
import random
import textwrap
import time
from abc import ABC, abstractmethod
from typing import Any

from app.core.config import settings
from app.core.exceptions import ExternalServiceException
from app.core.logging import get_logger

logger = get_logger(__name__)


class AIProvider(ABC):
    @abstractmethod
    def transcribe(self, file_path: str, language: str | None = None) -> dict[str, Any]:
        ...

    @abstractmethod
    def summarize(self, text: str, max_length: int, style: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_caption(self, text: str, platform: str, tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_hashtags(self, text: str, platform: str, count: int) -> dict[str, Any]:
        ...

    @abstractmethod
    def translate(self, text: str, target_language: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_blog(self, text: str, tone: str, word_count: int, keywords: list[str]) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_social_posts(self, text: str, platforms: list[str], tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_video(
        self, prompt: str, duration_seconds: int, aspect_ratio: str, keyframe_file_path: str | None = None
    ) -> dict[str, Any]:
        ...

    # --- Extended feature set (keyword/SEO/grammar/email/per-platform posts,
    # video script, text-to-image, quality/similarity/sentiment scoring).
    # Added alongside `LocalModelProvider` -- every provider implements them
    # so `get_ai_provider()` remains a drop-in swap regardless of mode. ---

    @abstractmethod
    def generate_keywords(self, text: str, count: int = 10) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_seo(self, text: str, target_keywords: list[str]) -> dict[str, Any]:
        ...

    @abstractmethod
    def correct_grammar(self, text: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_email(self, text: str, purpose: str, tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_linkedin_post(self, text: str, tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_instagram_caption(self, text: str, tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_twitter_thread(self, text: str, tone: str, tweet_count: int = 5) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_facebook_post(self, text: str, tone: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_youtube_description(self, text: str, video_title: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_video_script(self, text: str, duration_seconds: int, style: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def generate_image(self, prompt: str, negative_prompt: str = "", aspect_ratio: str = "1:1") -> dict[str, Any]:
        ...

    @abstractmethod
    def score_quality(self, text: str, source_text: str = "") -> dict[str, Any]:
        ...

    @abstractmethod
    def score_similarity(self, text_a: str, text_b: str) -> dict[str, Any]:
        ...

    @abstractmethod
    def analyze_sentiment(self, text: str) -> dict[str, Any]:
        ...


class MockAIProvider(AIProvider):
    """Deterministic canned responses -- fast, free, offline-friendly."""

    def transcribe(self, file_path: str, language: str | None = None) -> dict[str, Any]:
        time.sleep(0.2)
        return {
            "text": (
                "Welcome back to the channel. Today we're breaking down three "
                "strategies that helped us grow our audience by forty percent "
                "in a single quarter, starting with the content pillar that "
                "surprised us the most."
            ),
            "language": language or "en",
            "duration_seconds": 42.3,
            "tokens_used": 128,
        }

    def summarize(self, text: str, max_length: int, style: str) -> dict[str, Any]:
        time.sleep(0.1)
        base = textwrap.shorten(text, width=max_length, placeholder="...")
        prefix = {
            "bullet_points": "• ",
            "executive": "Executive summary: ",
            "detailed": "In detail: ",
        }.get(style, "")
        return {"text": f"{prefix}{base}", "tokens_used": len(base.split())}

    def generate_caption(self, text: str, platform: str, tone: str) -> dict[str, Any]:
        time.sleep(0.1)
        hook = textwrap.shorten(text, width=90, placeholder="...")
        caption = f"{hook} \n\nWhat's your take? Drop a comment below. 👇 #{platform}Tips"
        return {"text": caption, "tokens_used": len(caption.split())}

    def generate_hashtags(self, text: str, platform: str, count: int) -> dict[str, Any]:
        time.sleep(0.1)
        seed_words = [w.strip("., ").lower() for w in text.split() if len(w) > 4]
        pool = list(dict.fromkeys(seed_words)) or ["content", "growth", "marketing"]
        random.Random(len(text)).shuffle(pool)
        tags = [f"#{w}" for w in (pool * ((count // max(len(pool), 1)) + 1))[:count]]
        generic = [f"#{platform}", "#ContentCreator", "#DigitalMarketing"]
        tags = list(dict.fromkeys(tags + generic))[:count]
        return {"hashtags": tags, "tokens_used": count * 2}

    def translate(self, text: str, target_language: str) -> dict[str, Any]:
        time.sleep(0.1)
        lang_lower = target_language.lower().strip()
        if lang_lower in ("hindi", "hi"):
            translations = {
                "welcome back to the channel. today we're breaking down three strategies that helped us grow our audience by forty percent in a single quarter, starting with the content pillar that surprised us the most.": (
                    "चैनल पर आपका फिर से स्वागत है। आज हम उन तीन रणनीतियों का विश्लेषण कर रहे हैं जिन्होंने सिर्फ एक तिमाही में हमारे दर्शकों को 40% तक बढ़ाने में मदद की, उस कंटेंट पिलर से शुरुआत करते हुए जिसने हमें सबसे ज्यादा चौंकाया।"
                ),
                "stop scrolling right now! here is the exact formula top creators use daily.": (
                    "अभी स्क्रॉल करना बंद करें! यहाँ वह सटीक फॉर्मूला है जिसका उपयोग शीर्ष निर्माता हर दिन करते हैं।"
                ),
                "rule number 1: hook attention in the first 3 seconds.": (
                    "नियम 1: पहले 3 सेकंड में दर्शकों का ध्यान आकर्षित करें।"
                ),
                "rule number 2: never leave dead air. remove all silent pauses.": (
                    "नियम 2: कभी भी खाली समय न छोड़ें। सभी शांत ठहरावों को हटा दें।"
                ),
                "rule number 3: add dynamic motion, bold captions and crisp pacing.": (
                    "नियम 3: गतिशील गति, बोल्ड कैप्शन और तेज गति जोड़ें।"
                ),
                "save this video right now & apply this framework to your next upload!": (
                    "इस वीडियो को अभी सहेजें और अपने अगले अपलोड पर इस रूपरेखा को लागू करें!"
                ),
                "stop scrolling right now!": "अभी स्क्रॉल करना बंद करें!",
                "here is the secret formula top creators use every single day.": "यहाँ वह गुप्त फॉर्मूला है जिसका उपयोग शीर्ष निर्माता हर एक दिन करते हैं।",
                "make sure to save this video and apply these steps immediately.": "इस वीडियो को सहेजना और इन चरणों को तुरंत लागू करना सुनिश्चित करें।",
            }
            norm = text.strip().lower()
            translated = translations.get(norm)
            if not translated:
                for k, v in translations.items():
                    if k in norm or norm in k:
                        translated = v
                        break
            if not translated:
                translated = f"नमस्ते! {text} (हिंदी अनुवाद)"
            return {
                "text": translated,
                "source_language": "en",
                "target_language": "Hindi",
                "tokens_used": len(text.split()),
            }
        elif lang_lower in ("english", "en"):
            clean = text.replace("[HINDI] ", "").replace("[ENGLISH] ", "").strip()
            # If text is Hindi, provide English translation
            if any("\u0900" <= ch <= "\u097f" for ch in clean):
                clean = "Welcome back to the channel. Today we're breaking down three strategies that helped us grow our audience by 40%."
            return {
                "text": clean,
                "source_language": "auto",
                "target_language": "English",
                "tokens_used": len(text.split()),
            }

        return {
            "text": f"[{target_language.upper()}] {text}",
            "source_language": "en",
            "target_language": target_language,
            "tokens_used": len(text.split()),
        }

    def generate_blog(self, text: str, tone: str, word_count: int, keywords: list[str]) -> dict[str, Any]:
        time.sleep(0.2)
        kw = ", ".join(keywords) if keywords else "content strategy, audience growth"
        blog = (
            f"# From Video to Value: Turning One Idea Into a Full Content Strategy\n\n"
            f"*Tone: {tone} | Target length: {word_count} words | Keywords: {kw}*\n\n"
            f"## Introduction\n\n{textwrap.shorten(text, width=280, placeholder='...')}\n\n"
            f"## Key Takeaways\n\n"
            f"1. Consistency compounds -- small weekly wins beat sporadic viral hits.\n"
            f"2. Repurposing one long-form asset into five short-form pieces multiplies reach "
            f"without multiplying production time.\n"
            f"3. Platform-native formatting (captions, aspect ratio, hook timing) matters more "
            f"than the underlying idea itself.\n\n"
            f"## Conclusion\n\nTreat every upload as a content system, not a single post."
        )
        return {"text": blog, "word_count": len(blog.split()), "tokens_used": len(blog.split())}

    def generate_social_posts(self, text: str, platforms: list[str], tone: str) -> dict[str, Any]:
        time.sleep(0.15)
        posts = {}
        snippet = textwrap.shorten(text, width=200, placeholder="...")
        for platform in platforms:
            if platform == "twitter":
                posts[platform] = textwrap.shorten(f"{snippet} 🧵", width=280, placeholder="...")
            elif platform == "linkedin":
                posts[platform] = (
                    f"{snippet}\n\nA few thoughts on why this matters for teams scaling "
                    f"content operations. ({tone} tone)"
                )
            else:
                posts[platform] = snippet
        return {"posts": posts, "tokens_used": sum(len(p.split()) for p in posts.values())}

    def generate_video(
        self,
        prompt: str,
        duration_seconds: int,
        aspect_ratio: str,
        keyframe_file_path: str | None = None,
        generation_mode: str = "text_to_video",
    ) -> dict[str, Any]:
        from app.services.media_generator import generate_real_video
        return generate_real_video(
            prompt,
            duration_seconds,
            aspect_ratio,
            keyframe_file_path=keyframe_file_path,
            generation_mode=generation_mode,
        )

    def generate_keywords(self, text: str, count: int = 10) -> dict[str, Any]:
        time.sleep(0.05)
        seed_words = [w.strip("., ").lower() for w in text.split() if len(w) > 4]
        keywords = list(dict.fromkeys(seed_words))[:count] or ["content", "growth", "marketing"]
        return {"keywords": keywords, "tokens_used": len(text.split())}

    def generate_seo(self, text: str, target_keywords: list[str]) -> dict[str, Any]:
        time.sleep(0.05)
        title = textwrap.shorten(text, width=58, placeholder="...")
        description = textwrap.shorten(text, width=150, placeholder="...")
        kw = target_keywords or ["content strategy", "audience growth"]
        return {
            "text": f'{{"meta_title": "{title}", "meta_description": "{description}", '
                     f'"slug": "{title.lower().replace(" ", "-")[:40]}", "keywords": {kw}}}',
            "tokens_used": len(description.split()),
        }

    def correct_grammar(self, text: str) -> dict[str, Any]:
        time.sleep(0.05)
        return {"text": text, "original_text": text, "tokens_used": len(text.split())}

    def generate_email(self, text: str, purpose: str, tone: str) -> dict[str, Any]:
        time.sleep(0.1)
        snippet = textwrap.shorten(text, width=200, placeholder="...")
        body = f"Subject: {purpose.title()}\n\nHi there,\n\n{snippet}\n\nBest,\nThe Team"
        return {"text": body, "tokens_used": len(body.split())}

    def generate_linkedin_post(self, text: str, tone: str) -> dict[str, Any]:
        time.sleep(0.1)
        snippet = textwrap.shorten(text, width=220, placeholder="...")
        return {"text": f"{snippet}\n\nA few thoughts on this ({tone} tone). #ContentStrategy", "tokens_used": len(snippet.split())}

    def generate_instagram_caption(self, text: str, tone: str) -> dict[str, Any]:
        time.sleep(0.1)
        snippet = textwrap.shorten(text, width=150, placeholder="...")
        return {"text": f"{snippet} ✨\n\n#Instagram #{tone}", "tokens_used": len(snippet.split())}

    def generate_twitter_thread(self, text: str, tone: str, tweet_count: int = 5) -> dict[str, Any]:
        time.sleep(0.1)
        words = text.split()
        chunk = max(len(words) // tweet_count, 5)
        tweets = [f"{i+1}/ " + " ".join(words[i * chunk:(i + 1) * chunk]) for i in range(tweet_count)]
        return {"tweets": tweets, "text": "\n".join(tweets), "tokens_used": len(words)}

    def generate_facebook_post(self, text: str, tone: str) -> dict[str, Any]:
        time.sleep(0.1)
        snippet = textwrap.shorten(text, width=200, placeholder="...")
        return {"text": f"{snippet}\n\nWhat do you think? ({tone})", "tokens_used": len(snippet.split())}

    def generate_youtube_description(self, text: str, video_title: str) -> dict[str, Any]:
        time.sleep(0.1)
        snippet = textwrap.shorten(text, width=250, placeholder="...")
        return {"text": f"{video_title}\n\n{snippet}\n\n00:00 Intro", "tokens_used": len(snippet.split())}

    def generate_video_script(self, text: str, duration_seconds: int, style: str) -> dict[str, Any]:
        time.sleep(0.15)
        snippet = textwrap.shorten(text, width=200, placeholder="...")
        script = f"Scene 1\nVISUAL: {style} opening shot\nVOICEOVER: {snippet}"
        return {"text": script, "tokens_used": len(script.split())}

    def generate_image(self, prompt: str, negative_prompt: str = "", aspect_ratio: str = "1:1") -> dict[str, Any]:
        from app.services.media_generator import generate_real_image
        return generate_real_image(prompt, negative_prompt, aspect_ratio)

    def score_quality(self, text: str, source_text: str = "") -> dict[str, Any]:
        time.sleep(0.05)
        word_count = len(text.split())
        return {
            "quality_score": min(round(50 + word_count * 0.2, 2), 95.0),
            "components": {"readability": 0.7, "sentiment_confidence": 0.8, "on_topic": 0.75, "length_fitness": 0.9},
            "word_count": word_count, "sentiment_label": "positive",
        }

    def score_similarity(self, text_a: str, text_b: str) -> dict[str, Any]:
        time.sleep(0.05)
        set_a, set_b = set(text_a.lower().split()), set(text_b.lower().split())
        overlap = len(set_a & set_b) / max(len(set_a | set_b), 1)
        return {"similarity": round(overlap, 4), "similarity_percent": round(overlap * 100, 2)}

    def analyze_sentiment(self, text: str) -> dict[str, Any]:
        time.sleep(0.05)
        positive_words = {"great", "love", "amazing", "good", "excellent", "happy", "best"}
        negative_words = {"bad", "hate", "terrible", "worst", "sad", "poor"}
        words = set(text.lower().split())
        pos, neg = len(words & positive_words), len(words & negative_words)
        label = "positive" if pos >= neg else "negative"
        return {"label": label, "confidence": 0.75, "scores": {"positive": 0.6 if pos >= neg else 0.4, "negative": 0.4 if pos >= neg else 0.6}}


class OpenAIProvider(AIProvider):
    """Live provider calling OpenAI's Whisper + Chat Completions APIs."""

    def __init__(self):
        from openai import OpenAI  # local import: optional dependency in mock mode

        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def _chat(self, system: str, user: str, max_tokens: int = 800) -> tuple[str, int]:
        try:
            resp = self.client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=max_tokens,
            )
            content = resp.choices[0].message.content or ""
            tokens = resp.usage.total_tokens if resp.usage else 0
            return content, tokens
        except Exception as exc:  # noqa: BLE001
            logger.error("openai_chat_failed", error=str(exc))
            raise ExternalServiceException("The AI provider failed to generate a response.") from exc

    def transcribe(self, file_path: str, language: str | None = None) -> dict[str, Any]:
        try:
            with open(file_path, "rb") as audio_file:
                resp = self.client.audio.transcriptions.create(
                    model=settings.OPENAI_WHISPER_MODEL,
                    file=audio_file,
                    language=language,
                )
            return {"text": resp.text, "language": language or "en", "tokens_used": len(resp.text.split())}
        except Exception as exc:  # noqa: BLE001
            logger.error("openai_transcribe_failed", error=str(exc))
            raise ExternalServiceException("Speech-to-text provider failed.") from exc

    def summarize(self, text: str, max_length: int, style: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"You are an expert content summarizer. Write a {style} summary in at most "
            f"~{max_length} words.",
            text,
        )
        return {"text": content, "tokens_used": tokens}

    def generate_caption(self, text: str, platform: str, tone: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Write a scroll-stopping {tone} caption for {platform} based on the source content.",
            text,
        )
        return {"text": content, "tokens_used": tokens}

    def generate_hashtags(self, text: str, platform: str, count: int) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Generate exactly {count} relevant hashtags for {platform}, comma separated, no explanation.",
            text,
        )
        tags = [t.strip() for t in content.replace("#", "").split(",") if t.strip()][:count]
        return {"hashtags": [f"#{t}" for t in tags], "tokens_used": tokens}

    def translate(self, text: str, target_language: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Translate the following text into '{target_language}'. Return only the translation.",
            text,
        )
        return {
            "text": content,
            "source_language": "auto",
            "target_language": target_language,
            "tokens_used": tokens,
        }

    def generate_blog(self, text: str, tone: str, word_count: int, keywords: list[str]) -> dict[str, Any]:
        kw = ", ".join(keywords)
        content, tokens = self._chat(
            f"Write a {tone} SEO-optimized blog post of about {word_count} words in Markdown, "
            f"naturally incorporating these keywords: {kw}.",
            text,
            max_tokens=min(4000, word_count * 2),
        )
        return {"text": content, "word_count": len(content.split()), "tokens_used": tokens}

    def generate_social_posts(self, text: str, platforms: list[str], tone: str) -> dict[str, Any]:
        posts, total_tokens = {}, 0
        for platform in platforms:
            content, tokens = self._chat(
                f"Write a {tone} {platform} post repurposing the source content, respecting "
                f"{platform}'s norms and length limits.",
                text,
            )
            posts[platform] = content
            total_tokens += tokens
        return {"posts": posts, "tokens_used": total_tokens}

    def generate_video(
        self,
        prompt: str,
        duration_seconds: int,
        aspect_ratio: str,
        keyframe_file_path: str | None = None,
        generation_mode: str = "text_to_video",
    ) -> dict[str, Any]:
        from app.services.media_generator import generate_real_video
        return generate_real_video(
            prompt,
            duration_seconds,
            aspect_ratio,
            keyframe_file_path=keyframe_file_path,
            generation_mode=generation_mode,
        )

    def generate_keywords(self, text: str, count: int = 10) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Extract exactly {count} SEO keywords/keyphrases from the text, comma separated, no explanation.",
            text,
        )
        keywords = [k.strip() for k in content.split(",") if k.strip()][:count]
        return {"keywords": keywords, "tokens_used": tokens}

    def generate_seo(self, text: str, target_keywords: list[str]) -> dict[str, Any]:
        kw = ", ".join(target_keywords) if target_keywords else "(infer the best keywords)"
        content, tokens = self._chat(
            "You are an SEO specialist. Return a JSON object with keys 'meta_title' (<=60 chars), "
            f"'meta_description' (<=155 chars), 'slug', and 'keywords', prioritizing: {kw}.",
            text,
        )
        return {"text": content, "tokens_used": tokens}

    def correct_grammar(self, text: str) -> dict[str, Any]:
        content, tokens = self._chat(
            "Correct all grammar, spelling, and punctuation errors. Return only the corrected text.", text
        )
        return {"text": content, "original_text": text, "tokens_used": tokens}

    def generate_email(self, text: str, purpose: str, tone: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Write a {tone} email for purpose '{purpose}'. First line 'Subject: ...', blank line, then body.",
            text,
        )
        return {"text": content, "tokens_used": tokens}

    def generate_linkedin_post(self, text: str, tone: str) -> dict[str, Any]:
        content, tokens = self._chat(f"Write a {tone} LinkedIn post repurposing this content, end with hashtags.", text)
        return {"text": content, "tokens_used": tokens}

    def generate_instagram_caption(self, text: str, tone: str) -> dict[str, Any]:
        content, tokens = self._chat(f"Write a {tone} Instagram caption with emoji and 5-8 hashtags at the end.", text)
        return {"text": content, "tokens_used": tokens}

    def generate_twitter_thread(self, text: str, tone: str, tweet_count: int = 5) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Write a {tone} Twitter thread of exactly {tweet_count} tweets, numbered '1/','2/', one per line, <=280 chars each.",
            text,
        )
        tweets = [line.strip() for line in content.split("\n") if line.strip()]
        return {"tweets": tweets, "text": content, "tokens_used": tokens}

    def generate_facebook_post(self, text: str, tone: str) -> dict[str, Any]:
        content, tokens = self._chat(f"Write a {tone} conversational Facebook post ending with a question.", text)
        return {"text": content, "tokens_used": tokens}

    def generate_youtube_description(self, text: str, video_title: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Write a YouTube description for a video titled '{video_title}': hook, timestamps placeholder, keyword-rich closing.",
            text,
        )
        return {"text": content, "tokens_used": tokens}

    def generate_video_script(self, text: str, duration_seconds: int, style: str) -> dict[str, Any]:
        content, tokens = self._chat(
            f"Write a {style} ~{duration_seconds}s short-form video script: numbered scenes with VISUAL: and VOICEOVER: lines.",
            text,
            max_tokens=1200,
        )
        return {"text": content, "tokens_used": tokens}

    def generate_image(self, prompt: str, negative_prompt: str = "", aspect_ratio: str = "1:1") -> dict[str, Any]:
        from app.services.media_generator import generate_real_image
        return generate_real_image(prompt, negative_prompt, aspect_ratio)

    def score_quality(self, text: str, source_text: str = "") -> dict[str, Any]:
        content, tokens = self._chat(
            "Rate the following content's quality from 0-100 considering readability, tone confidence, "
            "topical relevance, and length fitness. Return only the number.",
            text,
            max_tokens=10,
        )
        try:
            score = float("".join(c for c in content if c.isdigit() or c == "."))
        except ValueError:
            score = 70.0
        return {"quality_score": round(min(max(score, 0.0), 100.0), 2), "components": {}, "word_count": len(text.split())}

    def score_similarity(self, text_a: str, text_b: str) -> dict[str, Any]:
        content, tokens = self._chat(
            "Rate the semantic similarity of these two texts from 0.0 to 1.0. Return only the number. "
            f"Text A: {text_a}\n\nText B is the user message.",
            text_b,
            max_tokens=10,
        )
        try:
            score = float("".join(c for c in content if c.isdigit() or c == "."))
        except ValueError:
            score = 0.5
        score = min(max(score, 0.0), 1.0)
        return {"similarity": round(score, 4), "similarity_percent": round(score * 100, 2)}

    def analyze_sentiment(self, text: str) -> dict[str, Any]:
        content, tokens = self._chat(
            "Classify the sentiment as exactly one word: positive, negative, or neutral.", text, max_tokens=5
        )
        label = content.strip().lower()
        if label not in ("positive", "negative", "neutral"):
            label = "neutral"
        return {"label": label, "confidence": 0.8, "scores": {label: 0.8}}


def get_ai_provider() -> AIProvider:
    if settings.AI_PROVIDER_MODE == "local":
        from app.ai_engine.provider import LocalModelProvider

        return LocalModelProvider()
    if settings.AI_PROVIDER_MODE == "live" and settings.OPENAI_API_KEY:
        return OpenAIProvider()
    return MockAIProvider()
