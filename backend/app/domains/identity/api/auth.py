import logging
import uuid
from datetime import timedelta, datetime, timezone
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    create_password_reset_token,
    create_email_verify_token,
)
from app.core.security import token_is_revoked
from app.api.deps import get_optional_user
from app.core.exceptions import AppException, AuthenticationError, EmailUnverifiedError, ValidationError, RateLimitedError
from app.core.utils import client_ip
from app.domains.identity.services import login_guard
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.community.models.activity import UserSession
from app.domains.identity.schemas.user import UserCreate, Token, TokenRefreshRequest, ForgotPasswordRequest, ResetPasswordRequest
from app.integrations.email.email_service import send_password_reset_email, send_verification_email, send_duplicate_signup_email
from jose import jwt, JWTError
from app.core.config import settings
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str

# Returned verbatim whether or not the address already has an account. Both
# branches must be byte-identical: any difference in body, status or shape is an
# account-enumeration oracle.
_SIGNUP_ACK = "Check your inbox — we've sent you an email to finish setting up your account."


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    if login_guard.is_register_throttled(ip):
        raise RateLimitedError(
            "Too many sign-up attempts from this network. Please try again later.",
            retry_after=login_guard.register_retry_after_seconds(),
        )
    # Charged before the duplicate check, so probing for registered addresses is
    # metered whether or not the address exists.
    login_guard.record_register_attempt(ip)

    existing_user = user_repository.get_by_email(db, user_in.email)
    if existing_user:
        # Deliberately NOT a 400 "user already exists". That response was a direct
        # enumeration oracle and made the uniform reply in /forgot-password
        # pointless — an attacker just probed this endpoint instead. Instead the
        # owner of the address is told out-of-band, which is also how they find
        # out someone is poking at their account.
        _send_quietly(send_duplicate_signup_email, existing_user.email, existing_user.full_name or "")
        return {"message": _SIGNUP_ACK}

    user_data = user_in.model_dump()
    new_user = user_repository.create_user(db, user_in=user_data)

    # Start the free trial. Best-effort: a subscription hiccup must never fail a
    # signup (the trial is granted lazily on first entitlement check anyway if the
    # row is missing? no — so we at least try here, and log if it can't be written).
    try:
        from app.domains.administration.services import subscription_service
        subscription_service.start_trial(db, new_user)
    except Exception as exc:  # pragma: no cover - never block registration
        db.rollback()
        logger.warning("Trial start skipped for %s: %s", new_user.id, exc)

    token = create_email_verify_token(new_user.id, new_user.email)
    _send_quietly(send_verification_email, new_user.email, token)

    return {"message": _SIGNUP_ACK}


def _send_quietly(fn, *args) -> None:
    """Best-effort send: never let mail delivery change the response.

    send_email raises on SMTP failure. If that propagated, the duplicate branch
    and the new-account branch could fail differently (or one 500 while the other
    201s), which re-opens the exact oracle this endpoint just closed. A signup is
    also too important to lose to a flaky mail server — same "persist first, mail
    is best-effort" rule the contact form follows.
    """
    try:
        fn(*args)
    except Exception as exc:  # pragma: no cover - depends on live SMTP
        logger.warning("Signup email could not be sent: %s", exc)

