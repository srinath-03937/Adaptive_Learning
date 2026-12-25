"""Adaptive Intelligence Service tying all 4 ML components + roadmap adaptation together."""

import json
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ml.completion_risk.model import CompletionRiskClassifier
from app.ml.knowledge_tracing.bkt import (
    BKTParams,
    bkt_params_from_dict,
    classify_mastery_status,
    update_mastery,
)
from app.ml.performance_prediction.features import difficulty_to_numeric
from app.ml.performance_prediction.model import PerformancePredictor
from app.ml.resource_recommendation.recommender import HybridResourceRecommender
from app.models.assessment import QuizAttempt
from app.models.course import Course, Topic
from app.models.lecture import Flashcard
from app.models.ml import (
    CompletionRiskPrediction,
    PerformancePrediction,
    RecommendationResult,
    TopicMastery,
)
from app.models.notification import UserNotification
from app.models.resource import Resource, ResourceInteraction
from app.models.roadmap import Roadmap, RoadmapTask, StudySession
from app.models.user import LearnerProfile, User
from app.services.roadmap_service import adapt_roadmap
from app.utils.datetime_utils import ensure_utc, today_utc, utc_now


def _load_bkt_params() -> tuple[BKTParams, str]:
    settings = get_settings()
    meta_path = Path(settings.ML_ARTIFACTS_DIR) / "bkt_model.json"
    if meta_path.exists():
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return bkt_params_from_dict(data.get("params", {})), data.get("version", "bkt-v1")
    return BKTParams(), "bkt-default-prior"


def update_topic_mastery_from_responses(
    db: Session,
    user: User,
    topic_id: str,
    responses: List[tuple[bool, float]],
) -> TopicMastery:
    """Update latent BKT topic mastery sequentially from quiz question responses."""
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    params, version = _load_bkt_params()

    rec = (
        db.query(TopicMastery)
        .filter(TopicMastery.user_id == user.id, TopicMastery.topic_id == topic_id)
        .first()
    )
    if not rec:
        rec = TopicMastery(
            user_id=user.id,
            topic_id=topic_id,
            course_id=topic.course_id if topic else None,
            mastery_probability=params.p_init,
            p_init=params.p_init,
            p_learn=params.p_learn,
            p_guess=params.p_guess,
            p_slip=params.p_slip,
            model_version=version,
        )
        db.add(rec)
        db.flush()

    mastery = rec.mastery_probability
    for is_correct, difficulty in responses:
        mastery = update_mastery(mastery, is_correct, params, difficulty)
        rec.attempt_count += 1
        if is_correct:
            rec.correct_count += 1

    rec.mastery_probability = mastery
    status_label, priority = classify_mastery_status(mastery)
    rec.status = status_label
    rec.revision_priority = priority
    rec.model_version = version
    db.flush()
    return rec


def get_performance_prediction(db: Session, user: User, persist: bool = True) -> Dict[str, Any]:
    settings = get_settings()
    predictor = PerformancePredictor(settings.ML_ARTIFACTS_DIR)
    if not predictor.is_available:
        return {
            "available": False,
            "status_message": "Performance prediction model is not trained yet. Run `python scripts/train_demo_models.py` or train on real educational data.",
            "predicted_score": None,
            "confidence_low": None,
            "confidence_high": None,
            "feature_importance": {},
            "improvement_areas": [],
            "model_version": None,
            "is_demo_prediction": False,
            "model_metrics": {},
        }

    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.submitted_at.desc())
        .limit(20)
        .all()
    )
    if not attempts:
        return {
            "available": False,
            "status_message": "Complete at least one quiz so performance prediction can run on your actual assessment and study history.",
            "predicted_score": None,
            "confidence_low": None,
            "confidence_high": None,
            "feature_importance": {},
            "improvement_areas": [],
            "model_version": None,
            "is_demo_prediction": False,
            "model_metrics": {},
        }

    masteries = db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()

    week_ago = utc_now() - timedelta(days=7)
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).all()
    recent_sessions = [s for s in sessions if ensure_utc(s.started_at) and ensure_utc(s.started_at) >= week_ago]
    study_mins_7d = sum(s.duration_minutes for s in recent_sessions)
    active_days_7d = len({ensure_utc(s.started_at).date() for s in recent_sessions if s.started_at})

    revisions = db.query(Flashcard).filter(Flashcard.user_id == user.id, Flashcard.review_count > 0).count()
    prev_avg = sum(a.score_percentage for a in attempts) / len(attempts) if attempts else 55.0
    recent_score = attempts[0].score_percentage if attempts else prev_avg
    avg_mastery = sum(m.mastery_probability for m in masteries) / len(masteries) if masteries else 0.35
    total_q = sum(a.total_questions for a in attempts)
    total_c = sum(a.correct_count for a in attempts)
    accuracy = (total_c / total_q) if total_q else avg_mastery

    features = {
        "prev_avg_score": round(prev_avg, 2),
        "recent_score": round(recent_score, 2),
        "topic_mastery": round(avg_mastery, 3),
        "accuracy_rate": round(accuracy, 3),
        "attempt_count": len(attempts),
        "study_minutes_7d": study_mins_7d,
        "revision_count": revisions,
        "consistency_score": round(min(1.0, active_days_7d / 5.0), 2),
        "topic_difficulty_num": difficulty_to_numeric(profile.skill_level if profile else "Beginner"),
    }

    result = predictor.predict(features)
    if result and persist:
        db.add(
            PerformancePrediction(
                user_id=user.id,
                course_id=profile.selected_course_id if profile else None,
                predicted_score=result["predicted_score"],
                confidence_low=result["confidence_low"],
                confidence_high=result["confidence_high"],
                feature_importance=result["feature_importance"],
                improvement_areas=result["improvement_areas"],
                input_features=features,
                model_version=result["model_version"],
                is_demo_prediction=result["is_demo_prediction"],
            )
        )
        db.commit()

    return {
        "available": True,
        "status_message": (
            "Demo-trained XGBoost prediction (for development demonstration)"
            if result["is_demo_prediction"]
            else "XGBoost prediction generated from trained model"
        ),
        **result,
    }


def get_completion_risk(db: Session, user: User, persist: bool = True) -> Dict[str, Any]:
    settings = get_settings()
    clf = CompletionRiskClassifier(settings.ML_ARTIFACTS_DIR)
    if not clf.is_available:
        return {
            "available": False,
            "status_message": "Completion-risk classifier is not trained yet. Run `python scripts/train_demo_models.py` or train on OULAD/platform data.",
            "risk_probability": None,
            "risk_level": None,
            "contributing_factors": [],
            "corrective_actions": [],
            "model_version": None,
            "is_demo_prediction": False,
            "model_metrics": {},
        }

    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user.id, Roadmap.status == "active")
        .order_by(Roadmap.created_at.desc())
        .first()
    )
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).order_by(StudySession.started_at.desc()).all()
    latest_attempt = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.submitted_at.desc())
        .first()
    )

    if not roadmap and not sessions and not latest_attempt:
        return {
            "available": False,
            "status_message": "Create a learning roadmap or log study/quiz activity to calculate your personalized completion risk.",
            "risk_probability": None,
            "risk_level": None,
            "contributing_factors": [],
            "corrective_actions": [],
            "model_version": None,
            "is_demo_prediction": False,
            "model_metrics": {},
        }

    today = today_utc()

    if roadmap:
        tasks = db.query(RoadmapTask).filter(RoadmapTask.roadmap_id == roadmap.id).all()
        unfinished = [t for t in tasks if t.status != "completed"]
        missed = sum(1 for t in unfinished if t.scheduled_date < today)
        remaining_days = max(1, (roadmap.target_completion_date - today).days) if roadmap.target_completion_date else 30
        avg_mins = (
            sum(t.estimated_minutes for t in unfinished) / len(unfinished) if unfinished else 45.0
        )
        completion_pct = roadmap.completion_percentage
        daily_mins = roadmap.daily_study_minutes
        remaining_topics = len(unfinished)
    else:
        missed, remaining_days, avg_mins, completion_pct, remaining_topics = 0, 30, 60.0, 0.0, 0
        daily_mins = profile.daily_study_minutes if profile else 60

    if sessions and sessions[0].started_at:
        inactivity_days = max(0, (utc_now() - ensure_utc(sessions[0].started_at)).days)
    else:
        inactivity_days = 0

    week_ago = utc_now() - timedelta(days=7)
    sessions_7d = [s for s in sessions if ensure_utc(s.started_at) and ensure_utc(s.started_at) >= week_ago]
    consistency = min(1.0, len({ensure_utc(s.started_at).date() for s in sessions_7d}) / 5.0)
    recent_score = latest_attempt.score_percentage if latest_attempt else 50.0

    features = {
        "missed_sessions": missed,
        "inactivity_days": inactivity_days,
        "completion_pct": completion_pct,
        "recent_quiz_score": recent_score,
        "study_consistency": round(consistency, 2),
        "daily_available_minutes": daily_mins,
        "remaining_topics": remaining_topics,
        "remaining_days": remaining_days,
        "avg_minutes_per_topic": round(avg_mins, 1),
        "sessions_last_7d": len(sessions_7d),
    }

    result = clf.predict(features)
    if result and persist:
        db.add(
            CompletionRiskPrediction(
                user_id=user.id,
                roadmap_id=roadmap.id if roadmap else None,
                risk_probability=result["risk_probability"],
                risk_level=result["risk_level"],
                contributing_factors=result["contributing_factors"],
                corrective_actions=result["corrective_actions"],
                input_features=features,
                model_version=result["model_version"],
                is_demo_prediction=result["is_demo_prediction"],
            )
        )
        db.commit()

    return {
        "available": True,
        "status_message": (
            "Demo-trained completion-risk estimate (supportive guidance)"
            if result["is_demo_prediction"]
            else "Completion-risk estimate from trained model"
        ),
        **result,
    }


def get_personalized_recommendations(
    db: Session, user: User, top_k: int = 8, persist: bool = True
) -> Dict[str, Any]:
    settings = get_settings()
    recommender = HybridResourceRecommender(settings.ML_ARTIFACTS_DIR)
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    course = (
        db.query(Course).filter(Course.id == profile.selected_course_id).first()
        if (profile and profile.selected_course_id)
        else db.query(Course).first()
    )

    weak_masteries = (
        db.query(TopicMastery)
        .filter(TopicMastery.user_id == user.id, TopicMastery.status == "weak")
        .all()
    )
    weak_topic_ids = {m.topic_id for m in weak_masteries}
    weak_titles = [
        t.title
        for t in db.query(Topic).filter(Topic.id.in_(weak_topic_ids)).all()
    ] if weak_topic_ids else []

    resources_orm = db.query(Resource).all()
    resources_dicts = [
        {
            "id": r.id,
            "course_id": r.course_id,
            "topic_id": r.topic_id,
            "title": r.title,
            "channel_name": r.channel_name,
            "description": r.description,
            "url": r.url,
            "thumbnail_url": r.thumbnail_url,
            "language": r.language,
            "difficulty": r.difficulty,
            "duration_seconds": r.duration_seconds,
            "resource_type": r.resource_type,
            "tags": r.tags or [],
            "is_demo_data": r.is_demo_data,
        }
        for r in resources_orm
    ]

    user_interactions = db.query(ResourceInteraction).filter(ResourceInteraction.user_id == user.id).all()
    interaction_stats: Dict[str, Dict[str, float]] = {}
    for ui in user_interactions:
        st = interaction_stats.setdefault(ui.resource_id, {"completed": 0.0, "rating": 3.0})
        if ui.completed:
            st["completed"] = 1.0
        if ui.feedback_rating:
            st["rating"] = float(ui.feedback_rating)

    # Lightweight collaborative signal from other users' positive ratings/completions
    other_interactions = (
        db.query(ResourceInteraction)
        .filter(ResourceInteraction.user_id != user.id)
        .all()
    )
    collab_acc: Dict[str, List[float]] = {}
    for oi in other_interactions:
        score = 1.0 if oi.completed else ((oi.feedback_rating or 3) / 5.0)
        collab_acc.setdefault(oi.resource_id, []).append(score)
    collab_scores = {rid: sum(vals) / len(vals) for rid, vals in collab_acc.items()}

    learner_dict = {
        "course_id": course.id if course else None,
        "course_title": course.title if course else "",
        "skill_level": profile.skill_level if profile else "Beginner",
        "preferred_language": profile.preferred_language if profile else user.preferred_language,
        "daily_study_minutes": profile.daily_study_minutes if profile else 60,
        "learning_objective": profile.learning_objective if profile else "Skill development",
        "weak_topic_titles": weak_titles,
    }

    output = recommender.recommend(
        learner_profile=learner_dict,
        resources=resources_dicts,
        weak_topic_ids=weak_topic_ids,
        interaction_stats=interaction_stats,
        collaborative_scores=collab_scores,
        top_k=top_k,
    )

    if persist and output["items"]:
        db.query(RecommendationResult).filter(RecommendationResult.user_id == user.id).delete()
        for item in output["items"]:
            res = item["resource"]
            db.add(
                RecommendationResult(
                    user_id=user.id,
                    resource_id=res["id"],
                    topic_id=res.get("topic_id"),
                    rank_position=item["rank"],
                    score=item["score"],
                    strategy=item["strategy"],
                    explanations=item["explanations"],
                    model_version=output["model_version"],
                )
            )
        db.commit()

    return output


def run_adaptive_feedback_loop(db: Session, user: User, topic_id: str | None = None) -> List[str]:
    """Execute end-to-end adaptive loop after quiz submission:
    BKT mastery -> Performance prediction -> Recommendations -> Completion risk -> Roadmap update.
    """
    notes: List[str] = []

    perf = get_performance_prediction(db, user, persist=True)
    if perf["available"]:
        notes.append(f"Updated predicted assessment score: {perf['predicted_score']}%.")

    rec = get_personalized_recommendations(db, user, top_k=6, persist=True)
    if rec["items"]:
        notes.append(f"Refreshed {len(rec['items'])} personalized resource recommendations.")

    risk = get_completion_risk(db, user, persist=True)
    if risk["available"]:
        notes.append(f"Estimated completion risk: {risk['risk_level']} ({int(risk['risk_probability'] * 100)}%).")
        if risk["risk_level"] == "high":
            db.add(
                UserNotification(
                    user_id=user.id,
                    title="High Deadline Risk Detected",
                    message=(
                        "Your active roadmap pace may fall behind the target date. "
                        "We've adjusted task priorities—review your roadmap to stay comfortably on track."
                    ),
                    category="risk",
                    action_url="/roadmap",
                )
            )

    active_roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user.id, Roadmap.status == "active")
        .order_by(Roadmap.created_at.desc())
        .first()
    )
    if active_roadmap:
        _, adapt_notes = adapt_roadmap(db, user, active_roadmap.id)
        notes.extend(adapt_notes[:2])

    return notes
