"""Learner profile and onboarding routes."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.profile import (
    FeasibilityCheckResponse,
    OnboardingRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services.profile_service import (
    compute_feasibility,
    get_profile_response,
    save_onboarding,
    update_profile,
)

router = APIRouter(prefix="/profile", tags=["Profile & Onboarding"])


@router.get("", response_model=ProfileResponse)
def read_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    return get_profile_response(db, current_user)


@router.put("", response_model=ProfileResponse)
def edit_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    return update_profile(db, current_user, payload)


@router.post("/onboarding")
def complete_onboarding(
    payload: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile, feasibility = save_onboarding(db, current_user, payload)
    return {"profile": profile, "feasibility": feasibility}


@router.get("/feasibility", response_model=FeasibilityCheckResponse)
def check_feasibility(
    course_id: str = Query(...),
    daily_study_minutes: int = Query(..., ge=15, le=720),
    target_completion_date: date = Query(...),
    skill_level: str = Query(default="Beginner"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeasibilityCheckResponse:
    return compute_feasibility(db, course_id, daily_study_minutes, target_completion_date, skill_level)
