"""Primary transcript extraction tier: YouTube existing captions via youtube-transcript-api."""

import logging
from typing import Dict, List, Optional, Tuple

from app.utils.text import normalize_whitespace

logger = logging.getLogger(__name__)


def extract_youtube_captions(
    video_id: str, preferred_language: str = "English"
) -> Tuple[Optional[List[Dict]], Optional[str]]:
    """Attempt to retrieve existing captions with preserved timestamps.

    Returns (segments, detected_language) or (None, None) when unavailable.
    """
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        logger.warning("youtube-transcript-api is not installed; skipping primary caption tier.")
        return None, None

    lang_codes = ["te", "en", "en-IN", "en-US"] if preferred_language.lower() == "telugu" else ["en", "en-IN", "en-US", "te"]

    try:
        raw_list = YouTubeTranscriptApi.get_transcript(video_id, languages=lang_codes)
        segments: List[Dict] = []
        for idx, item in enumerate(raw_list):
            text = normalize_whitespace(item.get("text", ""))
            if not text:
                continue
            start = float(item.get("start", 0.0))
            duration = float(item.get("duration", 0.0))
            segments.append(
                {
                    "segment_index": idx,
                    "start_seconds": round(start, 2),
                    "end_seconds": round(start + max(duration, 0.5), 2),
                    "text": text,
                }
            )
        if not segments:
            return None, None
        return segments, lang_codes[0]
    except Exception as exc:
        logger.info("Captions unavailable for video %s (%s); will consider fallback tier.", video_id, exc)
        return None, None
