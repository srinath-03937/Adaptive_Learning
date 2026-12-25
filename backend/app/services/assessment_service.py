"""Assessment & quiz service connecting submissions directly to BKT & adaptive engine."""

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.assessment import Question, Quiz, QuizAttempt
from app.models.user import User
from app.schemas.assessment import (
    QuestionReviewItem,
    QuizAttemptResultSchema,
    QuizCreateRequest,
    QuizSubmitRequest,
)
from app.services.adaptive_service import (
    run_adaptive_feedback_loop,
    update_topic_mastery_from_responses,
)
from app.utils.datetime_utils import utc_now


def create_quiz(db: Session, user: User, payload: QuizCreateRequest) -> Quiz:
    for q in payload.questions:
        if q.correct_option_index >= len(q.options):
            raise ValidationAppError("correct_option_index is out of bounds for the provided options.")

    quiz = Quiz(
        user_id=user.id,
        course_id=payload.course_id,
        topic_id=payload.topic_id,
        note_id=payload.note_id,
        title=payload.title,
        description=payload.description,
        difficulty=payload.difficulty,
        time_limit_minutes=payload.time_limit_minutes,
        is_demo_data=False,
    )
    db.add(quiz)
    db.flush()

    for idx, q in enumerate(payload.questions):
        db.add(
            Question(
                quiz_id=quiz.id,
                topic_id=payload.topic_id,
                prompt=q.prompt,
                options=q.options,
                correct_option_index=q.correct_option_index,
                explanation=q.explanation,
                difficulty=q.difficulty,
                order_index=idx,
            )
        )
    db.commit()
    db.refresh(quiz)
    return quiz


def submit_quiz(
    db: Session, user: User, quiz_id: str, payload: QuizSubmitRequest
) -> QuizAttemptResultSchema:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise NotFoundError("Quiz")

    answer_map = {a.question_id: a.selected_option_index for a in payload.answers}

    reviews = []
    bkt_responses = []
    stored_answers = []
    correct_count = 0

    for q in quiz.questions:
        selected = answer_map.get(q.id, -1)
        is_correct = selected == q.correct_option_index
        if is_correct:
            correct_count += 1
        bkt_responses.append((is_correct, q.difficulty))
        stored_answers.append(
            {
                "question_id": q.id,
                "selected_option_index": selected,
                "is_correct": is_correct,
            }
        )
        reviews.append(
            QuestionReviewItem(
                question_id=q.id,
                prompt=q.prompt,
                selected_option_index=selected,
                correct_option_index=q.correct_option_index,
                is_correct=is_correct,
                explanation=q.explanation,
            )
        )

    total = len(quiz.questions)
    if total == 0:
        raise ValidationAppError("Quiz contains no questions.")
    score_pct = round((correct_count / total) * 100.0, 1)
    now = utc_now()

    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        topic_id=quiz.topic_id,
        answers=stored_answers,
        correct_count=correct_count,
        total_questions=total,
        score_percentage=score_pct,
        time_spent_seconds=payload.time_spent_seconds,
        submitted_at=now,
    )
    db.add(attempt)
    db.flush()

    updated_mastery = None
    mastery_status = None
    if quiz.topic_id:
        mastery_rec = update_topic_mastery_from_responses(db, user, quiz.topic_id, bkt_responses)
        updated_mastery = mastery_rec.mastery_probability
        mastery_status = mastery_rec.status

    db.commit()
    db.refresh(attempt)

    adaptive_actions = run_adaptive_feedback_loop(db, user, quiz.topic_id)
    if updated_mastery is not None:
        adaptive_actions.insert(
            0,
            f"BKT updated topic mastery to {int(updated_mastery * 100)}% ({mastery_status}).",
        )

    return QuizAttemptResultSchema(
        attempt_id=attempt.id,
        quiz_id=quiz.id,
        quiz_title=quiz.title,
        topic_id=quiz.topic_id,
        correct_count=correct_count,
        total_questions=total,
        score_percentage=score_pct,
        time_spent_seconds=payload.time_spent_seconds,
        submitted_at=now,
        reviews=reviews,
        updated_mastery=updated_mastery,
        mastery_status=mastery_status,
        adaptive_actions=adaptive_actions,
    )
