# Praxis924 — Topic Practice discovery (Practice Engine V2, slice 1). Read-only.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Skill-first practice discovery under the RATIFIED Recommendation Policy
(`docs/plans/recommendation-policy-draft.md`) — this module composes shipped primitives
and adds NO new intelligence:

  * eligibility  = the D6 gates, in SQL (published lesson AND generated problem);
  * ordering     = ratified S4 (unsolved-first → difficulty → deterministic tie), TP-3;
  * annotation   = StateView (bulk, one query — TP-5) + deterministic reason codes (TP-7);
  * snapshot     = policy_version + generated_at on every response (TP-8);
  * framing      = NOT here — the API ships facts, the frontend owns copy (TP-4).

Read-only by construction: no session.commit anywhere; writes stay in the challenge
workspace's shipped evidence wire. Conservatism (R6): ambiguity in any gate resolves to
omission, never a guess.
"""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError
from app.domains.learning.models.skill import SkillNode
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.domains.learning.repositories.mastery_repository import StateView, mastery_repository
from app.domains.learning.services import assertion_service as asrt

# TP-8: the ratified policy identity stamped on every response. Bump ONLY when the
# ratified Recommendation Policy document changes in a way that alters output.
POLICY_VERSION = "recommendation-policy-v1"

# TP-7 reason-code vocabulary (additive-only; schema-freeze-tested).
NO_EVIDENCE = "NO_EVIDENCE"
BUILDING_EVIDENCE = "BUILDING_EVIDENCE"
WEAK_SKILL = "WEAK_SKILL"
NO_CHALLENGE_EVIDENCE = "NO_CHALLENGE_EVIDENCE"
DECAY_REVIEW = "DECAY_REVIEW"
ON_TRACK = "ON_TRACK"

_DECAY_P_KNOWN = 0.6       # mirrors diagnosis_service's decay rule inputs
_DECAY_RETRIEVABILITY = 0.7

_DIFFICULTY_RANK = {"Easy": 0, "Medium": 1, "Hard": 2}


def reason_codes(view: StateView) -> list[str]:
    """Deterministic TP-7 derivation from an already-computed StateView — pure, ordered,
    no queries. Codes are facts; sentences live in the frontend framing module."""
    if not view.exists or view.attempts == 0:
        return [NO_EVIDENCE]
    codes: list[str] = []
    if view.rung == asrt.SILENT:
        codes.append(BUILDING_EVIDENCE)
    elif view.state == asrt.WEAK:
        codes.append(WEAK_SKILL)
    if view.p_known >= _DECAY_P_KNOWN and view.retrievability < _DECAY_RETRIEVABILITY:
        codes.append(DECAY_REVIEW)
    if view.provisional and view.rung != asrt.SILENT:
        codes.append(NO_CHALLENGE_EVIDENCE)
    return codes or [ON_TRACK]


def _skill_entry(sk: SkillNode, view: StateView, eligible: int, solved: int) -> dict:
    return {
        "skill_id": str(sk.id),
        "slug": sk.slug,
        "name": sk.name,
        "description": sk.description or "",
        "state": view.state,
        "rung": view.rung,
        "provisional": view.provisional,
        "attempts": view.attempts,
        "eligible_challenges": eligible,
        "solved_challenges": solved,
        "reason_codes": reason_codes(view),
    }


def skills_index(db: Session, user_id: UUID, scope=None) -> dict:
    """TP-1/TP-2: every CANONICAL skill with ≥1 eligible challenge, annotated for the
    caller. Query budget: eligible counts (1) + solved counts (1) + skill rows (1) +
    bulk state views (1).

    `scope` (audit S4, owner ruling 2026-08-04): the practice hub lists only skills
    relevant to the active track — a platform-wide index put other-track topics in a
    learner's guidance. A `track_scope.TrackScope` (or None ⇒ unscoped, e.g. no track).
    The topic DETAIL route stays reachable by direct URL on purpose: deep links from
    history/timeline remain honest."""
    now = datetime.now(timezone.utc)
    eligible = challenge_repository.eligible_counts_by_skill(db)
    if scope is not None:
        eligible = {sid: n for sid, n in eligible.items() if scope.allows(sid)}
    if not eligible:
        return {"policy_version": POLICY_VERSION, "generated_at": now, "skills": []}
    solved = challenge_repository.solved_counts_by_skill(db, user_id)
    skills = (
        db.query(SkillNode)
        .filter(SkillNode.id.in_(eligible.keys()), SkillNode.framework_id.is_(None))
        .order_by(SkillNode.order_index, SkillNode.slug)
        .all()
    )
    views = mastery_repository.get_state_views(db, user_id, [s.id for s in skills], now)
    return {
        "policy_version": POLICY_VERSION,
        "generated_at": now,
        "skills": [
            _skill_entry(sk, views[sk.id], eligible.get(sk.id, 0), solved.get(sk.id, 0))
            for sk in skills
        ],
    }


def lesson_context(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    """Lucy's lesson-surface context (Lucy Everywhere S2-1): the lesson's taught skills
    annotated with the caller's evidence (bulk, TP-7 codes) + the lesson's first
    practicable challenge. Read-only; three queries; published-lesson gated like every
    learner lesson route. An untagged lesson returns empty skills honestly (never an
    error) — the frontend renders the 'unwired' copy, not a hidden mentor."""
    from app.domains.learning.models.challenge import LessonChallenge
    from app.domains.curriculum.models.content import ContentItem, ContentStatus
    from app.domains.learning.models.skill import ContentItemSkill

    now = datetime.now(timezone.utc)
    lesson = (
        db.query(ContentItem)
        .filter(ContentItem.id == lesson_id, ContentItem.status == ContentStatus.published)
        .first()
    )
    if lesson is None:
        raise ResourceNotFoundError("Lesson not found")

    skills = (
        db.query(SkillNode)
        .join(ContentItemSkill, ContentItemSkill.skill_id == SkillNode.id)
        .filter(ContentItemSkill.content_item_id == lesson_id)
        .order_by(SkillNode.order_index, SkillNode.slug)
        .all()
    )
    views = mastery_repository.get_state_views(db, user_id, [s.id for s in skills], now)

    challenge = (
        db.query(LessonChallenge)
        .filter(LessonChallenge.lesson_id == lesson_id, LessonChallenge.is_generated.is_(True))
        .order_by(LessonChallenge.order_index, LessonChallenge.id)
        .first()
    )
    # Completion State Machine (contract 2026-07-31): the canonical lesson state
    # rides along so every Lucy surface consuming lesson-context reads the same
    # derived truth as the lesson/practice pages (Amendment 2: one state, no
    # per-surface re-derivation).
    from app.domains.curriculum.services import lesson_state_service

    lstate = lesson_state_service.derive(db, user_id, lesson_id, now)

    return {
        "policy_version": POLICY_VERSION,
        "generated_at": now,
        "lesson_id": str(lesson_id),
        "lesson_state": lstate.state,
        "lesson_state_confidence": lstate.confidence,
        "challenge_proven": lstate.challenge_proven,
        "skills": [
            {
                "skill_id": str(sk.id),
                "slug": sk.slug,
                "name": sk.name,
                "state": views[sk.id].state,
                "rung": views[sk.id].rung,
                "provisional": views[sk.id].provisional,
                "attempts": views[sk.id].attempts,
                "reason_codes": reason_codes(views[sk.id]),
            }
            for sk in skills
        ],
        "challenge": (
            {"challenge_id": str(challenge.id), "title": challenge.title} if challenge else None
        ),
    }


def topic_detail(db: Session, user_id: UUID, skill_id: UUID) -> dict:
    """The skill's eligible challenges in ratified S4 order, caller-annotated."""
    now = datetime.now(timezone.utc)
    sk: Optional[SkillNode] = (
        db.query(SkillNode)
        .filter(SkillNode.id == skill_id, SkillNode.framework_id.is_(None))
        .first()
    )
    if sk is None:
        raise ResourceNotFoundError("Practice topic not found")

    rows = challenge_repository.eligible_for_skill(db, skill_id)
    stats = challenge_repository.stats_for_user_by_challenges(db, user_id, [c.id for c, _, _ in rows])

    entries = []
    for challenge, lesson_id, lesson_title in rows:
        st = stats.get(challenge.id, {"attempts": 0, "solved": False})
        entries.append({
            "challenge_id": str(challenge.id),
            "title": challenge.title,
            "difficulty": challenge.difficulty,
            "lesson_id": str(lesson_id),
            "lesson_title": lesson_title,
            "solved": st["solved"],
            "attempts": st["attempts"],
            # internal S4 sort fields (stripped below)
            "_key": (
                1 if st["solved"] else 0,
                _DIFFICULTY_RANK.get(challenge.difficulty, 1),
                str(lesson_id), challenge.order_index, str(challenge.id),
            ),
        })
    entries.sort(key=lambda e: e["_key"])   # TP-3: pure, stable, identical on re-request
    for e in entries:
        e.pop("_key", None)

    view = mastery_repository.get_state_view(db, user_id, sk.id, now)
    solved_count = sum(1 for e in entries if e["solved"])
    return {
        "policy_version": POLICY_VERSION,
        "generated_at": now,
        "skill": _skill_entry(sk, view, len(entries), solved_count),
        "challenges": entries,
    }
