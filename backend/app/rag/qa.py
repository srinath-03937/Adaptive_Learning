"""Textbook-grounded RAG answer generator with strict citations and evidence guardrails."""

import logging
from typing import Any, Dict, List, Tuple

from app.models.rag import Document, DocumentChunk

logger = logging.getLogger(__name__)

RAG_SYSTEM_PROMPT = (
    "You are an expert educational tutor. Answer ONLY using the provided reference "
    "context passages. NEVER invent citations, chapter numbers, page numbers, or unsupported facts. "
    "If the context does not adequately answer the question, explicitly state that the available "
    "reference documents do not provide sufficient evidence."
)


def generate_grounded_answer(
    question: str,
    retrieved: List[Tuple[DocumentChunk, Document, float]],
) -> Dict[str, Any]:
    """Generate a structured, cited answer or refuse when evidence is insufficient."""

    if not retrieved:
        return {
            "direct_answer": "The currently uploaded reference documents do not contain sufficient evidence to answer this question.",
            "detailed_explanation": (
                "No textbook passages met the similarity threshold for your query. "
                "Try rephrasing with subject terminology or upload the relevant authorized chapter PDF."
            ),
            "important_concepts": [],
            "has_sufficient_evidence": False,
            "top_similarity_score": 0.0,
            "citations": [],
            "llm_mode": "evidence_guardrail",
            "notice": "Refused to answer from ungrounded memory to avoid fabricated citations.",
        }

    citations = [
        {
            "document_id": doc.id,
            "document_title": doc.title,
            "source_name": doc.source_name,
            "chapter": chunk.chapter or doc.chapter,
            "section": chunk.section,
            "page_number": chunk.page_number,
            "similarity_score": sim,
            "excerpt": chunk.content[:320] + ("..." if len(chunk.content) > 320 else ""),
        }
        for chunk, doc, sim in retrieved
    ]
    top_score = retrieved[0][2]

    from app.services.gemini_service import (
        active_llm_label,
        generate_json_with_brain,
        llm_available,
    )

    if llm_available():
        context_blocks = []
        for idx, (chunk, doc, sim) in enumerate(retrieved, start=1):
            context_blocks.append(
                f"[Source {idx}] Title: {doc.title} | Chapter: {chunk.chapter or 'N/A'} | "
                f"Page: {chunk.page_number or 'N/A'} | Similarity: {sim}\n{chunk.content}"
            )
        prompt = (
            f"Question: {question}\n\n"
            "Authorized Reference Context:\n"
            + "\n\n".join(context_blocks)
            + "\n\nReturn ONLY a JSON object with keys: "
            '{"direct_answer": "...", "detailed_explanation": "...", "important_concepts": ["..."], "has_sufficient_evidence": true}'
        )
        parsed = generate_json_with_brain(prompt=prompt, system_instruction=RAG_SYSTEM_PROMPT, temperature=0.15)
        if parsed:
            return {
                "direct_answer": str(parsed.get("direct_answer", "")).strip(),
                "detailed_explanation": str(parsed.get("detailed_explanation", "")).strip(),
                "important_concepts": list(parsed.get("important_concepts", [])),
                "has_sufficient_evidence": bool(parsed.get("has_sufficient_evidence", True)),
                "top_similarity_score": top_score,
                "citations": citations,
                "llm_mode": active_llm_label(),
                "notice": None,
            }

    # Extractive grounded fallback (never fabricates facts outside retrieved passages)
    top_chunk, top_doc, _ = retrieved[0]
    concepts: List[str] = []
    for chunk, _doc, _sim in retrieved:
        if chunk.section and chunk.section not in concepts:
            concepts.append(chunk.section)
    detailed = "\n\n".join(
        f"**{doc.source_name} — {chunk.chapter or ''} (p. {chunk.page_number or 'N/A'}):** {chunk.content}"
        for chunk, doc, _sim in retrieved[:3]
    )
    return {
        "direct_answer": top_chunk.content[:350] + ("..." if len(top_chunk.content) > 350 else ""),
        "detailed_explanation": detailed,
        "important_concepts": concepts[:6],
        "has_sufficient_evidence": True,
        "top_similarity_score": top_score,
        "citations": citations,
        "llm_mode": "extractive_fallback",
        "notice": "Returned directly from retrieved reference passages. Configure GROQ_API_KEY for synthesized Llama explanations.",
    }
