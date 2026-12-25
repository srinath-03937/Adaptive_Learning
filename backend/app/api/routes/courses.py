"""Course catalog, dynamic Gemini curriculum generation, and topic routes (user-isolated)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.assessment import Quiz
from app.models.course import Course, CourseModule, Topic
from app.models.user import LearnerProfile, User
from app.schemas.common import MessageResponse
from app.schemas.course import (
    CourseCreateRequest,
    CourseDetailSchema,
    CourseSummarySchema,
    DynamicCourseRequest,
    TopicSchema,
)
from app.services.course_service import create_dynamic_course
from app.utils.text import safe_slug

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("", response_model=List[CourseSummarySchema])
def list_courses(
    q: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CourseSummarySchema]:
    query = db.query(Course).filter(
        Course.is_published.is_(True),
        Course.user_id == current_user.id,
        Course.is_demo_data.is_(False),
    )
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            Course.title.ilike(pattern)
            | Course.domain.ilike(pattern)
            | Course.description.ilike(pattern)
        )
    courses = query.order_by(Course.created_at.desc()).all()
    items: List[CourseSummarySchema] = []
    for c in courses:
        module_count = db.query(CourseModule).filter(CourseModule.course_id == c.id).count()
        topic_count = db.query(Topic).filter(Topic.course_id == c.id).count()
        items.append(
            CourseSummarySchema(
                id=c.id,
                slug=c.slug,
                title=c.title,
                domain=c.domain,
                description=c.description,
                difficulty=c.difficulty,
                supported_languages=c.supported_languages or [],
                estimated_hours=c.estimated_hours,
                requires_rag=c.requires_rag,
                rag_category_reason=c.rag_category_reason,
                official_notes_status=c.official_notes_status,
                official_notes_message=c.official_notes_message,
                is_demo_data=c.is_demo_data,
                module_count=module_count,
                topic_count=topic_count,
            )
        )
    return items


@router.get("/suggest")
def suggest_courses(
    q: str = Query(..., min_length=2, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return matching courses owned by this user plus Gemini dynamic suggestions."""
    term = q.strip()
    pattern = f"%{term}%"
    existing = (
        db.query(Course)
        .filter(
            Course.is_published.is_(True),
            Course.user_id == current_user.id,
            Course.title.ilike(pattern) | Course.domain.ilike(pattern),
        )
        .limit(5)
        .all()
    )

    from app.services.gemini_service import generate_json_with_brain

    ai_suggestions: List[dict] = []
    if not existing:
        parsed = generate_json_with_brain(
            prompt=(
                f"A learner searched for '{term}' on a universal learning platform. "
                "Suggest 4 specific, well-structured course/exam titles matching this search, "
                "and indicate whether each requires textbook RAG (`requires_rag`: true/false). "
                'Return JSON: {"suggestions": [{"title": "...", "domain": "...", "requires_rag": false, "summary": "..."}]}'
            )
        )
        if parsed and isinstance(parsed.get("suggestions"), list):
            ai_suggestions = parsed["suggestions"][:4]

    if not existing and not ai_suggestions:
        ai_suggestions = [
            {
                "title": term,
                "domain": term,
                "requires_rag": False,
                "summary": f"Generate a complete adaptive curriculum and roadmap for {term} with Gemini AI.",
            }
        ]

    return {
        "query": term,
        "existing_courses": [
            {
                "id": c.id,
                "title": c.title,
                "domain": c.domain,
                "requires_rag": c.requires_rag,
                "description": c.description,
            }
            for c in existing
        ],
        "dynamic_suggestions": ai_suggestions,
    }


@router.get("/{course_id}", response_model=CourseDetailSchema)
def get_course(
    course_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CourseDetailSchema:
    course = (
        db.query(Course)
        .filter(Course.id == course_id, Course.user_id == current_user.id)
        .first()
    )
    if not course:
        raise NotFoundError("Course")
    return CourseDetailSchema.model_validate(course)


@router.get("/topics/{topic_id}", response_model=TopicSchema)
def get_topic(
    topic_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicSchema:
    topic = (
        db.query(Topic)
        .join(Course, Topic.course_id == Course.id)
        .filter(Topic.id == topic_id, Course.user_id == current_user.id)
        .first()
    )
    if not topic:
        raise NotFoundError("Topic")
    return TopicSchema.model_validate(topic)


@router.post("", response_model=CourseDetailSchema, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CourseDetailSchema:
    base_slug = safe_slug(f"{payload.title}-{current_user.id[:8]}")
    slug = base_slug
    counter = 1
    while db.query(Course).filter(Course.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    course = Course(
        slug=slug,
        user_id=current_user.id,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        description=payload.description.strip(),
        difficulty=payload.difficulty,
        supported_languages=payload.supported_languages,
        estimated_hours=payload.estimated_hours,
        is_demo_data=False,
        is_published=True,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return CourseDetailSchema.model_validate(course)


@router.post("/dynamic", response_model=CourseDetailSchema, status_code=status.HTTP_201_CREATED)
def generate_dynamic_course(
    payload: DynamicCourseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CourseDetailSchema:
    course = create_dynamic_course(db, payload, user_id=current_user.id)
    return CourseDetailSchema.model_validate(course)


@router.delete("/{course_id}", response_model=MessageResponse)
def delete_course(
    course_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    course = (
        db.query(Course)
        .filter(Course.id == course_id, Course.user_id == current_user.id)
        .first()
    )
    if not course:
        raise NotFoundError("Course")

    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == current_user.id).first()
    if profile and profile.selected_course_id == course.id:
        profile.selected_course_id = None

    # Clean up quizzes created for this course so no orphaned quizzes remain
    for qz in db.query(Quiz).filter(Quiz.course_id == course.id, Quiz.user_id == current_user.id).all():
        db.delete(qz)

    db.delete(course)
    db.commit()
    return MessageResponse(message="Course and its associated modules were deleted.")
