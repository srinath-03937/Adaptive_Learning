"""Aggregate model exports so Alembic and SQLAlchemy register every table."""

from app.models.assessment import Question, Quiz, QuizAttempt
from app.models.certification import Certification, SavedCertification
from app.models.course import Course, CourseModule, Subtopic, Topic
from app.models.lecture import Flashcard, GeneratedNote, Lecture, Transcript, TranscriptSegment
from app.models.ml import (
    CompletionRiskPrediction,
    ModelVersion,
    PerformancePrediction,
    RecommendationResult,
    TopicMastery,
)
from app.models.notification import UserNotification
from app.models.rag import Document, DocumentChunk, RagConversation, RagMessage
from app.models.resource import Resource, ResourceInteraction
from app.models.roadmap import Roadmap, RoadmapTask, StudySession
from app.models.user import LearnerProfile, User

__all__ = [
    "User",
    "LearnerProfile",
    "Course",
    "CourseModule",
    "Topic",
    "Subtopic",
    "Roadmap",
    "RoadmapTask",
    "StudySession",
    "Resource",
    "ResourceInteraction",
    "Lecture",
    "Transcript",
    "TranscriptSegment",
    "GeneratedNote",
    "Flashcard",
    "Quiz",
    "Question",
    "QuizAttempt",
    "ModelVersion",
    "TopicMastery",
    "PerformancePrediction",
    "RecommendationResult",
    "CompletionRiskPrediction",
    "Certification",
    "SavedCertification",
    "Document",
    "DocumentChunk",
    "RagConversation",
    "RagMessage",
    "UserNotification",
]
