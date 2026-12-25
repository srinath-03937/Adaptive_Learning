"""Analytics dashboard and notification schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class DailyActivityPoint(BaseModel):
    date: str
    minutes: int
    sessions: int


class AnalyticsDashboardResponse(BaseModel):
    overall_completion_pct: float
    topics_completed: int
    topics_pending: int
    topics_overdue: int
    total_study_minutes: int
    weekly_study_minutes: int
    average_quiz_score: Optional[float] = None
    quizzes_taken: int
    learning_consistency_pct: float
    predicted_score: Optional[float] = None
    prediction_available: bool = False
    completion_risk_level: Optional[str] = None
    completion_risk_probability: Optional[float] = None
    weak_topics: List[Dict[str, Any]] = []
    topic_mastery: List[Dict[str, Any]] = []
    upcoming_tasks: List[Dict[str, Any]] = []
    recent_activity: List[Dict[str, Any]] = []
    daily_activity: List[DailyActivityPoint] = []
    recommended_next_action: str
    has_demo_data: bool = False


class ProgressAnalyticsResponse(BaseModel):
    roadmaps: List[Dict[str, Any]] = []
    quiz_trend: List[Dict[str, Any]] = []
    mastery_breakdown: Dict[str, int] = {}


class NotificationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    message: str
    category: str
    action_url: Optional[str] = None
    is_read: bool
    created_at: datetime
