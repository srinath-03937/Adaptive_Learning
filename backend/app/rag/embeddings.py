"""Embedding service using Sentence Transformers with deterministic offline dev fallback."""

import hashlib
import logging
import math
import re
from functools import lru_cache
from typing import List

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self, model_name: str, dim: int = 384) -> None:
        self.requested_model = model_name
        self.dim = dim
        self._st_model = None
        self._use_fallback = False
        self.model_name = model_name

    def _ensure_loaded(self) -> None:
        if self._st_model is not None or self._use_fallback:
            return
        try:
            from sentence_transformers import SentenceTransformer

            # Prefer cached local weights so offline test/dev runs never hang waiting on HF Hub
            self._st_model = SentenceTransformer(self.requested_model, local_files_only=True)
            self.model_name = self.requested_model
        except Exception as exc:
            logger.info(
                "SentenceTransformer '%s' not available locally (%s). Using deterministic hashed-token fallback embeddings for dev/test.",
                self.requested_model,
                exc,
            )
            self._use_fallback = True
            self.model_name = "local-hashed-tfidf-fallback-384"

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        self._ensure_loaded()
        if not self._use_fallback and self._st_model is not None:
            vectors = self._st_model.encode(texts, normalize_embeddings=True)
            return [[round(float(x), 6) for x in vec] for vec in vectors]
        return [self._hashed_embedding(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]

    def _hashed_embedding(self, text: str) -> List[float]:
        """Deterministic bag-of-tokens + bigram L2-normalized projection for offline dev/testing."""
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
        stop = {"the", "is", "are", "of", "and", "in", "to", "a", "an", "for", "with", "on", "as", "by", "what", "which", "how"}
        filtered = [t for t in tokens if len(t) > 1 and t not in stop]
        if not filtered:
            return vec

        for i, tok in enumerate(filtered):
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign * 1.5
            if i + 1 < len(filtered):
                bigram = f"{tok}_{filtered[i+1]}"
                bd = hashlib.blake2b(bigram.encode("utf-8"), digest_size=8).digest()
                bidx = int.from_bytes(bd[:4], "big") % self.dim
                vec[bidx] += 0.8 if (bd[4] % 2 == 0) else -0.8

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(v / norm, 6) for v in vec]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    settings = get_settings()
    return EmbeddingService(settings.EMBEDDING_MODEL_NAME, settings.EMBEDDING_DIMENSION)
