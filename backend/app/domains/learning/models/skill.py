# Praxis924 — Mentor OS skill graph models (SkillNode / SkillEdge / ContentItemSkill).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Phase 0 of the Mentor OS Learner Model (Spec 1, ADR 0018).

The skill graph is the Truth-layer *structure* content is measured against (Constitution
D4/D26) — NOT learner state. It is content-catalog data: `slug` is the business identity
(`source='admin'` nodes are regeneration-protected, mirroring the `slot_key` contract of
ADR 0010), and nodes carry provenance, not assertion-versioning (D10/D11 govern
`learner_skill_state`, a later ADR — do not add engine/rule_version here).

Scope is TWO-LEVEL (ADR 0018 Amendment 1, 2026-07-25): a skill is a **transferable competency**,
not a framework. A **canonical** node is global (`framework_id IS NULL`, identity = `slug` alone)
and accumulates evidence across every framework, so mastery transfers by construction. A
**framework-specific** node (`framework_id` set, identity `(framework_id, slug)`) stays local and
may point at the canonical concept it specialises via `canonical_skill_id` (grouping only — NOT a
mastery conduit; INV-SK3). `kind` is *derived* from `framework_id` nullability, never stored. The
`skill_edges` set is a canonical→canonical prerequisite DAG (INV-SK4); cycle rejection lives in the
repository (a query does topological unlocking in Spec 4/5).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON, Column, String, Text, Integer, DateTime, ForeignKey, UniqueConstraint, Index, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.core.database import Base

# JSONB on Postgres, plain JSON on SQLite (unit tests) — same pattern as PlatformSetting.
_JSON = JSON().with_variant(JSONB(), "postgresql")

# `skill_nodes.status`. `planned` = a real, mappable competency Praxis has no lessons for yet:
# a JD asking for it shows an honest "not on Praxis yet" and reaches admin Content Gaps,
# and the coverage gate does not count it as a missing tag (OpenSpec fix-first-learner-onboarding).
SKILL_ACTIVE = "active"
SKILL_PLANNED = "planned"
SKILL_STATUSES = (SKILL_ACTIVE, SKILL_PLANNED)


class SkillNode(Base):
    """A skill-graph vertex — a **transferable competency** (ADR 0018 Amendment 1).

    e.g. canonical "HTTP API Design", "Input Modeling", "Dependency Injection". NOT a lesson
    action ("Creating Resources (POST)") and NOT a pedagogical category ("conceptual"/... — a
    different, unrelated field on the generator).

    Two levels:
      • **canonical** — `framework_id IS NULL`; identity = `slug` alone (global, transferable).
      • **framework-specific** — `framework_id` set; identity `(framework_id, slug)`; local; may
        point at its canonical concept via `canonical_skill_id` (grouping only, INV-SK3).
    `kind` is DERIVED (`is_canonical` below), never stored — one source of truth.
    """
    __tablename__ = "skill_nodes"
    __table_args__ = (
        # Framework-specific nodes: unique per framework.
        UniqueConstraint("framework_id", "slug", name="uq_skill_framework_slug"),
        # Canonical nodes: `slug` alone is the global identity. A partial unique index is
        # required because SQL treats NULL framework_id as distinct, so the composite above
        # would NOT dedupe two canonical rows with the same slug. (Portable across pg + sqlite.)
        Index(
            "uq_skill_canonical_slug", "slug", unique=True,
            postgresql_where=text("framework_id IS NULL"),
            sqlite_where=text("framework_id IS NULL"),
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # NULL ⇒ canonical (global, transferable); set ⇒ framework-specific (local). Amendment 1.
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    # A framework-specific skill MAY specialise a canonical concept (grouping/navigation only —
    # mastery NEVER rolls up through this link, INV-SK3). Canonical skills leave it NULL.
    canonical_skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    name = Column(String(120), nullable=False)
    slug = Column(String(120), nullable=False, index=True)   # business identity (see __table_args__)
    description = Column(Text, nullable=True)
    order_index = Column(Integer, nullable=False, default=0)
    # 'ai' | 'admin'. Admin-authored nodes are NEVER overwritten by regeneration
    # (ADR 0018 §6, mirrors slot_key IS NULL admin-authored exercises, ADR 0010).
    source = Column(String(20), nullable=False, default="ai", server_default="ai")
    # Other words a JD or syllabus uses for this competency ("OOP", "pytest", "JWT"). The
    # requirement matcher treats each like the name. Loaded from curriculum_data/skills.
    aliases = Column(_JSON, nullable=True)
    status = Column(String(20), nullable=False, default=SKILL_ACTIVE, server_default=SKILL_ACTIVE)
    # foundation | intermediate | professional — ordering hint for a fresher's path.
    level = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    framework = relationship("Framework")
    # The canonical concept this framework-specific skill specialises (self-referential).
    canonical_skill = relationship("SkillNode", remote_side=[id], foreign_keys=[canonical_skill_id])
    # Outgoing prerequisite edges: this skill's own prerequisites.
    prerequisite_edges = relationship(
        "SkillEdge",
        foreign_keys="SkillEdge.skill_id",
        back_populates="skill",
        cascade="all, delete-orphan",
    )

    @property
    def is_canonical(self) -> bool:
        """Derived `kind`: canonical ⟺ not bound to a framework (Amendment 1)."""
        return self.framework_id is None


class SkillEdge(Base):
    """A prerequisite edge: `prerequisite_id` must be learned before `skill_id`.

    The edge set forms a DAG — cycle-creating inserts are rejected in the repository
    layer (ADR 0018 §8); the planner relies on the DAG for topological unlocking.
    """
    __tablename__ = "skill_edges"
    __table_args__ = (UniqueConstraint("skill_id", "prerequisite_id", name="uq_skill_edge"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    prerequisite_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    skill = relationship("SkillNode", foreign_keys=[skill_id], back_populates="prerequisite_edges")
    prerequisite = relationship("SkillNode", foreign_keys=[prerequisite_id])


class ContentItemSkill(Base):
    """Association: a lesson (ContentItem) teaches a SkillNode. Many-to-many.

    Drives "what to study" recommendations. A lesson legitimately teaches several skills;
    the load-bearing *assessed* edge is `exercises.skill_id` (where the graded signal is).
    """
    __tablename__ = "content_item_skills"

    content_item_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), primary_key=True,
    )
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="CASCADE"), primary_key=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
