"""RAG document ingestion & grounded QA service."""

from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.rag import Document, DocumentChunk, RagConversation, RagMessage
from app.models.user import User
from app.rag.embeddings import get_embedding_service
from app.rag.ingestion import chunk_document_pages, extract_document_pages
from app.rag.qa import generate_grounded_answer
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.rag import RagAskRequest, RagAskResponse
from app.utils.files import (
    ensure_dir,
    safe_remove_file,
    sanitize_filename,
    unique_temp_path,
    validate_upload_extension,
)


async def ingest_uploaded_document(
    db: Session,
    user: User,
    file: UploadFile,
    title: str,
    domain: str = "General",
    source_name: str = "Authorized Reference Material",
    chapter: str | None = None,
    is_shared: bool = False,
) -> Document:
    settings = get_settings()
    try:
        ext = validate_upload_extension(file.filename or "")
    except ValueError as exc:
        raise ValidationAppError(str(exc)) from exc

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValidationAppError(f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB upload limit.")
    if not content:
        raise ValidationAppError("Uploaded file is empty.")

    ensure_dir(settings.RAG_UPLOAD_DIR)
    temp_path = unique_temp_path(settings.RAG_UPLOAD_DIR, suffix=ext)
    try:
        Path(temp_path).write_bytes(content)
        file_type = ext.lstrip(".")
        pages = extract_document_pages(temp_path, file_type)
        if not pages:
            raise ValidationAppError("No readable text could be extracted from the uploaded document.")

        chunks = chunk_document_pages(pages, default_chapter=chapter)
        if not chunks:
            raise ValidationAppError("Document did not produce any usable text chunks.")

        embedder = get_embedding_service()
        vectors = embedder.embed_texts([c["content"] for c in chunks])

        doc = Document(
            user_id=user.id,
            domain=domain,
            title=title.strip() or sanitize_filename(file.filename or "Document"),
            source_name=source_name.strip(),
            chapter=chapter,
            file_name=sanitize_filename(file.filename or "document"),
            file_type=file_type,
            total_pages=len(pages),
            chunk_count=len(chunks),
            embedding_model=embedder.model_name,
            status="processed",
            is_shared=is_shared,
            is_demo_data=False,
        )
        db.add(doc)
        db.flush()

        for ch, vec in zip(chunks, vectors):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=ch["chunk_index"],
                    chapter=ch["chapter"],
                    section=ch["section"],
                    page_number=ch["page_number"],
                    content=ch["content"],
                    token_count=ch["token_count"],
                    embedding=vec,
                    metadata_json={"source_name": doc.source_name},
                )
            )
        db.commit()
        db.refresh(doc)
        return doc
    finally:
        safe_remove_file(temp_path)


def delete_document(db: Session, user: User, document_id: str) -> None:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundError("Document")
    if doc.user_id != user.id:
        raise ForbiddenError("You can only delete documents that you uploaded.")
    db.delete(doc)
    db.commit()


def ask_rag_question(db: Session, user: User, payload: RagAskRequest) -> RagAskResponse:
    conv = None
    if payload.conversation_id:
        conv = (
            db.query(RagConversation)
            .filter(RagConversation.id == payload.conversation_id, RagConversation.user_id == user.id)
            .first()
        )
    if conv is None:
        conv = RagConversation(
            user_id=user.id,
            domain=payload.domain,
            title=payload.question[:100],
        )
        db.add(conv)
        db.flush()

    db.add(
        RagMessage(
            conversation_id=conv.id,
            role="user",
            content=payload.question,
            citations=[],
            has_sufficient_evidence=True,
        )
    )

    retrieved = retrieve_relevant_chunks(
        db=db,
        query=payload.question,
        domain=payload.domain,
        user_id=user.id,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
    )
    if not retrieved:
        from app.models.course import Course
        from app.services.gemini_service import (
            active_llm_label,
            generate_text_with_brain,
            llm_available,
        )

        matching_course = (
            db.query(Course)
            .filter((Course.domain == payload.domain) | (Course.title == payload.domain))
            .first()
        )
        if matching_course and matching_course.official_notes_status == "unavailable":
            llm_ans = (
                generate_text_with_brain(
                    prompt=f"Domain: {payload.domain}\nQuestion: {payload.question}\nProvide a clear, accurate educational explanation.",
                    system_instruction="You are an expert tutor. Official reference notes were unavailable, so provide helpful LLM study guidance.",
                )
                if llm_available()
                else None
            )
            answer = {
                "direct_answer": llm_ans or (
                    f"Official downloadable notes are not available for '{payload.domain}'. "
                    "Configure GEMINI_API_KEY in .env to generate full LLM explanations, or upload your own authorized PDF/TXT notes."
                ),
                "detailed_explanation": (
                    "Official notes could not be downloaded automatically for this course, so this response is "
                    f"generated by {active_llm_label()} rather than retrieved from an official textbook."
                ),
                "important_concepts": [],
                "has_sufficient_evidence": False,
                "top_similarity_score": 0.0,
                "citations": [],
                "llm_mode": f"{active_llm_label()} (No Official RAG Notes)",
                "notice": "Official notes are not available for this course — showing LLM result instead of RAG citations.",
            }
        else:
            answer = generate_grounded_answer(payload.question, retrieved)
    else:
        answer = generate_grounded_answer(payload.question, retrieved)

    db.add(
        RagMessage(
            conversation_id=conv.id,
            role="assistant",
            content=answer["direct_answer"],
            citations=answer["citations"],
            has_sufficient_evidence=answer["has_sufficient_evidence"],
            top_similarity_score=answer["top_similarity_score"],
        )
    )
    db.commit()

    return RagAskResponse(
        conversation_id=conv.id,
        question=payload.question,
        direct_answer=answer["direct_answer"],
        detailed_explanation=answer["detailed_explanation"],
        important_concepts=answer["important_concepts"],
        has_sufficient_evidence=answer["has_sufficient_evidence"],
        top_similarity_score=answer["top_similarity_score"],
        citations=answer["citations"],
        llm_mode=answer["llm_mode"],
        notice=answer["notice"],
    )
