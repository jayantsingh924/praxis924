from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from app.models.user import ExperienceLevel, UserRole

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    experience_level: ExperienceLevel
    target_role: str
    target_companies: str = ""
    roadmap_data: Optional[str] = None
    # Onboarding profile
    goal: Optional[str] = None
    learning_track: Optional[str] = None
    focus_areas: Optional[str] = ""
    target_timeline_weeks: Optional[int] = None
    onboarding_completed: bool = False

class UserCreate(BaseModel):
    # Minimal sign-up; the rest of the profile is collected during onboarding.
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    experience_level: ExperienceLevel = ExperienceLevel.fresher
    target_role: str = ""
    target_companies: str = ""

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    experience_level: Optional[ExperienceLevel] = None
    target_role: Optional[str] = None
    target_companies: Optional[str] = None
    roadmap_data: Optional[str] = None
    goal: Optional[str] = None
    learning_track: Optional[str] = None
    focus_areas: Optional[str] = None
    target_timeline_weeks: Optional[int] = None
    onboarding_completed: Optional[bool] = None

class UserOut(UserBase):
    id: UUID
    role: UserRole = UserRole.user
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int

class TokenRefreshRequest(BaseModel):
    refresh_token: str
