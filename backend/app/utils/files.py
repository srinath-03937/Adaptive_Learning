"""Safe temporary file and upload handling utilities."""

import os
import re
import shutil
from pathlib import Path
from uuid import uuid4

ALLOWED_RAG_EXTENSIONS = {".pdf", ".txt", ".md"}


def ensure_dir(path: str | Path) -> Path:
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def sanitize_filename(filename: str) -> str:
    name = os.path.basename(filename or "upload")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name[:120] or "upload"


def validate_upload_extension(filename: str, allowed: set[str] = ALLOWED_RAG_EXTENSIONS) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in allowed:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed))}.")
    return ext


def unique_temp_path(base_dir: str | Path, suffix: str = "") -> Path:
    directory = ensure_dir(base_dir)
    return directory / f"{uuid4().hex}{suffix}"


def safe_remove_file(path: str | Path | None) -> None:
    if not path:
        return
    try:
        p = Path(path)
        if p.exists() and p.is_file():
            p.unlink()
    except OSError:
        pass


def safe_remove_dir(path: str | Path | None) -> None:
    if not path:
        return
    try:
        p = Path(path)
        if p.exists() and p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
    except OSError:
        pass


def file_size_mb(path: str | Path) -> float:
    return os.path.getsize(path) / (1024 * 1024)
