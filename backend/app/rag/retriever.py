"""Hybrid pgvector / SQLite-compatible semantic retriever for RAG."""

from typing import List, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.rag import Document, DocumentChunk
from app.rag.embeddings import get_embedding_service


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    va = np.asarray(a, dtype=float)
    vb = np.asarray(b, dtype=float)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    domain: str = "General",
    user_id: str | None = None,
    top_k: int = 5,
    similarity_threshold: float = 0.20,
) -> List[Tuple[DocumentChunk, Document, float]]:
    """Retrieve top-K document chunks filtered by domain and user ownership/shared visibility."""
    settings = get_settings()
    embedder = get_embedding_service()
    query_vec = embedder.embed_query(query)

    base_q = db.query(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
    if domain:
        base_q = base_q.filter(Document.domain == domain)
    if user_id:
        base_q = base_q.filter((Document.is_shared.is_(True)) | (Document.user_id == user_id))
    else:
        base_q = base_q.filter(Document.is_shared.is_(True))

    # Native pgvector cosine distance query on PostgreSQL
    if settings.is_postgres:
        try:
            distance_expr = DocumentChunk.embedding.cosine_distance(query_vec)
            rows = (
                base_q.filter(DocumentChunk.embedding.isnot(None))
                .order_by(distance_expr)
                .limit(top_k)
                .all()
            )
            scored: List[Tuple[DocumentChunk, Document, float]] = []
            for chunk, doc in rows:
                sim = _cosine_similarity(query_vec, list(chunk.embedding))
                if sim >= similarity_threshold:
                    scored.append((chunk, doc, round(sim, 4)))
            return scored
        except Exception:
            # Fall back to Python cosine scoring if extension index isn't active
            pass

    # Cross-dialect cosine similarity ranking (used on SQLite dev/test)
    rows = base_q.all()
    scored_all: List[Tuple[DocumentChunk, Document, float]] = []
    for chunk, doc in rows:
        if not chunk.embedding:
            continue
        sim = _cosine_similarity(query_vec, chunk.embedding)
        # Lightweight lexical overlap boost for fallback hashed embeddings
        if embedder.model_name.startswith("local-hashed"):
            q_words = {w for w in query.lower().split() if len(w) > 3}
            c_lower = chunk.content.lower()
            overlap = sum(1 for w in q_words if w in c_lower) / max(1, len(q_words))
            sim = 0.55 * sim + 0.45 * overlap
        if sim >= similarity_threshold:
            scored_all.append((chunk, doc, round(min(max(sim, 0.0), 1.0), 4)))

    scored_all.sort(key=lambda item: item[2], reverse=True)
    return scored_all[:top_k]
