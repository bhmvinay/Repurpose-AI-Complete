"""
Unified LLM text-generation engine.

Every "open-ended writing" feature (caption, blog, email, SEO copy,
platform-specific social posts, video script, hashtags) is really the same
operation -- prompt-templated instruction following -- so it shares one
`generate()` call instead of one bespoke pipeline per feature. Swapping the
backend (self-hosted Llama 3 <-> hosted GPT-4) is a single config flag
(`AI_LLM_BACKEND`) and never touches the prompt templates or callers.
"""
from typing import Any

from app.ai_engine.config import model_config
from app.ai_engine.device import resolve_device
from app.ai_engine.model_registry import load_llama3
from app.core.exceptions import ExternalServiceException
from app.core.logging import get_logger

logger = get_logger(__name__)


def _generate_llama3(system: str, user: str, max_new_tokens: int = 512, temperature: float = 0.7) -> tuple[str, int]:
    import torch

    bundle = load_llama3()
    model, tokenizer = bundle["model"], bundle["tokenizer"]

    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    input_ids = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").to(
        resolve_device()
    )
    with torch.no_grad():
        output_ids = model.generate(
            input_ids,
            max_new_tokens=max_new_tokens,
            do_sample=temperature > 0,
            temperature=max(temperature, 1e-4),
            top_p=0.9,
            pad_token_id=tokenizer.eos_token_id,
        )
    generated = output_ids[0][input_ids.shape[-1]:]
    text = tokenizer.decode(generated, skip_special_tokens=True).strip()
    return text, int(generated.shape[-1])


def _generate_gpt4(system: str, user: str, max_new_tokens: int = 512, temperature: float = 0.7) -> tuple[str, int]:
    from openai import OpenAI

    from app.core.config import settings

    if not settings.OPENAI_API_KEY:
        raise ExternalServiceException("AI_LLM_BACKEND=gpt4 requires OPENAI_API_KEY to be configured.")

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=model_config.gpt4_model_id,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=max_new_tokens,
        temperature=temperature,
    )
    content = resp.choices[0].message.content or ""
    tokens = resp.usage.total_tokens if resp.usage else len(content.split())
    return content, tokens


def generate(system: str, user: str, max_new_tokens: int = 512, temperature: float = 0.7) -> dict[str, Any]:
    """Backend-agnostic instruction-following call. Returns {"text", "tokens_used"}."""
    try:
        if model_config.llm_backend == "gpt4":
            text, tokens = _generate_gpt4(system, user, max_new_tokens, temperature)
        else:
            text, tokens = _generate_llama3(system, user, max_new_tokens, temperature)
    except Exception as exc:  # noqa: BLE001
        logger.error("llm_generation_failed", backend=model_config.llm_backend, error=str(exc))
        raise ExternalServiceException("The local LLM engine failed to generate a response.") from exc
    return {"text": text, "tokens_used": tokens}


# --- Feature-specific prompt templates built on top of generate() ---------

def summarize_llm(text: str, max_length: int, style: str) -> dict:
    style_instructions = {
        "concise": "Write a concise summary",
        "detailed": "Write a detailed, thorough summary",
        "bullet_points": "Write the summary as bullet points",
        "executive": "Write an executive-summary style overview",
    }.get(style, "Write a concise summary")
    system = f"{style_instructions} in at most ~{max_length} words. Return only the summary, no preamble."
    return generate(system, text, max_new_tokens=min(800, max_length * 3))


def caption(text: str, platform: str, tone: str) -> dict:
    system = f"Write one scroll-stopping {tone} caption for {platform} based on the source content. Return only the caption."
    return generate(system, text, max_new_tokens=180)


def hashtags(text: str, platform: str, count: int) -> dict:
    system = (
        f"Generate exactly {count} relevant, non-generic hashtags for a {platform} post about the "
        f"following content. Return them comma-separated, no explanation, no numbering."
    )
    result = generate(system, text, max_new_tokens=120, temperature=0.6)
    tags = [t.strip().lstrip("#") for t in result["text"].replace("\n", ",").split(",") if t.strip()][:count]
    return {"hashtags": [f"#{t}" for t in tags], "tokens_used": result["tokens_used"]}


