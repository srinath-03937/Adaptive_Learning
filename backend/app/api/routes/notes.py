"""Notes and flashcard revision routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.lecture import Flashcard, GeneratedNote
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.lecture import (
    FlashcardSchema,
    FlashcardUpdateRequest,
    GeneratedNoteSchema,
    NoteUpdateRequest,
)

router = APIRouter(prefix="/notes", tags=["Notes & Revision"])


@router.get("", response_model=List[GeneratedNoteSchema])
def list_notes(
    q: Optional[str] = Query(default=None),
    topic_id: Optional[str] = Query(default=None),
    bookmarked_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[GeneratedNoteSchema]:
    query = db.query(GeneratedNote).filter(GeneratedNote.user_id == current_user.id)
    if topic_id:
        query = query.filter(GeneratedNote.topic_id == topic_id)
    if bookmarked_only:
        query = query.filter(GeneratedNote.is_bookmarked.is_(True))
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(GeneratedNote.title.ilike(pattern) | GeneratedNote.content_markdown.ilike(pattern))
    notes = query.order_by(GeneratedNote.updated_at.desc()).all()
    return [GeneratedNoteSchema.model_validate(n) for n in notes]


@router.get("/flashcards/all", response_model=List[FlashcardSchema])
def list_flashcards(
    topic_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FlashcardSchema]:
    query = db.query(Flashcard).filter(Flashcard.user_id == current_user.id)
    if topic_id:
        query = query.filter(Flashcard.topic_id == topic_id)
    return [FlashcardSchema.model_validate(f) for f in query.all()]


@router.patch("/flashcards/{flashcard_id}", response_model=FlashcardSchema)
def update_flashcard(
    flashcard_id: str,
    payload: FlashcardUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlashcardSchema:
    card = (
        db.query(Flashcard)
        .filter(Flashcard.id == flashcard_id, Flashcard.user_id == current_user.id)
        .first()
    )
    if not card:
        raise NotFoundError("Flashcard")
    if payload.is_mastered is not None:
        card.is_mastered = payload.is_mastered
    if payload.increment_review:
        card.review_count += 1
    db.commit()
    db.refresh(card)
    return FlashcardSchema.model_validate(card)


@router.delete("/flashcards/{flashcard_id}", response_model=MessageResponse)
def delete_flashcard(
    flashcard_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    card = (
        db.query(Flashcard)
        .filter(Flashcard.id == flashcard_id, Flashcard.user_id == current_user.id)
        .first()
    )
    if not card:
        raise NotFoundError("Flashcard")
    db.delete(card)
    db.commit()
    return MessageResponse(message="Flashcard deleted.")


@router.get("/{note_id}", response_model=GeneratedNoteSchema)
def get_note(
    note_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GeneratedNoteSchema:
    note = (
        db.query(GeneratedNote)
        .filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id)
        .first()
    )
    if not note:
        raise NotFoundError("Note")
    return GeneratedNoteSchema.model_validate(note)


@router.put("/{note_id}", response_model=GeneratedNoteSchema)
def update_note(
    note_id: str,
    payload: NoteUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GeneratedNoteSchema:
    note = (
        db.query(GeneratedNote)
        .filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id)
        .first()
    )
    if not note:
        raise NotFoundError("Note")
    if payload.title is not None:
        note.title = payload.title.strip()
    if payload.content_markdown is not None:
        note.content_markdown = payload.content_markdown
    if payload.is_bookmarked is not None:
        note.is_bookmarked = payload.is_bookmarked
    db.commit()
    db.refresh(note)
    return GeneratedNoteSchema.model_validate(note)


@router.delete("/{note_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def delete_note(
    note_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    note = (
        db.query(GeneratedNote)
        .filter(GeneratedNote.id == note_id, GeneratedNote.user_id == current_user.id)
        .first()
    )
    if not note:
        raise NotFoundError("Note")
    db.delete(note)
    db.commit()
    return MessageResponse(message="Note deleted successfully.")
