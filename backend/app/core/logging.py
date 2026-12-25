"""Structured logging configuration without exposing secrets."""

import logging
import sys
from typing import Any, Dict


class SafeFormatter(logging.Formatter):
    """Formatter producing clean, structured log lines."""

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        extras: Dict[str, Any] = {}
        for key in ("request_id", "user_id", "job_id", "endpoint", "status_code"):
            if hasattr(record, key):
                extras[key] = getattr(record, key)
        if extras:
            extra_str = " ".join(f"{k}={v}" for k, v in extras.items())
            return f"{base} | {extra_str}"
        return base


def configure_logging(debug: bool = False) -> None:
    """Configure application-wide root logger."""
    level = logging.DEBUG if debug else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        SafeFormatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    root.addHandler(handler)
    # Quieten overly noisy third-party loggers
    for noisy in ("urllib3", "httpx", "httpcore", "sentence_transformers"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
