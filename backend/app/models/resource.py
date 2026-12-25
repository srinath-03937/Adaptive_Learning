"""Educational resource and interaction tracking ORM models."""

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType


class Resource(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "resources"

    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    external_id: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(32), default="youtube", nullable=False)
    resource_type: Mapped[str] = mapped_column(String(32), default="video", nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    channel_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    playlist_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    language: Mapped[str] = mapped_column(String(32), default="English", nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False, index=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    learning_objective: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tags: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ResourceInteraction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "resource_interactions"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    interaction_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    watch_progress_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    watch_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    feedback_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    feedback_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    subsequent_quiz_delta: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (
        Index("ix_resource_interactions_user_res", "user_id", "resource_id", "interaction_type"),
    )
