"""Lecture transcription, generated notes, and flashcard ORM models."""

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType


class Lecture(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "lectures"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    resource_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("resources.id", ondelete="SET NULL"), nullable=True
    )
    youtube_video_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    youtube_url: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    language: Mapped[str] = mapped_column(String(32), default="English", nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    job_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="queued", nullable=False, index=True)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_method: Mapped[str | None] = mapped_column(String(40), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_authorized: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    transcript: Mapped["Transcript | None"] = relationship(
        back_populates="lecture", uselist=False, cascade="all, delete-orphan"
    )
    notes: Mapped[list["GeneratedNote"]] = relationship(
        back_populates="lecture", cascade="all, delete-orphan"
    )


class Transcript(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "transcripts"

    lecture_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("lectures.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    source_method: Mapped[str] = mapped_column(String(40), nullable=False)
    language: Mapped[str] = mapped_column(String(32), default="en", nullable=False)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    total_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    segment_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    has_gaps: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes_disclosure: Mapped[str | None] = mapped_column(Text, nullable=True)

    lecture: Mapped["Lecture"] = relationship(back_populates="transcript")
    segments: Mapped[list["TranscriptSegment"]] = relationship(
        back_populates="transcript",
        cascade="all, delete-orphan",
        order_by="TranscriptSegment.segment_index",
    )


class TranscriptSegment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "transcript_segments"

    transcript_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    segment_index: Mapped[int] = mapped_column(Integer, nullable=False)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    transcript: Mapped["Transcript"] = relationship(back_populates="segments")


class GeneratedNote(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "generated_notes"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lecture_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("lectures.id", ondelete="SET NULL"), nullable=True, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    youtube_video_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    structured_data: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    llm_model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_bookmarked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    uncertainty_disclosure: Mapped[str | None] = mapped_column(Text, nullable=True)

    lecture: Mapped["Lecture | None"] = relationship(back_populates="notes")
    flashcards: Mapped[list["Flashcard"]] = relationship(
        back_populates="note", cascade="all, delete-orphan"
    )


class Flashcard(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "flashcards"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    note_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("generated_notes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    front_question: Mapped[str] = mapped_column(Text, nullable=False)
    back_answer: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Medium", nullable=False)
    timestamp_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_mastered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    note: Mapped["GeneratedNote | None"] = relationship(back_populates="flashcards")
