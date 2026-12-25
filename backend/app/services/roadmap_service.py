"""Feasibility-aware, prerequisite-ordered Roadmap Generation, Scheduling, CRUD, and Adaptive Engine."""

import math
from datetime import date, timedelta
from typing import Dict, List

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.course import Course, CourseModule, Topic
from app.models.ml import TopicMastery
from app.models.notification import UserNotification
from app.models.resource import Resource
from app.models.roadmap import Roadmap, RoadmapTask, StudySession
from app.models.user import User
from app.schemas.course import DynamicCourseRequest
from app.schemas.roadmap import (
    RoadmapAdaptRequest,
    RoadmapGenerateRequest,
    RoadmapTaskUpdateRequest,
    RoadmapUpdateRequest,
    StudySessionCreateRequest,
)
from app.services.course_service import create_dynamic_course
from app.services.profile_service import compute_feasibility
from app.utils.datetime_utils import today_utc, utc_now


def _topological_sort_topics(topics: List[Topic]) -> List[Topic]:
    """Order topics respecting prerequisite dependencies and curriculum order_index."""
    by_id = {t.id: t for t in topics}
    visited: set[str] = set()
    result: List[Topic] = []

    def visit(topic: Topic) -> None:
        if topic.id in visited:
            return
        visited.add(topic.id)
        for pid in topic.prerequisite_topic_ids or []:
            if pid in by_id:
                visit(by_id[pid])
        result.append(topic)

    for topic in sorted(topics, key=lambda t: t.order_index):
        visit(topic)
    return result


def _pick_resource_ids(db: Session, topic_id: str, preferred_language: str) -> List[str]:
    resources = db.query(Resource).filter(Resource.topic_id == topic_id).all()
    if not resources:
        return []
    resources.sort(key=lambda r: 0 if r.language.lower() == preferred_language.lower() else 1)
    return [r.id for r in resources[:3]]


def _recompute_completion(roadmap: Roadmap) -> None:
    total = len(roadmap.tasks)
    if total == 0:
        roadmap.completion_percentage = 0.0
        return
    completed = sum(1 for t in roadmap.tasks if t.status == "completed")
    roadmap.completion_percentage = round((completed / total) * 100.0, 1)


def _advance_study_day(day: date, days_per_week: int) -> date:
    """Advance to next study day respecting weekly availability (e.g., 5 days/week skips Sat/Sun)."""
    next_day = day + timedelta(days=1)
    while next_day.weekday() >= max(1, min(days_per_week, 7)):
        next_day += timedelta(days=1)
    return next_day


