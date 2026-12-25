"""Aggregate API router registering all domain routes under /api."""

from fastapi import APIRouter

from app.api.routes import (
    analytics,
    assessments,
    auth,
    certifications,
    courses,
    health,
    lectures,
    ml,
    notes,
    profile,
    rag,
    resources,
    roadmaps,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(courses.router)
api_router.include_router(roadmaps.router)
api_router.include_router(resources.router)
api_router.include_router(lectures.router)
api_router.include_router(notes.router)
api_router.include_router(assessments.router)
api_router.include_router(ml.router)
api_router.include_router(rag.router)
api_router.include_router(certifications.router)
api_router.include_router(analytics.router)
