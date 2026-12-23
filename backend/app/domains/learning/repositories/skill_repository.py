# Praxis924 — Mentor OS skill graph repository (Phase 0, ADR 0018 / Spec 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""DB access for the skill graph. Two invariants are load-bearing and enforced here
(not just documented), each with a contract test:

  * DAG integrity — a prerequisite edge that would create a cycle is rejected
    (ADR 0018 §8; the planner relies on the graph staying acyclic for topological
    unlocking, Spec 4/5).
  * Admin protection — `source='admin'` nodes are never overwritten by an AI upsert
    (ADR 0018 §6; mirrors the slot_key IS NULL admin-authored-exercise guarantee of
    ADR 0010).

This layer is content-catalog access; it holds NO learner state (Constitution D4/D26).
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.domains.learning.models.skill import SkillNode, SkillEdge, ContentItemSkill
from app.domains.curriculum.models.content import Exercise


class SkillRepository:
    # ---- nodes -----------------------------------------------------------------

    def create_skill_node(
        self, db: Session, *, framework_id: Optional[UUID] = None, name: str, slug: str,
        description: Optional[str] = None, order_index: int = 0, source: str = "ai",
        canonical_skill_id: Optional[UUID] = None,
    ) -> SkillNode:
        """Create a node. `framework_id=None` ⇒ a **canonical** (global, transferable) skill
        (Amendment 1); a value ⇒ a framework-specific skill. `canonical_skill_id` groups a
        framework-specific skill under its canonical concept (grouping only, INV-SK3) and must
        be None for a canonical node (a canonical never specialises another)."""
        if framework_id is None and canonical_skill_id is not None:
            raise ValidationError("A canonical skill cannot specialise another skill (INV-SK3).")
        node = SkillNode(
            framework_id=framework_id, name=name, slug=slug,
            description=description, order_index=order_index, source=source,
            canonical_skill_id=canonical_skill_id,
        )
        db.add(node)
        db.commit()
        db.refresh(node)
        return node

    def get_by_slug(self, db: Session, framework_id: UUID, slug: str) -> Optional[SkillNode]:
        return (
            db.query(SkillNode)
            .filter(SkillNode.framework_id == framework_id, SkillNode.slug == slug)
            .first()
        )

    def get_canonical_by_slug(self, db: Session, slug: str) -> Optional[SkillNode]:
        """Canonical skills are keyed by `slug` alone (framework_id IS NULL) — Amendment 1."""
        return (
            db.query(SkillNode)
            .filter(SkillNode.framework_id.is_(None), SkillNode.slug == slug)
            .first()
        )

    def upsert_canonical_skill(
        self, db: Session, *, name: str, slug: str,
        description: Optional[str] = None, order_index: int = 0, source: str = "admin",
    ) -> SkillNode:
        """Idempotently create/return a canonical skill by its global slug. Defaults to
        `source='admin'` — canonical skills are authored deliberately and are extremely stable
        (INV-SK1), so they carry the regeneration-protected provenance by default."""
        existing = self.get_canonical_by_slug(db, slug)
        if existing is not None:
            return existing
        return self.create_skill_node(
            db, framework_id=None, name=name, slug=slug,
            description=description, order_index=order_index, source=source,
        )

    def apply_taxonomy_skill(
        self, db: Session, *, slug: str, name: str, description: Optional[str],
        order_index: int, aliases: list, status: str, level: Optional[str], ratified: bool,
    ) -> tuple[SkillNode, str]:
        """Create or update a canonical skill from the approved taxonomy. Returns (node, action)
        where action is "created", "updated" or "unchanged". Does not commit; the caller does.

        The taxonomy is authoritative for the nodes it lists, so name and description are
        brought in line. A RATIFIED node (ADR 0022) is the exception: its name is an
        evidence-identity contract, so it is never rewritten here (only metadata is)."""
        node = self.get_canonical_by_slug(db, slug)
        if node is None:
            node = SkillNode(
                framework_id=None, slug=slug, name=name, description=description,
                order_index=order_index, source="admin", aliases=list(aliases),
                status=status, level=level,
            )
            db.add(node)
            db.flush()
            return node, "created"
        wanted = {"aliases": list(aliases), "status": status, "level": level, "order_index": order_index}
        if not ratified:
            wanted.update(name=name, description=description, source="admin")
        changed = False
        for attr, value in wanted.items():
            if getattr(node, attr) != value:
                setattr(node, attr, value)
                changed = True
        return node, ("updated" if changed else "unchanged")

    def list_for_framework(self, db: Session, framework_id: UUID) -> List[SkillNode]:
        return (
            db.query(SkillNode)
            .filter(SkillNode.framework_id == framework_id)
            .order_by(SkillNode.order_index, SkillNode.name)
            .all()
        )

    def upsert_ai_skill_node(
        self, db: Session, *, framework_id: UUID, name: str, slug: str,
        description: Optional[str] = None, order_index: int = 0,
    ) -> SkillNode:
        """Create or update an AI-derived node — the regeneration path.

        If a node with this (framework_id, slug) already exists and is `source='admin'`,
        it is returned UNCHANGED: admin authorship is sacred (ADR 0018 §6). Otherwise the
        AI values are written and `source` stays/becomes 'ai'.
        """
        existing = self.get_by_slug(db, framework_id, slug)
        if existing is not None:
            if existing.source == "admin":
                return existing  # protected — never overwritten by regeneration
            existing.name = name
            existing.description = description
            existing.order_index = order_index
            db.commit()
            db.refresh(existing)
            return existing
        return self.create_skill_node(
            db, framework_id=framework_id, name=name, slug=slug,
            description=description, order_index=order_index, source="ai",
        )

    # ---- edges (prerequisite DAG) ---------------------------------------------

    def _reaches(self, db: Session, start_id: UUID, target_id: UUID) -> bool:
        """True if `target_id` is reachable from `start_id` by following prerequisite
        edges (start -> its prerequisite -> ... -> target). Iterative BFS; tolerates
        pre-existing cycles defensively via a visited set."""
        seen: set = set()
        stack = [start_id]
        while stack:
            cur = stack.pop()
            if cur == target_id:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            rows = db.query(SkillEdge.prerequisite_id).filter(SkillEdge.skill_id == cur).all()
            stack.extend(r[0] for r in rows)
        return False

    def add_prerequisite(self, db: Session, *, skill_id: UUID, prerequisite_id: UUID) -> SkillEdge:
        """Add "skill requires prerequisite". Rejects self-loops and any edge that would
        close a cycle, keeping the graph a DAG (ADR 0018 §8). Idempotent on an existing edge."""
        if skill_id == prerequisite_id:
            raise ValidationError("A skill cannot be its own prerequisite.")
        # INV-SK4 — real skill graphs wire the prerequisite DAG canonical→canonical (the transferable
        # structure the planner walks); the seed follows this by construction. It is an AUTHORING
        # convention, not a repository-enforced constraint: framework-scoped edges remain valid (the
        # engine is skill-agnostic), so we do not reject them here — only self-loops and cycles.
        # A cycle forms iff the new prerequisite can already reach the skill via prerequisites.
        if self._reaches(db, prerequisite_id, skill_id):
            raise ValidationError("This prerequisite would create a cycle in the skill graph.")

        existing = (
            db.query(SkillEdge)
            .filter(SkillEdge.skill_id == skill_id, SkillEdge.prerequisite_id == prerequisite_id)
            .first()
        )
        if existing is not None:
            return existing

        edge = SkillEdge(skill_id=skill_id, prerequisite_id=prerequisite_id)
        db.add(edge)
        db.commit()
        db.refresh(edge)
        return edge

    def get_prerequisites(self, db: Session, skill_id: UUID) -> List[SkillNode]:
        """Direct prerequisites of a skill (one hop)."""
        return (
            db.query(SkillNode)
            .join(SkillEdge, SkillEdge.prerequisite_id == SkillNode.id)
            .filter(SkillEdge.skill_id == skill_id)
            .all()
        )

    # ---- content <-> skill tagging --------------------------------------------

    def tag_lesson_skill(self, db: Session, *, content_item_id: UUID, skill_id: UUID) -> ContentItemSkill:
        """Idempotently record that a lesson teaches a skill."""
        existing = (
            db.query(ContentItemSkill)
            .filter(
                ContentItemSkill.content_item_id == content_item_id,
                ContentItemSkill.skill_id == skill_id,
            )
            .first()
        )
        if existing is not None:
            return existing
        link = ContentItemSkill(content_item_id=content_item_id, skill_id=skill_id)
        db.add(link)
        db.commit()
        return link

    def set_exercise_skill(self, db: Session, exercise: Exercise, skill_id: Optional[UUID]) -> Exercise:
        """Set (or clear, with None) the skill an exercise measures. `skill_id=None` is a
        first-class value — an untagged exercise is never guessed onto a node (D22)."""
        exercise.skill_id = skill_id
        db.commit()
        db.refresh(exercise)
        return exercise


skill_repository = SkillRepository()
