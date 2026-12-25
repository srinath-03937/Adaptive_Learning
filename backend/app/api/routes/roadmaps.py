"""Roadmap generation, CRUD management, task updates, regeneration, adaptation, and study sessions."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.roadmap import Roadmap, StudySession
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.roadmap import (
    RoadmapAdaptRequest,
    RoadmapGenerateRequest,
    RoadmapSchema,
    RoadmapTaskSchema,
    RoadmapTaskUpdateRequest,
    RoadmapUpdateRequest,
    StudySessionCreateRequest,
    StudySessionSchema,
)
from app.services.roadmap_service import (
    adapt_roadmap,
    delete_roadmap,
    generate_roadmap,
    log_study_session,
    update_roadmap_metadata,
    update_roadmap_task,
)

router = APIRouter(prefix="/roadmaps", tags=["Roadmaps"])


@router.post("/generate", response_model=RoadmapSchema, status_code=status.HTTP_201_CREATED)
def generate(
    payload: RoadmapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapSchema:
    roadmap = generate_roadmap(db, current_user, payload)
    return RoadmapSchema.model_validate(roadmap)


@router.get("", response_model=List[RoadmapSchema])
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RoadmapSchema]:
    roadmaps = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.created_at.desc())
        .all()
    )
    return [RoadmapSchema.model_validate(r) for r in roadmaps]


@router.get("/sessions", response_model=List[StudySessionSchema])
def list_study_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[StudySessionSchema]:
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == current_user.id)
        .order_by(StudySession.started_at.desc())
        .limit(30)
        .all()
    )
    return [StudySessionSchema.model_validate(s) for s in sessions]


@router.post("/sessions", response_model=StudySessionSchema, status_code=status.HTTP_201_CREATED)
def create_study_session(
    payload: StudySessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudySessionSchema:
    return StudySessionSchema.model_validate(log_study_session(db, current_user, payload))


@router.get("/{roadmap_id}", response_model=RoadmapSchema)
def get_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapSchema:
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
        .first()
    )
    if not roadmap:
        raise NotFoundError("Roadmap")
    return RoadmapSchema.model_validate(roadmap)


@router.put("/{roadmap_id}", response_model=RoadmapSchema)
def update_roadmap(
    roadmap_id: str,
    payload: RoadmapUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapSchema:
    roadmap = update_roadmap_metadata(db, current_user, roadmap_id, payload)
    return RoadmapSchema.model_validate(roadmap)


@router.delete("/{roadmap_id}", response_model=MessageResponse)
def remove_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    delete_roadmap(db, current_user, roadmap_id)
    return MessageResponse(message="Roadmap and its scheduled tasks were deleted successfully.")


@router.post("/{roadmap_id}/regenerate", response_model=RoadmapSchema)
def regenerate_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapSchema:
    existing = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
        .first()
    )
    if not existing:
        raise NotFoundError("Roadmap")

    roadmap = generate_roadmap(
        db,
        current_user,
        RoadmapGenerateRequest(
            course_id=existing.course_id,
            skill_level=existing.skill_level,
            preferred_language=existing.preferred_language,
            learning_objective=existing.learning_objective or "Learn from scratch",
            goal_description=existing.goal_description,
            daily_study_minutes=existing.daily_study_minutes,
            days_per_week=existing.days_per_week,
            target_completion_date=existing.target_completion_date,
            preserve_existing_id=existing.id,
        ),
    )
    return RoadmapSchema.model_validate(roadmap)


@router.patch("/tasks/{task_id}", response_model=RoadmapTaskSchema)
def patch_task(
    task_id: str,
    payload: RoadmapTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapTaskSchema:
    task = update_roadmap_task(db, current_user, task_id, payload)
    return RoadmapTaskSchema.model_validate(task)


@router.post("/{roadmap_id}/adapt")
def adapt(
    roadmap_id: str,
    payload: RoadmapAdaptRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    roadmap, actions = adapt_roadmap(db, current_user, roadmap_id, payload)
    return {"roadmap": RoadmapSchema.model_validate(roadmap), "actions": actions}
