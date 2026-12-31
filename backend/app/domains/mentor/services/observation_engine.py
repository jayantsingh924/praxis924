# Praxis924 — the Observation + Recommendation Engine (ADR 0024). Deterministic.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Observation → Evidence → Recommendation → Because.

D1: every function here is a deterministic rule over persisted evidence — no LLM
anywhere in this path, reproducible from the DB at any time. The rules CONSUME the
already-shipped derivations (mastery StateViews, assertion states) and add no new
mastery math; they materialize *patterns* as inspectable, evidence-linked rows.

D4: recommendations are DERIVED ON READ, never stored — a stored recommendation
contradicting a fresh skill state would be a false model claim.

D8 (the spine): an observation without evidence_refs is refused at write; every
recommendation's `because` carries {observation_id, statement_seed, evidence_refs}
down to attempt ids, and a dismissed observation drops out of every chain.

Thresholds are experiment-layer config (OQ-1): tune freely via env/settings; the
active values are stamped into each observation's policy_version so history stays
interpretable after tuning.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import Exercise
from app.domains.mentor.models.mentor_observation import MentorObservation
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.skill import SkillNode
from app.domains.learning.repositories.mastery_repository import StateView, mastery_repository
from app.domains.learning.services import assertion_service as asrt

# Bumped when the RULES change shape; threshold values are appended at runtime so a
# tuned deployment is distinguishable from a rule change (OQ-1).
# v2 (2026-07-30): QUIZ_STRONG_CODE_MISSING tightened — see candidate_kinds.
_RULES_VERSION = "observation-engine-v2"

# Mirrors practice_service's decay inputs — same condition, same numbers, one meaning.
_DECAY_P_KNOWN = 0.6
_DECAY_RETRIEVABILITY = 0.7

# ---------------------------------------------------------------------------
# Observation kinds (additive-only vocabulary) + their statement seeds.
# Voice-guide-bound (D7): work-directed, confidence carried by the confidence field
# (rendered as "early signal" vs "consistent pattern" client-side), no predictions.
# ---------------------------------------------------------------------------
WEAK_SKILL_PERSISTENT = "WEAK_SKILL_PERSISTENT"
DECAY = "DECAY"
QUIZ_STRONG_CODE_MISSING = "QUIZ_STRONG_CODE_MISSING"
STRONG_CONFIRMED = "STRONG_CONFIRMED"

_STATEMENT_SEEDS = {
    WEAK_SKILL_PERSISTENT: "{name} keeps missing — the evidence says it needs focused practice.",
    DECAY: "{name} was solid earlier and is fading — a short review restores it.",
    QUIZ_STRONG_CODE_MISSING: "{name} is quiz-strong with no code evidence yet — confirming it in code is the harder claim.",
    STRONG_CONFIRMED: "{name} is confirmed in code — the strongest evidence there is.",
}

# What each observation kind recommends (v1: WHICH action, never how hard — OQ-3).
# STRONG_CONFIRMED is deliberately absent: it is a note, not an action.
_ACTIONS = {
    WEAK_SKILL_PERSISTENT: ("practice_skill", "Practice {name}", 10),
    DECAY: ("review_skill", "Review {name}", 8),
    QUIZ_STRONG_CODE_MISSING: ("solve_challenge", "Solve a {name} challenge", 15),
}
_PRIORITY = [WEAK_SKILL_PERSISTENT, DECAY, QUIZ_STRONG_CODE_MISSING]

_EVIDENCE_CAP = 20
_MAX_RECOMMENDATIONS = 3


def policy_version() -> str:
    return f"{_RULES_VERSION}(min={settings.OBS_MIN_EVIDENCE},high={settings.OBS_HIGH_EVIDENCE})"


# ---------------------------------------------------------------------------
# Pure rules — unit-tested directly.
# ---------------------------------------------------------------------------

