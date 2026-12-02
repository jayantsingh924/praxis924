# Praxis924 — Mentor OS daily plan model (LearnerDailyPlan).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The planner's output cache (Spec 5 §4). One row per (learner, UTC day): the ordered
plan of what to do today, generated lazily on first access and STABLE within the day
(Spec 5 INV-36). A cache/projection — regenerated per day, never a source of truth.

`items` is an ordered JSON list of plan items, each carrying a `recommendation_id`
(D35 — the effectiveness-loop join key) and a `prediction` (D17). The planner writes this
table only; every consumer (incl. Lucy, later) is read-only.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, UniqueConstraint, JSON, func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.core.database import Base

# JSONB on Postgres, plain JSON on SQLite (unit tests) — same idiom as models/content.py.
JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class LearnerDailyPlan(Base):
    __tablename__ = "learner_daily_plan"
    __table_args__ = (UniqueConstraint("user_id", "plan_date", name="uq_learner_daily_plan"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    plan_date = Column(Date, nullable=False)                    # UTC day
    items = Column(JSONColumn, nullable=False)                  # ordered [{kind, skill_id, reason, est_minutes, prediction, recommendation_id}]
    est_minutes = Column(Integer, nullable=False, default=0)
    engine_version = Column(String(40), nullable=False)        # D11
    rule_version = Column(String(40), nullable=False)          # D11
    generated_at = Column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc),
    )
