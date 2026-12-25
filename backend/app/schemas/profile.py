"""Learner profile and onboarding schemas."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class OnboardingRequest(BaseModel):
    selected_course_id: str
    skill_level: str = Field(..., pattern="^(Complete Beginner|Beginner|Intermediate|Advanced)$")
    preferred_language: str = Field(..., pattern="^(English|Telugu)$")
    daily_study_minutes: int = Field(..., ge=15, le=720)
    days_per_week: int = Field(default=5, ge=1, le=7)
    target_completion_date: Optional[date] = None
    learning_objective: str = Field(..., min_length=2, max_length=120)
    preferred_format: Optional[str] = Field(default=None, max_length=64)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[str] = Field(default=None, pattern="^(English|Telugu)$")
    education_level: Optional[str] = Field(default=None, max_length=100)
    learning_interests: Optional[List[str]] = None
    consent_ml_training: Optional[bool] = None
    selected_course_id: Optional[str] = None
    skill_level: Optional[str] = Field(
        default=None, pattern="^(Complete Beginner|Beginner|Intermediate|Advanced)$"
    )
    daily_study_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    target_completion_date: Optional[date] = None
    learning_objective: Optional[str] = Field(default=None, max_length=64)
    preferred_format: Optional[str] = Field(default=None, max_length=64)
    bio: Optional[str] = Field(default=None, max_length=1000)


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    full_name: str
    email: str
    preferred_language: str
    education_level: Optional[str] = None
    learning_interests: List[str] = []
    consent_ml_training: bool = False
    selected_course_id: Optional[str] = None
    skill_level: str = "Beginner"
    daily_study_minutes: int = 60
    target_completion_date: Optional[date] = None
    learning_objective: str = "Skill development"
    preferred_format: Optional[str] = None
    onboarding_completed: bool = False
    bio: Optional[str] = None
    created_at: Optional[datetime] = None


class FeasibilityCheckResponse(BaseModel):
    is_feasible: bool
    required_minutes: int
    available_minutes: int
    days_remaining: int
    suggested_daily_minutes: int
    suggested_completion_date: date
    message: str
