# Praxis924 — Mentor OS mastery repository: the SINGLE WRITER of learner_skill_state.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""ADR 0019 INV-A: `apply_attempt_evidence` is the ONLY code path that writes
`LearnerSkillState.p_known`. Everything else reads it. This is enforced by a regex/AST
contract test (test_mastery_repository) that fails the build if any other module assigns
`.p_known`.

The update is incremental (O(1) per attempt) but MUST equal an in-order replay of the same
attempts (INV-B) — both use the same pure `mastery_service` primitives, so `rebuild_state`
(a fold over the stored stream) reproduces the incrementally-written row. Replay is the
canonical recovery path; the incremental write is the fast path.
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.curriculum.models.content import Exercise
from app.domains.learning.services import mastery_service as ms
from app.domains.learning.services import assertion_service as asrt
from app.domains.mentor.services import mentor_events

logger = logging.getLogger("Praxis924.Mentor")

# The mastery POLICY identity (which params apply to which item type). Distinct from the
# algorithm identity (mastery_service.ENGINE_VERSION). Bump ⇒ recompute-by-replay (D11).
MASTERY_RULE_VERSION = "mastery-policy-v1"
MILESTONE_P_KNOWN = 0.8   # crossing this from below emits a mastery_milestone event


@dataclass(frozen=True)
class Observation:
    """One attempt as the mastery math sees it — the unit `rebuild_state` folds over."""
    correct: bool
    at: datetime
    is_challenge: bool = False
    is_first_on_item: bool = False


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _delta_days(prev_at: Optional[datetime], at: datetime) -> Optional[float]:
    prev_at, at = _aware(prev_at), _aware(at)
    if prev_at is None:
        return None
    return (at - prev_at).total_seconds() / 86400.0


@dataclass
class _Projection:
    p_known: float
    half_life_days: float
    last_practiced_at: Optional[datetime]
    attempts: int
    first_try_correct: int
    distinct_items: int
    non_mcq: int = 0   # challenge observations — rebuilds learner_skill_state.non_mcq_attempts


def _fold(observations: List[Observation]) -> _Projection:
    """Pure fold of observations (in order) → projected state. The rebuild computation."""
    proj = _Projection(ms.P_L0, 1.0, None, 0, 0, 0, 0)
    for obs in observations:
        params = ms.CHALLENGE_PARAMS if obs.is_challenge else ms.MCQ_PARAMS
        delta = _delta_days(proj.last_practiced_at, obs.at)
        proj.p_known = ms.bkt_update(proj.p_known, obs.correct, params)
        proj.half_life_days = ms.update_half_life(proj.half_life_days, obs.correct, delta)
        proj.last_practiced_at = _aware(obs.at)
        proj.attempts += 1
        if obs.is_first_on_item and obs.correct:
            proj.first_try_correct += 1
        if obs.is_first_on_item:
            proj.distinct_items += 1
        if obs.is_challenge:
            proj.non_mcq += 1
    return proj


@dataclass
class StateView:
    """The derived, read-only view of a learner's state on one skill — what Diagnosis
    (Spec 4) and the Planner (Spec 5) consume. All decay math is on-read (ADR 0019 INV-H)."""
    skill_id: UUID
    exists: bool
    p_known: float
    effective_mastery: float
    certainty: float
    first_try_rate: float
    retrievability: float
    attempts: int
    distinct_items: int
    state: str   # assertion_service state class
    # Full Assertion Policy outputs (Spec 3). `has_non_mcq_evidence` is derived here —
    # `non_mcq_attempts > 0`, an O(1) read off the row (design D5) — so this is the
    # production call site of assertion_service.classify. MCQ-only evidence caps at
    # Firm and stays provisional (INV-17).
    rung: str = "silent"
    provisional: bool = True


