"""Learning Analytics Dashboard service computed directly from database records."""

from datetime import timedelta
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.assessment import Quiz, QuizAttempt
from app.models.course import Topic
from app.models.ml import (
    CompletionRiskPrediction,
    PerformancePrediction,
    TopicMastery,
)
from app.models.roadmap import Roadmap, RoadmapTask, StudySession
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsDashboardResponse,
    DailyActivityPoint,
    ProgressAnalyticsResponse,
)
from app.utils.datetime_utils import ensure_utc, today_utc, utc_now


def get_dashboard_analytics(db: Session, user: User) -> AnalyticsDashboardResponse:
    today = today_utc()
    week_ago = utc_now() - timedelta(days=7)

    roadmaps = db.query(Roadmap).filter(Roadmap.user_id == user.id).order_by(Roadmap.created_at.desc()).all()
    active_roadmap = roadmaps[0] if roadmaps else None

    completed = pending = overdue = 0
    upcoming_tasks: List[Dict] = []
    if active_roadmap:
        tasks = db.query(RoadmapTask).filter(RoadmapTask.roadmap_id == active_roadmap.id).all()
        for t in tasks:
            if t.status == "completed":
                completed += 1
            elif t.scheduled_date < today:
                overdue += 1
            else:
                pending += 1
        unfinished = sorted([t for t in tasks if t.status != "completed"], key=lambda x: (x.scheduled_date, x.priority))
        upcoming_tasks = [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "title": t.title,
                "task_type": t.task_type,
                "scheduled_date": t.scheduled_date.isoformat(),
                "estimated_minutes": t.estimated_minutes,
                "status": "overdue" if t.scheduled_date < today else t.status,
                "priority": t.priority,
            }
            for t in unfinished[:6]
        ]

    total_tasks = completed + pending + overdue
    completion_pct = round((completed / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0

    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).all()
    total_study_mins = sum(s.duration_minutes for s in sessions)
    weekly_study_mins = sum(
        s.duration_minutes
        for s in sessions
        if s.started_at and ensure_utc(s.started_at) >= week_ago
    )

    daily_map: Dict[str, Dict[str, int]] = {}
    for offset in range(6, -1, -1):
        d = (today - timedelta(days=offset)).isoformat()
        daily_map[d] = {"minutes": 0, "sessions": 0}
    for s in sessions:
        if not s.started_at:
            continue
        d_str = ensure_utc(s.started_at).date().isoformat()
        if d_str in daily_map:
            daily_map[d_str]["minutes"] += s.duration_minutes
            daily_map[d_str]["sessions"] += 1

    daily_activity = [
        DailyActivityPoint(date=d, minutes=v["minutes"], sessions=v["sessions"])
        for d, v in daily_map.items()
    ]
    active_days = sum(1 for v in daily_map.values() if v["minutes"] > 0)
    consistency_pct = round((active_days / 7.0) * 100.0, 1)

    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.submitted_at.desc())
        .all()
    )
    avg_quiz = round(sum(a.score_percentage for a in attempts) / len(attempts), 1) if attempts else None

    masteries = db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    topic_titles = {t.id: t.title for t in db.query(Topic).all()}
    topic_mastery_list = [
        {
            "topic_id": m.topic_id,
            "topic_title": topic_titles.get(m.topic_id, "Topic"),
            "mastery_pct": round(m.mastery_probability * 100.0, 1),
            "status": m.status,
            "attempts": m.attempt_count,
        }
        for m in sorted(masteries, key=lambda x: x.mastery_probability)
    ]
    weak_topics = [tm for tm in topic_mastery_list if tm["status"] == "weak"]

    latest_pred = (
        db.query(PerformancePrediction)
        .filter(PerformancePrediction.user_id == user.id)
        .order_by(PerformancePrediction.created_at.desc())
        .first()
    )
    latest_risk = (
        db.query(CompletionRiskPrediction)
        .filter(CompletionRiskPrediction.user_id == user.id)
        .order_by(CompletionRiskPrediction.created_at.desc())
        .first()
    )

    recent_activity: List[Dict] = []
    quiz_map = {q.id: q.title for q in db.query(Quiz).all()}
    for a in attempts[:4]:
        recent_activity.append(
            {
                "type": "quiz",
                "title": f"Completed {quiz_map.get(a.quiz_id, 'Quiz')}",
                "detail": f"Score: {a.score_percentage}%",
                "timestamp": a.submitted_at.isoformat(),
            }
        )
    for s in sorted(sessions, key=lambda x: x.started_at, reverse=True)[:4]:
        recent_activity.append(
            {
                "type": "study",
                "title": "Logged study session",
                "detail": f"{s.duration_minutes} min",
                "timestamp": s.started_at.isoformat(),
            }
        )
    recent_activity.sort(key=lambda x: x["timestamp"], reverse=True)
    recent_activity = recent_activity[:6]

    if not active_roadmap:
        next_action = "Complete onboarding to generate your personalized study roadmap."
    elif weak_topics:
        next_action = f"Revise weak topic '{weak_topics[0]['topic_title']}' ({weak_topics[0]['mastery_pct']}% mastery) and attempt a practice quiz."
    elif overdue > 0:
        next_action = f"Adapt your roadmap to reschedule {overdue} overdue task(s) across the coming days."
    elif upcoming_tasks:
        next_action = f"Continue with '{upcoming_tasks[0]['title']}' scheduled for {upcoming_tasks[0]['scheduled_date']}."
    else:
        next_action = "Take an assessment to benchmark your knowledge and unlock adaptive insights."

    return AnalyticsDashboardResponse(
        overall_completion_pct=completion_pct,
        topics_completed=completed,
        topics_pending=pending,
        topics_overdue=overdue,
        total_study_minutes=total_study_mins,
        weekly_study_minutes=weekly_study_mins,
        average_quiz_score=avg_quiz,
        quizzes_taken=len(attempts),
        learning_consistency_pct=consistency_pct,
        predicted_score=latest_pred.predicted_score if latest_pred else None,
        prediction_available=latest_pred is not None,
        completion_risk_level=latest_risk.risk_level if latest_risk else None,
        completion_risk_probability=latest_risk.risk_probability if latest_risk else None,
        weak_topics=weak_topics,
        topic_mastery=topic_mastery_list,
        upcoming_tasks=upcoming_tasks,
        recent_activity=recent_activity,
        daily_activity=daily_activity,
        recommended_next_action=next_action,
        has_demo_data=bool(latest_pred and latest_pred.is_demo_prediction),
    )


def get_progress_analytics(db: Session, user: User) -> ProgressAnalyticsResponse:
    roadmaps = db.query(Roadmap).filter(Roadmap.user_id == user.id).all()
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.submitted_at.asc())
        .all()
    )
    quiz_map = {q.id: q.title for q in db.query(Quiz).all()}
    masteries = db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()

    breakdown = {"mastered": 0, "developing": 0, "weak": 0}
    for m in masteries:
        breakdown[m.status] = breakdown.get(m.status, 0) + 1

    return ProgressAnalyticsResponse(
        roadmaps=[
            {
                "id": r.id,
                "title": r.title,
                "completion_percentage": r.completion_percentage,
                "target_completion_date": r.target_completion_date.isoformat(),
                "is_feasible": r.is_feasible,
            }
            for r in roadmaps
        ],
        quiz_trend=[
            {
                "date": a.submitted_at.date().isoformat(),
                "quiz": quiz_map.get(a.quiz_id, "Quiz"),
                "score": a.score_percentage,
            }
            for a in attempts
        ],
        mastery_breakdown=breakdown,
    )
