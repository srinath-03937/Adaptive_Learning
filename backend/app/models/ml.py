"""Machine Learning tracking, prediction, recommendation, and risk ORM models."""

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.database.types import GUID, JSONType


class ModelVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "model_versions"

    model_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_demo_trained: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(String(400), nullable=True)
    metrics: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    baseline_metrics: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_model_name_version"),)


class TopicMastery(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "topic_mastery"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    mastery_probability: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="weak", nullable=False)
    revision_priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    p_init: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    p_learn: Mapped[float] = mapped_column(Float, default=0.18, nullable=False)
    p_guess: Mapped[float] = mapped_column(Float, default=0.20, nullable=False)
    p_slip: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), default="bkt-default", nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "topic_id", name="uq_user_topic_mastery"),
        Index("ix_topic_mastery_user_status", "user_id", "status"),
    )


class PerformancePrediction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "performance_predictions"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    predicted_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    feature_importance: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    improvement_areas: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    input_features: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    is_demo_prediction: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class RecommendationResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "recommendation_results"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    rank_position: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    explanations: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)


class CompletionRiskPrediction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "completion_risk_predictions"

    user_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    roadmap_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=True, index=True
    )
    risk_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    contributing_factors: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    corrective_actions: Mapped[list] = mapped_column(JSONType(), default=list, nullable=False)
    input_features: Mapped[dict] = mapped_column(JSONType(), default=dict, nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    is_demo_prediction: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
