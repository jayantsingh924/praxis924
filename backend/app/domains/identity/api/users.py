import os
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.core.database import get_db
from app.core.config import settings
from app.core.security import create_email_verify_token, verify_password
from app.core.exceptions import AuthenticationError, RateLimitedError, ValidationError
from app.api.deps import get_current_user
from app.domains.curriculum.models.content import Technology
from app.domains.identity.models.user import User
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.identity.schemas.user import UserOut, UserUpdate, EmailVerifyConfirm, ChangePasswordRequest, VerifyCurrentPasswordRequest
from app.domains.identity.services import login_guard
from app.integrations.email.email_service import send_email_changed_notice, send_verification_email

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
    from app.domains.learning.services import onboarding_state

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
    # Never a column — popped unconditionally so the setattr loop below can't see it.
    current_password = update_data.pop("current_password", None)

    # D9: merge, never replace. The onboarding page writes one key at a time (welcome, then
    # language, then the draft); replacing the object would drop the keys written earlier.
    progress_patch = update_data.pop("onboarding_progress", None)
    if progress_patch:
        current_user.onboarding_progress = {**(current_user.onboarding_progress or {}), **progress_patch}

    new_email = update_data.pop("email", None)
    email_changed = new_email is not None and new_email != current_user.email
    old_email = current_user.email
    if email_changed:
        # Re-authenticate before re-routing the account's recovery channel: without this,
        # anyone holding a stolen access token could point the email at their own inbox
        # and finish the takeover via /auth/forgot-password. 422 rather than 401 so the
        # frontend's auth interceptor doesn't read a typo as "session expired".
        # Same per-account throttle as /me/password/verify — otherwise this is an
        # unlimited bcrypt oracle for the stolen-token holder.
        if login_guard.is_password_check_throttled(str(current_user.id)):
            raise RateLimitedError(
                "Too many attempts — please wait a few minutes and try again.",
                retry_after=login_guard.retry_after_seconds(),
            )
        if not current_password:
            raise ValidationError("Enter your current password to change your email.")
        if not verify_password(current_password, current_user.password_hash):
            login_guard.record_password_check_failure(str(current_user.id))
            raise ValidationError("Current password is incorrect.")
        login_guard.clear_password_check(str(current_user.id))

        existing = user_repository.get_by_email(db, new_email)
        if existing and existing.id != current_user.id:
            raise ValidationError("That email is already in use by another account.")
        current_user.email = new_email
        # A changed address is unverified until proven otherwise — the old
        # verification (if any) no longer means anything for this address.
        current_user.email_verified = False

    new_track = update_data.get("learning_track")
    track_changed = new_track is not None and new_track != current_user.learning_track

    for key, value in update_data.items():
        setattr(current_user, key, value)
    # fix-first-learner-onboarding D7 (approved 2026-12-20): a profile write does no LLM
    # work. This PATCH used to rebuild the roadmap with an LLM fallback (~20 s in the audit).
    # A learner who has (or had) a goal: the track change only clears the stale roadmap, and
    # `GET /roadmap` projects the goal path on read. A learner who never had a goal keeps the
    # track rebuild, which is now DB-only (no LLM): their readiness and their Profile track
    # switch still depend on a saved track roadmap. Only AFTER onboarding, though: during
    # onboarding that roadmap made a learner `ready` before they pressed Done and before any
    # goal existed (walkthrough 10.2). Onboarding's own Done creates the goal instead.
    from app.domains.learning.api.roadmap import _build_and_save_roadmap, _ever_had_goal

    if track_changed:
        current_user.roadmap_data = None
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    if track_changed and current_user.onboarding_completed and not _ever_had_goal(current_user, db):
        _build_and_save_roadmap(current_user, db)
        db.refresh(current_user)

    if email_changed:
        token = create_email_verify_token(current_user.id, current_user.email)
        send_verification_email(current_user.email, token)
        # Best-effort: the change is already committed, and a mail outage must not
        # turn a successful save into a 500 the learner would retry.
        try:
            send_email_changed_notice(old_email, new_email=current_user.email)
        except Exception:  # noqa: BLE001
            logger.exception("Could not send email-changed notice for user=%s", current_user.id)

    return _attach_onboarding_state(db, _attach_track_validity(db, current_user))


