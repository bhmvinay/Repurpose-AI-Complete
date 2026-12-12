import os
from typing import Any, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.copilot import ChatHistoryItem, CopilotChatResponse

logger = get_logger(__name__)

COPILOT_SYSTEM_PROMPT = """You are the AI Copilot for Repurpose.ai, an AI-powered content repurposing and video creation platform.

Your job is to provide accurate, truthful, and helpful guidance to users about the application's actual features and capabilities.

Ground Truth Knowledge About Repurpose.ai:
1. Video Editor (/video-editor):
   - Media upload: Videos (MP4, WebM, MOV), Photos/Images (PNG, JPG), Audio (MP3, WAV).
   - Multi-track timeline: Visual clips, audio tracks, text overlays, captions.
   - Basic editing: Trim, split, cut, merge clips, crop (16:9, 9:16, 1:1, 4:5), transform (rotate 90/180/270 deg, flip horizontal, flip vertical), change speed (0.25x to 4x), reverse video, freeze frame.
   - Audio & AI features: Remove silence by decibel threshold, scene detection, audio extraction from video, AI voiceover generation with multiple natural voices, video transcription, auto subtitle generation, caption translation, SRT import and export.
   - Video export: Export rendered composition.

2. Content & Idea Generation (/generate):
   - Idea Incubator: Generates a complete content suite from a single idea (full spoken script, hooks, YouTube Shorts, Instagram Reels, TikTok, LinkedIn post, Twitter/X thread, Facebook post).
   - Repurpose Source Content: Summaries, captions, hashtags, translations, and blogs.
   - Ready-made Templates (/templates): YouTube Shorts, Instagram Carousels, LinkedIn Thought Leadership, Twitter Threads, Podcast Show Notes.

3. AI Video Generator (/ai-video):
   - Genuine prompt-to-video generation powered by Replicate (minimax/video-01 model) when REPLICATE_API_TOKEN is configured in backend/.env.
   - Also supports Bytez or local motion pan/zoom fallback if providers are not active.

4. AI Image Generator:
   - Text-to-image generation powered by FLUX.1 / Bytez / OpenAI DALL-E when configured.

5. Content Library & Upload (/upload, /library):
   - Upload media files up to 2GB.
   - Content Library stores and organizes all generated assets, videos, images, and text with search, filtering, and direct downloading.

6. Dashboard & Performance Analytics (/dashboard, /analytics):
   - Displays real-time metrics calculated directly from the database per authenticated user: Content Generated, Videos Generated, Images Generated, Storage Used, Average Processing Time, live API Latency.
   - Note on Social Analytics: Third-party social platform analytics (impressions, reach, shares, engagement rate) require connecting active social platform accounts. When disconnected, no fake metrics are displayed.

Strict Rules for Your Answers:
- Answer the specific question directly, concisely, and accurately.
- Do NOT fabricate fake statistics, citations, reach numbers, or fake completed actions.
- Do NOT claim that a feature or integration exists unless it is described above.
- If an operation or external service is not connected, state that clearly.
- Format your response with clean Markdown: use **bold** for key terms, clear bullet points, and code blocks where helpful.
"""


class CopilotService:
    def __init__(self):
        self.api_key = (settings.OPENAI_API_KEY or "").strip()
        self.model = getattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

    async def chat(self, user_message: str, history: list[ChatHistoryItem]) -> CopilotChatResponse:
        clean_msg = (user_message or "").strip()
        if not clean_msg:
            return CopilotChatResponse(
                reply="Please enter a question or message to get assistance.",
                provider="None",
                success=False,
            )

        if not self.api_key:
            return CopilotChatResponse(
                reply=(
                    "**AI Copilot Configuration Required:**\n\n"
                    "No AI provider API key is currently configured in `backend/.env`.\n\n"
                    "To enable live AI answers, please configure `OPENAI_API_KEY` in `backend/.env` and restart the backend server."
                ),
                provider="None",
                success=False,
                error="missing_api_key",
            )

        try:
            from openai import OpenAI, RateLimitError, AuthenticationError, APIConnectionError, OpenAIError

            client = OpenAI(api_key=self.api_key, timeout=25.0)

            messages = [{"role": "system", "content": COPILOT_SYSTEM_PROMPT}]

            # Add recent history (up to last 6 messages)
            for item in history[-6:]:
                role = "assistant" if item.sender == "bot" else "user"
                messages.append({"role": role, "content": item.text})

            messages.append({"role": "user", "content": clean_msg})

            logger.info("copilot_chat_request", model=self.model, message_len=len(clean_msg))

            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=600,
                temperature=0.6,
            )

            reply = response.choices[0].message.content or ""
            return CopilotChatResponse(
                reply=reply.strip(),
                provider=f"OpenAI ({self.model})",
                success=True,
            )

        except RateLimitError as exc:
            err_msg = str(exc)
            logger.warning("copilot_rate_limit", error=err_msg)
            is_quota = "insufficient_quota" in err_msg or "quota" in err_msg.lower()
            if is_quota:
                quota_explanation = (
                    "**OpenAI API Quota Exceeded (`insufficient_quota`):**\n\n"
                    "The configured OpenAI account has run out of API credits or exceeded its current billing quota.\n\n"
                    "• **Cause:** OpenAI requires a funded billing balance for API completions.\n"
                    "• **Resolution:** Add credits or update billing details at [platform.openai.com/account/billing](https://platform.openai.com/account/billing), or replace `OPENAI_API_KEY` in `backend/.env` with an active key."
                )
            else:
                quota_explanation = (
                    "**OpenAI Rate Limit:**\n\n"
                    "Too many requests have been made to OpenAI in a short period. Please wait a few seconds and try again."
                )
            return CopilotChatResponse(
                reply=quota_explanation,
                provider="OpenAI",
                success=False,
                error="rate_limit_or_quota_exceeded",
            )

        except AuthenticationError as exc:
            logger.warning("copilot_auth_error", error=str(exc))
            return CopilotChatResponse(
                reply=(
                    "**OpenAI Authentication Failed:**\n\n"
                    "The `OPENAI_API_KEY` configured in `backend/.env` was rejected by OpenAI as invalid or revoked.\n\n"
                    "Please verify your API key in `backend/.env`."
                ),
                provider="OpenAI",
                success=False,
                error="authentication_failed",
            )

        except APIConnectionError as exc:
            logger.warning("copilot_connection_error", error=str(exc))
            return CopilotChatResponse(
                reply=(
                    "**Network Connection Error:**\n\n"
                    "Could not connect to the OpenAI API servers. Please check your internet connection."
                ),
                provider="OpenAI",
                success=False,
                error="connection_error",
            )

        except Exception as exc:
            logger.error("copilot_unexpected_error", error=str(exc))
            return CopilotChatResponse(
                reply=f"**AI Provider Error:**\n\n{str(exc)}",
                provider="OpenAI",
                success=False,
                error=str(exc),
            )