@router.post("/token", response_model=Token)
def login_user(login_in: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)

    # Checked BEFORE the password comparison so a throttled attacker never gets a
    # verification signal, and so bcrypt (deliberately slow) isn't run for them —
    # otherwise an attempt flood is also a cheap CPU exhaustion vector.
    if login_guard.is_throttled(login_in.email, ip):
        raise RateLimitedError(
            "Too many failed sign-in attempts. Please wait a few minutes and try again.",
            retry_after=login_guard.retry_after_seconds(),
        )

    user = user_repository.get_by_email(db, login_in.email)
    if not user or not verify_password(login_in.password, user.password_hash):
        login_guard.record_failure(login_in.email, ip)
        raise AuthenticationError("Incorrect email or password")
    if not user.is_active:
        # Counted too: without it, a deactivated account is an unmetered oracle for
        # confirming which addresses are registered.
        login_guard.record_failure(login_in.email, ip)
        raise AuthenticationError("This account has been deactivated")
    if settings.REQUIRE_VERIFIED_EMAIL_FOR_LOGIN and not user.email_verified:
        # Not a failed-credential event, so it is not counted — the password was
        # right, and metering it would let someone lock a real user out by
        # repeatedly hitting a known-unverified address.
        raise EmailUnverifiedError()

    # Credentials were good: retire this account's failure streak so a user who
    # eventually remembers their password isn't still serving a cool-off.
    login_guard.clear_account(login_in.email)

    access_token = create_access_token(user.id, token_version=user.token_version)
    refresh_token = create_refresh_token(user.id, token_version=user.token_version)

    now = datetime.now(timezone.utc)
    session = UserSession(
        user_id=user.id,
        login_at=now,
        last_seen_at=now,
        # Prefer the proxy-forwarded client IP (set by the Nginx config in
        # docs/ops/nginx/praxis924.conf) — behind that proxy, request.client.host
        # is always the loopback address, not the real visitor.
        ip_address=(request.headers.get("x-real-ip") or request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else None)),
        user_agent=request.headers.get("user-agent", "")[:512],
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Best-effort: a login must succeed regardless of whether this analytics
    # log write does. Account activity, not learning activity — see
    # analytics_events_service's module docstring for the distinction this
    # feeds into (canonical-analytics-events). Wrapped here too (emit() is
    # already internally best-effort) so a future bug inside emit() itself
    # still can't take login down with it.
    try:
        from app.domains.administration.services.analytics_events_service import analytics_events, SESSION_STARTED
        analytics_events.emit(db, user_id=user.id, event_type=SESSION_STARTED, occurred_at=now)
    except Exception:  # noqa: BLE001 - login succeeding matters more than this log
        logger.exception("session_started emit failed for user=%s", user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "session_id": str(session.id),
    }


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: str


_VERIFY_INVALID = "Verification link is invalid or has expired."
# Same reply whether or not the address exists or is already verified: anything else is an
# account-enumeration oracle (the rule /register and /forgot-password already follow).
_RESEND_ACK = "If that address has an account waiting for verification, we've sent a new link."


def _throttle_verify(request: Request) -> None:
    ip = client_ip(request)
    if login_guard.is_verify_throttled(ip):
        raise RateLimitedError(
            "Too many attempts from this network. Please try again later.",
            retry_after=login_guard.register_retry_after_seconds(),
        )
    login_guard.record_verify_attempt(ip)


@router.post("/verify-email")
def verify_email_public(payload: VerifyEmailRequest, request: Request, db: Session = Depends(get_db),
                        session_user=Depends(get_optional_user)):
    """Confirm an email from the mailed link WITHOUT a session (D12, audit F10).

    The signed token is the proof: type `email_verify`, unexpired, and bound to both the
    account (`sub`) and the address it was sent to (`email`), so a link stops working once
    the address changes. Requiring a sign-in first made the link useless exactly when it
    matters, for a learner who cannot sign in until they verify.

    Opened while signed in as SOMEONE ELSE, the link is refused (409 `VERIFY_OTHER_ACCOUNT`)
    and nothing changes: the learner is told to sign out first, rather than verifying an
    account that is not the one on screen.
    """
    _throttle_verify(request)
    try:
        data = jwt.decode(payload.token, settings.SECRET_KEY, algorithms=["HS256"])
    except JWTError:
        raise ValidationError(_VERIFY_INVALID)
    if data.get("type") != "email_verify" or not data.get("sub") or not data.get("email"):
        raise ValidationError(_VERIFY_INVALID)
    try:
        user_id = uuid.UUID(str(data["sub"]))
    except ValueError:
        raise ValidationError(_VERIFY_INVALID)
    user = user_repository.get(db, user_id)
    if user is None or not user.is_active or user.email != data["email"]:
        raise ValidationError(_VERIFY_INVALID)
    if session_user is not None and session_user.id != user.id:
        raise AppException(
            "VERIFY_OTHER_ACCOUNT",
            "This link is for another account. Sign out, then open the link again.",
            status_code=409,
        )
    if not user.email_verified:
        user.email_verified = True
        db.add(user)
        db.commit()
    return {"message": "Email verified.", "email_verified": True, "user_id": str(user.id)}


@router.post("/verify-email/resend")
def resend_verification_public(payload: ResendVerificationRequest, request: Request,
                               db: Session = Depends(get_db)):
    """Send a new verification link to a learner who cannot sign in yet (D12, audit F11).
    Always the same reply; the mail goes out only to an existing, unverified, active account."""
    _throttle_verify(request)
    user = user_repository.get_by_email(db, payload.email.strip())
    if user is not None and user.is_active and not user.email_verified:
        _send_quietly(send_verification_email, user.email, create_email_verify_token(user.id, user.email))
    return {"message": _RESEND_ACK}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Request a password-reset link. Always returns the same message so callers
    cannot probe whether an email is registered."""
    user = user_repository.get_by_email(db, payload.email)
    if user and user.is_active:
        token = create_password_reset_token(user.id, user.email, token_version=user.token_version)
        send_password_reset_email(user.email, token)
    return {"message": "If an account exists for that email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        data = jwt.decode(payload.token, settings.SECRET_KEY, algorithms=["HS256"])
        if data.get("type") != "password_reset" or not data.get("sub") or not data.get("email"):
            raise ValidationError("Invalid or expired reset link.")
        user_id = uuid.UUID(data["sub"])
    except (JWTError, ValueError):
        raise ValidationError("Invalid or expired reset link.")

    user = user_repository.get(db, user_id)
    if not user or not user.is_active or user.email != data["email"]:
        raise ValidationError("Invalid or expired reset link.")
    # Single use. Redeeming a link bumps token_version past the version stamped in
    # the link, so the same URL cannot be replayed for the rest of its hour —
    # previously a leaked reset link (forwarded mail, a mail scanner's logs,
    # browser history) was a repeatable account takeover for its full lifetime.
    if token_is_revoked(data, user.token_version):
        raise ValidationError("This reset link has already been used. Please request a new one.")

    # update_user bumps token_version in the same write, revoking every access and
    # refresh token minted under the old password — including any an attacker
    # already holds. That is the whole point of resetting a compromised password.
    user_repository.update_user(db, user, {"password": payload.password})
    return {"message": "Password updated. You can sign in with your new password."}


@router.post("/refresh", response_model=Token)
def refresh_access_token(payload: TokenRefreshRequest, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a fresh access/refresh pair.

    The frontend api-client calls this automatically on a 401; without it every
    session hard-expires after ACCESS_TOKEN_EXPIRE_MINUTES.
    """
    try:
        data = jwt.decode(payload.refresh_token, settings.SECRET_KEY, algorithms=["HS256"])
        if data.get("type") != "refresh" or not data.get("sub"):
            raise AuthenticationError("Invalid refresh token")
        user_id = uuid.UUID(data["sub"])
    except (JWTError, ValueError):
        raise AuthenticationError("Invalid refresh token")

    user = user_repository.get(db, user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User is inactive or no longer exists")
    # Without this, a stolen refresh token survived a password change and could be
    # rolled here indefinitely — each call minting a fresh pair — so the account
    # never actually recovered. This is the single most important check on the route.
    if token_is_revoked(data, user.token_version):
        raise AuthenticationError("Session expired. Please sign in again.")

    return {
        "access_token": create_access_token(user.id, token_version=user.token_version),
        "refresh_token": create_refresh_token(user.id, token_version=user.token_version),
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
