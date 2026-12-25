"""Certification discovery and saved opportunities routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.certification import Certification, SavedCertification
from app.models.user import User
from app.schemas.certification import CertificationCreateRequest, CertificationSchema
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/certifications", tags=["Certifications"])


@router.get("", response_model=List[CertificationSchema])
def list_certifications(
    course_id: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    saved_only: bool = Query(default=False),
    q: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CertificationSchema]:
    saved_ids = {
        s.certification_id
        for s in db.query(SavedCertification).filter(SavedCertification.user_id == current_user.id).all()
    }
    query = db.query(Certification)
    if course_id:
        query = query.filter(Certification.course_id == course_id)
    if difficulty:
        query = query.filter(Certification.difficulty == difficulty)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(Certification.name.ilike(pattern) | Certification.provider.ilike(pattern))

    certs = query.order_by(Certification.created_at.desc()).all()
    results: List[CertificationSchema] = []
    for c in certs:
        is_saved = c.id in saved_ids
        if saved_only and not is_saved:
            continue
        item = CertificationSchema.model_validate(c)
        item.is_saved = is_saved
        results.append(item)
    return results


@router.post("", response_model=CertificationSchema, status_code=status.HTTP_201_CREATED)
def create_certification(
    payload: CertificationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CertificationSchema:
    cert = Certification(
        course_id=payload.course_id,
        name=payload.name.strip(),
        provider=payload.provider.strip(),
        description=payload.description.strip(),
        skills_covered=payload.skills_covered,
        difficulty=payload.difficulty,
        career_goal=payload.career_goal,
        official_url=payload.official_url.strip(),
        eligibility=payload.eligibility,
        eligibility_verified=payload.eligibility_verified,
        deadline=payload.deadline,
        deadline_verified=payload.deadline_verified,
        cost_status=payload.cost_status,
        cost_verified=payload.cost_verified,
        is_verified=False,
        created_by_user_id=current_user.id,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    schema = CertificationSchema.model_validate(cert)
    schema.is_saved = False
    return schema


@router.post("/{certification_id}/save", response_model=MessageResponse)
def toggle_save_certification(
    certification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    cert = db.query(Certification).filter(Certification.id == certification_id).first()
    if not cert:
        raise NotFoundError("Certification")

    existing = (
        db.query(SavedCertification)
        .filter(
            SavedCertification.user_id == current_user.id,
            SavedCertification.certification_id == certification_id,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return MessageResponse(message="Certification removed from saved list.")

    db.add(SavedCertification(user_id=current_user.id, certification_id=certification_id))
    db.commit()
    return MessageResponse(message="Certification saved.")
