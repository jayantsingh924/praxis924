# Praxis924 — Mentor Dashboard composer (Lucy Everywhere S3). Read-only; zero LLM calls.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""`GET /mentor/home`'s single composer: weekly narrative facts, D-4 technology readiness,
and the deterministic weekly digest. Everything here is derived from what Mentor OS already
stores (attempt records, StateViews, the skill graph) — the prime directive in code: Lucy
presents; she never invents.

Honesty rules (ADR 0023 Article V, design S3-2/3/4):
- The narrative claims measured ACTIVITY and current STANDING only — never a trend or
  delta ("you improved by…") the engine did not measure. Empty window ⇒ empty facts.
- Readiness exists only over ≥ MIN_MEASURED_SKILLS measured skills in the learner's track
  technology; below that the field is None (no fake 0%, no thin-evidence number).
- The digest is pure counts; zero attempts ⇒ None (guilt-free absence, not a zero row).

The only write is the `learner_readiness` cache row — a re-derivable projection whose
stored value is reused until a constituent skill's rung/provisional flag changes
("updates only on rung transitions", policy D-4).
"""
import hashlib

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.learning.models.challenge import LessonChallenge, ChallengeAttempt
from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise
from app.domains.learning.models.learner_readiness import LearnerReadiness
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.skill import SkillNode, ContentItemSkill
from app.domains.identity.models.user import User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services import assertion_service as asrt
from app.domains.learning.services import practice_service

POLICY_VERSION = "mentor-home-v1"
WINDOW_DAYS = 7

# D-4 (ratified): weighted rung score × retrievability, provisional capped at firm weight.
RUNG_WEIGHT = {"mastery": 1.0, "firm": 0.75, "soft": 0.4, "silent": 0.0}
PROVISIONAL_CAP = RUNG_WEIGHT["firm"]
MIN_MEASURED_SKILLS = 3   # below this: honest absence, never a thin-evidence number

# Narrative thresholds (S3-2): "real evidence this week" needs sustained correct work.
ADVANCED_MIN_CORRECT = 3
MAX_ADVANCED = 2
MAX_NEEDS_EVIDENCE = 1


def _window_start(now: datetime) -> datetime:
    return now - timedelta(days=WINDOW_DAYS)


def _week_attempt_rows(db: Session, user_id: UUID, now: datetime):
    """The last-7-day attempt record, as (skill_id|None, correct, created_at) tuples.

    Exercise attempts resolve their skill through `exercises.skill_id`; the LEFT joins
    keep orphaned attempts (exercise deleted → SET NULL) and untagged items — they count
    toward effort (digest) even when they can't feed a per-skill fact (narrative).
    Challenge rows count SUBMITS only ("Run" is a practice check, not evidence).
    """
    start = _window_start(now)
    ex_rows = (
        db.query(Exercise.skill_id, ExerciseAttempt.is_correct, ExerciseAttempt.created_at)
        .select_from(ExerciseAttempt)
        .outerjoin(Exercise, Exercise.id == ExerciseAttempt.exercise_id)
        .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.created_at >= start, ExerciseAttempt.evidence())
        .all()
    )
    ch_rows = (
        db.query(LessonChallenge.skill_id, ChallengeAttempt.passed, ChallengeAttempt.created_at)
        .select_from(ChallengeAttempt)
        .outerjoin(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
        .filter(
            ChallengeAttempt.user_id == user_id,
            ChallengeAttempt.is_submit.is_(True),
            ChallengeAttempt.created_at >= start,
        )
        .all()
    )
    return ex_rows, ch_rows


def _narrative(db: Session, user_id: UUID, now: datetime, scope=None) -> dict:
    """S3-2: weekly facts — measured activity × current standing. Never a delta.

    `scope` (audit S2, owner ruling 2026-08-04): "Your week, as I measured it" names
    SKILLS, so after a track switch it must not narrate other-track-only ones. Read-time
    filter over the same attempt rows — the digest (pure counts, names nothing) stays
    deliberately unfiltered per the same ruling (S6)."""
    ex_rows, ch_rows = _week_attempt_rows(db, user_id, now)
    if not ex_rows and not ch_rows:
        # A silent week produces silence (Article V) — even a standing fact ("Y needs
        # evidence") would read as guilt when the learner did nothing this week.
        return {"advanced": [], "needs_evidence": []}
    correct_by_skill: dict = {}
    for skill_id, correct, _at in list(ex_rows) + list(ch_rows):
        if skill_id is None:
            continue
        if scope is not None and not scope.allows(skill_id):
            continue
        if correct:
            correct_by_skill[skill_id] = correct_by_skill.get(skill_id, 0) + 1

    advanced = []
    if correct_by_skill:
        views = mastery_repository.get_state_views(db, user_id, list(correct_by_skill), now)
        names = dict(
            db.query(SkillNode.id, SkillNode.name).filter(SkillNode.id.in_(correct_by_skill)).all()
        )
        candidates = [
            (skill_id, n) for skill_id, n in correct_by_skill.items()
            if n >= ADVANCED_MIN_CORRECT
            and views[skill_id].state in (asrt.DEVELOPING, asrt.STRONG)
        ]
        # Deterministic: most correct evidence first, then name.
        candidates.sort(key=lambda c: (-c[1], names.get(c[0], "")))
        advanced = [
            {"skill_id": str(sid), "name": names.get(sid, "this skill"), "correct_attempts": n}
            for sid, n in candidates[:MAX_ADVANCED]
        ]

    # Below the assertion floor among TOUCHED skills (a state row exists) — lowest first.
    needs = []
    touched = (
        db.query(SkillNode, LearnerSkillState)
        .join(LearnerSkillState, LearnerSkillState.skill_id == SkillNode.id)
        .filter(LearnerSkillState.user_id == user_id)
        .all()
    )
    if scope is not None:
        touched = [(sk, st) for sk, st in touched if scope.allows(sk.id)]
    if touched:
        views = mastery_repository.get_state_views(db, user_id, [sk.id for sk, _ in touched], now)
        weak = [
            (sk, views[sk.id]) for sk, _ in touched
            if views[sk.id].state in (asrt.WEAK, asrt.UNKNOWN)
        ]
        weak.sort(key=lambda t: (t[1].effective_mastery, t[0].slug))
        needs = [
            {
                "skill_id": str(sk.id), "name": sk.name, "state": view.state,
                "reason_codes": practice_service.reason_codes(view),
            }
            for sk, view in weak[:MAX_NEEDS_EVIDENCE]
        ]

    return {"advanced": advanced, "needs_evidence": needs}


def _technology_skill_ids(db: Session, technology_id: UUID) -> list:
    """Skills assessed through a technology's content: ContentItemSkill → ContentItem →
    Framework → Domain(technology). The content-tagging route reaches canonical skills
    too (framework_id NULL), which a SkillNode.framework_id scope would silently drop."""
    rows = (
        db.query(ContentItemSkill.skill_id)
        .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
        .join(Framework, Framework.id == ContentItem.framework_id)
        .join(Domain, Domain.id == Framework.domain_id)
        .filter(Domain.technology_id == technology_id)
        .distinct()
        .all()
    )
    return [r[0] for r in rows]


def _fingerprint(views: list) -> str:
    parts = sorted(f"{v.skill_id}:{v.rung}:{int(v.provisional)}" for v in views)
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def d4_value(views: list) -> float:
    """The ratified D-4 formula, verbatim: mean over measured skills of
    weight(rung) × retrievability, provisional capped at firm weight."""
    total = 0.0
    for v in views:
        weight = RUNG_WEIGHT.get(v.rung, 0.0)
        if v.provisional:
            weight = min(weight, PROVISIONAL_CAP)
        total += weight * v.retrievability
    return round(total / len(views), 4) if views else 0.0


def _readiness(db: Session, user: User, now: datetime) -> dict | None:
    """S3-3: the D-4 readiness for the learner's track technology, rung-transition-stable."""
    track = (user.learning_track or "").strip()
    if not track:
        return None
    tech = db.query(Technology).filter(Technology.slug == track).first()
    if tech is None:
        return None

    scope = _technology_skill_ids(db, tech.id)
    if not scope:
        return None
    measured_ids = [
        r[0] for r in
        db.query(LearnerSkillState.skill_id)
        .filter(LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id.in_(scope))
        .all()
    ]
    if len(measured_ids) < MIN_MEASURED_SKILLS:
        return None

    views = list(mastery_repository.get_state_views(db, user.id, measured_ids, now).values())
    fp = _fingerprint(views)
    cached = (
        db.query(LearnerReadiness)
        .filter(LearnerReadiness.user_id == user.id, LearnerReadiness.technology_id == tech.id)
        .first()
    )
    if cached is not None and cached.fingerprint == fp:
        # Stable between rung transitions (D-4): retrievability drift never moves the number.
        return {"technology": tech.name, "value": cached.value, "skill_count": cached.skill_count}

    value = d4_value(views)

    if cached is None:
        cached = LearnerReadiness(user_id=user.id, technology_id=tech.id,
                                  value=value, skill_count=len(views), fingerprint=fp)
        db.add(cached)
    else:
        cached.value, cached.skill_count, cached.fingerprint = value, len(views), fp
    db.commit()
    return {"technology": tech.name, "value": value, "skill_count": len(views)}