def candidate_kinds(view: StateView) -> List[str]:
    """Which observation kinds a skill's current StateView supports. Pure.

    The threshold gate is absolute: below OBS_MIN_EVIDENCE relevant attempts, the
    engine says NOTHING about a skill (C8 — no claim without enough evidence)."""
    if not view.exists or view.attempts < settings.OBS_MIN_EVIDENCE:
        return []
    kinds: List[str] = []
    if view.state == asrt.WEAK:
        kinds.append(WEAK_SKILL_PERSISTENT)
    if view.p_known >= _DECAY_P_KNOWN and view.retrievability < _DECAY_RETRIEVABILITY:
        kinds.append(DECAY)
    # v2 tightening: the kind's name PROMISES "quiz-strong", so the quiz evidence
    # must actually read strong — firm rung (the provisional cap, INV-17) and not a
    # weak state. v1 fired on any provisional non-silent skill, which let the engine
    # claim "strong on quizzes" about a skill it simultaneously called weak — the
    # owner caught the contradiction on the dashboard, in one card. Previously
    # written v1 rows self-heal: refresh no longer emits the kind for them, so the
    # next read resolves them.
    if (
        view.provisional
        and view.rung in (asrt.FIRM, asrt.MASTERY)
        and view.state != asrt.WEAK
    ):
        kinds.append(QUIZ_STRONG_CODE_MISSING)
    if view.state == asrt.STRONG and not view.provisional:
        kinds.append(STRONG_CONFIRMED)
    return kinds


def confidence_for(attempts: int) -> str:
    """Evidence volume → carried confidence (C8). `low` is unreachable by design in
    v1 (below OBS_MIN_EVIDENCE nothing is written) — reserved for future kinds."""
    return "high" if attempts >= settings.OBS_HIGH_EVIDENCE else "medium"


# ---------------------------------------------------------------------------
# Evidence lookup (D8) — attempt ids, newest first, capped.
# ---------------------------------------------------------------------------

