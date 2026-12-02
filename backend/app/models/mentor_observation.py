# Praxis924 — Mentor OS observations (ADR 0024, D3/D5/D8).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A persisted, evidence-linked observation about ONE learner's learning behaviour.

Contract (docs/plans/observation-recommendation-engine-contract.md):
  * D3 — append-only; confidence-labelled; policy-versioned; statement copy is a
    server-authored SEED (same precedent as the mentor timeline's `title_seed`).
  * D8 — `evidence_refs` is the spine: an observation with no evidence is INVALID and
    the engine refuses to write it (enforced in `observation_engine`, tested).
  * D5 — the learner owns this data: it is inspectable (Mentor Notes renders it),
    refusable (`dismissed_at`, learner-set, never system-set), and leaves with them.

Two distinct "inactive" states, deliberately separate columns:
  * `dismissed_at` — the LEARNER refused it (C4). Never set by the system, never
    resurfaces, excluded from every recommendation `because` chain.
  * `resolved_at`  — the SYSTEM observed the condition no longer holds (e.g. a weak
    skill became strong). Conflating this with dismissal would erase the difference
    between "you told me to drop it" and "it stopped being true" — and A9 provenance
    requires that difference to stay visible.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.database import Base

JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class MentorObservation(Base):
    __tablename__ = "mentor_observations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # OBSERVATION_KINDS in observation_engine — additive-only vocabulary (schema-freeze
    # spirit of TP-7's reason codes).
    kind = Column(String(40), nullable=False, index=True)
    # SET NULL, not CASCADE: an observation is a historical record of what was seen —
    # it outlives the skill node it was seen on (same rule as exercise_attempts).
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    # Denormalized so the note stays renderable if the skill node is ever gone.
    skill_name = Column(String(120), nullable=False, default="", server_default="")
    statement_seed = Column(Text, nullable=False)
    # low | medium | high — from evidence volume, thresholds are experiment-layer
    # config stamped into policy_version (OQ-1 ruling).
    confidence = Column(String(10), nullable=False)
    # D8: attempt ids (exercise + challenge), non-empty by contract.
    evidence_refs = Column(JSONColumn, nullable=False)
    policy_version = Column(String(60), nullable=False)
    generated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True,
    )
    # Learner refusal (C4). Only the learner's dismiss endpoint writes this.
    dismissed_at = Column(DateTime(timezone=True), nullable=True)
    # System resolution: the condition stopped holding on a later refresh.
    resolved_at = Column(DateTime(timezone=True), nullable=True)
