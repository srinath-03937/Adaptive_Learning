"""Adaptive ML intelligence endpoints."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.database.session import get_db
from app.ml.training.registry import load_all_model_metadata
from app.models.course import Topic
from app.models.ml import TopicMastery
from app.models.user import User
from app.schemas.ml import (
    CompletionRiskResponse,
    MasteryListResponse,
    PerformancePredictionResponse,
    TopicMasterySchema,
)
from app.services.adaptive_service import (
    get_completion_risk,
    get_performance_prediction,
    get_personalized_recommendations,
)

router = APIRouter(prefix="/ml", tags=["Adaptive Intelligence (ML)"])


@router.get("/mastery", response_model=MasteryListResponse)
def get_mastery(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MasteryListResponse:
    recs = (
        db.query(TopicMastery)
        .filter(TopicMastery.user_id == current_user.id)
        .order_by(TopicMastery.mastery_probability.asc())
        .all()
    )
    titles = {t.id: t.title for t in db.query(Topic).all()}
    items: List[TopicMasterySchema] = [
        TopicMasterySchema(
            topic_id=r.topic_id,
            topic_title=titles.get(r.topic_id, "Topic"),
            course_id=r.course_id,
            mastery_probability=r.mastery_probability,
            status=r.status,
            revision_priority=r.revision_priority,
            attempt_count=r.attempt_count,
            correct_count=r.correct_count,
            model_version=r.model_version,
            updated_at=r.updated_at,
        )
        for r in recs
    ]
    avg = round(sum(i.mastery_probability for i in items) / len(items), 4) if items else 0.0
    return MasteryListResponse(
        items=items,
        model_status="active" if items else "awaiting_quiz_attempts",
        average_mastery=avg,
    )


@router.get("/performance", response_model=PerformancePredictionResponse)
def get_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PerformancePredictionResponse:
    data = get_performance_prediction(db, current_user, persist=False)
    return PerformancePredictionResponse(**data)


@router.get("/recommendations")
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return get_personalized_recommendations(db, current_user, top_k=8, persist=False)


@router.get("/completion-risk", response_model=CompletionRiskResponse)
def get_risk(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompletionRiskResponse:
    data = get_completion_risk(db, current_user, persist=False)
    return CompletionRiskResponse(**data)


@router.get("/models")
def list_model_versions(current_user: User = Depends(get_current_user)) -> dict:
    settings = get_settings()
    metadata = load_all_model_metadata(settings.ML_ARTIFACTS_DIR)
    return {
        "trained_count": len(metadata),
        "models": metadata,
    }
