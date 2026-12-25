"""Health-check and service status endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "demo_mode": settings.DEMO_MODE,
        "database_connected": db_ok,
        "database_dialect": "postgresql" if settings.is_postgres else "sqlite",
        "integrations": {
            "gemini_api_configured": settings.gemini_configured,
            "youtube_api_configured": settings.youtube_configured,
            "groq_api_configured": settings.groq_configured,
        },
    }