class MasteryRepository:
    def _view_from(self, row, skill_id: UUID, now: datetime) -> StateView:
        """THE single derivation of a StateView from a state row (or its absence). Every
        read path — single or bulk — must come through here so decay/assertion math has
        exactly one home."""
        if row is None:
            return StateView(skill_id, False, ms.P_L0, 0.0, 0.0, 0.0, 1.0, 0, 0, asrt.UNKNOWN)
        delta = _delta_days(row.last_practiced_at, now)
        r = ms.retrievability(row.half_life_days, delta)
        eff = row.p_known * r
        ftr = (row.first_try_correct / row.attempts) if row.attempts else 0.0
        cert = ms.certainty(row.attempts, row.half_life_days, delta)
        assertion = asrt.classify(
            effective_mastery=eff, certainty=cert, first_try_rate=ftr,
            attempts=row.attempts, distinct_items=row.distinct_items, retrievability=r,
            has_non_mcq_evidence=(row.non_mcq_attempts or 0) > 0,
        )
        return StateView(
            skill_id, True, row.p_known, eff, cert, ftr, r, row.attempts, row.distinct_items,
            assertion.state, assertion.rung, assertion.provisional,
        )

    def get_state_view(self, db: Session, user_id: UUID, skill_id: UUID, now: datetime) -> StateView:
        """Read a learner's skill state and derive its view (effective mastery, certainty,
        state class) at `now`. No row ⇒ an `unknown`, never-attempted view (D22 spirit)."""
        row = (
            db.query(LearnerSkillState)
            .filter(LearnerSkillState.user_id == user_id, LearnerSkillState.skill_id == skill_id)
            .first()
        )
        return self._view_from(row, skill_id, now)

    def get_state_views(self, db: Session, user_id: UUID, skill_ids: List[UUID], now: datetime) -> dict:
        """Bulk read: {skill_id: StateView} for many skills in ONE query (request-path
        surfaces like practice discovery must not fan out per skill — TP-5). Missing rows
        derive the same unknown view as get_state_view."""
        rows = (
            db.query(LearnerSkillState)
            .filter(LearnerSkillState.user_id == user_id, LearnerSkillState.skill_id.in_(skill_ids))
            .all()
        ) if skill_ids else []
        by_skill = {r.skill_id: r for r in rows}
        return {sid: self._view_from(by_skill.get(sid), sid, now) for sid in skill_ids}

    def apply_attempt_evidence(
        self, db: Session, *, user_id: UUID, skill_id: UUID, correct: bool, at: datetime,
        is_challenge: bool = False, is_first_attempt_on_item: bool = False,
    ) -> LearnerSkillState:
        """THE single writer of p_known. Incremental update from one attempt (ADR 0019 INV-A).

        The caller resolves `skill_id` from the attempt's exercise and MUST NOT call this when
        the skill is NULL (an untagged exercise updates no state — D22 / INV-F)."""
        params = ms.CHALLENGE_PARAMS if is_challenge else ms.MCQ_PARAMS
        state = (
            db.query(LearnerSkillState)
            .filter(LearnerSkillState.user_id == user_id, LearnerSkillState.skill_id == skill_id)
            .first()
        )
        if state is None:
            prior_p, half_life, delta = ms.P_L0, 1.0, None
            attempts = first_try = distinct = non_mcq = 0
            state = LearnerSkillState(user_id=user_id, skill_id=skill_id)
            db.add(state)
        else:
            prior_p, half_life = state.p_known, state.half_life_days
            delta = _delta_days(state.last_practiced_at, at)
            attempts, first_try, distinct = state.attempts, state.first_try_correct, state.distinct_items
            non_mcq = state.non_mcq_attempts or 0

        state.p_known = ms.bkt_update(prior_p, correct, params)          # <-- the only p_known write
        state.half_life_days = ms.update_half_life(half_life, correct, delta)
        state.last_practiced_at = at
        state.attempts = attempts + 1
        state.first_try_correct = first_try + (1 if (is_first_attempt_on_item and correct) else 0)
        state.distinct_items = distinct + (1 if is_first_attempt_on_item else 0)
        # Non-MCQ (challenge) observation counter — `> 0` is the signal that unlocks the
        # Mastery rung (INV-17); derived as has_non_mcq_evidence in get_state_view.
        state.non_mcq_attempts = non_mcq + (1 if is_challenge else 0)
        state.engine_version = ms.ENGINE_VERSION
        state.rule_version = MASTERY_RULE_VERSION
        db.commit()
        db.refresh(state)

        # Mentor OS emits a milestone event when p_known first crosses the mastery threshold —
        # contextual (the learner just achieved something). Best-effort; never break the write.
        if prior_p < MILESTONE_P_KNOWN <= state.p_known:
            try:
                mentor_events.mentor_events.emit(
                    db, user_id=user_id, event_type=mentor_events.MASTERY_MILESTONE,
                    mode=mentor_events.CONTEXTUAL, skill_id=skill_id,
                    payload={"p_known": state.p_known}, engine_version=ms.ENGINE_VERSION,
                )
            except Exception:  # noqa: BLE001 - a milestone is a nicety; the write is the source of truth
                logger.exception("mastery_milestone emit failed for user=%s skill=%s", user_id, skill_id)
                db.rollback()
        return state

    def _observations_for(self, db: Session, user_id: UUID, skill_id: UUID) -> List[Observation]:
        """Replay source: the learner's MCQ attempts AND passing challenge Submits on this
        skill, merged in created_at order (fix-mixed-evidence-rebuild, owner-approved
        Option A — challenge history replays first-class, mirroring the live emission).

        MCQ half maps attempt -> exercise -> skill via exercises.skill_id. Challenge half
        maps attempt -> lesson_challenges.skill_id; ALL Submits (pass or fail) establish
        per-challenge first-Submit ordering — the live path judges is_first against every
        prior Submit — but ONLY passes emit observations (D4: Runs and failing Submits are
        never evidence). Ties on created_at order MCQ before challenge, deterministically.

        Known replay shadows (both sides, same class, accepted): history whose exercise was
        orphaned (exercise_id NULL) or whose challenge was cascade-deleted/re-attributed
        cannot be re-mapped — the incremental path captured it when the link was live."""
        from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge

        rows = (
            db.query(ExerciseAttempt.is_correct, ExerciseAttempt.created_at, ExerciseAttempt.exercise_id)
            .join(Exercise, Exercise.id == ExerciseAttempt.exercise_id)
            .filter(ExerciseAttempt.user_id == user_id, Exercise.skill_id == skill_id, ExerciseAttempt.evidence())
            .order_by(ExerciseAttempt.created_at.asc())
            .all()
        )
        seen: set = set()
        merged: list = []   # (aware_at, source_rank, Observation) — source_rank 0=MCQ, 1=challenge
        for is_correct, created_at, exercise_id in rows:
            first = exercise_id not in seen
            seen.add(exercise_id)
            merged.append((_aware(created_at), 0,
                           Observation(correct=bool(is_correct), at=created_at, is_first_on_item=first)))

        submits = (
            db.query(ChallengeAttempt.passed, ChallengeAttempt.created_at, ChallengeAttempt.challenge_id)
            .join(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.is_submit.is_(True),
                LessonChallenge.skill_id == skill_id,
            )
            .order_by(ChallengeAttempt.created_at.asc())
            .all()
        )
        seen_ch: set = set()
        for passed, created_at, challenge_id in submits:
            first = challenge_id not in seen_ch
            seen_ch.add(challenge_id)
            if passed:
                merged.append((_aware(created_at), 1,
                               Observation(correct=True, at=created_at, is_challenge=True,
                                           is_first_on_item=first)))

        merged.sort(key=lambda t: (t[0], t[1]))
        return [o for _, _, o in merged]

    def rebuild_state(self, db: Session, user_id: UUID, skill_id: UUID) -> _Projection:
        """Recompute the projection from the stored attempt stream (INV-B verification / D49
        recovery). Returns the computed values; does not persist."""
        return _fold(self._observations_for(db, user_id, skill_id))

    def rebuild_and_persist(self, db: Session, user_id: UUID, skill_id: UUID) -> int:
        """Replay the immutable attempt stream and OVERWRITE the projection row — the canonical
        recovery/backfill path (INV-B / D49). Returns attempts replayed (0 ⇒ no row written).

        Idempotent: recomputing from the same immutable attempts always yields the same row, so
        re-running is a no-op. Deliberately does NOT go through `apply_attempt_evidence`, so replay
        does not re-emit milestone events — state is reconstructed, the event timeline is not
        fabricated. Writes `p_known` here, inside the single-writer module (INV-A holds)."""
        obs = self._observations_for(db, user_id, skill_id)
        if not obs:
            return 0
        proj = _fold(obs)
        state = (
            db.query(LearnerSkillState)
            .filter(LearnerSkillState.user_id == user_id, LearnerSkillState.skill_id == skill_id)
            .first()
        )
        if state is None:
            state = LearnerSkillState(user_id=user_id, skill_id=skill_id)
            db.add(state)
        state.p_known = proj.p_known                                     # single-writer module
        state.half_life_days = proj.half_life_days
        state.last_practiced_at = proj.last_practiced_at
        state.attempts = proj.attempts
        state.first_try_correct = proj.first_try_correct
        state.distinct_items = proj.distinct_items
        state.non_mcq_attempts = proj.non_mcq   # rebuilt, not preserved — INV-B parity
        state.engine_version = ms.ENGINE_VERSION
        state.rule_version = MASTERY_RULE_VERSION
        db.commit()
        db.refresh(state)
        return len(obs)


mastery_repository = MasteryRepository()
