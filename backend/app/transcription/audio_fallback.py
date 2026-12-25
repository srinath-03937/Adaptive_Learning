"""Backup transcript extraction tier: yt-dlp (audio-only M4A) + FFmpeg chunking + Groq Whisper.

Always enforces:
  - Audio-only download (never video).
  - Conservative 20 MB splitting threshold before Whisper upload.
  - 30–40 minute chunk splitting via FFmpeg with per-chunk size verification.
  - Retries with exponential backoff for transient API errors.
  - Guaranteed temporary file & chunk cleanup, including on failure paths.
"""

import logging
import shutil
import subprocess
import time
from pathlib import Path
from typing import Dict, List

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.utils.files import (
    ensure_dir,
    file_size_mb,
    safe_remove_dir,
    safe_remove_file,
    unique_temp_path,
)
from app.utils.text import normalize_whitespace

logger = logging.getLogger(__name__)


def _download_audio_m4a(video_url: str, output_dir: Path) -> Path:
    """Download audio-only M4A using yt-dlp."""
    try:
        import yt_dlp
    except ImportError as exc:
        raise ExternalServiceError("yt-dlp", "yt-dlp package is not installed.") from exc

    out_template = str(output_dir / "lecture_audio.%(ext)s")
    ydl_opts = {
        "format": "bestaudio[ext=m4a]/bestaudio",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=True)
        filename = ydl.prepare_filename(info)
    downloaded = Path(filename)
    if not downloaded.exists():
        matches = list(output_dir.glob("lecture_audio.*"))
        if not matches:
            raise ExternalServiceError("yt-dlp", "Audio download completed but output file was not found.")
        downloaded = matches[0]
    return downloaded


def _resolve_ffmpeg_binary() -> str:
    """Resolve system ffmpeg or fall back to imageio-ffmpeg's bundled binary."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def _split_audio_ffmpeg(audio_path: Path, chunk_dir: Path, chunk_minutes: int) -> List[Path]:
    """Split and transcode audio into speech-optimized mono AAC chunks well under 20 MB."""
    ensure_dir(chunk_dir)
    # 20-minute chunks at 48k mono AAC are ~7 MB, safely below Groq's 20 MB limit
    segment_seconds = max(600, min(chunk_minutes, 20) * 60)
    pattern = str(chunk_dir / "chunk_%03d.m4a")
    ffmpeg_bin = _resolve_ffmpeg_binary()
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(audio_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "aac",
        "-b:a",
        "48k",
        "-f",
        "segment",
        "-segment_time",
        str(segment_seconds),
        pattern,
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise ExternalServiceError("FFmpeg", "FFmpeg binary is not installed or not on PATH.") from exc
    except subprocess.CalledProcessError as exc:
        raise ExternalServiceError("FFmpeg", f"Audio splitting failed: {exc.stderr[:300]}") from exc

    chunks = sorted(chunk_dir.glob("chunk_*.m4a"))
    if not chunks:
        raise ExternalServiceError("FFmpeg", "No audio chunks were produced.")
    return chunks


def _transcribe_chunk_groq(chunk_path: Path, model_name: str, api_key: str, max_retries: int = 3) -> Dict:
    """Call Groq Whisper Large V3 Turbo with verbose JSON segment timestamps and retry backoff."""
    try:
        from groq import Groq
    except ImportError as exc:
        raise ExternalServiceError("Groq", "groq Python package is not installed.") from exc

    client = Groq(api_key=api_key)
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            with open(chunk_path, "rb") as audio_file:
                resp = client.audio.transcriptions.create(
                    file=(chunk_path.name, audio_file.read()),
                    model=model_name,
                    response_format="verbose_json",
                    timestamp_granularities=["segment"],
                )
            return resp.model_dump() if hasattr(resp, "model_dump") else dict(resp)
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                delay = 2**attempt
                logger.warning("Groq Whisper attempt %d failed (%s); retrying in %ds.", attempt, exc, delay)
                time.sleep(delay)
    raise ExternalServiceError("Groq Whisper", f"Transcription failed after {max_retries} attempts: {last_exc}")


def transcribe_audio_fallback(video_url: str, preferred_language: str = "English") -> List[Dict]:
    """Run full audio-only fallback pipeline with guaranteed cleanup."""
    settings = get_settings()
    if not settings.groq_configured:
        raise ExternalServiceError(
            "Groq Whisper",
            "GROQ_API_KEY is not configured. Captions were unavailable and audio fallback requires a Groq API key.",
        )

    job_dir = unique_temp_path(settings.TRANSCRIPTION_TEMP_DIR)
    ensure_dir(job_dir)
    audio_path: Path | None = None
    chunk_dir = job_dir / "chunks"
    chunks: List[Path] = []

    try:
        audio_path = _download_audio_m4a(video_url, job_dir)
        size_mb = file_size_mb(audio_path)
        logger.info("Downloaded audio-only file %.2f MB for fallback transcription.", size_mb)

        if size_mb > settings.WHISPER_MAX_FILE_MB:
            chunks = _split_audio_ffmpeg(audio_path, chunk_dir, settings.WHISPER_CHUNK_MINUTES)
            for c in chunks:
                c_size = file_size_mb(c)
                if c_size > settings.WHISPER_MAX_FILE_MB:
                    raise ExternalServiceError(
                        "Audio Chunking",
                        f"Chunk {c.name} is {c_size:.1f} MB, exceeding the {settings.WHISPER_MAX_FILE_MB} MB upload threshold.",
                    )
        else:
            chunks = [audio_path]

        all_segments: List[Dict] = []
        time_offset = 0.0
        seg_idx = 0

        for chunk in chunks:
            result = _transcribe_chunk_groq(
                chunk_path=chunk,
                model_name=settings.GROQ_WHISPER_MODEL,
                api_key=settings.GROQ_API_KEY,
            )
            raw_segs = result.get("segments") or []
            chunk_duration = float(result.get("duration") or 0.0)
            if raw_segs:
                for s in raw_segs:
                    txt = normalize_whitespace(s.get("text", ""))
                    if not txt:
                        continue
                    start = time_offset + float(s.get("start", 0.0))
                    end = time_offset + float(s.get("end", start + 1.0))
                    all_segments.append(
                        {
                            "segment_index": seg_idx,
                            "start_seconds": round(start, 2),
                            "end_seconds": round(max(end, start + 0.2), 2),
                            "text": txt,
                        }
                    )
                    seg_idx += 1
                time_offset += max(chunk_duration, float(raw_segs[-1].get("end", 0.0)))
            else:
                txt = normalize_whitespace(result.get("text", ""))
                if txt:
                    all_segments.append(
                        {
                            "segment_index": seg_idx,
                            "start_seconds": round(time_offset, 2),
                            "end_seconds": round(time_offset + max(chunk_duration, 10.0), 2),
                            "text": txt,
                        }
                    )
                    seg_idx += 1
                time_offset += max(chunk_duration, 10.0)

        return all_segments
    finally:
        # Guaranteed cleanup on both success and failure paths
        for c in chunks:
            safe_remove_file(c)
        safe_remove_file(audio_path)
        safe_remove_dir(chunk_dir)
        safe_remove_dir(job_dir)
