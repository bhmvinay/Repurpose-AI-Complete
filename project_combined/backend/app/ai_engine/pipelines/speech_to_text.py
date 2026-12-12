"""Speech-to-Text pipeline: Whisper large-v3 (via faster-whisper/CTranslate2)."""
from app.ai_engine.model_registry import load_whisper


def transcribe(file_path: str, language: str | None = None) -> dict:
    model = load_whisper()
    segments, info = model.transcribe(file_path, language=language, beam_size=5, vad_filter=True)
    segments = list(segments)
    text = " ".join(seg.text.strip() for seg in segments)
    return {
        "text": text,
        "language": info.language,
        "language_probability": round(float(info.language_probability), 4),
        "duration_seconds": round(float(info.duration), 2),
        "segments": [
            {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments
        ],
        "tokens_used": len(text.split()),
    }
