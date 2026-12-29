# Praxis924 — Journey Authority: ONE current journey, owned by the active goal.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The single answer to *"what is this learner's current journey?"*.

Before this module, five surfaces answered that question from five different inputs —
`/journey` from `learning_track`, `/roadmap` from `roadmap_data`, the dashboard's Continue
from lesson progress, Today's Mission from *touched* skills, and `/goal` from the GoalTarget.
Measured in a browser on 2026-08-20: a learner whose active goal was "Backend Engineer
(REST / HTTP API design / error handling)" was shown a journey of *Code Review, OOP, File
I/O, mypy* — 110 lessons with no overlap with the goal at all. Worse, after Redo onboarding
archived the goal, re-picking a track resurrected that same 110-lesson journey even though
the learner had **no active goal**.

So: the goal owns the journey, and every surface reads THIS resolver. A second derivation is
exactly how the five drifted apart in the first place.

    active GoalTarget  ->  the Goal Path IS the current journey        (kind="goal")
    no goal, legacy learner (never had one) -> the track journey       (kind="legacy")
    no goal, post-lifecycle learner         -> nothing                 (kind="none")

The legacy branch exists ONLY so learners who predate the goal lifecycle keep a usable app on
deploy day. It can never override an active goal, and it is deliberately unavailable to a
learner who has used goals — resurrecting a track journey for them is the defect above.

`learning_track` and `roadmap_data` keep their other jobs (scoping progress, unlocks, the
track-reselect flow). They are simply no longer the authority on where the learner is going.
"""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.learning.models.goal import GoalTarget
from app.domains.identity.models.user import User

KIND_GOAL = "goal"
KIND_LEGACY = "legacy"
KIND_NONE = "none"


def _has_ever_had_a_goal(db: Session, user_id: UUID) -> bool:
    """Any goal, active or archived. A learner who has been through the lifecycle must not
    fall back to the track journey when they archive their goal — that fallback is what made
    Redo onboarding look broken."""
    return db.query(GoalTarget.id).filter(GoalTarget.user_id == user_id).first() is not None


def resolve(db: Session, user: User, now: datetime | None = None) -> dict:
    """The current journey. Never raises; a failure resolves to `none` rather than taking a
    learner surface down with it.

    Returns:
        kind          — "goal" | "legacy" | "none"
        goal_id/title — set for kind="goal"
        paths         — journey spine, SHAPE-COMPATIBLE with `learner_state.journey_paths`
                        so existing consumers keep rendering (one entry per required skill
                        for a goal journey, one per learning path for a legacy one)
        lesson_ids    — every lesson ON the journey; the membership set the dashboard's
                        Continue is gated on
        skill_ids     — required skills; the planner's candidate universe
    """
    now = now or datetime.now(timezone.utc)
    empty = {"kind": KIND_NONE, "goal_id": None, "title": None,
             "paths": [], "lesson_ids": [], "skill_ids": []}
    try:
        from app.domains.learning.services.goal_path_service import goal_path_service

        goal = goal_path_service.active_for_user(db, user.id)
        if goal is not None:
            return _from_goal(db, goal, now)
        if _has_ever_had_a_goal(db, user.id):
            # Deliberate: they archived it. No journey until they set a new one.
            return empty
        return _legacy(db, user)
    except Exception:                                   # noqa: BLE001 — never break a surface
        import logging
        logging.getLogger("Praxis924.Journey").warning(
            "current_journey.resolve failed for user %s; reporting no journey", user.id,
            exc_info=True)
        return empty


def _from_goal(db: Session, goal: GoalTarget, now: datetime) -> dict:
    """The Goal Path, rendered as a journey. Ordering, skips and content gaps come straight
    from the Goal Engine — nothing is re-sorted or re-decided here."""
    from app.domains.learning.services.goal_path_service import goal_path_service

    path = goal_path_service.build_path(db, goal=goal, now=now)
    lesson_ids: list[str] = []
    skill_ids: list[str] = []
    # One journey entry per required skill, in the Goal Engine's order. Grouping by skill (not
    # by learning path) is the point: a goal journey crosses paths and technologies freely.
    by_skill: dict[str, dict] = {}
    for item in path["path"]:
        skill_slug = item.get("skill_slug") or item["id"]
        entry = by_skill.setdefault(skill_slug, {
            "path": skill_slug,
            "name": item.get("skill_name") or item["title"],
            "done": 0, "total": 0, "completed": False,
            "identity": "", "identity_future": "",
            # Extra, additive: lets a surface explain WHY this is on the journey without
            # re-deriving it (a content gap is not a lesson the learner failed to do).
            "action": item["action"],
        })
        if item["action"] == "learn" and item.get("lesson_id"):
            entry["total"] += 1
            lesson_ids.append(item["lesson_id"])
        if item.get("skill_id"):
            skill_ids.append(item["skill_id"])

    completed = _completed_ids(db, goal.user_id)
    for item in path["path"]:
        if item["action"] == "learn" and item.get("lesson_id"):
            slug = item.get("skill_slug") or item["id"]
            if _as_uuid(item["lesson_id"]) in completed:
                by_skill[slug]["done"] += 1
    for entry in by_skill.values():
        entry["completed"] = entry["total"] > 0 and entry["done"] == entry["total"]

    # Skills already proved are part of the story ("you can skip this"), not hidden work.
    for item in path["skipped"]:
        slug = item.get("skill_slug") or item["id"]
        by_skill.setdefault(slug, {
            "path": slug, "name": item.get("skill_name") or item["title"],
            "done": 0, "total": 0, "completed": True,
            "identity": "", "identity_future": "", "action": "skip",
        })
        if item.get("skill_id"):
            skill_ids.append(item["skill_id"])

    # EVERY required skill is on the journey, exactly once. The path emits each lesson once,
    # under the first skill that needs it, so a requirement whose lessons are all shared with
    # an earlier skill had no path item and vanished here — the dashboard said "1/5
    # requirements" while /goal listed 6. Its entry counts its OWN lessons (shared ones too),
    # so finishing them completes both requirements, as it truly does.
    for gap in path.get("gaps", []):
        slug = gap.get("skill_slug") or gap["skill_id"]
        if slug in by_skill:
            continue
        own = [lid for lid in gap.get("lesson_ids", []) if lid]
        done = sum(1 for lid in own if _as_uuid(lid) in completed)
        by_skill[slug] = {
            "path": slug, "name": gap.get("skill_name") or gap.get("requirement_label") or slug,
            "done": done, "total": len(own), "completed": bool(own) and done == len(own),
            "identity": "", "identity_future": "", "action": "learn",
        }
        skill_ids.append(gap["skill_id"])

    return {
        "kind": KIND_GOAL,
        "goal_id": path["goal_id"],
        "title": path["title"],
        "paths": list(by_skill.values()),
        "lesson_ids": lesson_ids,
        "skill_ids": sorted(set(skill_ids)),
    }


def _legacy(db: Session, user: User) -> dict:
    from app.domains.learning.services import learner_state

    paths = learner_state.journey_paths(db, user.id, user.learning_track)
    return {
        "kind": KIND_LEGACY if paths else KIND_NONE,
        "goal_id": None,
        "title": None,
        "paths": paths,
        # Legacy journeys do not gate Continue: the track journey has always been the
        # learner's whole track, and narrowing it now would change behaviour for learners
        # this branch exists to protect.
        "lesson_ids": [],
        "skill_ids": [],
    }


def _completed_ids(db: Session, user_id: UUID) -> set:
    from app.domains.learning.services import learner_state

    return learner_state._completed_ids(db, user_id)


def _as_uuid(value):
    try:
        return UUID(str(value))
    except (ValueError, TypeError):
        return value


def is_on_journey(journey: dict, lesson_id) -> bool:
    """Membership test for the dashboard's Continue card.

    A legacy journey carries no lesson set and answers True — it never gated Continue, and
    switching it on for those learners would be a behaviour change this slice does not want.
    """
    if journey.get("kind") != KIND_GOAL:
        return True
    if not lesson_id:
        return False
    return str(lesson_id) in {str(x) for x in journey.get("lesson_ids") or []}
