"""Authentication and user account service."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import LearnerProfile, User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserSummary,
)


def _build_token_response(user: User, onboarding_completed: bool) -> TokenResponse:
    settings = get_settings()
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        token_type="bearer",
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserSummary.model_validate(user),
        onboarding_completed=onboarding_completed,
    )


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise ConflictError("An account with this email address already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferred_language,
        education_level=payload.education_level,
        learning_interests=payload.learning_interests,
    )
    db.add(user)
    db.flush()

    profile = LearnerProfile(
        user_id=user.id,
        preferred_language=payload.preferred_language,
        onboarding_completed=False,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)
    return _build_token_response(user, onboarding_completed=False)


def login_user(db: Session, payload: LoginRequest) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")

    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    return _build_token_response(user, onboarding_completed=bool(profile and profile.onboarding_completed))


def refresh_access_token(db: Session, refresh_token: str) -> TokenResponse:
    try:
        claims = decode_token(refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    user = db.query(User).filter(User.id == claims["sub"], User.is_active.is_(True)).first()
    if not user:
        raise UnauthorizedError("User account not found or deactivated.")
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    return _build_token_response(user, onboarding_completed=bool(profile and profile.onboarding_completed))


def change_password(db: Session, user: User, payload: ChangePasswordRequest) -> None:
    if not verify_password(payload.current_password, user.password_hash):
        raise UnauthorizedError("Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
