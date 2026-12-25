"""Certification discovery schemas."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CertificationCreateRequest(BaseModel):
    course_id: Optional[str] = None
    name: str = Field(..., min_length=3, max_length=250)
    provider: str = Field(..., min_length=2, max_length=150)
    description: str = Field(..., min_length=10, max_length=2000)
    skills_covered: List[str] = Field(default_factory=list)
    difficulty: str = Field(default="Beginner", pattern="^(Beginner|Intermediate|Advanced)$")
    career_goal: Optional[str] = Field(default=None, max_length=120)
    official_url: str = Field(..., min_length=8, max_length=500)
    eligibility: Optional[str] = None
    eligibility_verified: bool = False
    deadline: Optional[date] = None
    deadline_verified: bool = False
    cost_status: str = Field(default="Unverified", max_length=32)
    cost_verified: bool = False


class CertificationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: Optional[str] = None
    name: str
    provider: str
    description: str
    skills_covered: List[str] = []
    difficulty: str
    career_goal: Optional[str] = None
    official_url: str
    eligibility: Optional[str] = None
    eligibility_verified: bool
    deadline: Optional[date] = None
    deadline_verified: bool
    cost_status: str
    cost_verified: bool
    is_verified: bool
    is_saved: bool = False
    created_at: datetime
