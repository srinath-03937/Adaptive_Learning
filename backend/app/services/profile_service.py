"""Learner profile and intelligent onboarding service with feasibility checks."""

import math
from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.course import Course, Topic
from app.models.user import LearnerProfile, User
from app.schemas.profile import (
    FeasibilityCheckResponse,
    OnboardingRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.utils.datetime_utils import today_utc


def compute_feasibility(
    db: Session,
    course_id: str,
    daily_study_minutes: int,
    target_completion_date: date,
    skill_level: str = "Beginner",
) -> FeasibilityCheckResponse:
    topics = db.query(Topic).filter(Topic.course_id == course_id).all()
    if not topics:
        raise NotFoundError("Course topics")

    # Adjust effort estimate modestly by starting skill level
    multiplier = {"Beginner": 1.0, "Intermediate": 0.85, "Advanced": 0.70}.get(skill_level, 1.0)
    required_minutes = int(math.ceil(sum(t.estimated_minutes for t in topics) * multiplier))

    today = today_utc()
    days_remaining = max(1, (target_completion_date - today).days)
    available_minutes = days_remaining * max(15, daily_study_minutes)
    is_feasible = target_completion_date > today and available_minutes >= required_minutes

    suggested_daily = max(15, int(math.ceil(required_minutes / days_remaining)))
    suggested_days = max(1, int(math.ceil(required_minutes / max(15, daily_study_minutes))))
    suggested_date = today + timedelta(days=suggested_days)

    if target_completion_date <= today:
        message = (
            f"Target completion date must be in the future. At {daily_study_minutes} min/day, "
            f"this course realistically takes about {suggested_days} days (target: {suggested_date})."
        )
        is_feasible = False
    elif not is_feasible:
        message = (
            f"Your target date ({target_completion_date}) provides {available_minutes} min, "
            f"but the course needs ~{required_minutes} min. Consider studying {suggested_daily} min/day "
            f"or extending the target date to {suggested_date}."
        )
    else:
        message = (
            f"Schedule is feasible: {available_minutes} min available vs. ~{required_minutes} min required "
            f"over {days_remaining} days."
        )

    return FeasibilityCheckResponse(
        is_feasible=is_feasible,
        required_minutes=required_minutes,
        available_minutes=available_minutes,
        days_remaining=days_remaining,
        suggested_daily_minutes=suggested_daily,
        suggested_completion_date=suggested_date,
        message=message,
    )


def get_profile_response(db: Session, user: User) -> ProfileResponse:
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    if not profile:
        profile = LearnerProfile(user_id=user.id, preferred_language=user.preferred_language)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return ProfileResponse(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        preferred_language=profile.preferred_language or user.preferred_language,
        education_level=user.education_level,
        learning_interests=user.learning_interests or [],
        consent_ml_training=user.consent_ml_training,
        selected_course_id=profile.selected_course_id,
        skill_level=profile.skill_level,
        daily_study_minutes=profile.daily_study_minutes,
        target_completion_date=profile.target_completion_date,
        learning_objective=profile.learning_objective,
        preferred_format=profile.preferred_format,
        onboarding_completed=profile.onboarding_completed,
        bio=profile.bio,
        created_at=user.created_at,
    )


def save_onboarding(db: Session, user: User, payload: OnboardingRequest) -> tuple[ProfileResponse, Optional[FeasibilityCheckResponse]]:
    course = db.query(Course).filter(Course.id == payload.selected_course_id).first()
    if not course:
        raise NotFoundError("Course")

    feasibility = (
        compute_feasibility(
            db=db,
            course_id=course.id,
            daily_study_minutes=payload.daily_study_minutes,
            target_completion_date=payload.target_completion_date,
            skill_level=payload.skill_level,
        )
        if payload.target_completion_date
        else None
    )

    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    if not profile:
        profile = LearnerProfile(user_id=user.id)
        db.add(profile)

    profile.selected_course_id = course.id
    profile.skill_level = payload.skill_level
    profile.preferred_language = payload.preferred_language
    profile.daily_study_minutes = payload.daily_study_minutes
    profile.target_completion_date = payload.target_completion_date
    profile.learning_objective = payload.learning_objective
    profile.preferred_format = payload.preferred_format
    profile.onboarding_completed = True
    user.preferred_language = payload.preferred_language

    db.commit()
    db.refresh(user)
    return get_profile_response(db, user), feasibility


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> ProfileResponse:
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    if not profile:
        profile = LearnerProfile(user_id=user.id)
        db.add(profile)

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language
        profile.preferred_language = payload.preferred_language
    if payload.education_level is not None:
        user.education_level = payload.education_level
    if payload.learning_interests is not None:
        user.learning_interests = payload.learning_interests
    if payload.consent_ml_training is not None:
        user.consent_ml_training = payload.consent_ml_training
    if payload.selected_course_id is not None:
        course = db.query(Course).filter(Course.id == payload.selected_course_id).first()
        if not course:
            raise NotFoundError("Course")
        profile.selected_course_id = course.id
    if payload.skill_level is not None:
        profile.skill_level = payload.skill_level
    if payload.daily_study_minutes is not None:
        profile.daily_study_minutes = payload.daily_study_minutes
    if payload.target_completion_date is not None:
        profile.target_completion_date = payload.target_completion_date
    if payload.learning_objective is not None:
        profile.learning_objective = payload.learning_objective
    if payload.preferred_format is not None:
        profile.preferred_format = payload.preferred_format
    if payload.bio is not None:
        profile.bio = payload.bio

    db.commit()
    db.refresh(user)
    return get_profile_response(db, user)
