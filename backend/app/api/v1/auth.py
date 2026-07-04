from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.core.exceptions import AuthenticationError
from app.repositories.user_repository import user_repository
from app.schemas.user import UserCreate, UserOut, Token, TokenRefreshRequest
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
    return user_repository.create_user(db, user_in=user_data)

@router.post("/token", response_model=Token)
def login_user(login_in: LoginRequest, db: Session = Depends(get_db)):
    user = user_repository.get_by_email(db, login_in.email)
    if not user or not verify_password(login_in.password, user.password_hash):
        raise AuthenticationError("Incorrect email or password")
        
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }
