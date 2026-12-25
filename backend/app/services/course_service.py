"""Dynamic Course Creation via Gemini API, RAG Categorization, and Official Notes Fetcher."""

import logging
import re
from typing import List, Optional, Tuple

import httpx
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.exceptions import ExternalServiceError
from app.models.assessment import Question, Quiz
from app.models.course import Course, CourseModule, Subtopic, Topic
from app.models.rag import Document, DocumentChunk
from app.rag.embeddings import get_embedding_service
from app.rag.ingestion import chunk_document_pages
from app.schemas.course import DynamicCourseRequest, GeminiCurriculumSpec
from app.services.gemini_service import (
    active_llm_label,
    generate_json_strict,
    generate_text_with_brain,
    llm_available,
)
from app.utils.text import safe_slug

logger = logging.getLogger(__name__)

_RAG_KEYWORDS = (
    "exam", "syllabus", "textbook", "biology", "chemistry", "physics",
    "anatomy", "medicine", "medical", "law", "constitution", "polity",
    "history", "geography", "economics", "ncert", "upsc", "gate", "neet", "jee",
)


def _heuristic_requires_rag(title: str, objective: str) -> Tuple[bool, str]:
    text = f"{title} {objective}".lower()
    if any(k in text for k in _RAG_KEYWORDS) or "competitive" in text:
        return (
            True,
            f"'{title}' is an exam/syllabus-driven subject where textbook-grounded RAG ensures factual accuracy and citations.",
        )
    return (
        False,
        f"'{title}' is a practical/applied skill best learned via structured roadmap tasks, video lectures, and hands-on practice.",
    )


def _fetch_official_notes_from_internet(
    course_title: str,
    queries: List[str],
) -> Tuple[Optional[List[Tuple[str, str, str]]], Optional[str]]:
    """Attempt to fetch verified open educational reference summaries/notes from official public APIs."""
    headers = {"User-Agent": "AdaptLearnEducationPlatform/1.0 (educational-rag-fetcher)"}
    collected: List[Tuple[str, str, str]] = []

    search_terms = [q.strip() for q in ([course_title] + queries) if q and q.strip()][:3]
    try:
        with httpx.Client(timeout=8.0, headers=headers, follow_redirects=True) as client:
            for term in search_terms:
                slug = re.sub(r"\s+", "_", term)
                resp = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}")
                if resp.status_code == 200:
                    data = resp.json()
                    extract = (data.get("extract") or "").strip()
                    page_url = (
                        data.get("content_urls", {}).get("desktop", {}).get("page")
                        or f"https://en.wikipedia.org/wiki/{slug}"
                    )
                    if len(extract) >= 120 and data.get("type") != "disambiguation":
                        collected.append((data.get("title", term), extract, page_url))
    except Exception as exc:
        logger.info("Official notes internet fetch unavailable for '%s' (%s).", course_title, exc)
        return None, None

    if not collected:
        return None, None
    return collected, collected[0][2]


def _ingest_fetched_notes(
    db: Session,
    user_id: Optional[str],
    course: Course,
    sections: List[Tuple[str, str, str]],
) -> Document:
    embedder = get_embedding_service()
    pages = [(idx + 1, f"{title}: {body}") for idx, (title, body, _url) in enumerate(sections)]
    chunks = chunk_document_pages(pages, default_chapter=course.title)

    doc = Document(
        user_id=user_id,
        course_id=course.id,
        domain=course.domain,
        title=f"{course.title} — Open Reference Notes",
        source_name=f"Open Educational Reference ({sections[0][2]})",
        chapter=course.title,
        file_name="fetched_official_reference.txt",
        file_type="txt",
        total_pages=len(pages),
        chunk_count=len(chunks),
        embedding_model=embedder.model_name,
        status="processed",
        is_shared=False,
        is_demo_data=False,
    )
    db.add(doc)
    db.flush()

    vectors = embedder.embed_texts([c["content"] for c in chunks])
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
                metadata_json={"source_url": sections[0][2]},
            )
        )
    return doc


def _build_llm_fallback_study_guide(course_title: str, skill_level: str, language: str) -> str:
    prompt = (
        f"Official downloadable notes were not found for '{course_title}'. "
        f"Create a clear, structured {skill_level}-level study & exam preparation guide in {language} "
        "covering: 1) Core Syllabus Pillars, 2) Key Definitions & Concepts, 3) Common Pitfalls, "
        "and 4) Preparation Strategy. Clearly state at the top that this is LLM-generated guidance."
    )
    llm_text = generate_text_with_brain(
        prompt=prompt,
        system_instruction="You are an expert academic tutor. Be accurate, structured, and concise.",
    )
    if llm_text:
        return llm_text
    return (
        f"Official downloadable notes were not available for '{course_title}'. "
        "Use the generated roadmap modules, or upload your own authorized PDF/TXT reference material."
    )


