"""End-to-end backend service integration tests (no live external APIs required)."""

from datetime import timedelta

from app.core.security import hash_password, verify_password
from app.models.assessment import Quiz
from app.models.roadmap import RoadmapTask
from app.models.user import User
from app.schemas.assessment import QuizAnswerItem, QuizSubmitRequest
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.profile import OnboardingRequest
from app.schemas.rag import RagAskRequest
from app.schemas.roadmap import RoadmapGenerateRequest, RoadmapTaskUpdateRequest
from app.services.adaptive_service import get_personalized_recommendations
from app.services.analytics_service import get_dashboard_analytics
from app.services.assessment_service import submit_quiz
from app.services.auth_service import login_user, register_user
from app.services.profile_service import save_onboarding
from app.services.rag_service import ask_rag_question
from app.services.roadmap_service import adapt_roadmap, generate_roadmap, update_roadmap_task
from app.utils.datetime_utils import today_utc


def test_password_hashing():
    pw = "SecurePass123!"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_full_end_to_end_learning_workflow(db_session):
    # 1. Register & login
    reg = register_user(
        db_session,
        RegisterRequest(
            full_name="Test Learner",
            email="e2e.learner@example.com",
            password="StrongPassword123",
            preferred_language="Telugu",
            education_level="Undergraduate",
        ),
    )
    assert reg.access_token
    assert reg.onboarding_completed is False

    login_res = login_user(
        db_session,
        LoginRequest(email="e2e.learner@example.com", password="StrongPassword123"),
    )
    assert login_res.user.email == "e2e.learner@example.com"
    user = db_session.query(User).filter(User.id == login_res.user.id).first()

    # 2. Dynamically create a course via mocked Gemini AI (Test A)
    from unittest.mock import patch

    from app.schemas.course import DynamicCourseRequest
    from app.services.course_service import create_dynamic_course

    def _mock_curriculum(title: str, requires_rag: bool = False):
        return {
            "course_title": title,
            "domain": title,
            "description": f"Complete structured curriculum for {title}.",
            "proficiency_level": "Beginner",
            "learning_objective": "Learn from scratch",
            "estimated_total_hours": 40,
            "requires_rag": requires_rag,
            "rag_category_reason": "Curriculum classification",
            "official_source_queries": [],
            "modules": [
                {
                    "module_title": f"{title} Module 1",
                    "description": "Foundations",
                    "order": 1,
                    "estimated_hours": 20,
                    "topics": [
                        {
                            "topic_title": f"{title} Core Concepts",
                            "description": "Core foundations",
                            "difficulty": "Beginner",
                            "estimated_hours": 10,
                            "prerequisites": [],
                            "subtopics": [{"subtopic_title": "Part 1", "description": "Intro", "estimated_minutes": 120, "learning_outcome": "Understand basics"}],
                            "practical_exercises": ["Exercise 1"],
                            "assessment_requirements": ["Quiz 1"],
                        },
                        {
                            "topic_title": f"{title} Algorithms & Models",
                            "description": "Core models",
                            "difficulty": "Intermediate",
                            "estimated_hours": 10,
                            "prerequisites": [f"{title} Core Concepts"],
                            "subtopics": [{"subtopic_title": "Part 2", "description": "Models", "estimated_minutes": 120, "learning_outcome": "Build models"}],
                            "practical_exercises": ["Exercise 2"],
                            "assessment_requirements": ["Quiz 2"],
                        },
                    ],
                },
                {
                    "module_title": f"{title} Module 2",
                    "description": "Applied mastery",
                    "order": 2,
                    "estimated_hours": 20,
                    "topics": [
                        {
                            "topic_title": f"{title} Applied Capstone",
                            "description": "Real project",
                            "difficulty": "Intermediate",
                            "estimated_hours": 20,
                            "prerequisites": [f"{title} Algorithms & Models"],
                            "subtopics": [{"subtopic_title": "Project", "description": "Build capstone", "estimated_minutes": 180, "learning_outcome": "Deploy"}],
                            "practical_exercises": ["Capstone"],
                            "assessment_requirements": ["Review"],
                        }
                    ],
                },
            ],
        }

    with (
        patch("app.services.course_service.llm_available", return_value=True),
        patch("app.services.course_service.generate_json_strict", return_value=_mock_curriculum("Machine Learning")),
    ):
        ml_course = create_dynamic_course(
            db_session,
            DynamicCourseRequest(
                title="Machine Learning",
                skill_level="Beginner",
                preferred_language="Telugu",
                learning_objective="Learn from scratch",
            ),
            user_id=user.id,
        )
    assert ml_course is not None
    assert "Machine Learning" in ml_course.title

    profile, feas_bad = save_onboarding(
        db_session,
        user,
        OnboardingRequest(
            selected_course_id=ml_course.id,
            skill_level="Beginner",
            preferred_language="Telugu",
            daily_study_minutes=30,
            target_completion_date=today_utc() + timedelta(days=2),
            learning_objective="Learn from scratch",
        ),
    )
    assert profile.onboarding_completed is True
    assert feas_bad.is_feasible is False

    # 3. Feasible roadmap generation
    roadmap = generate_roadmap(
        db_session,
        user,
        RoadmapGenerateRequest(
            course_id=ml_course.id,
            skill_level="Beginner",
            preferred_language="Telugu",
            daily_study_minutes=60,
            target_completion_date=today_utc() + timedelta(days=50),
        ),
    )
    assert roadmap.is_feasible is True
    assert len(roadmap.tasks) >= 3

    # Complete first task and verify adaptation NEVER deletes completed tasks
    first_task = roadmap.tasks[0]
    update_roadmap_task(db_session, user, first_task.id, RoadmapTaskUpdateRequest(status="completed"))

    # 4. Attempt quiz -> updates BKT mastery & runs adaptive loop
    quiz = db_session.query(Quiz).filter(Quiz.course_id == ml_course.id).first()
    assert quiz is not None
    submit_res = submit_quiz(
        db_session,
        user,
        quiz.id,
        QuizSubmitRequest(
            answers=[QuizAnswerItem(question_id=q.id, selected_option_index=q.correct_option_index) for q in quiz.questions],
            time_spent_seconds=90,
        ),
    )
    assert submit_res.score_percentage == 100.0
    assert submit_res.updated_mastery is not None
    assert len(submit_res.adaptive_actions) >= 1

    # 5. Personalized recommendations
    from app.models.resource import Resource

    db_session.add(
        Resource(
            course_id=ml_course.id,
            topic_id=ml_course.modules[0].topics[0].id,
            external_id="test-ml-te-1",
            source="youtube",
            resource_type="video",
            title="Machine Learning Foundations in Telugu",
            channel_name="Test Channel",
            description="Learn ML fundamentals in Telugu",
            url="https://www.youtube.com/watch?v=rfscVS0vtbw",
            language="Telugu",
            difficulty="Beginner",
            duration_seconds=900,
            tags=["ml", "telugu"],
        )
    )
    db_session.commit()

    recs = get_personalized_recommendations(db_session, user, top_k=5, persist=True)
    assert len(recs["items"]) > 0

    # 6. Roadmap adaptation preserves completed task
    adapted, _actions = adapt_roadmap(db_session, user, roadmap.id)
    reloaded_first = db_session.query(RoadmapTask).filter(RoadmapTask.id == first_task.id).first()
    assert reloaded_first.status == "completed"
    assert adapted.completion_percentage > 0

    # 7. Dashboard analytics reflect real database records
    dash = get_dashboard_analytics(db_session, user)
    assert dash.topics_completed >= 1
    assert dash.quizzes_taken >= 1
    assert dash.average_quiz_score == 100.0

    # 8. Seed a dynamic RAG document and verify grounded citations
    from app.models.rag import Document, DocumentChunk
    from app.rag.embeddings import get_embedding_service

    embedder = get_embedding_service()
    doc = Document(
        user_id=user.id,
        domain="Cell & Plant Biology",
        title="Photosynthesis Reference",
        source_name="Authorized Biology Textbook",
        chapter="Chapter 13",
        file_type="txt",
        total_pages=1,
        chunk_count=1,
        embedding_model=embedder.model_name,
        status="processed",
        is_shared=False,
    )
    db_session.add(doc)
    db_session.flush()
    chunk_txt = "C4 plants such as maize and sugarcane exhibit Kranz anatomy. PEP carboxylase fixes CO2 in mesophyll cells to minimize photorespiration."
    db_session.add(
        DocumentChunk(
            document_id=doc.id,
            chunk_index=0,
            chapter="Chapter 13",
            section="C4 Pathway",
            page_number=218,
            content=chunk_txt,
            token_count=24,
            embedding=embedder.embed_texts([chunk_txt])[0],
        )
    )
    db_session.commit()

    rag_res = ask_rag_question(
        db_session,
        user,
        RagAskRequest(
            question="How does the C4 pathway prevent photorespiration in sugarcane?",
            domain="Cell & Plant Biology",
            top_k=3,
            similarity_threshold=0.15,
        ),
    )
    assert rag_res.has_sufficient_evidence is True
    assert len(rag_res.citations) >= 1
    assert rag_res.citations[0].page_number == 218

    # 9. RAG refuses unrelated query when threshold is strict
    rag_refuse = ask_rag_question(
        db_session,
        user,
        RagAskRequest(
            question="Explain quantum chromodynamics quark confinement",
            domain="Cell & Plant Biology",
            top_k=3,
            similarity_threshold=0.75,
        ),
    )
    assert rag_refuse.has_sufficient_evidence is False
    assert rag_refuse.citations == []


def test_dynamic_course_rag_categorization_and_user_isolation(db_session):
    from unittest.mock import patch

    import pytest

    from app.core.exceptions import NotFoundError
    from app.models.roadmap import Roadmap
    from app.schemas.course import DynamicCourseRequest
    from app.services.course_service import create_dynamic_course
    from app.services.roadmap_service import delete_roadmap

    user_b_res = register_user(
        db_session,
        RegisterRequest(
            full_name="Second User",
            email="user.b@example.com",
            password="StrongPassword123",
            preferred_language="English",
        ),
    )
    user_b = db_session.query(User).filter(User.id == user_b_res.user.id).first()

    mock_dm = {
        "course_title": "Digital Marketing",
        "domain": "Marketing",
        "description": "Complete Digital Marketing curriculum.",
        "proficiency_level": "Beginner",
        "learning_objective": "Professional skill development",
        "estimated_total_hours": 30,
        "requires_rag": True,
        "rag_category_reason": "Includes marketing frameworks and platform policies.",
        "official_source_queries": [],
        "modules": [
            {
                "module_title": "SEO & Content",
                "description": "Search optimization",
                "order": 1,
                "estimated_hours": 15,
                "topics": [
                    {
                        "topic_title": "Keyword Research",
                        "description": "Search intent",
                        "difficulty": "Beginner",
                        "estimated_hours": 5,
                        "prerequisites": [],
                        "subtopics": [{"subtopic_title": "Intent", "description": "Types", "estimated_minutes": 60, "learning_outcome": "Map keywords"}],
                    }
                ],
            },
            {
                "module_title": "Paid Acquisition",
                "description": "Ads & Analytics",
                "order": 2,
                "estimated_hours": 15,
                "topics": [
                    {
                        "topic_title": "Conversion Tracking",
                        "description": "Attribution",
                        "difficulty": "Intermediate",
                        "estimated_hours": 5,
                        "prerequisites": ["Keyword Research"],
                        "subtopics": [{"subtopic_title": "Funnels", "description": "Metrics", "estimated_minutes": 60, "learning_outcome": "Track ROI"}],
                    }
                ],
            },
        ],
    }

    with (
        patch("app.services.course_service.llm_available", return_value=True),
        patch("app.services.course_service.generate_json_strict", return_value=mock_dm),
        patch("app.services.course_service._fetch_official_notes_from_internet", return_value=(None, None)),
    ):
        dm_course = create_dynamic_course(
            db_session,
            DynamicCourseRequest(
                title="Digital Marketing",
                skill_level="Beginner",
                preferred_language="English",
                learning_objective="Professional skill development",
            ),
            user_id=user_b.id,
        )
    assert dm_course.requires_rag is True
    assert dm_course.official_notes_status == "unavailable"

    rm_b = generate_roadmap(
        db_session,
        user_b,
        RoadmapGenerateRequest(
            course_id=dm_course.id,
            skill_level="Beginner",
            preferred_language="English",
            daily_study_minutes=60,
            target_completion_date=None,
        ),
    )
    assert rm_b.target_completion_date is None

    # Test G: User A cannot delete User B's roadmap
    user_a = db_session.query(User).filter(User.email == "e2e.learner@example.com").first()
    with pytest.raises(NotFoundError):
        delete_roadmap(db_session, user_a, rm_b.id)

    # Test C: User B can delete their own roadmap cleanly
    delete_roadmap(db_session, user_b, rm_b.id)
    assert db_session.query(Roadmap).filter(Roadmap.id == rm_b.id).first() is None
