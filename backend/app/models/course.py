"""Course hierarchy models: Course -> Module -> Topic -> Subtopic."""

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType


class Course(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "courses"

    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    supported_languages: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=40, nullable=False)
    requires_rag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rag_category_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    official_notes_status: Mapped[str] = mapped_column(String(32), default="not_required", nullable=False)
    official_notes_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_fallback_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    modules: Mapped[list["CourseModule"]] = relationship(
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="CourseModule.order_index",
    )


class CourseModule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "course_modules"

    course_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=120, nullable=False)

    course: Mapped["Course"] = relationship(back_populates="modules")
    topics: Mapped[list["Topic"]] = relationship(
        back_populates="module",
        cascade="all, delete-orphan",
        order_by="Topic.order_index",
    )

    __table_args__ = (UniqueConstraint("course_id", "order_index", name="uq_module_course_order"),)


class Topic(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "topics"

    module_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prerequisite_topic_ids: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    keywords: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)

    module: Mapped["CourseModule"] = relationship(back_populates="topics")
    subtopics: Mapped[list["Subtopic"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
        order_by="Subtopic.order_index",
    )

    __table_args__ = (
        UniqueConstraint("course_id", "slug", name="uq_topic_course_slug"),
        Index("ix_topics_course_difficulty", "course_id", "difficulty"),
    )


class Subtopic(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "subtopics"

    topic_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)

    topic: Mapped["Topic"] = relationship(back_populates="subtopics")
