import asyncio
import os
import uuid
from typing import Any, Dict, List
import edge_tts

from app.core.config import settings
from app.core.exceptions import ExternalServiceException
from app.core.logging import get_logger

logger = get_logger(__name__)

VOICE_CATALOG = [
    {"id": "en-US-ChristopherNeural", "name": "Christopher (US Male - Deep & Cinematic)", "lang": "en-US", "gender": "male"},
    {"id": "en-US-JennyNeural", "name": "Jenny (US Female - Clear & Engaging)", "lang": "en-US", "gender": "female"},
    {"id": "en-US-GuyNeural", "name": "Guy (US Male - Casual Creator)", "lang": "en-US", "gender": "male"},
    {"id": "en-US-AriaNeural", "name": "Aria (US Female - Vibrant Storyteller)", "lang": "en-US", "gender": "female"},
    {"id": "en-GB-SoniaNeural", "name": "Sonia (UK Female - Sophisticated & Elegant)", "lang": "en-GB", "gender": "female"},
    {"id": "en-GB-RyanNeural", "name": "Ryan (UK Male - Authoritative)", "lang": "en-GB", "gender": "male"},
    {"id": "es-ES-AlvaroNeural", "name": "Alvaro (Spanish Male)", "lang": "es-ES", "gender": "male"},
    {"id": "es-MX-DaliaNeural", "name": "Dalia (Spanish Mexico Female)", "lang": "es-MX", "gender": "female"},
    {"id": "fr-FR-HenriNeural", "name": "Henri (French Male)", "lang": "fr-FR", "gender": "male"},
    {"id": "fr-FR-DeniseNeural", "name": "Denise (French Female)", "lang": "fr-FR", "gender": "female"},
    {"id": "de-DE-ConradNeural", "name": "Conrad (German Male)", "lang": "de-DE", "gender": "male"},
    {"id": "hi-IN-MadhurNeural", "name": "Madhur (Hindi Male)", "lang": "hi-IN", "gender": "male"},
    {"id": "hi-IN-SwaraNeural", "name": "Swara (Hindi Female)", "lang": "hi-IN", "gender": "female"},
    {"id": "ja-JP-KeitaNeural", "name": "Keita (Japanese Male)", "lang": "ja-JP", "gender": "male"},
]


class VoiceoverService:
    @staticmethod
    def list_available_voices() -> List[Dict[str, str]]:
        return VOICE_CATALOG

    @staticmethod
    async def generate_voiceover(
        text: str,
        voice: str = "en-US-ChristopherNeural",
        rate: str = "+0%",
    ) -> Dict[str, Any]:
        """
        Generate AI speech audio file with word-level boundary metadata for karaoke sync.
        """
        clean_text = text.strip()
        if not clean_text:
            raise ExternalServiceException("Voiceover text cannot be empty.")

        out_dir = os.path.join(settings.UPLOAD_DIR, "generated", "audio")
        os.makedirs(out_dir, exist_ok=True)

        audio_id = uuid.uuid4().hex[:12]
        filename = f"tts_{audio_id}.mp3"
        file_path = os.path.join(out_dir, filename)

        # Generate audio using Edge-TTS (Natural Neural TTS)
        try:
            communicate = edge_tts.Communicate(clean_text, voice, rate=rate)
            submaker = edge_tts.SubMaker()

            with open(file_path, "wb") as f:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        submaker.create_sub((chunk["offset"], chunk["duration"]), chunk["text"])

            audio_url = f"/media/generated/audio/{filename}"
            word_subtitles = []

            # Extract word boundaries if available
            try:
                raw_subs = submaker.generate_subs()
                # parse srt-like subtitle segments
                word_subtitles = submaker.subtitles
            except Exception:
                pass

            return {
                "audio_url": audio_url,
                "file_path": file_path,
                "duration_seconds": round(len(clean_text.split()) / 2.5, 2),
                "voice": voice,
                "word_subtitles": word_subtitles,
            }
        except Exception as exc:
            logger.error("tts_generation_failed", error=str(exc))
            raise ExternalServiceException(f"AI Voiceover generation failed: {exc}") from exc
