"""Authorized PDF/TXT/MD document parsing and concept-aware chunking for RAG."""

import re
from pathlib import Path
from typing import Dict, List, Tuple

from pypdf import PdfReader

from app.utils.text import estimate_tokens, normalize_whitespace


def extract_document_pages(file_path: str | Path, file_type: str) -> List[Tuple[int, str]]:
    """Return list of (page_number, cleaned_text)."""
    path = Path(file_path)
    if file_type.lower() == "pdf":
        reader = PdfReader(str(path))
        pages: List[Tuple[int, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            cleaned = normalize_whitespace(raw)
            if cleaned:
                pages.append((idx, cleaned))
        return pages

    # TXT or MD
    raw_text = path.read_text(encoding="utf-8", errors="replace")
    parts = [p.strip() for p in re.split(r"\n{2,}", raw_text) if p.strip()]
    if not parts:
        return []
    return [(idx, normalize_whitespace(part)) for idx, part in enumerate(parts, start=1)]


def _detect_section_heading(text: str) -> str | None:
    match = re.match(r"^((?:Chapter|Section|Unit)\s+[0-9IVX]+[^.\n]{0,80})", text, flags=re.IGNORECASE)
    return match.group(1).strip() if match else None


def chunk_document_pages(
    pages: List[Tuple[int, str]],
    default_chapter: str | None = None,
    max_words: int = 240,
    overlap_words: int = 40,
) -> List[Dict]:
    """Split extracted pages into meaningful overlapping chunks retaining page metadata."""
    chunks: List[Dict] = []
    current_chapter = default_chapter

    for page_no, text in pages:
        detected = _detect_section_heading(text)
        if detected:
            current_chapter = detected

        words = text.split()
        if not words:
            continue

        start = 0
        while start < len(words):
            end = min(len(words), start + max_words)
            chunk_text = " ".join(words[start:end]).strip()
            if len(chunk_text) >= 20:
                chunks.append(
                    {
                        "chunk_index": len(chunks),
                        "chapter": current_chapter,
                        "section": detected or current_chapter,
                        "page_number": page_no,
                        "content": chunk_text,
                        "token_count": estimate_tokens(chunk_text),
                    }
                )
            if end >= len(words):
                break
            start = max(start + 1, end - overlap_words)

    return chunks
