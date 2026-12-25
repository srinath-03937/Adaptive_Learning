"""RAG exam preparation schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RagAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    domain: str = Field(default="General", max_length=100)
    conversation_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=12)
    similarity_threshold: float = Field(default=0.20, ge=0.0, le=1.0)


class CitationSchema(BaseModel):
    document_id: str
    document_title: str
    source_name: str
    chapter: Optional[str] = None
    section: Optional[str] = None
    page_number: Optional[int] = None
    similarity_score: float
    excerpt: str


class RagAskResponse(BaseModel):
    conversation_id: str
    question: str
    direct_answer: str
    detailed_explanation: str
    important_concepts: List[str] = []
    has_sufficient_evidence: bool
    top_similarity_score: float
    citations: List[CitationSchema] = []
    llm_mode: str  # "groq_llama" | "extractive_fallback"
    notice: Optional[str] = None


class DocumentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    domain: str
    title: str
    source_name: str
    chapter: Optional[str] = None
    file_name: Optional[str] = None
    file_type: str
    total_pages: int
    chunk_count: int
    embedding_model: str
    status: str
    is_shared: bool
    is_demo_data: bool
    created_at: datetime


class RagMessageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    citations: List[dict] = []
    has_sufficient_evidence: bool
    top_similarity_score: Optional[float] = None
    created_at: datetime


class RagConversationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    domain: str
    title: str
    created_at: datetime
    messages: List[RagMessageSchema] = []
