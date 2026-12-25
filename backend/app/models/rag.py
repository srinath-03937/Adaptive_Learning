"""RAG documents, vector chunks, conversations, and messages ORM models."""

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import get_settings
from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, EmbeddingVector, JSONType

_EMBED_DIM = get_settings().EMBEDDING_DIMENSION


class Document(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "documents"

    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    domain: Mapped[str] = mapped_column(String(100), default="General", nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    source_name: Mapped[str] = mapped_column(String(200), default="Authorized Reference Material", nullable=False)
    chapter: Mapped[str | None] = mapped_column(String(200), nullable=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_type: Mapped[str] = mapped_column(String(20), default="pdf", nullable=False)
    total_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="processed", nullable=False)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentChunk.chunk_index",
    )


class DocumentChunk(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "document_chunks"

    document_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chapter: Mapped[str | None] = mapped_column(String(200), nullable=True)
    section: Mapped[str | None] = mapped_column(String(200), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding: Mapped[list | None] = mapped_column(EmbeddingVector(_EMBED_DIM), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)

    document: Mapped["Document"] = relationship(back_populates="chunks")

    __table_args__ = (Index("ix_doc_chunks_doc_page", "document_id", "page_number"),)


class RagConversation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rag_conversations"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    title: Mapped[str] = mapped_column(String(250), default="Exam Prep Session", nullable=False)

    messages: Mapped[list["RagMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="RagMessage.created_at",
    )


class RagMessage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rag_messages"

    conversation_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("rag_conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    has_sufficient_evidence: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    top_similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    conversation: Mapped["RagConversation"] = relationship(back_populates="messages")
