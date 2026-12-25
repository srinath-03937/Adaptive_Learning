"""Two-tier transcript extraction orchestrator."""

from typing import Dict, List, Tuple

from app.transcription.audio_fallback import transcribe_audio_fallback
from app.transcription.caption_extractor import extract_youtube_captions


def extract_transcript_two_tier(
    video_id: str,
    video_url: str,
    preferred_language: str = "English",
    user_authorized: bool = True,
) -> Tuple[List[Dict], str, str, bool]:
    """Extract transcript using exact two-tier pipeline.

    Returns (segments, method, detected_language, has_gaps).
    """
    # Tier 1: Existing YouTube captions
    segments, detected_lang = extract_youtube_captions(video_id, preferred_language)
    if segments:
        has_gaps = _detect_gaps(segments)
        return segments, "youtube_captions", detected_lang or "en", has_gaps

    # Tier 2: Audio-only fallback via yt-dlp + FFmpeg + Groq Whisper
    if not user_authorized:
        raise ValueError(
            "Captions are unavailable and audio-only fallback requires explicit user authorization."
        )
    fallback_segments = transcribe_audio_fallback(video_url, preferred_language)
    has_gaps = _detect_gaps(fallback_segments)
    return fallback_segments, "groq_whisper_fallback", preferred_language.lower()[:2], has_gaps


def _detect_gaps(segments: List[Dict], gap_threshold_seconds: float = 45.0) -> bool:
    for prev, curr in zip(segments, segments[1:]):
        if curr["start_seconds"] - prev["end_seconds"] > gap_threshold_seconds:
            return True
    return False