def generate_roadmap(db: Session, user: User, payload: RoadmapGenerateRequest) -> Roadmap:
    if payload.course_id:
        course = (
            db.query(Course)
            .filter(Course.id == payload.course_id, Course.user_id == user.id)
            .first()
        )
        if not course:
            raise NotFoundError("Course")
    elif payload.course_title and payload.course_title.strip():
        course = create_dynamic_course(
            db,
            DynamicCourseRequest(
                title=payload.course_title.strip(),
                skill_level=payload.skill_level,
                preferred_language=payload.preferred_language,
                learning_objective=payload.learning_objective,
                goal_description=payload.goal_description,
                daily_study_minutes=payload.daily_study_minutes,
                days_per_week=payload.days_per_week,
                target_completion_date=payload.target_completion_date.isoformat() if payload.target_completion_date else None,
            ),
            user_id=user.id,
        )
    else:
        raise ValidationAppError("Either course_id or course_title is required to generate a roadmap.")

    topics = db.query(Topic).filter(Topic.course_id == course.id).all()
    if not topics:
        raise NotFoundError("Course topics")

    modules_by_id = {
        m.id: m.title for m in db.query(CourseModule).filter(CourseModule.course_id == course.id).all()
    }

    today = today_utc()
    if payload.target_completion_date:
        feasibility = compute_feasibility(
            db=db,
            course_id=course.id,
            daily_study_minutes=payload.daily_study_minutes,
            target_completion_date=payload.target_completion_date,
            skill_level=payload.skill_level,
        )
        is_feasible = feasibility.is_feasible
        feas_msg = feasibility.message
        suggested_daily = feasibility.suggested_daily_minutes
        est_date = feasibility.suggested_completion_date
    else:
        total_req = sum(t.estimated_minutes for t in topics)
        study_days_needed = max(1, math.ceil(total_req / max(15, payload.daily_study_minutes)))
        cal_days = math.ceil(study_days_needed * (7.0 / max(1, payload.days_per_week)))
        est_date = today + timedelta(days=cal_days)
        is_feasible = True
        feas_msg = f"Flexible open-ended schedule: ~{study_days_needed} study days ({round(total_req / 60, 1)} hrs total) at {payload.daily_study_minutes} min/day."
        suggested_daily = payload.daily_study_minutes

    ordered_topics = _topological_sort_topics(topics)
    mastery_map: Dict[str, TopicMastery] = {
        m.topic_id: m
        for m in db.query(TopicMastery)
        .filter(TopicMastery.user_id == user.id, TopicMastery.course_id == course.id)
        .all()
    }

    existing_completed_topic_ids: set[str] = set()
    roadmap: Roadmap | None = None

    if payload.preserve_existing_id:
        roadmap = (
            db.query(Roadmap)
            .filter(Roadmap.id == payload.preserve_existing_id, Roadmap.user_id == user.id)
            .first()
        )
        if roadmap:
            for t in roadmap.tasks:
                if t.status == "completed":
                    existing_completed_topic_ids.add(t.topic_id)
            for t in list(roadmap.tasks):
                if t.status != "completed":
                    db.delete(t)
            db.flush()

    if roadmap is None:
        roadmap = Roadmap(
            user_id=user.id,
            course_id=course.id,
            title=f"{course.title} Roadmap",
            status="active",
            skill_level=payload.skill_level,
            preferred_language=payload.preferred_language,
            daily_study_minutes=payload.daily_study_minutes,
            days_per_week=payload.days_per_week,
            learning_objective=payload.learning_objective,
            goal_description=payload.goal_description,
            start_date=today,
            target_completion_date=payload.target_completion_date,
            estimated_completion_date=est_date,
            is_feasible=is_feasible,
            feasibility_message=feas_msg,
            suggested_daily_minutes=suggested_daily,
            completion_percentage=0.0,
            adaptation_notes=[],
        )
        db.add(roadmap)
        db.flush()
    else:
        roadmap.skill_level = payload.skill_level
        roadmap.preferred_language = payload.preferred_language
        roadmap.daily_study_minutes = payload.daily_study_minutes
        roadmap.days_per_week = payload.days_per_week
        roadmap.learning_objective = payload.learning_objective
        roadmap.goal_description = payload.goal_description
        roadmap.target_completion_date = payload.target_completion_date
        roadmap.is_feasible = is_feasible
        roadmap.feasibility_message = feas_msg
        roadmap.suggested_daily_minutes = suggested_daily

    # Deterministic scheduling across study days respecting daily_study_minutes and days_per_week
    daily_cap = max(15, payload.daily_study_minutes)
    current_day = today
    while current_day.weekday() >= max(1, min(payload.days_per_week, 7)):
        current_day += timedelta(days=1)
    day_used = 0
    order_idx = len(existing_completed_topic_ids)
    multiplier = {"Complete Beginner": 1.15, "Beginner": 1.0, "Intermediate": 0.85, "Advanced": 0.70}.get(payload.skill_level, 1.0)

    for idx_topic, topic in enumerate(ordered_topics):
        if topic.id in existing_completed_topic_ids:
            continue

        mastery_rec = mastery_map.get(topic.id)
        est_mins = max(25, int(math.ceil(topic.estimated_minutes * multiplier)))
        priority = 2
        task_type = "Learn"
        reason = None

        if mastery_rec:
            if mastery_rec.status == "weak":
                est_mins = int(math.ceil(est_mins * 1.25))
                priority = 1
                task_type = "Practice"
                reason = f"Extra practice allocated because mastery is {int(mastery_rec.mastery_probability * 100)}%."
            elif mastery_rec.status == "mastered":
                est_mins = max(20, int(math.ceil(est_mins * 0.6)))
                priority = 3
                task_type = "Revision"
                reason = f"Condensed review because mastery is already {int(mastery_rec.mastery_probability * 100)}%."

        subtopic_names = [s.title for s in (topic.subtopics or [])[:3]]
        sub_label = ", ".join(subtopic_names) if subtopic_names else None

        if day_used > 0 and day_used + est_mins > daily_cap:
            current_day = _advance_study_day(current_day, payload.days_per_week)
            day_used = 0

        res_ids = _pick_resource_ids(db, topic.id, payload.preferred_language)
        db.add(
            RoadmapTask(
                roadmap_id=roadmap.id,
                topic_id=topic.id,
                module_title=modules_by_id.get(topic.module_id),
                subtopic_title=sub_label,
                title=topic.title,
                description=topic.description,
                task_type=task_type,
                estimated_minutes=est_mins,
                difficulty=topic.difficulty,
                prerequisite_topic_ids=topic.prerequisite_topic_ids or [],
                recommended_resource_ids=res_ids,
                status="pending",
                priority=priority,
                scheduled_date=current_day,
                order_index=order_idx,
                adaptation_reason=reason,
            )
        )
        day_used += est_mins
        order_idx += 1

        if day_used >= daily_cap:
            current_day = _advance_study_day(current_day, payload.days_per_week)
            day_used = 0

        # Allocate periodic Revision & Assessment checkpoints every 4 topics
        if (idx_topic + 1) % 4 == 0:
            rev_mins = min(daily_cap, 45)
            if day_used > 0 and day_used + rev_mins > daily_cap:
                current_day = _advance_study_day(current_day, payload.days_per_week)
                day_used = 0
            db.add(
                RoadmapTask(
                    roadmap_id=roadmap.id,
                    topic_id=topic.id,
                    module_title=modules_by_id.get(topic.module_id),
                    subtopic_title="Checkpoint & Spaced Recall",
                    title=f"Assessment & Revision: {topic.title}",
                    description=f"Consolidate recent concepts and complete a checkpoint quiz covering {topic.title}.",
                    task_type="Assessment",
                    estimated_minutes=rev_mins,
                    difficulty=topic.difficulty,
                    prerequisite_topic_ids=[topic.id],
                    recommended_resource_ids=[],
                    status="pending",
                    priority=2,
                    scheduled_date=current_day,
                    order_index=order_idx,
                    adaptation_reason="Scheduled periodic assessment & spaced repetition.",
                )
            )
            day_used += rev_mins
            order_idx += 1
            if day_used >= daily_cap:
                current_day = _advance_study_day(current_day, payload.days_per_week)
                day_used = 0

    db.flush()
    db.refresh(roadmap)
    roadmap.estimated_completion_date = max(
        [t.scheduled_date for t in roadmap.tasks], default=est_date
    )
    _recompute_completion(roadmap)

    if not is_feasible:
        db.add(
            UserNotification(
                user_id=user.id,
                title="Schedule Feasibility Notice",
                message=feas_msg,
                category="warning",
                action_url="/roadmap",
            )
        )

    db.commit()
    db.refresh(roadmap)
    return roadmap


