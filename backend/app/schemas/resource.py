"""Resource discovery and interaction tracking schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ResourceSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    external_id: Optional[str] = None
    source: str
    resource_type: str
    title: str
    channel_name: Optional[str] = None
    description: str
    url: str
    thumbnail_url: Optional[str] = None
    playlist_id: Optional[str] = None
    language: str
    difficulty: str
    duration_seconds: Optional[int] = None
    learning_objective: Optional[str] = None
    tags: List[str] = []
    is_demo_data: bool = False


class ResourceSearchResponse(BaseModel):
    items: List[ResourceSchema]
    source_mode: str  # "youtube_api" | "database_demo_fallback"
    notice: Optional[str] = None
    total: int


class ResourceInteractionRequest(BaseModel):
    resource_id: str
    topic_id: Optional[str] = None
    interaction_type: str = Field(
        ...,
        pattern="^(opened|started|progress|completed|saved|unsaved|feedback)$",
    )
    watch_progress_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    watch_seconds: int = Field(default=0, ge=0)
    completed: bool = False
    saved: bool = False
    feedback_rating: Optional[int] = Field(default=None, ge=1, le=5)
    feedback_comment: Optional[str] = Field(default=None, max_length=1000)


class ResourceInteractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resource_id: str
    interaction_type: str
    watch_progress_pct: float
    completed: bool
    saved: bool
    feedback_rating: Optional[int] = None
    created_at: datetime


class RecommendedResourceItem(BaseModel):
    resource: ResourceSchema
    score: float
    rank: int
    strategy: str
    explanations: List[str] = []