def _generate_curriculum_via_gemini(payload: DynamicCourseRequest) -> GeminiCurriculumSpec:
    title = payload.title.strip()
    daily_hours = round(payload.daily_study_minutes / 60.0, 1)

    prompt = (
        f"Design a COMPLETE, realistic, level-appropriate learning curriculum for:\n"
        f"- Course / Subject: {title}\n"
        f"- Proficiency Level: {payload.skill_level}\n"
        f"- Learning Objective: {payload.learning_objective}\n"
        + (f"- Goal Details: {payload.goal_description}\n" if payload.goal_description else "")
        + f"- Daily Study Time: {daily_hours} hours/day, {payload.days_per_week} days/week\n"
        + (f"- Target Completion Date: {payload.target_completion_date}\n" if payload.target_completion_date else "- Target Completion: Open-ended / flexible\n")
        + "\nInstructions:\n"
        "1. Tailor depth and starting point strictly to the learner's proficiency level "
        "(e.g., Complete Beginner starts with fundamentals; Intermediate skips redundant basics; "
        "Advanced focuses on deep/specialized mastery).\n"
        "2. Generate 5 to 7 comprehensive modules, with 3 to 5 specific topics per module, "
        "and 2 to 4 concrete subtopics per topic.\n"
        "3. Include realistic `estimated_hours` per module/topic and `estimated_minutes` per subtopic, "
        "plus `prerequisites` (topic titles), `practical_exercises`, and `assessment_requirements`.\n"
        "4. Classify `requires_rag`: true if textbook/syllabus citations are essential (academic/competitive exams, "
        "law, medicine, history, sciences), false for hands-on practical/coding/design skills.\n"
        "5. Return ONLY valid JSON matching this exact schema:\n"
        "{\n"
        '  "course_title": "Course Name",\n'
        '  "domain": "Subject Domain",\n'
        '  "description": "Clear 2-sentence overview",\n'
        '  "proficiency_level": "Beginner",\n'
        '  "learning_objective": "Learn from scratch",\n'
        '  "estimated_total_hours": 60,\n'
        '  "requires_rag": false,\n'
        '  "rag_category_reason": "1-sentence justification",\n'
        '  "official_source_queries": ["Exact topic 1"],\n'
        '  "modules": [\n'
        "    {\n"
        '      "module_title": "Module Name",\n'
        '      "description": "Module description",\n'
        '      "order": 1,\n'
        '      "estimated_hours": 12,\n'
        '      "topics": [\n'
        "        {\n"
        '          "topic_title": "Topic Name",\n'
        '          "description": "Topic explanation",\n'
        '          "difficulty": "Beginner",\n'
        '          "estimated_hours": 4,\n'
        '          "prerequisites": [],\n'
        '          "subtopics": [\n'
        "            {\n"
        '              "subtopic_title": "Subtopic Name",\n'
        '              "description": "Detailed description",\n'
        '              "estimated_minutes": 60,\n'
        '              "learning_outcome": "Expected outcome"\n'
        "            }\n"
        "          ],\n"
        '          "practical_exercises": ["Exercise 1"],\n'
        '          "assessment_requirements": ["Quiz / Checkpoint"]\n'
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ]\n"
        "}\n"
    )

    raw_dict = generate_json_strict(
        prompt=prompt,
        system_instruction="You are an expert curriculum designer. Return ONLY valid JSON matching the exact schema.",
        temperature=0.25,
    )
    try:
        return GeminiCurriculumSpec.model_validate(raw_dict)
    except ValidationError as exc:
        # Retry once with validation error feedback
        repair_prompt = (
            f"The JSON curriculum failed schema validation: {exc.errors()[:3]}. "
            "Fix the structure so `modules` has at least 2 items, every module has `topics` with `subtopics`, "
            "and return ONLY valid JSON."
        )
        repaired = generate_json_strict(prompt=repair_prompt, temperature=0.1)
        try:
            return GeminiCurriculumSpec.model_validate(repaired)
        except ValidationError as exc2:
            raise ExternalServiceError(
                "Gemini Curriculum Validation",
                f"Generated curriculum did not match required structure: {exc2}",
            ) from exc2