def update_roadmap_metadata(
    db: Session, user: User, roadmap_id: str, payload: RoadmapUpdateRequest
) -> Roadmap:
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == user.id)
        .first()
    )
    if not roadmap:
        raise NotFoundError("Roadmap")

    if payload.title is not None:
        roadmap.title = payload.title.strip()
    if payload.status is not None:
        roadmap.status = payload.status
    if payload.daily_study_minutes is not None:
        roadmap.daily_study_minutes = payload.daily_study_minutes
    if payload.days_per_week is not None:
        roadmap.days_per_week = payload.days_per_week
    if payload.target_completion_date is not None:
        roadmap.target_completion_date = payload.target_completion_date

    db.commit()
    db.refresh(roadmap)
    return roadmap


def delete_roadmap(db: Session, user: User, roadmap_id: str) -> None:
    """Ownership-verified deletion of a roadmap and its scheduled tasks (preserving notes/quizzes/profile)."""
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == user.id)
        .first()
    )
    if not roadmap:
        raise NotFoundError("Roadmap")
    db.delete(roadmap)
    db.commit()


def update_roadmap_task(
    db: Session, user: User, task_id: str, payload: RoadmapTaskUpdateRequest
) -> RoadmapTask:
    task = (
        db.query(RoadmapTask)
        .join(Roadmap, RoadmapTask.roadmap_id == Roadmap.id)
        .filter(RoadmapTask.id == task_id, Roadmap.user_id == user.id)
        .first()
    )
    if not task:
        raise NotFoundError("Roadmap task")

    if payload.status is not None:
        task.status = payload.status
        task.completed_at = utc_now() if payload.status == "completed" else None
    if payload.scheduled_date is not None:
        task.scheduled_date = payload.scheduled_date
    if payload.priority is not None:
        task.priority = payload.priority

    roadmap = db.query(Roadmap).filter(Roadmap.id == task.roadmap_id).first()
    if roadmap:
        _recompute_completion(roadmap)
    db.commit()
    db.refresh(task)
    return task


