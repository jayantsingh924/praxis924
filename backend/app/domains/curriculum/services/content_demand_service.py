# Praxis924 — Content demand: record what goals need, derive what admin should build.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The supply/demand bridge.

Two operations, deliberately separated:

* `record_gaps` — WRITE. Called when a goal path is computed and finds a required canonical
  skill with no published, tagged content. Idempotent per (learner, goal, skill), because the
  path is recomputed on every read and a demand queue that counts page loads is worthless.
* `demand_queue` — READ. Derives the admin queue by counting rows whose goal is still
  **active**. Nothing is stored: archiving a goal removes its demand with no cleanup job, and
  publishing content removes the gap on the next recomputation without touching these rows.

Rows are never deleted when a gap is filled — they are the record of what learners needed and
when, which is what makes "was that content worth building?" answerable later.
"""
import logging
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from sqlalchemy import true as sa_true

from app.domains.curriculum.models.content import ContentItem, ContentStatus
from app.domains.administration.models.content_demand import ContentDemandEvent
from app.domains.learning.models.skill import ContentItemSkill
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.models.skill import SkillNode

logger = logging.getLogger("Praxis924.ContentDemand")


def record_gaps(db: Session, *, user_id: UUID, goal_id, skill_ids: list) -> int:
    """Record demand for skills a goal needs and Praxis cannot teach. Returns rows created.

    BEST-EFFORT: this runs inside a READ (building a path), so a failure here must never take
    a learner surface down. It also must not leave the caller's session broken — a failed
    INSERT is rolled back to a savepoint, not left poisoning the outer transaction.
    """
    if not skill_ids:
        return 0
    created = 0
    try:
        goal_uuid = UUID(str(goal_id))
        existing = {
            r[0] for r in db.query(ContentDemandEvent.skill_id).filter(
                ContentDemandEvent.user_id == user_id,
                ContentDemandEvent.goal_id == goal_uuid,
            ).all()
        }
        for raw in skill_ids:
            skill_uuid = UUID(str(raw))
            if skill_uuid in existing:
                continue      # same learner, same goal, same skill — one demand, not many
            db.add(ContentDemandEvent(user_id=user_id, goal_id=goal_uuid, skill_id=skill_uuid))
            existing.add(skill_uuid)
            created += 1
        if created:
            db.commit()
    except Exception:                                   # noqa: BLE001 — never break the read
        logger.warning("Could not record content demand for user %s", user_id, exc_info=True)
        db.rollback()
        return 0
    return created


def demand_queue(db: Session, *, limit: int = 100) -> list[dict]:
    """The admin queue: skills learners' ACTIVE goals need, highest demand first.

    Demand counts **distinct learner goals**, not events and not page loads. An archived or
    replaced goal drops out automatically — the join is on `status = "active"`, so "who still
    needs this?" is always answered from current reality rather than from history.
    """
    # A skill leaves this queue by getting CONTENT, not by anyone marking it resolved. Demand
    # rows are kept as history, so the queue must exclude skills that now have published,
    # tagged lessons — otherwise admin keeps seeing work they already did.
    covered = {
        r[0] for r in db.query(ContentItemSkill.skill_id)
        .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
        .filter(ContentItem.status == ContentStatus.published,
                ContentItem.deleted_at.is_(None))
        .distinct().all()
    }

    rows = (
        db.query(
            SkillNode.id, SkillNode.slug, SkillNode.name,
            func.count(func.distinct(ContentDemandEvent.goal_id)).label("goals"),
            func.count(func.distinct(ContentDemandEvent.user_id)).label("learners"),
            func.max(ContentDemandEvent.occurred_at).label("last_requested_at"),
        )
        .join(ContentDemandEvent, ContentDemandEvent.skill_id == SkillNode.id)
        .join(GoalTarget, GoalTarget.id == ContentDemandEvent.goal_id)
        .filter(GoalTarget.status == "active")
        .filter(~SkillNode.id.in_(covered) if covered else sa_true())
        .group_by(SkillNode.id, SkillNode.slug, SkillNode.name)
        .order_by(func.count(func.distinct(ContentDemandEvent.goal_id)).desc(), SkillNode.slug)
        .limit(limit)
        .all()
    )
    return [
        {
            "skill_id": str(r[0]), "skill_slug": r[1], "skill_name": r[2],
            "demand": r[3], "learners": r[4],
            "last_requested_at": r[5].isoformat() if r[5] else None,
            # Always "missing" today: a skill leaves this queue by getting published, tagged
            # content, at which point the goal path stops emitting a gap for it.
            "status": "missing",
        }
        for r in rows
    ]


def unmapped_queue(db: Session, *, limit: int = 100) -> list[dict]:
    """Requirements learners' ACTIVE goals name that Praxis has no canonical SKILL for.

    The step BEFORE a content gap, and previously invisible to admin: a JD asking for "RAG
    Evaluation" when no such `skill_node` exists produces no gap and no demand — the Goal
    Engine simply reports it unmapped to the learner and nothing reaches the content roadmap.
    Measured while verifying the demand loop: the first run recorded 0 gaps precisely because
    the skill did not exist yet.

    Derived, not stored: read off each active goal's own extracted requirements, so it needs
    no table and cannot drift from what the learner was actually shown. Counted by DISTINCT
    GOAL, like content demand.
    """
    goals = db.query(GoalTarget).filter(GoalTarget.status == "active").all()

    # LATE MAPPING, same rule the Goal Engine applies when it rebuilds a path: a requirement
    # stored as unmapped may since have had its canonical skill defined. Without this the
    # queue kept demanding a skill admin had just created — "Define skill" appeared to do
    # nothing, because the goal's STORED snapshot still said unmapped. The snapshot is
    # deliberately never rewritten (the learner confirmed those requirements), so the
    # re-derivation has to happen on read, here as well as in the path.
    from app.domains.learning.services.goal_path_service import goal_path_service

    skills = db.query(SkillNode).order_by(SkillNode.slug).all()

    by_label: dict[str, dict] = {}
    for goal in goals:
        seen_here = set()
        for row in goal.extracted_requirements or []:
            if row.get("mapping_status") == "mapped":
                continue
            label = (row.get("label") or "").strip()
            if not label or label.lower() in seen_here:
                continue
            late = goal_path_service._best_skill(skills, label, list(row.get("source_terms") or []))
            if late is not None:
                # A canonical skill exists for it now — it is a CONTENT gap, not an unmodelled
                # one, and belongs in the other queue. Record that demand HERE: otherwise it
                # only reached the queue on the learner's next goal-page load, so a skill admin
                # just defined vanished from both lists. record_gaps is idempotent, and the
                # content queue already drops skills that have published, tagged lessons.
                record_gaps(db, user_id=goal.user_id, goal_id=goal.id, skill_ids=[late.id])
                continue
            seen_here.add(label.lower())
            entry = by_label.setdefault(label.lower(), {"label": label, "demand": 0, "learners": set()})
            entry["demand"] += 1
            entry["learners"].add(str(goal.user_id))
    out = [
        {"label": e["label"], "demand": e["demand"], "learners": len(e["learners"]),
         # No canonical skill exists yet — that is the admin's next action, and it is a
         # different action from "write a lesson".
         "status": "no_skill"}
        for e in by_label.values()
    ]
    out.sort(key=lambda r: (-r["demand"], r["label"].lower()))
    return out[:limit]
