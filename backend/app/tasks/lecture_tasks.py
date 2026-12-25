"""Celery background tasks for lecture transcription and structured notes generation."""

from app.database.session import SessionLocal
from app.services.lecture_service import execute_lecture_pipeline
from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, name="lectures.process_lecture_task")
def process_lecture_task(self, lecture_id: str) -> dict:
    db = SessionLocal()
    try:
        lecture = execute_lecture_pipeline(db, lecture_id)
        return {
            "lecture_id": lecture.id,
            "status": lecture.status,
            "extraction_method": lecture.extraction_method,
            "error_message": lecture.error_message,
        }
    finally:
        db.close()
