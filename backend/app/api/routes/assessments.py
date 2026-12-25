"""Quizzes, submissions, and assessment history routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.assessment import Quiz, QuizAttempt
from app.models.user import User
from app.schemas.assessment import (
    AssessmentHistoryItem,
    QuizAttemptResultSchema,
    QuizCreateRequest,
    QuizDetailSchema,
    QuizSubmitRequest,
    QuizSummarySchema,
)
from app.schemas.common import MessageResponse
from app.services.assessment_service import create_quiz, submit_quiz

router = APIRouter(tags=["Assessments"])


@router.get("/quizzes", response_model=List[QuizSummarySchema])
def list_quizzes(
    course_id: Optional[str] = Query(default=None),
    topic_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[QuizSummarySchema]:
    q = db.query(Quiz).filter(Quiz.user_id == current_user.id, Quiz.is_demo_data.is_(False))
    if course_id:
        q = q.filter(Quiz.course_id == course_id)
    if topic_id:
        q = q.filter(Quiz.topic_id == topic_id)
    quizzes = q.order_by(Quiz.created_at.desc()).all()
    return [
        QuizSummarySchema(
            id=qz.id,
            course_id=qz.course_id,
            topic_id=qz.topic_id,
            title=qz.title,
            description=qz.description,
            difficulty=qz.difficulty,
            time_limit_minutes=qz.time_limit_minutes,
            question_count=len(qz.questions),
            is_demo_data=qz.is_demo_data,
        )
        for qz in quizzes
    ]


@router.post("/quizzes", response_model=QuizDetailSchema, status_code=status.HTTP_201_CREATED)
def create(
    payload: QuizCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizDetailSchema:
    quiz = create_quiz(db, current_user, payload)
    return QuizDetailSchema.model_validate(quiz)


@router.get("/quizzes/{quiz_id}", response_model=QuizDetailSchema)
def get_quiz(
    quiz_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizDetailSchema:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not quiz:
        raise NotFoundError("Quiz")
    return QuizDetailSchema.model_validate(quiz)


@router.delete("/quizzes/{quiz_id}", response_model=MessageResponse)
def delete_quiz(
    quiz_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not quiz:
        raise NotFoundError("Quiz")
    db.delete(quiz)
    db.commit()
    return MessageResponse(message="Quiz deleted successfully.")


@router.post("/quizzes/{quiz_id}/submit", response_model=QuizAttemptResultSchema)
def submit(
    quiz_id: str,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizAttemptResultSchema:
    return submit_quiz(db, current_user, quiz_id, payload)


@router.get("/assessments/history", response_model=List[AssessmentHistoryItem])
def assessment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AssessmentHistoryItem]:
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.submitted_at.desc())
        .all()
    )
    quiz_titles = {q.id: q.title for q in db.query(Quiz).all()}
    return [
        AssessmentHistoryItem(
            id=a.id,
            quiz_id=a.quiz_id,
            quiz_title=quiz_titles.get(a.quiz_id, "Assessment"),
            topic_id=a.topic_id,
            correct_count=a.correct_count,
            total_questions=a.total_questions,
            score_percentage=a.score_percentage,
            time_spent_seconds=a.time_spent_seconds,
            submitted_at=a.submitted_at,
        )
        for a in attempts
    ]


@router.delete("/assessments/history/{attempt_id}", response_model=MessageResponse)
def delete_assessment_attempt(
    attempt_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    attempt = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.id == attempt_id, QuizAttempt.user_id == current_user.id)
        .first()
    )
    if not attempt:
        raise NotFoundError("Assessment attempt")
    db.delete(attempt)
    db.commit()
    return MessageResponse(message="Assessment attempt deleted from history.")
