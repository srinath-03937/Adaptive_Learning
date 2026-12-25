"""Analytics dashboard and user notification routes."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.notification import UserNotification
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsDashboardResponse,
    NotificationSchema,
    ProgressAnalyticsResponse,
)
from app.schemas.common import MessageResponse
from app.services.analytics_service import get_dashboard_analytics, get_progress_analytics

router = APIRouter(tags=["Analytics & Notifications"])


@router.get("/analytics/dashboard", response_model=AnalyticsDashboardResponse)
def dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsDashboardResponse:
    return get_dashboard_analytics(db, current_user)


@router.get("/analytics/progress", response_model=ProgressAnalyticsResponse)
def progress_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressAnalyticsResponse:
    return get_progress_analytics(db, current_user)


@router.get("/analytics/learning-activity")
def learning_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    dash = get_dashboard_analytics(db, current_user)
    return {
        "daily_activity": dash.daily_activity,
        "weekly_study_minutes": dash.weekly_study_minutes,
        "total_study_minutes": dash.total_study_minutes,
        "learning_consistency_pct": dash.learning_consistency_pct,
    }


@router.get("/notifications", response_model=List[NotificationSchema])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationSchema]:
    items = (
        db.query(UserNotification)
        .filter(UserNotification.user_id == current_user.id)
        .order_by(UserNotification.created_at.desc())
        .limit(20)
        .all()
    )
    return [NotificationSchema.model_validate(n) for n in items]


@router.patch("/notifications/{notification_id}/read", response_model=MessageResponse)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    notif = (
        db.query(UserNotification)
        .filter(UserNotification.id == notification_id, UserNotification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise NotFoundError("Notification")
    notif.is_read = True
    db.commit()
    return MessageResponse(message="Notification marked as read.")
