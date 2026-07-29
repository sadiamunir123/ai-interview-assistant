"""
Speech-to-text via OpenAI Whisper (local inference, no external API needed).

The Whisper model is loaded lazily and cached — it's a few-hundred-MB download
on first use, so we avoid paying that cost at import time / app startup.
"""
from functools import lru_cache

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _get_whisper_model():
    import whisper

    return whisper.load_model(get_settings().WHISPER_MODEL_SIZE)


def transcribe_audio(file_path: str) -> dict:
    """Returns {"text": str, "segments": [...], "duration_seconds": float}.

    `segments` (word/phrase-level timing) feeds directly into speaking-speed
    and pause detection in communication.py.
    """
    model = _get_whisper_model()
    result = model.transcribe(file_path, word_timestamps=True)

    duration = 0.0
    if result.get("segments"):
        duration = result["segments"][-1].get("end", 0.0)

    return {
        "text": result.get("text", "").strip(),
        "segments": result.get("segments", []),
        "duration_seconds": duration,
    }
