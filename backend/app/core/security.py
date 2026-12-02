from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
from jose import jwt
import bcrypt
from app.core.config import settings

ALGORITHM = "HS256"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _issued_at() -> datetime:
    """Every token carries `iat` so it can be compared against
    users.password_changed_at. A token without it cannot be revoked."""
    return datetime.now(timezone.utc)


def token_is_revoked(payload: dict, token_version: Optional[int]) -> bool:
    """True when this token was minted under a superseded revocation version.

    The revocation primitive. Callers refuse the token when this returns True,
    which is what makes a password change evict already-issued access and refresh
    tokens, and what makes a password-reset link single-use (redeeming it bumps
    the version past the link's own).

    An exact integer comparison, deliberately. The previous timestamp-based check
    compared the token's `iat` against a "password changed at" column and could
    not resolve a token minted in the SAME SECOND as the change — JWT `iat` is
    whole seconds, the column has microseconds. Whichever way that ambiguity was
    resolved, it was wrong: floor and a stolen token could survive the change;
    round up and a user was signed out immediately after setting a new password.

    A token with no `tv` predates this mechanism and is read as version 0, which
    matches the column's default — so shipping this does not invalidate every
    live session on deploy. Those tokens are retired by the next password change,
    like any other.
    """
    return int(payload.get("tv", 0) or 0) != int(token_version or 0)


def create_access_token(
    subject: Union[str, Any], expires_delta: timedelta = None, token_version: int = 0
) -> str:
    now = _issued_at()
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode = {"exp": expire, "iat": now, "sub": str(subject), "type": "access", "tv": int(token_version or 0)}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(
    subject: Union[str, Any], expires_delta: timedelta = None, token_version: int = 0
) -> str:
    now = _issued_at()
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode = {"exp": expire, "iat": now, "sub": str(subject), "type": "refresh", "tv": int(token_version or 0)}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

def create_email_verify_token(subject: Union[str, Any], email: str) -> str:
    """Binds the token to the email at issue time so a later email change
    invalidates any outstanding verification links.

    Deliberately carries no `tv`: a verification link must survive a password
    change, or a user who resets their password mid-signup can never verify.
    """
    now = _issued_at()
    expire = now + timedelta(hours=24)
    to_encode = {"exp": expire, "iat": now, "sub": str(subject), "email": email, "type": "email_verify"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

def create_password_reset_token(subject: Union[str, Any], email: str, token_version: int = 0) -> str:
    """Short-lived token for the forgot-password flow. Bound to the email at issue
    time so a later email change invalidates outstanding links, and stamped with
    the current token_version so redeeming it retires it (see token_is_revoked) —
    otherwise the same link stays replayable for its whole lifetime."""
    now = _issued_at()
    expire = now + timedelta(hours=1)
    to_encode = {
        "exp": expire, "iat": now, "sub": str(subject), "email": email,
        "type": "password_reset", "tv": int(token_version or 0),
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
