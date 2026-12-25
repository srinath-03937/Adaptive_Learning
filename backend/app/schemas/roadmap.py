"""Roadmap, task, and study session schemas."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RoadmapGenerateRequest(BaseModel):
    course_id: Optional[str] = None
    course_title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    skill_level: str = Field(
        default="Beginner",
        pattern="^(Complete Beginner|Beginner|Intermediate|Advanced)$",
    )
    preferred_language: str = Field(default="English", pattern="^(English|Telugu)$")
    learning_objective: str = Field(default="Learn from scratch", max_length=120)
    goal_description: Optional[str] = Field(default=None, max_length=500)
    daily_study_minutes: int = Field(..., ge=15, le=720)
    days_per_week: int = Field(default=5, ge=1, le=7)
    target_completion_date: Optional[date] = None
    proceed_with_infeasible: bool = True
    preserve_existing_id: Optional[str] = None


class RoadmapTaskSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    roadmap_id: str
    topic_id: str
    module_title: Optional[str] = None
    subtopic_title: Optional[str] = None
    title: str
    description: str
    task_type: str
    estimated_minutes: int
    difficulty: str
    prerequisite_topic_ids: List[str] = []
    recommended_resource_ids: List[str] = []
    status: str
    priority: int
    scheduled_date: date
    completed_at: Optional[datetime] = None
    order_index: int
    adaptation_reason: Optional[str] = None


class RoadmapTaskUpdateRequest(BaseModel):
    status: Optional[str] = Field(
        default=None, pattern="^(pending|in_progress|completed|skipped|overdue)$"
    )
    scheduled_date: Optional[date] = None
    priority: Optional[int] = Field(default=None, ge=1, le=5)


class RoadmapUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    status: Optional[str] = Field(default=None, pattern="^(active|paused|completed)$")
    daily_study_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    target_completion_date: Optional[date] = None


class RoadmapSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    course_id: str
    title: str
    status: str
    skill_level: str
    preferred_language: str
    daily_study_minutes: int
    days_per_week: int = 5
    learning_objective: Optional[str] = None
    goal_description: Optional[str] = None
    start_date: date
    target_completion_date: Optional[date] = None
    estimated_completion_date: date
    is_feasible: bool
    feasibility_message: Optional[str] = None
    suggested_daily_minutes: Optional[int] = None
    completion_percentage: float
    last_adapted_at: Optional[datetime] = None
    adaptation_notes: List[str] = []
    tasks: List[RoadmapTaskSchema] = []


class RoadmapAdaptRequest(BaseModel):
    reason: Optional[str] = "Manual adaptive refresh"
    daily_study_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    target_completion_date: Optional[date] = None


class StudySessionCreateRequest(BaseModel):
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    roadmap_task_id: Optional[str] = None
    duration_minutes: int = Field(..., ge=1, le=720)
    notes: Optional[str] = Field(default=None, max_length=1000)


class StudySessionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    roadmap_task_id: Optional[str] = None
    duration_minutes: int
    started_at: datetime
    ended_at: Optional[datetime] = None
    notes: Optional[str] = None
