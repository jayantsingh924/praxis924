from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import List, Literal, Optional
from datetime import datetime
from uuid import UUID
from app.domains.identity.models.user import ExperienceLevel, UserRole
from app.core.passwords import MIN_LENGTH as PASSWORD_MIN_LENGTH, validate_password_strength

class UserBase(BaseModel):
    # Plain str, not EmailStr: this is the base for *output* schemas (UserOut,
    # AdminUserOut) — re-validating an already-persisted email on read would 500
    # the whole list if any stored row has a technically-invalid address (e.g. a
    # reserved-TLD address like a "*.local" service account). Input schemas
    # (UserCreate, UserUpdate, AdminUserCreate) each declare their own EmailStr.
    email: str
    full_name: str
    experience_level: Optional[ExperienceLevel] = None
    target_role: str
    target_companies: str = ""
    roadmap_data: Optional[str] = None
    # Onboarding profile
    goal: Optional[str] = None
    learning_track: Optional[str] = None
    focus_areas: Optional[str] = ""
    target_timeline_weeks: Optional[int] = None   # deprecated (R5) — read-only legacy
    weekly_commitment: Optional[str] = None
    # Derived, never stored (contract §3): not_started | in_progress | awaiting_roadmap |
    # ready. It rides the profile payload every surface already fetches, so no surface
    # needs a second call to know whether onboarding is genuinely finished — and `ready`
    # is the ONLY state that licenses "you're all set" (R3).
    onboarding_state: Optional[dict] = None
    onboarding_completed: bool = False
    onboarding_progress: Optional[dict] = None
    # Profile
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    email_verified: bool = False
    # True/False if learning_track is set (whether that Technology still exists,
    # is active, and isn't soft-deleted); None if no track has been chosen yet.
    learning_track_valid: Optional[bool] = None
    # Presentation-only learner language preference — see User.preferred_language.
    # Never influences Mentor OS/mastery/planner decisions, only which lesson/quiz
    # text variant and which Lucy response language get served.
    preferred_language: str = "en"

class UserCreate(BaseModel):
    # Minimal sign-up; the rest of the profile is collected during onboarding.
    # Password max is 72: bcrypt rejects longer inputs with a ValueError (500).
    email: EmailStr
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=72)
    full_name: str = Field(..., min_length=1, max_length=255)

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return validate_password_strength(v)
    # No default: registration must not answer an onboarding question on the learner's
    # behalf. Unanswered is a real, representable state now.
    experience_level: Optional[ExperienceLevel] = None
    target_role: str = Field(default="", max_length=100)
    target_companies: str = Field(default="", max_length=512)

class OnboardingProgress(BaseModel):
    """D9. Every field optional: PATCH merges the keys it is given into what is stored."""
    welcome_seen: Optional[bool] = None
    language_confirmed: Optional[bool] = None
    # 20k mirrors the goal-path JD limit; "" clears the draft.
    target_text_draft: Optional[str] = Field(default=None, max_length=20000)


class UserUpdate(BaseModel):
    # max_lengths mirror the VARCHAR column bounds — without them an oversized
    # value 500s with StringDataRightTruncation instead of a clean 422.
    email: Optional[EmailStr] = None
    # Required (and verified) only when `email` actually changes. An email change
    # re-routes password resets, so it must clear the same "prove you know the
    # secret" bar as /users/me/password — otherwise a stolen 15-minute access token
    # becomes a permanent takeover via change-email → forgot-password.
    current_password: Optional[str] = Field(default=None, max_length=72)
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    experience_level: Optional[ExperienceLevel] = None
    target_role: Optional[str] = Field(default=None, max_length=100)
    target_companies: Optional[str] = Field(default=None, max_length=512)
    roadmap_data: Optional[str] = None
    goal: Optional[str] = Field(default=None, max_length=40)
    learning_track: Optional[str] = Field(default=None, max_length=100)
    focus_areas: Optional[str] = Field(default=None, max_length=512)
    # DEPRECATED (contract R5) — onboarding no longer writes it. Kept so existing callers
    # and stored rows keep working; the column outlives the question by design.
    target_timeline_weeks: Optional[int] = Field(default=None, ge=1, le=104)
    # Validated against the band list rather than a free string: an unknown band would
    # reach the Roadmap Service, which derives an estimate from it, and produce a silently
    # wrong completion date — the exact class of defect R5 exists to remove.
    weekly_commitment: Optional[Literal["2_3_hrs", "4_6_hrs", "7_10_hrs", "10_plus_hrs"]] = None
    onboarding_completed: Optional[bool] = None
    phone: Optional[str] = Field(default=None, max_length=20, pattern=r"^[0-9+\-\s()]{6,20}$")
    preferred_language: Optional[Literal["en", "hi"]] = None
    onboarding_progress: Optional[OnboardingProgress] = None

class EmailVerifyConfirm(BaseModel):
    token: str

class VerifyCurrentPasswordRequest(BaseModel):
    """Live check for the change-password form's Current-password field — lets the
    UI flag a typo while the learner is still typing, before they even reach
    submit. See app/services/login_guard.py for why this gets its own throttle."""
    current_password: str

class ChangePasswordRequest(BaseModel):
    """Self-service change for an already-authenticated learner (profile page) —
    distinct from ResetPasswordRequest, which redeems a mailed token instead of
    proving knowledge of the current password."""
    current_password: str
    new_password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=72)

    @field_validator("new_password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return validate_password_strength(v)

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=72)

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return validate_password_strength(v)

class UserOut(UserBase):
    id: UUID
    role: UserRole = UserRole.user
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# --------------------------- Admin user management ---------------------------
class AdminUserCreate(BaseModel):
    """Admin-side account creation (learner or admin)."""
    email: EmailStr
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=72)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: UserRole = UserRole.user

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return validate_password_strength(v)
    experience_level: ExperienceLevel = ExperienceLevel.senior
    target_role: str = Field(default="", max_length=100)
    target_companies: str = Field(default="", max_length=512)


class AdminUserUpdate(BaseModel):
    """Admin-side account edit. All fields optional (partial update)."""
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    experience_level: Optional[ExperienceLevel] = None
    target_role: Optional[str] = Field(default=None, max_length=100)
    target_companies: Optional[str] = Field(default=None, max_length=512)
    password: Optional[str] = Field(default=None, min_length=PASSWORD_MIN_LENGTH, max_length=72)

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: Optional[str]) -> Optional[str]:
        # Partial update: None means "leave the password alone", which must stay
        # allowed — only an actual new value is held to the policy.
        return v if v is None else validate_password_strength(v)


class AdminUserOut(UserOut):
    updated_at: Optional[datetime] = None
    is_online: Optional[bool] = None


class UserListResponse(BaseModel):
    items: List[AdminUserOut]
    total: int


class UserStats(BaseModel):
    total: int
    admins: int
    learners: int
    active: int
    inactive: int
    # Genuinely time-varying, unlike `active` (an account-enabled flag that equals
    # `total` for every install that has never deactivated anyone). Same
    # UserSession/ONLINE_WINDOW_SECONDS signal the "Online only" list filter
    # already uses — see user_repository.list_users(is_online=...).
    online_now: int

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    session_id: Optional[str] = None

class TokenRefreshRequest(BaseModel):
    refresh_token: str