def _evidence_for_skill(db: Session, user_id: UUID, skill_id: UUID) -> List[str]:
    quiz_ids = [
        str(row[0]) for row in (
            db.query(ExerciseAttempt.id)
            .join(Exercise, Exercise.id == ExerciseAttempt.exercise_id)
            .filter(ExerciseAttempt.user_id == user_id, Exercise.skill_id == skill_id, ExerciseAttempt.evidence())
            .order_by(ExerciseAttempt.created_at.desc())
            .limit(_EVIDENCE_CAP)
            .all()
        )
    ]
    code_ids = [
        str(row[0]) for row in (
            db.query(ChallengeAttempt.id)
            .join(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
            .filter(ChallengeAttempt.user_id == user_id, LessonChallenge.skill_id == skill_id)
            .order_by(ChallengeAttempt.created_at.desc())
            .limit(_EVIDENCE_CAP)
            .all()
        )
    ]
    return (quiz_ids + code_ids)[:_EVIDENCE_CAP]


def _views_for_user(db: Session, user_id: UUID, now: datetime) -> List[tuple]:
    """(SkillNode, StateView) for every canonical skill. One bulk state read."""
    skills = (
        db.query(SkillNode)
        .filter(SkillNode.framework_id.is_(None))
        .order_by(SkillNode.order_index, SkillNode.slug)
        .all()
    )
    if not skills:
        return []
    views = mastery_repository.get_state_views(db, user_id, [s.id for s in skills], now)
    return [(s, views[s.id]) for s in skills]


# ---------------------------------------------------------------------------
# Refresh — the only write path. Append-only + resolution, never mutation.
# ---------------------------------------------------------------------------

def refresh_observations(db: Session, user_id: UUID, now: Optional[datetime] = None) -> int:
    """Materialize newly-true observations; resolve ones whose condition stopped
    holding. Returns how many were written. Idempotent per state of the evidence:
    an active observation of the same (kind, skill) is never duplicated."""
    now = now or datetime.now(timezone.utc)
    pairs = _views_for_user(db, user_id, now)
    if not pairs:
        return 0

    # Unresolved rows = active + learner-dismissed. BOTH block re-creation: a
    # dismissed observation never resurfaces while its condition still holds (D5).
    # Only RESOLVED rows stop blocking — the condition genuinely ended, so a later
    # recurrence is a new observation with fresh evidence.
    unresolved: List[MentorObservation] = (
        db.query(MentorObservation)
        .filter(
            MentorObservation.user_id == user_id,
            MentorObservation.resolved_at.is_(None),
        )
        .all()
    )
    blocked = {(o.kind, o.skill_id) for o in unresolved}
    active = {(o.kind, o.skill_id): o for o in unresolved if o.dismissed_at is None}

    current: set = set()
    written = 0
    for skill, view in pairs:
        for kind in candidate_kinds(view):
            current.add((kind, skill.id))
            if (kind, skill.id) in blocked:
                continue
            evidence = _evidence_for_skill(db, user_id, skill.id)
            if not evidence:
                # D8: no evidence, no observation — refuse, never fabricate.
                continue
            db.add(MentorObservation(
                user_id=user_id,
                kind=kind,
                skill_id=skill.id,
                skill_name=skill.name,
                statement_seed=_STATEMENT_SEEDS[kind].format(name=skill.name),
                confidence=confidence_for(view.attempts),
                evidence_refs=evidence,
                policy_version=policy_version(),
                generated_at=now,
            ))
            written += 1

    # System resolution — distinct from learner dismissal (see model docstring).
    for (kind, skill_id), row in active.items():
        if (kind, skill_id) not in current:
            row.resolved_at = now

    db.commit()
    return written


# ---------------------------------------------------------------------------
# Recommendations — derived on read (D4), fully traceable (D8).
# ---------------------------------------------------------------------------

@dataclass
class Because:
    observation_id: str
    statement_seed: str
    evidence_refs: List[str]


@dataclass
class Recommendation:
    action: str
    label: str
    skill_id: str
    skill_name: str
    est_minutes: int
    because: List[Because]


def recommendations(db: Session, user_id: UUID, now: Optional[datetime] = None) -> List[Recommendation]:
    """Top actions, each justified by active observations. Refreshes first so the
    answer always reflects the evidence as of NOW. Dismissed observations are
    excluded here by the active filter — they feed no chain (D5/D8)."""
    now = now or datetime.now(timezone.utc)
    refresh_observations(db, user_id, now)
    rows: List[MentorObservation] = (
        db.query(MentorObservation)
        .filter(
            MentorObservation.user_id == user_id,
            MentorObservation.dismissed_at.is_(None),
            MentorObservation.resolved_at.is_(None),
            MentorObservation.kind.in_(_PRIORITY),
        )
        .order_by(MentorObservation.generated_at.desc())
        .all()
    )
    out: List[Recommendation] = []
    seen_skills: set = set()
    for kind in _PRIORITY:
        for o in rows:
            if o.kind != kind or o.skill_id in seen_skills or o.skill_id is None:
                continue
            seen_skills.add(o.skill_id)
            action, label_tpl, minutes = _ACTIONS[kind]
            out.append(Recommendation(
                action=action,
                label=label_tpl.format(name=o.skill_name),
                skill_id=str(o.skill_id),
                skill_name=o.skill_name,
                est_minutes=minutes,
                because=[Because(str(o.id), o.statement_seed, list(o.evidence_refs or []))],
            ))
            if len(out) >= _MAX_RECOMMENDATIONS:
                return out
    return out


def dismiss(db: Session, user_id: UUID, observation_id: UUID) -> bool:
    """Learner refusal (C4). Only sets dismissed_at on the caller's own row."""
    row = (
        db.query(MentorObservation)
        .filter(MentorObservation.id == observation_id, MentorObservation.user_id == user_id)
        .first()
    )
    if row is None:
        return False
    if row.dismissed_at is None:
        row.dismissed_at = datetime.now(timezone.utc)
        db.commit()
    return True
