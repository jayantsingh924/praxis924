import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import JSON, Column, String, Boolean, DateTime, ARRAY, Enum, Integer, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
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
    # NULLABLE since 2026-08-02 (onboarding contract, owner ruling). It was non-nullable
    # with a registration default of `fresher`, which made "they told us" and "we guessed"
    # indistinguishable by value — so a brand-new account read as `in_progress` with an
    # answer nobody had given. The problem was never the requirement; it was the default.
    experience_level = Column(Enum(ExperienceLevel), nullable=True)
    target_role = Column(String(100), nullable=False)
    target_companies = Column(String(512), default="")
    roadmap_data = Column(String, nullable=True)
    # Onboarding profile — drives goal-aware roadmap + dashboard tailoring.
    goal = Column(String(40), nullable=True)                # interview_prep | skill_enhancement | job_switch | certification
    learning_track = Column(String(100), nullable=True)     # primary technology slug chosen at onboarding
    focus_areas = Column(String(512), default="")           # comma-separated focus topics
    # fix-first-learner-onboarding D9 (approved 2026-12-20): where the learner is in the
    # onboarding SCREENS, which the four facts cannot say: {welcome_seen, language_confirmed,
    # target_text_draft}. Without it a refresh restarted onboarding and lost a pasted JD.
    # The draft is learner content: in the GDPR export, cleared by the GDPR delete and by
    # onboarding reset, and never sent to an LLM (the JD is sent only on finish).
    onboarding_progress = Column(JSON().with_variant(JSONB(), "postgresql"), nullable=True)
    # DEPRECATED 2026-08-02 (onboarding contract R5): never asked, silently defaulted to
    # 4 for every learner, and drove a visible roadmap target date nobody chose. Onboarding
    # no longer writes it. The column stays because it has live rows — removing the
    # QUESTION and dropping the COLUMN are separate steps, deliberately not done together.
    target_timeline_weeks = Column(Integer, nullable=True)  # legacy: desired plan length in weeks
    # Replaces it (R5): a learner does not estimate weeks, they know roughly how much time
    # they have. The Roadmap Service DERIVES an estimated completion from this — the
    # estimate is never an answer the learner gave. A validated string, not a native PG
    # enum (design D11), so adding a band is a data change rather than a migration.
    weekly_commitment = Column(String(16), nullable=True)   # 2_3_hrs | 4_6_hrs | 7_10_hrs | 10_plus_hrs
    onboarding_completed = Column(Boolean, default=False, server_default="false")
    # Lucy preference: opt into the Socratic "topper" style (never answers
    # directly, always a guiding counter-question) instead of the
    # experience_level-derived default.
    topper_socratic_opt_in = Column(Boolean, nullable=False, default=False, server_default="false")
    # Profile
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(512), nullable=True)
    email_verified = Column(Boolean, nullable=False, default=False, server_default="false")
    # The revocation counter. Every token embeds the version it was minted under
    # (`tv`); a mismatch is refused. Incremented on password change, which is what
    # makes changing a compromised password actually evict the attacker — without
    # it a stolen refresh token stayed valid for its full lifetime and could be
    # rolled indefinitely via /auth/refresh. It also makes reset links single-use.
    #
    # A COUNTER, not a timestamp. The timestamp version of this compared the token's
    # `iat` against a "password last changed" time, which cannot work reliably: JWT
    # `iat` is whole seconds while the column has microseconds, so a token minted in
    # the same second as the change is indistinguishable from one minted before it.
    # Erring one way silently failed to revoke; erring the other signed users out
    # the instant they set a new password. A counter has no such ambiguity.
    #
    # Starts at 0 and tokens predating this column carry no `tv`, which is read as
    # 0 — so deploying this does NOT sign the whole userbase out. The first password
    # change is what retires those tokens.
    token_version = Column(Integer, nullable=False, default=0, server_default="0")
    # Informational only (profile display, "you last changed your password on…").
    # NOT used for revocation — see token_version above.
    # server_default is required, not decorative: create_all and Alembic must build
    # the same column (CLAUDE.md — DB-level defaults belong on the model too).
    password_changed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    # Learner language preference (presentation-only — see docs/decisions/
    # 00XX-learner-language-preference.md). "en" | "hi". Deliberately a plain
    # validated string, not a native Postgres enum (same reasoning as
    # weekly_commitment above): adding a third language later is a data change,
    # not a migration. NEVER read by Mentor OS / learner_state / planner /
    # goal_path_service — those stay language-independent by construction; this
    # column is consumed only by content-serving and Lucy's prompt assembly.
    preferred_language = Column(String(5), nullable=False, default="en", server_default="en")
    role = Column(Enum(UserRole), nullable=False, default=UserRole.user, server_default=UserRole.user.value)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))
