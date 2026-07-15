import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ARRAY, Enum, Integer, func
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base

class ExperienceLevel(str, enum.Enum):
    fresher = "fresher"
    junior = "1-3_years"
    mid = "3-5_years"
    senior = "senior"

class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    experience_level = Column(Enum(ExperienceLevel), nullable=False)
    target_role = Column(String(100), nullable=False)
    target_companies = Column(String(512), default="")
    roadmap_data = Column(String, nullable=True)
    # Onboarding profile — drives goal-aware roadmap + dashboard tailoring.
    goal = Column(String(40), nullable=True)                # interview_prep | skill_enhancement | job_switch | certification
    learning_track = Column(String(100), nullable=True)     # primary technology slug chosen at onboarding
    focus_areas = Column(String(512), default="")           # comma-separated focus topics
    target_timeline_weeks = Column(Integer, nullable=True)  # desired plan length in weeks
    onboarding_completed = Column(Boolean, default=False, server_default="false")
    # Lucy preference: opt into the Socratic "topper" style (never answers
    # directly, always a guiding counter-question) instead of the
    # experience_level-derived default.
    topper_socratic_opt_in = Column(Boolean, nullable=False, default=False, server_default="false")
    # Profile
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(512), nullable=True)
    email_verified = Column(Boolean, nullable=False, default=False, server_default="false")
    role = Column(Enum(UserRole), nullable=False, default=UserRole.user, server_default=UserRole.user.value)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))
