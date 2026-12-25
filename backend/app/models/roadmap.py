"""Roadmap, roadmap tasks, and study session ORM models."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType

if TYPE_CHECKING:
    from app.models.user import User


class Roadmap(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roadmaps"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    skill_level: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(32), default="English", nullable=False)
    daily_study_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    days_per_week: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    learning_objective: Mapped[str | None] = mapped_column(String(120), nullable=True)
    goal_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    target_completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    estimated_completion_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_feasible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    feasibility_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_daily_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_adapted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    adaptation_notes: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)

    user: Mapped["User"] = relationship(back_populates="roadmaps")  # type: ignore[name-defined]
    tasks: Mapped[list["RoadmapTask"]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapTask.scheduled_date, RoadmapTask.order_index",
    )


class RoadmapTask(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roadmap_tasks"

    roadmap_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subtopic_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), default="study", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    prerequisite_topic_ids: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    recommended_resource_ids: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    adaptation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="tasks")

    __table_args__ = (Index("ix_roadmap_tasks_status_date", "roadmap_id", "status", "scheduled_date"),)


class StudySession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "study_sessions"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    roadmap_task_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("roadmap_tasks.id", ondelete="SET NULL"), nullable=True
    )
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