def _digest(db: Session, user_id: UUID, now: datetime) -> dict | None:
    """S3-4: pure last-7-day counts; zero attempts ⇒ None (absence, not a zero row)."""
    ex_rows, ch_rows = _week_attempt_rows(db, user_id, now)
    if not ex_rows and not ch_rows:
        return None
    attempts = len(ex_rows) + len(ch_rows)
    correct = sum(1 for _s, ok, _at in list(ex_rows) + list(ch_rows) if ok)
    challenges_passed = sum(1 for _s, ok, _at in ch_rows if ok)
    skills_practiced = len({s for s, _ok, _at in list(ex_rows) + list(ch_rows) if s is not None})
    active_days = len({at.date() for _s, _ok, at in list(ex_rows) + list(ch_rows) if at is not None})
    return {
        "attempts": attempts, "correct": correct, "challenges_passed": challenges_passed,
        "skills_practiced": skills_practiced, "active_days": active_days,
    }


def home(db: Session, user: User, now: datetime) -> dict:
    """The Mentor Dashboard payload: narrative + readiness + digest, one snapshot (TP-8).

    Scope split per the audit rulings (2026-08-04): narrative names skills → track-scoped
    (S2); digest is pure effort counts → deliberately global (S6); readiness was already
    track-scoped by construction."""
    from app.domains.learning.services import track_scope

    scope = track_scope.resolve(db, user)
    return {
        "policy_version": POLICY_VERSION,
        "generated_at": now,
        "narrative": _narrative(db, user.id, now, scope=scope),
        "readiness": _readiness(db, user, now),
        "digest": _digest(db, user.id, now),
    }
