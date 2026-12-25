"""Lecture transcription, generated notes, and flashcard schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class LectureProcessRequest(BaseModel):
    youtube_url_or_id: str = Field(..., min_length=5, max_length=500)
    title: Optional[str] = Field(default=None, max_length=300)
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    resource_id: Optional[str] = None
    language: str = Field(default="English", pattern="^(English|Telugu)$")
    user_authorized: bool = Field(
        default=True,
        description="User confirms authorization/fair-use educational processing of this video.",
    )


class LectureStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    youtube_video_id: str
    youtube_url: str
    title: str
    language: str
    job_id: Optional[str] = None
    status: str
    progress_pct: int
    extraction_method: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TranscriptSegmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    segment_index: int
    start_seconds: float
    end_seconds: float
    text: str


class TranscriptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lecture_id: str
    source_method: str
    language: str
    full_text: str
    total_duration_seconds: float
    segment_count: int
    has_gaps: bool
    notes_disclosure: Optional[str] = None
    segments: List[TranscriptSegmentSchema] = []


class FlashcardSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    note_id: Optional[str] = None
    topic_id: Optional[str] = None
    front_question: str
    back_answer: str
    difficulty: str
    timestamp_seconds: Optional[float] = None
    is_mastered: bool
    review_count: int


class FlashcardUpdateRequest(BaseModel):
    is_mastered: Optional[bool] = None
    increment_review: bool = False


class GeneratedNoteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lecture_id: Optional[str] = None
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    title: str
    youtube_video_id: Optional[str] = None
    content_markdown: str
    structured_data: Dict[str, Any] = {}
    is_ai_generated: bool
    llm_model_used: Optional[str] = None
    is_bookmarked: bool
    uncertainty_disclosure: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    flashcards: List[FlashcardSchema] = []


class NoteUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=300)
    content_markdown: Optional[str] = None
    is_bookmarked: Optional[bool] = None