def adapt_roadmap(
    db: Session, user: User, roadmap_id: str, payload: RoadmapAdaptRequest | None = None
) -> tuple[Roadmap, List[str]]:
    """Run adaptive scheduling rules while strictly preserving completed tasks."""
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == user.id)
        .first()
    )
    if not roadmap:
        raise NotFoundError("Roadmap")

    if payload and payload.daily_study_minutes:
        roadmap.daily_study_minutes = payload.daily_study_minutes
    if payload and payload.days_per_week:
        roadmap.days_per_week = payload.days_per_week
    if payload and payload.target_completion_date:
        roadmap.target_completion_date = payload.target_completion_date

    today = today_utc()
    actions: List[str] = []
    mastery_map = {
        m.topic_id: m
        for m in db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    }

    unfinished = [t for t in roadmap.tasks if t.status != "completed"]
    overdue_tasks = [t for t in unfinished if t.scheduled_date < today]
    if overdue_tasks:
        actions.append(f"Rescheduled {len(overdue_tasks)} missed/overdue task(s) starting from today.")

    def sort_key(t: RoadmapTask):
        m = mastery_map.get(t.topic_id)
        weak_boost = 0 if (m and m.status == "weak") else (1 if (m and m.status == "developing") else 2)
        return (weak_boost, t.order_index)

    unfinished.sort(key=sort_key)

    daily_cap = max(15, roadmap.daily_study_minutes)
    current_day = today
    while current_day.weekday() >= max(1, min(roadmap.days_per_week, 7)):
        current_day += timedelta(days=1)
    day_used = 0
    for task in unfinished:
        m = mastery_map.get(task.topic_id)
        if m and m.status == "weak":
            if task.task_type != "Practice":
                task.estimated_minutes = min(180, int(math.ceil(task.estimated_minutes * 1.2)))
                task.task_type = "Practice"
            task.priority = 1
            task.adaptation_reason = f"High priority practice (mastery {int(m.mastery_probability * 100)}%)."
            actions.append(f"Increased practice focus on '{task.title}'.")
        elif m and m.status == "mastered":
            task.estimated_minutes = max(15, int(math.ceil(task.estimated_minutes * 0.75)))
            task.priority = 3
            task.task_type = "Revision"
            task.adaptation_reason = f"Condensed review (mastery {int(m.mastery_probability * 100)}%)."

        if day_used > 0 and day_used + task.estimated_minutes > daily_cap:
            current_day = _advance_study_day(current_day, roadmap.days_per_week)
            day_used = 0

        if task.scheduled_date < today or task.status == "overdue":
            task.status = "pending"
        task.scheduled_date = current_day
        day_used += task.estimated_minutes
        if day_used >= daily_cap:
            current_day = _advance_study_day(current_day, roadmap.days_per_week)
            day_used = 0

    roadmap.estimated_completion_date = max(
        [t.scheduled_date for t in unfinished], default=today
    )
    remaining_minutes = sum(t.estimated_minutes for t in unfinished)
    if roadmap.target_completion_date:
        days_left = max(1, (roadmap.target_completion_date - today).days)
        available = days_left * daily_cap
        roadmap.is_feasible = roadmap.target_completion_date > today and available >= remaining_minutes
        roadmap.suggested_daily_minutes = max(15, int(math.ceil(remaining_minutes / days_left)))
        if not roadmap.is_feasible:
            roadmap.feasibility_message = (
                f"Remaining workload (~{remaining_minutes} min) exceeds {available} min before "
                f"{roadmap.target_completion_date}. Consider {roadmap.suggested_daily_minutes} min/day."
            )
            actions.append("Updated feasibility warning based on remaining tasks.")
        else:
            roadmap.feasibility_message = f"Adapted plan is on track to finish by {roadmap.estimated_completion_date}."
    else:
        roadmap.is_feasible = True
        roadmap.feasibility_message = f"Flexible schedule updated; estimated completion {roadmap.estimated_completion_date}."

    roadmap.last_adapted_at = utc_now()
    note_entry = f"[{today.isoformat()}] {payload.reason if payload and payload.reason else 'Adaptive schedule refresh'} — {len(unfinished)} unfinished task(s) updated."
    roadmap.adaptation_notes = (list(roadmap.adaptation_notes or []) + [note_entry])[-15:]
    _recompute_completion(roadmap)

    db.commit()
    db.refresh(roadmap)
    return roadmap, actions


def log_study_session(db: Session, user: User, payload: StudySessionCreateRequest) -> StudySession:
    now = utc_now()
    session = StudySession(
        user_id=user.id,
        course_id=payload.course_id,
        topic_id=payload.topic_id,
        roadmap_task_id=payload.roadmap_task_id,
        duration_minutes=payload.duration_minutes,
        started_at=now - timedelta(minutes=payload.duration_minutes),
        ended_at=now,
        notes=payload.notes,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session
