"""RAG exam preparation routes: document upload, listing, deletion, QA, and history."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.rag import Document, RagConversation
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.rag import (
    DocumentSchema,
    RagAskRequest,
    RagAskResponse,
    RagConversationSchema,
)
from app.services.rag_service import (
    ask_rag_question,
    delete_document,
    ingest_uploaded_document,
)

router = APIRouter(prefix="/rag", tags=["RAG Exam Preparation"])


@router.post("/ask", response_model=RagAskResponse)
def ask(
    payload: RagAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RagAskResponse:
    return ask_rag_question(db, current_user, payload)


@router.post("/documents", response_model=DocumentSchema, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    domain: str = Form(default="NEET Biology"),
    source_name: str = Form(default="Authorized NCERT Reference"),
    chapter: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentSchema:
    doc = await ingest_uploaded_document(
        db=db,
        user=current_user,
        file=file,
        title=title,
        domain=domain,
        source_name=source_name,
        chapter=chapter,
        is_shared=False,
    )
    return DocumentSchema.model_validate(doc)


@router.get("/documents", response_model=List[DocumentSchema])
def list_documents(
    domain: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[DocumentSchema]:
    q = db.query(Document).filter((Document.is_shared.is_(True)) | (Document.user_id == current_user.id))
    if domain:
        q = q.filter(Document.domain == domain)
    docs = q.order_by(Document.created_at.desc()).all()
    return [DocumentSchema.model_validate(d) for d in docs]


@router.delete("/documents/{document_id}", response_model=MessageResponse)
def remove_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    delete_document(db, current_user, document_id)
    return MessageResponse(message="Document removed successfully.")


@router.get("/conversations", response_model=List[RagConversationSchema])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RagConversationSchema]:
    convs = (
        db.query(RagConversation)
        .filter(RagConversation.user_id == current_user.id)
        .order_by(RagConversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return [RagConversationSchema.model_validate(c) for c in convs]
