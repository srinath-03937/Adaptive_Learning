"""YouTube resource discovery, personalized recommendations, and interaction tracking routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.resource import Resource
from app.models.user import User
from app.schemas.resource import (
    ResourceInteractionRequest,
    ResourceInteractionResponse,
    ResourceSchema,
    ResourceSearchResponse,
)
from app.services.adaptive_service import get_personalized_recommendations
from app.services.resource_service import record_resource_interaction, search_resources

router = APIRouter(prefix="/resources", tags=["Resources"])


@router.get("/search", response_model=ResourceSearchResponse)
def search(
    q: str = Query(default=""),
    course_id: Optional[str] = Query(default=None),
    topic_id: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    max_duration_minutes: Optional[int] = Query(default=None, ge=5, le=600),
    max_results: int = Query(default=12, ge=1, le=25),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceSearchResponse:
    items, mode, notice = search_resources(
        db=db,
        query=q,
        course_id=course_id,
        topic_id=topic_id,
        language=language,
        difficulty=difficulty,
        max_duration_minutes=max_duration_minutes,
        max_results=max_results,
    )
    return ResourceSearchResponse(
        items=[ResourceSchema.model_validate(i) for i in items],
        source_mode=mode,
        notice=notice,
        total=len(items),
    )


@router.get("/recommendations")
def recommendations(
    top_k: int = Query(default=8, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return get_personalized_recommendations(db, current_user, top_k=top_k, persist=True)


@router.get("/{resource_id}", response_model=ResourceSchema)
def get_resource(
    resource_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceSchema:
    from app.core.exceptions import NotFoundError

    res = db.query(Resource).filter(Resource.id == resource_id).first()
    if not res:
        raise NotFoundError("Resource")
    return ResourceSchema.model_validate(res)


@router.post("/interactions", response_model=ResourceInteractionResponse, status_code=status.HTTP_201_CREATED)
def track_interaction(
    payload: ResourceInteractionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceInteractionResponse:
    rec = record_resource_interaction(db, current_user, payload)
    return ResourceInteractionResponse.model_validate(rec)
