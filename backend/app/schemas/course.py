"""Course, module, topic, and subtopic schemas including Gemini curriculum validation."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SubtopicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic_id: str
    title: str
    description: Optional[str] = None
    order_index: int
    estimated_minutes: int


class TopicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    module_id: str
    course_id: str
    title: str
    slug: str
    description: str
    difficulty: str
    estimated_minutes: int
    order_index: int
    prerequisite_topic_ids: List[str] = []
    keywords: List[str] = []
    subtopics: List[SubtopicSchema] = []


class CourseModuleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: str
    title: str
    description: Optional[str] = None
    order_index: int
    estimated_minutes: int
    topics: List[TopicSchema] = []


class CourseSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    domain: str
    description: str
    difficulty: str
    supported_languages: List[str] = []
    estimated_hours: int
    requires_rag: bool = False
    rag_category_reason: Optional[str] = None
    official_notes_status: str = "not_required"
    official_notes_message: Optional[str] = None
    is_demo_data: bool = False
    module_count: int = 0
    topic_count: int = 0


class CourseDetailSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    domain: str
    description: str
    difficulty: str
    supported_languages: List[str] = []
    estimated_hours: int
    requires_rag: bool = False
    rag_category_reason: Optional[str] = None
    official_notes_status: str = "not_required"
    official_notes_message: Optional[str] = None
    llm_fallback_notes: Optional[str] = None
    is_demo_data: bool = False
    modules: List[CourseModuleSchema] = []


class CourseCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    domain: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=10, max_length=2000)
    difficulty: str = Field(
        default="Beginner",
        pattern="^(Complete Beginner|Beginner|Intermediate|Advanced)$",
    )
    supported_languages: List[str] = Field(default_factory=lambda: ["English"])
    estimated_hours: int = Field(default=40, ge=1, le=500)


class DynamicCourseRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    skill_level: str = Field(
        default="Beginner",
        pattern="^(Complete Beginner|Beginner|Intermediate|Advanced)$",
    )
    preferred_language: str = Field(default="English", pattern="^(English|Telugu)$")
    learning_objective: str = Field(default="Learn from scratch", max_length=120)
    goal_description: Optional[str] = Field(default=None, max_length=500)
    daily_study_minutes: int = Field(default=60, ge=15, le=720)
    days_per_week: int = Field(default=5, ge=1, le=7)
    target_completion_date: Optional[str] = None


# --- Pydantic validation models for Gemini structured curriculum JSON ---

class GeminiSubtopicSpec(BaseModel):
    subtopic_title: str = Field(..., min_length=2)
    description: str = ""
    estimated_minutes: int = Field(default=45, ge=10, le=300)
    learning_outcome: str = ""


class GeminiTopicSpec(BaseModel):
    topic_title: str = Field(..., min_length=2)
    description: str = ""
    difficulty: str = "Beginner"
    estimated_hours: float = Field(default=2.0, ge=0.5, le=40.0)
    prerequisites: List[str] = Field(default_factory=list)
    subtopics: List[GeminiSubtopicSpec] = Field(..., min_length=1)
    practical_exercises: List[str] = Field(default_factory=list)
    assessment_requirements: List[str] = Field(default_factory=list)


class GeminiModuleSpec(BaseModel):
    module_title: str = Field(..., min_length=2)
    description: str = ""
    order: int = 1
    estimated_hours: float = Field(default=8.0, ge=1.0, le=120.0)
    topics: List[GeminiTopicSpec] = Field(..., min_length=1)


class GeminiCurriculumSpec(BaseModel):
    course_title: str = Field(..., min_length=2)
    domain: str = ""
    description: str = Field(..., min_length=10)
    proficiency_level: str = "Beginner"
    learning_objective: str = "Learn from scratch"
    estimated_total_hours: float = Field(default=40.0, ge=2.0, le=500.0)
    requires_rag: bool = False
    rag_category_reason: str = ""
    official_source_queries: List[str] = Field(default_factory=list)
    modules: List[GeminiModuleSpec] = Field(..., min_length=2)
