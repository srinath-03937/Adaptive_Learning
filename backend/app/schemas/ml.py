"""Adaptive ML schemas: BKT mastery, performance prediction, recommendations, risk."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ModelVersionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_name: str
    version: str
    algorithm: str
    dataset_name: str
    is_demo_trained: bool
    metrics: Dict[str, Any] = {}
    baseline_metrics: Dict[str, Any] = {}
    is_active: bool
    created_at: datetime


class TopicMasterySchema(BaseModel):
    topic_id: str
    topic_title: str
    course_id: Optional[str] = None
    mastery_probability: float
    status: str  # mastered | developing | weak
    revision_priority: int
    attempt_count: int
    correct_count: int
    model_version: str
    updated_at: Optional[datetime] = None


class MasteryListResponse(BaseModel):
    items: List[TopicMasterySchema]
    model_status: str
    average_mastery: float


class PerformancePredictionResponse(BaseModel):
    available: bool
    status_message: str
    predicted_score: Optional[float] = None
    confidence_low: Optional[float] = None
    confidence_high: Optional[float] = None
    feature_importance: Dict[str, float] = {}
    improvement_areas: List[str] = []
    model_version: Optional[str] = None
    is_demo_prediction: bool = False
    model_metrics: Dict[str, Any] = {}


class CompletionRiskResponse(BaseModel):
    available: bool
    status_message: str
    risk_probability: Optional[float] = None
    risk_level: Optional[str] = None
    contributing_factors: List[str] = []
    corrective_actions: List[str] = []
    model_version: Optional[str] = None
    is_demo_prediction: bool = False
    model_metrics: Dict[str, Any] = {}


class MLRecommendationsResponse(BaseModel):
    strategy: str
    model_version: str
    items: List[Dict[str, Any]]
