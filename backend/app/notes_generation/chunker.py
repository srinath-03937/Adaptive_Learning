"""Chronological transcript chunker targeting ~40-minute sections or 6,000–8,000 tokens."""

from typing import Dict, List

from app.utils.text import estimate_tokens, format_timestamp


def chunk_transcript_segments(
    segments: List[Dict],
    max_chunk_minutes: int = 40,
    max_chunk_tokens: int = 7000,
    overlap_segments: int = 4,
) -> List[Dict]:
    """Group timestamped segments chronologically with boundary overlap."""
    if not segments:
        return []

    max_seconds = max_chunk_minutes * 60
    chunks: List[Dict] = []
    current: List[Dict] = []
    chunk_tokens = 0
    chunk_start = float(segments[0]["start_seconds"])

    for seg in segments:
        line = f"[{format_timestamp(seg['start_seconds'])}] {seg['text']}"
        seg_tokens = estimate_tokens(line)
        seg_end = float(seg["end_seconds"])

        would_exceed_tokens = current and (chunk_tokens + seg_tokens > max_chunk_tokens)
        would_exceed_time = current and ((seg_end - chunk_start) > max_seconds)

        if would_exceed_tokens or would_exceed_time:
            chunks.append(_finalize_chunk(len(chunks), current))
            carry = current[-overlap_segments:] if overlap_segments > 0 else []
            current = list(carry)
            chunk_start = float(current[0]["start_seconds"]) if current else float(seg["start_seconds"])
            chunk_tokens = sum(
                estimate_tokens(f"[{format_timestamp(s['start_seconds'])}] {s['text']}") for s in current
            )

        current.append(seg)
        chunk_tokens += seg_tokens

    if current:
        chunks.append(_finalize_chunk(len(chunks), current))

    return chunks


def _finalize_chunk(index: int, segs: List[Dict]) -> Dict:
    formatted_lines = [f"[{format_timestamp(s['start_seconds'])}] {s['text']}" for s in segs]
    text = "\n".join(formatted_lines)
    return {
        "chunk_index": index,
        "start_seconds": float(segs[0]["start_seconds"]),
        "end_seconds": float(segs[-1]["end_seconds"]),
        "start_label": format_timestamp(segs[0]["start_seconds"]),
        "end_label": format_timestamp(segs[-1]["end_seconds"]),
        "text": text,
        "token_estimate": estimate_tokens(text),
    }