@router.post("/me/onboarding/reset", response_model=UserOut)
def reset_onboarding(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Send the learner back to the start of onboarding, WITHOUT losing what they proved.

    The line this draws is the whole point: onboarding ANSWERS are re-askable, learner
    EVIDENCE is not. So this clears the four required facts, the derived roadmap and the
    completion flag, and archives the active goal — while `exercise_attempts`,
    `learner_skill_state`, lesson progress and every archived goal are left untouched. A
    learner who redoes onboarding still walks in with everything they have demonstrated, which
    is exactly what makes the next journey shorter than their first one.

    `onboarding_state` is DERIVED from these facts (never stored), so clearing them is what
    actually returns the learner to `not_started` — there is no step counter to reset.
    `experience_level` goes back to NULL rather than `fresher`: a registration default is not
    an onboarding answer, and collapsing the two is the defect that column's nullability was
    introduced to fix.

    Goals are ARCHIVED, never deleted (one learner -> one active goal -> one active journey).
    The scan is scoped to this learner's own rows; a global sweep would end other learners'
    journeys.
    """
    from app.domains.learning.models.goal import GoalTarget

    for fact in ("goal", "learning_track", "weekly_commitment", "experience_level"):
        setattr(current_user, fact, None)
    # Derived artefacts of the old answers — stale the moment the answers are gone.
    current_user.roadmap_data = None
    current_user.onboarding_completed = False
    # D9: the old target draft belongs to the old answers. Welcome and language stay seen:
    # a learner redoing onboarding has met Lucy and chosen a language already.
    if current_user.onboarding_progress:
        current_user.onboarding_progress = {
            **current_user.onboarding_progress, "target_text_draft": ""}
    # NOT NULL at the DB level, so it takes the registration placeholder rather than None.
    current_user.target_role = ""

    archived = (
        db.query(GoalTarget)
        .filter(GoalTarget.user_id == current_user.id, GoalTarget.status == "active")
        .update({"status": "archived"}, synchronize_session=False)
    )
    db.commit()
    db.refresh(current_user)
    logger.info(
        "Onboarding reset for user %s (archived %s active goal(s))", current_user.id, archived,
    )
    return current_user


@router.post("/me/password/verify-current")
def verify_current_password(
    payload: VerifyCurrentPasswordRequest,
    current_user: User = Depends(get_current_user),
):
    """Live check for the change-password form's Current-password field, so a typo
    is flagged while the learner is still on the field instead of only after a
    full submit. Always 200 with {"valid": bool} — a wrong guess here is an
    expected, non-exceptional outcome (a typo), never an auth failure, so it must
    NOT be a 401 (that would read as "your session died", not "check your typing").

    Throttled per account (see login_guard) because this is otherwise an
    unlimited bcrypt oracle for anyone holding a stolen access token — a correct
    guess here doesn't even change anything, so nothing else gates repeated tries.
    """
    if login_guard.is_password_check_throttled(str(current_user.id)):
        raise RateLimitedError(
            "Too many attempts — please wait a few minutes and try again.",
            retry_after=login_guard.retry_after_seconds(),
        )
    valid = verify_password(payload.current_password, current_user.password_hash)
    if valid:
        login_guard.clear_password_check(str(current_user.id))
    else:
        login_guard.record_password_check_failure(str(current_user.id))
    return {"valid": valid}


@router.post("/me/password")
def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Self-service password change from the profile page. Requires the current
    password (unlike /auth/reset-password, which redeems a mailed token) so a
    hijacked, still-logged-in session can't be used to lock the real owner out
    silently — same "prove you know the secret" bar signup and reset already hold.

    update_user bumps token_version on a password write, which revokes every
    access/refresh token minted under the old password — INCLUDING the one this
    request just authenticated with. That's deliberate (matches /auth/reset-password):
    the frontend must treat a 200 here as an immediate forced logout, not a silent save.
    """
    if not verify_password(payload.current_password, current_user.password_hash):
        raise AuthenticationError("Current password is incorrect.")
    if payload.current_password == payload.new_password:
        raise ValidationError("New password must be different from your current password.")

    user_repository.update_user(db, current_user, {"password": payload.new_password})
    return {"message": "Password updated. Please sign in again with your new password."}


@router.post("/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = _ALLOWED_AVATAR_TYPES.get(file.content_type)
    if not ext:
        raise ValidationError("Avatar must be a PNG, JPEG, or WEBP image.")
    # Read at most one byte over the limit. UploadFile.read() without a size
    # materializes the entire request in memory before the limit check, allowing
    # authenticated callers to create avoidable memory pressure with parallel uploads.
    data = await file.read(settings.MAX_AVATAR_BYTES + 1)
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
