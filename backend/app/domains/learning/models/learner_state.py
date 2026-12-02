# Praxis924 — Mentor OS learner state model (LearnerSkillState).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The canonical learner model (ADR 0019). One row per (learner, skill): the CURRENT
projected mastery. It is a *materialized projection* of the append-only attempt stream —
rebuildable by replay, NEVER a source of truth (D10/D11). Written by exactly one path,
`mastery_repository.apply_attempt_evidence` (ADR 0019 INV-A); every other subsystem
(Lucy, planner, recommendations, analytics) is a read-only consumer (D26).

`p_known`/`half_life_days` are the stored latent state; `effective_mastery`/`certainty`
are DERIVED on read (mastery_service), never stored (INV-H). `engine_version`/
`rule_version` stamp the algorithm+params so a bump recomputes by replay (D11).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, DateTime, ForeignKey, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class LearnerSkillState(Base):
    __tablename__ = "learner_skill_state"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_learner_skill"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    p_known = Column(Float, nullable=False, default=0.25, server_default="0.25")           # BKT latent P(mastered)
    half_life_days = Column(Float, nullable=False, default=1.0, server_default="1.0")      # decay stability
    last_practiced_at = Column(DateTime(timezone=True), nullable=True)
    attempts = Column(Integer, nullable=False, default=0, server_default="0")              # denormalized, rebuildable
    first_try_correct = Column(Integer, nullable=False, default=0, server_default="0")     # memorize/guess proxy
    distinct_items = Column(Integer, nullable=False, default=0, server_default="0")        # D7 "≥2 distinct items"
    # Count of non-MCQ (challenge) observations applied to this row. has_non_mcq_evidence
    # is derived as `non_mcq_attempts > 0` (O(1), no extra query) — the signal INV-17 needs
    # to unlock the Mastery rung. Denormalized like `attempts`, rebuildable by replay.
    non_mcq_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    engine_version = Column(String(40), nullable=False)   # D11 — algorithm identity
    rule_version = Column(String(40), nullable=False)     # D11 — params/thresholds identity
    evidence_hash = Column(String(64), nullable=True)     # D10 — contributing-attempts fingerprint
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )
