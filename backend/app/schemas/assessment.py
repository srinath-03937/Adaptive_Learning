"""Quiz, question, submission, and assessment history schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class QuestionCreateItem(BaseModel):
    prompt: str = Field(..., min_length=5)
    options: List[str] = Field(..., min_length=2, max_length=6)
    correct_option_index: int = Field(..., ge=0)
    explanation: str = ""
    difficulty: float = Field(default=0.5, ge=0.0, le=1.0)


class QuizCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=250)
    description: str = ""
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    note_id: Optional[str] = None
    difficulty: str = Field(default="Beginner", pattern="^(Beginner|Intermediate|Advanced)$")
    time_limit_minutes: Optional[int] = Field(default=15, ge=1, le=180)
    questions: List[QuestionCreateItem] = Field(..., min_length=1)


class QuestionPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic_id: Optional[str] = None
    prompt: str
    options: List[str]
    difficulty: float
    order_index: int


class QuizSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    title: str
    description: str
    difficulty: str
    time_limit_minutes: Optional[int] = None
    question_count: int = 0
    is_demo_data: bool = False


class QuizDetailSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: Optional[str] = None
    topic_id: Optional[str] = None
    title: str
    description: str
    difficulty: str
    time_limit_minutes: Optional[int] = None
    is_demo_data: bool = False
    questions: List[QuestionPublicSchema] = []


class QuizAnswerItem(BaseModel):
    question_id: str
    selected_option_index: int = Field(..., ge=0)


class QuizSubmitRequest(BaseModel):
    answers: List[QuizAnswerItem] = Field(..., min_length=1)
    time_spent_seconds: int = Field(default=0, ge=0)


class QuestionReviewItem(BaseModel):
    question_id: str
    prompt: str
    selected_option_index: int
    correct_option_index: int
    is_correct: bool
    explanation: str


class QuizAttemptResultSchema(BaseModel):
    attempt_id: str
    quiz_id: str
    quiz_title: str
    topic_id: Optional[str] = None
    correct_count: int
    total_questions: int
    score_percentage: float
    time_spent_seconds: int
    submitted_at: datetime
    reviews: List[QuestionReviewItem]
    updated_mastery: Optional[float] = None
    mastery_status: Optional[str] = None
    adaptive_actions: List[str] = []


class AssessmentHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    quiz_id: str
    quiz_title: str
    topic_id: Optional[str] = None
    correct_count: int
    total_questions: int
    score_percentage: float
    time_spent_seconds: int
    submitted_at: datetime
