"""Lecture transcription & notes orchestration service with stage tracking and regeneration."""

import logging
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.lecture import Flashcard, GeneratedNote, Lecture, Transcript, TranscriptSegment
from app.models.user import User
from app.notes_generation.generator import generate_structured_notes
from app.schemas.lecture import LectureProcessRequest
from app.transcription.pipeline import extract_transcript_two_tier
from app.utils.text import extract_youtube_video_id

logger = logging.getLogger(__name__)


def create_lecture_job(db: Session, user: User, payload: LectureProcessRequest) -> Lecture:
    video_id = extract_youtube_video_id(payload.youtube_url_or_id)
    if not video_id:
        raise ValidationAppError("Please provide a valid YouTube video URL or 11-character video ID.")

    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    existing = (
        db.query(Lecture)
        .filter(
            Lecture.user_id == user.id,
            Lecture.youtube_video_id == video_id,
            Lecture.status.in_(["queued", "fetching_captions", "transcribing_audio", "processing_transcript", "generating_notes", "synthesizing_lecture", "saving_study_material"]),
        )
        .first()
    )
    if existing:
        return existing

    lecture = Lecture(
        user_id=user.id,
        course_id=payload.course_id,
        topic_id=payload.topic_id,
        resource_id=payload.resource_id,
        youtube_video_id=video_id,
        youtube_url=canonical_url,
        title=payload.title or f"YouTube Lecture ({video_id})",
        language=payload.language,
        job_id=f"lec-{uuid4().hex[:12]}",
        status="queued",
        progress_pct=5,
        user_authorized=payload.user_authorized,
    )
    db.add(lecture)
    db.commit()
    db.refresh(lecture)
    return lecture


def _persist_generated_notes(
    db: Session,
    lecture: Lecture,
    segments: list[dict],
    has_gaps: bool,
) -> GeneratedNote:
    def _update_stage(stage: str, pct: int) -> None:
        lecture.status = stage
        lecture.progress_pct = pct
        db.commit()

    structured, markdown = generate_structured_notes(
        title=lecture.title,
        segments=segments,
        has_gaps=has_gaps,
        stage_callback=_update_stage,
    )

    _update_stage("saving_study_material", 92)

    # Remove prior auto-generated note for this lecture on regeneration
    old_notes = (
        db.query(GeneratedNote)
        .filter(GeneratedNote.lecture_id == lecture.id, GeneratedNote.user_id == lecture.user_id)
        .all()
    )
    for old in old_notes:
        db.delete(old)
    db.flush()

    note = GeneratedNote(
        user_id=lecture.user_id,
        lecture_id=lecture.id,
        course_id=lecture.course_id,
        topic_id=lecture.topic_id,
        title=f"{lecture.title} — Study Guide",
        youtube_video_id=lecture.youtube_video_id,
        content_markdown=markdown,
        structured_data=structured,
        is_ai_generated=True,
        llm_model_used=structured.get("llm_model_used"),
        uncertainty_disclosure=structured.get("uncertainty_disclosure"),
    )
    db.add(note)
    db.flush()

    for fc in structured.get("flashcards", []):
        if fc.get("question") and fc.get("answer"):
            db.add(
                Flashcard(
                    user_id=lecture.user_id,
                    note_id=note.id,
                    topic_id=lecture.topic_id,
                    front_question=str(fc["question"]),
                    back_answer=str(fc["answer"]),
                    difficulty=str(fc.get("difficulty", "Medium")),
                    timestamp_seconds=fc.get("timestamp_seconds"),
                )
            )
    return note


def execute_lecture_pipeline(db: Session, lecture_id: str) -> Lecture:
    """Execute transcript extraction -> chunked LLM notes -> synthesis -> storage."""
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lecture:
        raise NotFoundError("Lecture")

    try:
        lecture.status = "fetching_captions"
        lecture.progress_pct = 15
        db.commit()

        segments, method, detected_lang, has_gaps = extract_transcript_two_tier(
            video_id=lecture.youtube_video_id,
            video_url=lecture.youtube_url,
            preferred_language=lecture.language,
            user_authorized=lecture.user_authorized,
        )

        lecture.status = "processing_transcript"
        lecture.progress_pct = 45
        full_text = " ".join(s["text"] for s in segments)
        total_dur = float(segments[-1]["end_seconds"]) if segments else 0.0
        lecture.extraction_method = method
        lecture.duration_seconds = int(total_dur)

        existing_tr = db.query(Transcript).filter(Transcript.lecture_id == lecture.id).first()
        if existing_tr:
            db.delete(existing_tr)
            db.flush()

        transcript = Transcript(
            lecture_id=lecture.id,
            source_method=method,
            language=detected_lang,
            full_text=full_text,
            total_duration_seconds=total_dur,
            segment_count=len(segments),
            has_gaps=has_gaps,
            notes_disclosure="Gap detected in transcript timestamps." if has_gaps else None,
        )
        db.add(transcript)
        db.flush()

        for s in segments:
            db.add(
                TranscriptSegment(
                    transcript_id=transcript.id,
                    segment_index=s["segment_index"],
                    start_seconds=s["start_seconds"],
                    end_seconds=s["end_seconds"],
                    text=s["text"],
                )
            )
        db.commit()

        _persist_generated_notes(db, lecture, segments, has_gaps)

        lecture.status = "completed"
        lecture.progress_pct = 100
        lecture.error_message = None
        db.commit()
        db.refresh(lecture)
        return lecture
    except Exception as exc:
        logger.exception("Lecture pipeline failed for lecture %s", lecture_id)
        db.rollback()
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if lecture:
            lecture.status = "failed"
            lecture.error_message = str(exc)[:600]
            db.commit()
            db.refresh(lecture)
        return lecture


def regenerate_lecture_notes(db: Session, user: User, lecture_id: str) -> Lecture:
    """Re-run LLM notes generation & synthesis from an existing lecture transcript."""
    lecture = (
        db.query(Lecture)
        .filter(Lecture.id == lecture_id, Lecture.user_id == user.id)
        .first()
    )
    if not lecture:
        raise NotFoundError("Lecture")

    transcript = db.query(Transcript).filter(Transcript.lecture_id == lecture.id).first()
    if not transcript or not transcript.segments:
        return execute_lecture_pipeline(db, lecture.id)

    segments = [
        {
            "segment_index": s.segment_index,
            "start_seconds": s.start_seconds,
            "end_seconds": s.end_seconds,
            "text": s.text,
        }
        for s in transcript.segments
    ]
    try:
        lecture.status = "generating_notes"
        lecture.progress_pct = 50
        db.commit()
        _persist_generated_notes(db, lecture, segments, transcript.has_gaps)
        lecture.status = "completed"
        lecture.progress_pct = 100
        lecture.error_message = None
        db.commit()
        db.refresh(lecture)
        return lecture
    except Exception as exc:
        db.rollback()
        lecture.status = "failed"
        lecture.error_message = str(exc)[:600]
        db.commit()
        db.refresh(lecture)
        return lecture
