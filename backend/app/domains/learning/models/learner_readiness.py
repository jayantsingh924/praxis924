# Praxis924 — technology-readiness cache (Lucy Everywhere S3, policy D-4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""One row per (learner, technology): the D-4 readiness value plus the rung fingerprint it
was computed from. A cache, never a source of truth — the value is fully re-derivable from
StateViews. The fingerprint (sorted skill/rung/provisional hash) is what makes the number
STABLE: reads recompute the fingerprint cheaply and reuse the stored value until a
constituent rung actually changes, so retrievability drift never jitters the surface
("updates only on rung transitions", D-4).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class LearnerReadiness(Base):
    __tablename__ = "learner_readiness"
    __table_args__ = (UniqueConstraint("user_id", "technology_id", name="uq_learner_readiness"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    technology_id = Column(
        UUID(as_uuid=True), ForeignKey("technologies.id", ondelete="CASCADE"), nullable=False,
    )
    value = Column(Float, nullable=False)            # 0.0–1.0 (surface renders a %)
    skill_count = Column(Integer, nullable=False)    # the honest basis ("based on N measured skills")
    fingerprint = Column(String(64), nullable=False) # sha256 over sorted (skill, rung, provisional)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
