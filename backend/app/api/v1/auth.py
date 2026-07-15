import uuid
from datetime import timedelta, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    create_password_reset_token,
    create_email_verify_token,
)
from app.core.exceptions import AuthenticationError, ValidationError
from app.repositories.user_repository import user_repository
from app.models.activity import UserSession
from app.schemas.user import (
    UserCreate,
    UserOut,
    Token,
    TokenRefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.services.email_service import send_password_reset_email, send_verification_email
from jose import jwt, JWTError
from app.core.config import settings
from pydantic import BaseModel

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    existing_user = user_repository.get_by_email(db, user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists."
        )
    user_data = user_in.model_dump()
    new_user = user_repository.create_user(db, user_in=user_data)
    
    # Send verification email on registration
    token = create_email_verify_token(new_user.id, new_user.email)
    send_verification_email(new_user.email, token)
    
    return new_user

@router.post("/token", response_model=Token)
def login_user(login_in: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = user_repository.get_by_email(db, login_in.email)
    if not user or not verify_password(login_in.password, user.password_hash):
        raise AuthenticationError("Incorrect email or password")
    if not user.is_active:
        raise AuthenticationError("This account has been deactivated")

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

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

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "session_id": str(session.id),
    }


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Request a password-reset link. Always returns the same message so callers
    cannot probe whether an email is registered."""
    user = user_repository.get_by_email(db, payload.email)
    if user and user.is_active:
        token = create_password_reset_token(user.id, user.email)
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

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
