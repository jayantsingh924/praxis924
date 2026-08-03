import os
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.core.database import get_db
from app.core.config import settings
from app.core.security import create_email_verify_token
from app.core.exceptions import ValidationError
from app.api.deps import get_current_user
from app.models.content import Technology
from app.models.user import User
from app.repositories.user_repository import user_repository
from app.schemas.user import UserOut, UserUpdate, EmailVerifyConfirm
from app.services.email_service import send_verification_email

router = APIRouter()
logger = logging.getLogger("Praxis924.Users")

_ALLOWED_AVATAR_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


def _attach_track_validity(db: Session, user: User) -> User:
    """Set a transient (never persisted) `learning_track_valid` attribute so
    UserOut can report whether the learner's chosen technology still exists,
    is active, and isn't soft-deleted/trashed — None if no track is set."""
    if not user.learning_track:
        setattr(user, "learning_track_valid", None)
        return user
    exists = (
        db.query(Technology.id)
        .filter(
            Technology.slug == user.learning_track,
            Technology.is_active.is_(True),
            Technology.deleted_at.is_(None),
        )
        .first()
        is not None
    )
    setattr(user, "learning_track_valid", exists)
    return user


def _attach_onboarding_state(db: Session, user: User) -> User:
    """Set the transient (never persisted) derived onboarding state.

    Attached HERE, on the payload every surface already fetches, rather than behind its own
    endpoint — the same reasoning as the Journey Authority's act: a second round trip to
    learn something already derivable from data in hand is how two surfaces start
    disagreeing about it.
    """
    from app.services import onboarding_state

    setattr(user, "onboarding_state", onboarding_state.derive(db, user))
    return user


@router.get("/me", response_model=UserOut)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _attach_onboarding_state(db, _attach_track_validity(db, current_user))

@router.patch("/me", response_model=UserOut)
def update_my_profile(
    profile_in: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # exclude_none too: an explicit JSON null for a NOT NULL column would otherwise
    # be written and blow up with an IntegrityError (500). None of these fields
    # legitimately accept null via this endpoint.
    update_data = profile_in.model_dump(exclude_unset=True, exclude_none=True)

    new_email = update_data.pop("email", None)
    email_changed = new_email is not None and new_email != current_user.email
    if email_changed:
        existing = user_repository.get_by_email(db, new_email)
        if existing and existing.id != current_user.id:
            raise ValidationError("That email is already in use by another account.")
        current_user.email = new_email
        # A changed address is unverified until proven otherwise — the old
        # verification (if any) no longer means anything for this address.
        current_user.email_verified = False

    new_track = update_data.get("learning_track")
    if new_track is not None and new_track != current_user.learning_track:
        current_user.roadmap_data = None

    for key, value in update_data.items():
        setattr(current_user, key, value)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)

    if email_changed:
        token = create_email_verify_token(current_user.id, current_user.email)
        send_verification_email(current_user.email, token)

    return _attach_onboarding_state(db, _attach_track_validity(db, current_user))


@router.post("/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = _ALLOWED_AVATAR_TYPES.get(file.content_type)
    if not ext:
        raise ValidationError("Avatar must be a PNG, JPEG, or WEBP image.")
    data = await file.read()
    if len(data) > settings.MAX_AVATAR_BYTES:
        raise ValidationError(f"Avatar must be under {settings.MAX_AVATAR_BYTES // (1024 * 1024)}MB.")

    avatars_dir = os.path.join(settings.UPLOAD_DIR, "avatars")
    os.makedirs(avatars_dir, exist_ok=True)
    filename = f"{current_user.id}-{uuid.uuid4().hex[:8]}{ext}"
    with open(os.path.join(avatars_dir, filename), "wb") as f:
        f.write(data)

    current_user.avatar_url = f"/uploads/avatars/{filename}"
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/email/verify/request")
def request_email_verification(
    current_user: User = Depends(get_current_user),
):
    if current_user.email_verified:
        return {"message": "Email already verified."}
    token = create_email_verify_token(current_user.id, current_user.email)
    send_verification_email(current_user.email, token)
    return {"message": "Verification email sent."}


@router.post("/me/email/verify/confirm", response_model=UserOut)
def confirm_email_verification(
    payload: EmailVerifyConfirm,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = jwt.decode(payload.token, settings.SECRET_KEY, algorithms=["HS256"])
    except JWTError:
        raise ValidationError("Verification link is invalid or has expired.")
    if (
        data.get("type") != "email_verify"
        or data.get("sub") != str(current_user.id)
        or data.get("email") != current_user.email
    ):
        raise ValidationError("Verification link is invalid or has expired.")

    current_user.email_verified = True
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user