def seo_generate(text: str, target_keywords: list[str]) -> dict:
    kw = ", ".join(target_keywords) if target_keywords else "(infer the best keywords from the content)"
    system = (
        "You are an SEO specialist. Given the source content, produce a JSON object with keys "
        "'meta_title' (<=60 chars), 'meta_description' (<=155 chars), 'slug', and 'keywords' "
        f"(a list of 8-12 SEO keywords, prioritizing: {kw}). Return only valid JSON."
    )
    result = generate(system, text, max_new_tokens=300, temperature=0.4)
    return {"text": result["text"], "tokens_used": result["tokens_used"]}


def blog(text: str, tone: str, word_count: int, keywords: list[str]) -> dict:
    kw = ", ".join(keywords) if keywords else "content strategy, audience growth"
    system = (
        f"Write a {tone} SEO-optimized blog post of about {word_count} words in Markdown, with an "
        f"H1 title, section headers, and a conclusion. Naturally incorporate these keywords: {kw}."
    )
    result = generate(system, text, max_new_tokens=min(4000, word_count * 2), temperature=0.75)
    return {"text": result["text"], "word_count": len(result["text"].split()), "tokens_used": result["tokens_used"]}


def email(text: str, purpose: str, tone: str) -> dict:
    system = (
        f"Write a {tone} marketing/newsletter email with the purpose: '{purpose}', repurposing the "
        f"source content. Include a subject line on the first line prefixed 'Subject: ', then a blank "
        f"line, then the email body."
    )
    return generate(system, text, max_new_tokens=500)


def linkedin_post(text: str, tone: str) -> dict:
    system = (
        f"Write a {tone} LinkedIn post repurposing the source content: a strong hook line, 2-4 short "
        f"paragraphs of value/insight, and a call-to-action question. No hashtags in-line; end with "
        f"3-5 relevant hashtags on the final line."
    )
    return generate(system, text, max_new_tokens=350)


def instagram_caption(text: str, tone: str) -> dict:
    system = (
        f"Write a {tone} Instagram caption: a punchy first line (shown before 'more'), short body with "
        f"line breaks and emoji where natural, and a call-to-action. End with 5-8 hashtags."
    )
    return generate(system, text, max_new_tokens=220)


def twitter_thread(text: str, tone: str, tweet_count: int = 5) -> dict:
    system = (
        f"Write a {tone} Twitter/X thread of exactly {tweet_count} tweets repurposing the source "
        f"content. Each tweet must be <=280 characters. Number them '1/', '2/', etc., one per line."
    )
    result = generate(system, text, max_new_tokens=500, temperature=0.75)
    tweets = [line.strip() for line in result["text"].split("\n") if line.strip()]
    return {"tweets": tweets, "text": result["text"], "tokens_used": result["tokens_used"]}


def facebook_post(text: str, tone: str) -> dict:
    system = f"Write a {tone} Facebook post repurposing the source content: conversational, 2-4 sentences, ending with a question to drive comments."
    return generate(system, text, max_new_tokens=220)


def youtube_description(text: str, video_title: str) -> dict:
    system = (
        f"Write a YouTube video description for a video titled '{video_title}', based on the source "
        f"content: a 2-3 sentence hook, a timestamps placeholder section, and a keyword-rich closing "
        f"paragraph for discoverability."
    )
    return generate(system, text, max_new_tokens=400)


def video_script(text: str, duration_seconds: int, style: str) -> dict:
    system = (
        f"Write a {style} short-form video script (~{duration_seconds} seconds spoken) repurposing the "
        f"source content. Format as numbered scenes, each with a 'VISUAL:' line and a 'VOICEOVER:' line."
    )
    return generate(system, text, max_new_tokens=700, temperature=0.75)
