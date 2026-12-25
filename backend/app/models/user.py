"""User and learner profile ORM models."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType

if TYPE_CHECKING:
    from app.models.notification import UserNotification
    from app.models.roadmap import Roadmap


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(32), default="English", nullable=False)
    education_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    learning_interests: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_ml_training: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    profile: Mapped["LearnerProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    roadmaps: Mapped[list["Roadmap"]] = relationship(  # type: ignore[name-defined]
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[list["UserNotification"]] = relationship(  # type: ignore[name-defined]
        back_populates="user", cascade="all, delete-orphan"
    )


class LearnerProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "learner_profiles"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    selected_course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    skill_level: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(32), default="English", nullable=False)
    daily_study_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    target_completion_date: Mapped[str | None] = mapped_column(Date, nullable=True)
    learning_objective: Mapped[str] = mapped_column(
        String(64), default="Skill development", nullable=False
    )
    preferred_format: Mapped[str | None] = mapped_column(String(64), nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")

    __table_args__ = (Index("ix_learner_profiles_course_skill", "selected_course_id", "skill_level"),)
