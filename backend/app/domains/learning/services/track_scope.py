# Praxis924 — track-relevant scoping for learner-guidance reads (audit 2026-08-04).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""THE one definition of "relevant to the learner's active track" for skill-centric
surfaces (Learner State Consumer Audit, owner rulings 2026-08-04).

Why "relevant" and not "evidenced-in": skills are two-level (ADR 0018 Amendment 1) and a
CANONICAL skill accumulates evidence across every framework — mastery transfers by
construction, and that is frozen design. Filtering by where evidence CAME FROM would break
that transfer. Filtering by where a skill is TAUGHT (≥1 lesson in the active technology)
keeps transfer intact — a canonical skill taught in both tracks stays visible everywhere —
while dropping other-track-only skills from guidance surfaces (the "UI Composition on a
.NET dashboard" defect).

Same fallback rule as Journey Authority 2.0.2: an unresolvable track means DO NOT SCOPE,
never scope-to-empty — a broken track slug is the TrackReselectModal's problem, and
blanking a learner's mentor on top of it would punish them twice.

This module is read-only and evidence-preserving by design: nothing here deletes or
invalidates rows on a track switch. Every consumer filters at read time, so a switch-back
re-activates the old track's guidance losslessly (the property 2.0.2 proved for Resume).
"""
from dataclasses import dataclass
from typing import Optional, Set
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology
from app.domains.learning.models.skill import ContentItemSkill


@dataclass
class TrackScope:
    """`skill_ids is None` ⇒ don't scope (no track, or the slug didn't resolve)."""
    technology: Optional[Technology]
    skill_ids: Optional[Set[UUID]]

    def allows(self, skill_id) -> bool:
        """True when the skill may appear on a guidance surface. Accepts UUID or str;
        an item with NO skill attribution is never suppressed by scoping."""
        if self.skill_ids is None or not skill_id:
            return True
        sid = skill_id if isinstance(skill_id, UUID) else UUID(str(skill_id))
        return sid in self.skill_ids


_UNSCOPED = TrackScope(technology=None, skill_ids=None)


def resolve(db: Session, user) -> TrackScope:
    """The learner's active-track scope. One call per request, threaded to every read —
    a second resolution is how two widgets drift (same rule as learner_state.resume)."""
    slug = (getattr(user, "learning_track", None) or "").strip()
    if not slug:
        return _UNSCOPED
    tech = (
        db.query(Technology)
        .filter(func.lower(Technology.slug) == slug.lower(), Technology.deleted_at.is_(None))
        .first()
    )
    if tech is None:
        return _UNSCOPED
    # Skills ASSESSED THROUGH the technology's content: ContentItemSkill → ContentItem →
    # Framework → Domain(technology). Same join `mentor_home._technology_skill_ids` has
    # always used for readiness — the one Mentor OS read that was already track-correct.
    rows = (
        db.query(ContentItemSkill.skill_id)
        .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
        .join(Framework, Framework.id == ContentItem.framework_id)
        .join(Domain, Domain.id == Framework.domain_id)
        .filter(Domain.technology_id == tech.id)
        .distinct()
        .all()
    )
    return TrackScope(technology=tech, skill_ids={r[0] for r in rows})
