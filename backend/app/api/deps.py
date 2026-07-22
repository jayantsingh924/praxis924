from typing import Optional
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import token_is_revoked
from app.repositories.user_repository import user_repository
from app.models.user import User, UserRole

security_scheme = HTTPBearer()
# auto_error=False so unauthenticated requests pass through (returns None)
security_scheme_optional = HTTPBearer(auto_error=False)

def get_current_user(
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security_scheme)
) -> User:
    try:
        payload = jwt.decode(token.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")
        if not user_id or token_type != "access":
            raise AuthenticationError("Could not validate credentials")
        import uuid
        user_uuid = uuid.UUID(user_id)
    except (JWTError, ValueError):
        raise AuthenticationError("Could not validate credentials")
        
    user = user_repository.get(db, user_uuid)
    if not user:
        raise AuthenticationError("User does not exist")
    if not user.is_active:
        raise AuthenticationError("Inactive user")
    # A password change revokes every token issued before it. Checked here rather
    # than only at /refresh so a stolen ACCESS token also dies immediately —
    # otherwise the victim changes their password and the attacker keeps reading
    # for the rest of the access token's lifetime.
    if token_is_revoked(payload, user.token_version):
        raise AuthenticationError("Credentials are no longer valid. Please sign in again.")
    return user

def get_optional_user(
    db: Session = Depends(get_db),
    token: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme_optional),
) -> Optional[User]:
    """Returns the authenticated user if a valid token is present, else None.
    Used for public-browse endpoints that work for guests but can also serve logged-in users."""
    if not token:
        return None
    try:
        import uuid
        payload = jwt.decode(token.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if not user_id or payload.get("type") != "access":
            return None
        user = user_repository.get(db, uuid.UUID(user_id))
        if not user or not user.is_active:
            return None
        if token_is_revoked(payload, user.token_version):
            return None
        return user
    except (JWTError, ValueError):
        return None


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Allow access only to users with the admin role."""
    if current_user.role != UserRole.admin:
        raise AuthorizationError("Admin privileges are required for this operation")
    return current_user