def create_dynamic_course(
    db: Session,
    payload: DynamicCourseRequest,
    user_id: Optional[str] = None,
) -> Course:
    """Create a user-isolated dynamic course generated by Gemini AI."""
    if not llm_available():
        raise ExternalServiceError(
            "Gemini API",
            "GEMINI_API_KEY is not configured. Add your Gemini API key in .env to generate dynamic course curricula.",
        )

    spec = _generate_curriculum_via_gemini(payload)

    base_slug = safe_slug(f"{spec.course_title}-{user_id[:8] if user_id else 'pub'}")
    slug = base_slug
    counter = 1
    while db.query(Course).filter(Course.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    requires_rag = bool(spec.requires_rag)
    rag_reason = spec.rag_category_reason.strip()
    if not rag_reason:
        _, rag_reason = _heuristic_requires_rag(spec.course_title, payload.learning_objective)

    course = Course(
        slug=slug,
        user_id=user_id,
        title=spec.course_title[:200],
        domain=(spec.domain or spec.course_title)[:100],
        description=spec.description,
        difficulty=payload.skill_level,
        supported_languages=["English", "Telugu"],
        estimated_hours=max(4, min(400, int(round(spec.estimated_total_hours)))),
        requires_rag=requires_rag,
        rag_category_reason=rag_reason,
        official_notes_status="not_required" if not requires_rag else "checking",
        official_notes_message=(
            "RAG textbook notes are not required for this practical/skill track."
            if not requires_rag
            else None
        ),
        is_demo_data=False,
        is_published=True,
    )
    db.add(course)
    db.flush()

    title_to_topic_id: dict[str, str] = {}
    order_counter = 0
    first_topic: Optional[Topic] = None

    for m_idx, mod_spec in enumerate(sorted(spec.modules, key=lambda m: m.order)):
        mod_minutes = sum(
            max(30, int(round(t.estimated_hours * 60))) for t in mod_spec.topics
        )
        mod = CourseModule(
            course_id=course.id,
            title=mod_spec.module_title[:200],
            description=mod_spec.description,
            order_index=m_idx,
            estimated_minutes=mod_minutes,
        )
        db.add(mod)
        db.flush()

        for t_spec in mod_spec.topics:
            prereq_ids = [
                title_to_topic_id[p]
                for p in t_spec.prerequisites
                if p in title_to_topic_id
            ]
            sub_mins = sum(s.estimated_minutes for s in t_spec.subtopics)
            est_mins = max(30, sub_mins or int(round(t_spec.estimated_hours * 60)))
            t_slug = safe_slug(f"{t_spec.topic_title}-{order_counter}")
            topic = Topic(
                module_id=mod.id,
                course_id=course.id,
                title=t_spec.topic_title[:200],
                slug=t_slug,
                description=t_spec.description or t_spec.topic_title,
                difficulty=t_spec.difficulty if t_spec.difficulty in {"Beginner", "Intermediate", "Advanced"} else "Beginner",
                estimated_minutes=est_mins,
                order_index=order_counter,
                prerequisite_topic_ids=prereq_ids,
                keywords=[k[:60] for k in (t_spec.practical_exercises[:3] + [course.domain.lower()])],
            )
            db.add(topic)
            db.flush()
            title_to_topic_id[t_spec.topic_title] = topic.id
            if first_topic is None:
                first_topic = topic

            for s_idx, sub in enumerate(t_spec.subtopics):
                db.add(
                    Subtopic(
                        topic_id=topic.id,
                        title=sub.subtopic_title[:200],
                        description=sub.description or sub.learning_outcome or None,
                        order_index=s_idx,
                        estimated_minutes=sub.estimated_minutes,
                    )
                )
            order_counter += 1

    if first_topic:
        starter_quiz = Quiz(
            user_id=user_id,
            course_id=course.id,
            topic_id=first_topic.id,
            title=f"{course.title}: {first_topic.title} Checkpoint",
            description=f"Diagnostic checkpoint for {first_topic.title} to initialize BKT mastery.",
            difficulty="Beginner" if "Beginner" in payload.skill_level else payload.skill_level,
            time_limit_minutes=10,
            is_demo_data=False,
        )
        db.add(starter_quiz)
        db.flush()
        db.add_all(
            [
                Question(
                    quiz_id=starter_quiz.id,
                    topic_id=first_topic.id,
                    prompt=f"Which approach best builds durable mastery in '{first_topic.title}'?",
                    options=[
                        "Skipping fundamentals and memorizing answers",
                        "Mastering core concepts, practicing exercises, and reviewing weak subtopics",
                        "Avoiding checkpoints",
                        "Studying without a plan",
                    ],
                    correct_option_index=1,
                    explanation="Active recall paired with foundational concepts drives durable mastery.",
                    difficulty=0.4,
                    order_index=0,
                ),
            ]
        )

    if requires_rag:
        fetched, source_url = _fetch_official_notes_from_internet(
            course.title, spec.official_source_queries
        )
        if fetched:
            _ingest_fetched_notes(db, user_id, course, fetched)
            course.official_notes_status = "available"
            course.official_notes_message = (
                f"Official open reference notes downloaded and indexed for RAG ({source_url})."
            )
        else:
            course.official_notes_status = "unavailable"
            course.official_notes_message = (
                "Official notes are not available for automatic download for this course. "
                f"Showing AI-generated study guidance from {active_llm_label()} below."
            )
            course.llm_fallback_notes = _build_llm_fallback_study_guide(
                course.title, payload.skill_level, payload.preferred_language
            )

    db.commit()
    db.refresh(course)
    return course
