"""Certification and saved certification ORM models."""

from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType


class Certification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "certifications"

    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(250), nullable=False)
    provider: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    skills_covered: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False, index=True)
    career_goal: Mapped[str | None] = mapped_column(String(120), nullable=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    eligibility: Mapped[str | None] = mapped_column(Text, nullable=True)
    eligibility_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cost_status: Mapped[str] = mapped_column(String(32), default="Unverified", nullable=False)
    cost_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class SavedCertification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "saved_certifications"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    certification_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("certifications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "certification_id", name="uq_user_saved_certification"),
    )
