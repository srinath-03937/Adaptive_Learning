"""Lecture transcription & structured notes processing routes."""

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import SessionLocal, get_db
from app.models.lecture import GeneratedNote, Lecture, Transcript
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.lecture import (
    GeneratedNoteSchema,
    LectureProcessRequest,
    LectureStatusResponse,
    TranscriptResponse,
)
from app.services.lecture_service import (
    create_lecture_job,
    execute_lecture_pipeline,
    regenerate_lecture_notes,
)

router = APIRouter(prefix="/lectures", tags=["Lectures & Transcription"])


def _run_pipeline_in_background(lecture_id: str) -> None:
    db = SessionLocal()
    try:
        execute_lecture_pipeline(db, lecture_id)
    finally:
        db.close()


@router.get("", response_model=List[LectureStatusResponse])
def list_lectures(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[LectureStatusResponse]:
    lectures = (
        db.query(Lecture)
        .filter(Lecture.user_id == current_user.id)
        .order_by(Lecture.created_at.desc())
        .all()
    )
    return [LectureStatusResponse.model_validate(lec) for lec in lectures]


@router.post("/process", response_model=LectureStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def process_lecture(
    payload: LectureProcessRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LectureStatusResponse:
    lecture = create_lecture_job(db, current_user, payload)
    settings = get_settings()

    if not settings.CELERY_TASK_ALWAYS_EAGER:
        try:
            from app.tasks.lecture_tasks import process_lecture_task

            process_lecture_task.delay(lecture.id)
            return LectureStatusResponse.model_validate(lecture)
        except Exception:
            pass

    background_tasks.add_task(_run_pipeline_in_background, lecture.id)
    return LectureStatusResponse.model_validate(lecture)


@router.get("/{lecture_id}/status", response_model=LectureStatusResponse)
def get_lecture_status(
    lecture_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LectureStatusResponse:
    lecture = (
        db.query(Lecture)
        .filter(Lecture.id == lecture_id, Lecture.user_id == current_user.id)
        .first()
    )
    if not lecture:
        raise NotFoundError("Lecture")
    return LectureStatusResponse.model_validate(lecture)


@router.get("/{lecture_id}/transcript", response_model=TranscriptResponse)
def get_lecture_transcript(
    lecture_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TranscriptResponse:
    lecture = (
        db.query(Lecture)
        .filter(Lecture.id == lecture_id, Lecture.user_id == current_user.id)
        .first()
    )
    if not lecture:
        raise NotFoundError("Lecture")
    transcript = db.query(Transcript).filter(Transcript.lecture_id == lecture.id).first()
    if not transcript:
        raise NotFoundError("Transcript")
    return TranscriptResponse.model_validate(transcript)


@router.get("/{lecture_id}/notes", response_model=List[GeneratedNoteSchema])
def get_lecture_notes(
    lecture_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[GeneratedNoteSchema]:
    lecture = (
        db.query(Lecture)
        .filter(Lecture.id == lecture_id, Lecture.user_id == current_user.id)
        .first()
    )
    if not lecture:
        raise NotFoundError("Lecture")
    notes = (
        db.query(GeneratedNote)
        .filter(GeneratedNote.lecture_id == lecture.id, GeneratedNote.user_id == current_user.id)
        .all()
    )
    return [GeneratedNoteSchema.model_validate(n) for n in notes]


@router.post("/{lecture_id}/regenerate-notes", response_model=LectureStatusResponse)
def regenerate_notes(
    lecture_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LectureStatusResponse:
    lecture = regenerate_lecture_notes(db, current_user, lecture_id)
    return LectureStatusResponse.model_validate(lecture)


@router.delete("/{lecture_id}", response_model=MessageResponse)
def delete_lecture(
    lecture_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    lecture = (
        db.query(Lecture)
        .filter(Lecture.id == lecture_id, Lecture.user_id == current_user.id)
        .first()
    )
    if not lecture:
        raise NotFoundError("Lecture")
    db.delete(lecture)
    db.commit()
    return MessageResponse(message="Lecture processing record deleted.")
