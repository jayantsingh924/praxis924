# Praxis924 — the Completion State Machine (contract 2026-07-31, RATIFIED). Derived, never stored.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""The canonical per-lesson learner state — the owner's ladder:

    unread → reading → quiz_done → reviewed → practiced → mastered

D2: every state is DERIVED on read from persisted facts; there is no state column,
so the state can never drift from the evidence (the audit's root finding about
`completed`). The only stored inputs are learner ACTS (row creation on open,
`reading_finished_at`, `quiz_reviewed_at`) and the evidence that already exists
(exercise_attempts, challenge_attempts, skill states). No reading-time or scroll
telemetry, ever (C5).

OQ-3 (owner): `mastered` never requires a challenge — it derives from the skill
evidence model (provisional strong counts). A passed challenge sets the SEPARATE
`challenge_proven` marker, the strongest claim, above mastered.

The ladder is strictly sequential: each state requires every state below it, so
what the learner sees always reads as a journey, not a scatter of flags.

Every surface consumes THIS derivation (owner sequencing rule: end-to-end before
Step 2). No surface may re-derive its own completion truth.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.challenge import ChallengeAttempt, LessonChallenge
from app.models.content import Exercise, ExerciseType
from app.models.progress import ExerciseAttempt, LessonProgress
from app.models.skill import ContentItemSkill
from app.repositories.mastery_repository import mastery_repository
from app.services import assertion_service as asrt

# The ladder, in order. Index = rank; a state requires every state below it.
UNREAD, READING, QUIZ_DONE, REVIEWED, PRACTICED, MASTERED = (
    "unread", "reading", "quiz_done", "reviewed", "practiced", "mastered",
)
LADDER = [UNREAD, READING, QUIZ_DONE, REVIEWED, PRACTICED, MASTERED]

# Which exercise types the quiz gate counts — MUST match the frontend's GRADEABLE
# set (practice workspace) or the two would disagree about quiz_done.
_GRADEABLE_TYPES = (ExerciseType.mcq, ExerciseType.fill_blank)


@dataclass
class LessonState:
    lesson_id: str
    state: str
    # Engine confidence (owner addition, Amendment 1): backend-derived, not a
    # learner state. "provisional" until every mastered skill has code-confirmed
    # (non-provisional) evidence; then "high". Empty when state < mastered.
    confidence: str
    # The strongest claim, SEPARATE from the ladder (OQ-3): a passing challenge.
    challenge_proven: bool
    # The facts behind the state — D8 spirit: any surface can answer "based on
    # what?" without re-querying.
    facts: Dict[str, object] = field(default_factory=dict)


def _attempts_per_exercise(
    db: Session, user_id: UUID, exercise_ids: List[UUID]
) -> tuple:
    """(latest, first) attempt per exercise for this learner. `latest` answers
    correctness ("what do they know now"); `first` answers WHEN the quiz gate was
    earned — the anchor must be the moment all exercises had been attempted once,
    not the newest attempt, or post-review reinforcement would move its own goal.
    Attempts are read via exercise_id (nullable, ADR 0010 — orphans don't match a
    current exercise and are ignored here; they still exist as history)."""
    if not exercise_ids:
        return {}, {}
    rows = (
        db.query(ExerciseAttempt)
        .filter(
            ExerciseAttempt.user_id == user_id,
            ExerciseAttempt.exercise_id.in_(exercise_ids),
        )
        .order_by(ExerciseAttempt.created_at.asc())
        .all()
    )
    latest: Dict[UUID, ExerciseAttempt] = {}
    first: Dict[UUID, ExerciseAttempt] = {}
    for a in rows:
        latest[a.exercise_id] = a  # ascending order → last write wins
        first.setdefault(a.exercise_id, a)
    return latest, first


def derive(db: Session, user_id: UUID, lesson_id: UUID, now: Optional[datetime] = None) -> LessonState:
    """The one derivation. Deterministic: same facts, same state."""
    now = now or datetime.now(timezone.utc)

    row: Optional[LessonProgress] = (
        db.query(LessonProgress)
        .filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id)
        .first()
    )

    gradeable: List[Exercise] = (
        db.query(Exercise)
        .filter(Exercise.lesson_id == lesson_id, Exercise.exercise_type.in_(_GRADEABLE_TYPES))
        .all()
    )
    gradeable_ids = [e.id for e in gradeable]
    latest, first = _attempts_per_exercise(db, user_id, gradeable_ids)

    # ---- fact: reading -------------------------------------------------------
    # Row exists = the learner opened the lesson (an act).
    reading = row is not None
    # PURE ACT: reading is only ever TOLD, never inferred (C5/D4). This must not
    # read `completed` — the D7 bridge writes that column once the quiz gate is
    # earned, so an `or row.completed` clause fed the bridge's output back in and
    # claimed a learner "finished reading" a lesson they never said they read
    # (found in walkthrough D, 2026-07-31).
    reading_finished = bool(row and row.reading_finished_at)
    # D7 legacy: a pre-machine `completed` row means the learner finished this
    # lesson under the old rules. It satisfies the QUIZ GATE — never the reading
    # act — so old learners never regress even if their attempts were orphaned
    # by a regeneration (ADR 0010).
    legacy_completed = bool(row and row.completed)

    # ---- fact: quiz_done -----------------------------------------------------
    # Every gradeable exercise has ≥1 attempt. A lesson with NO gradeable
    # exercises satisfies the gate only via the explicit finish-reading act —
    # otherwise an empty quiz would auto-complete lessons nobody read (audit H7).
    if gradeable_ids:
        quiz_done = all(eid in latest for eid in gradeable_ids) or legacy_completed
        # The gate was earned when the LAST not-yet-attempted exercise got its
        # FIRST attempt — never the newest attempt, or reinforcement after
        # review would move its own anchor forward and un-earn `practiced`.
        quiz_done_at = max((a.created_at for a in first.values()), default=None) if quiz_done else None
    else:
        quiz_done = reading_finished or legacy_completed
        quiz_done_at = row.reading_finished_at if (row and row.reading_finished_at) else None
    wrong_count = sum(1 for a in latest.values() if not a.is_correct)

    # ---- fact: reviewed (Amendment 1 / OQ-1: wrong-answer review, NOT SRS) ---
    # Explicit act, auto-satisfied when there was nothing to review.
    reviewed_at = row.quiz_reviewed_at if row else None
    reviewed = quiz_done and (reviewed_at is not None or wrong_count == 0)
    review_anchor = reviewed_at or quiz_done_at

    # ---- fact: practiced (Amendment 1: reinforcement AFTER review) -----------
    practiced = False
    if reviewed and review_anchor is not None:
        practiced = (
            db.query(ExerciseAttempt.id)
            .filter(
                ExerciseAttempt.user_id == user_id,
                ExerciseAttempt.lesson_id == lesson_id,
                ExerciseAttempt.created_at > review_anchor,
            )
            .first()
            is not None
            or db.query(ChallengeAttempt.id)
            .join(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
            .filter(
                ChallengeAttempt.user_id == user_id,
                LessonChallenge.lesson_id == lesson_id,
            )
            .first()
            is not None
        )
    elif reviewed and review_anchor is None:
        # No-quiz lesson reviewed vacuously with no timestamps: any attempt at
        # all (e.g. a challenge) counts as practice.
        practiced = (
            db.query(ChallengeAttempt.id)
            .join(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
            .filter(ChallengeAttempt.user_id == user_id, LessonChallenge.lesson_id == lesson_id)
            .first()
            is not None
        )

    # ---- fact: mastered (D3/OQ-3: an EVIDENCE claim; provisional counts) -----
    skill_ids = [
        sid for (sid,) in db.query(ContentItemSkill.skill_id)
        .filter(ContentItemSkill.content_item_id == lesson_id)
        .all()
    ]
    mastered = False
    confidence = ""
    if skill_ids:
        views = mastery_repository.get_state_views(db, user_id, skill_ids, now)
        vs = [views[sid] for sid in skill_ids]
        mastered = all(v.exists and v.state == asrt.STRONG for v in vs)
        if mastered:
            confidence = "high" if all(not v.provisional for v in vs) else "provisional"
    # Untagged lessons cap at practiced (no evidence → no mastery claim, C8);
    # the cap itself surfaces the tagging gap.

    # ---- challenge_proven (SEPARATE marker, the strongest claim) -------------
    challenge_proven = bool(row and row.challenge_passed) or (
        db.query(ChallengeAttempt.id)
        .join(LessonChallenge, LessonChallenge.id == ChallengeAttempt.challenge_id)
        .filter(
            ChallengeAttempt.user_id == user_id,
            LessonChallenge.lesson_id == lesson_id,
            ChallengeAttempt.passed.is_(True),
        )
        .first()
        is not None
    )

    # ---- the ladder: strictly sequential ------------------------------------
    state = UNREAD
    if reading:
        state = READING
    if state == READING and quiz_done:
        state = QUIZ_DONE
    if state == QUIZ_DONE and reviewed:
        state = REVIEWED
    if state == REVIEWED and practiced:
        state = PRACTICED
    if state == PRACTICED and mastered:
        state = MASTERED

    return LessonState(
        lesson_id=str(lesson_id),
        state=state,
        confidence=confidence if state == MASTERED else "",
        challenge_proven=challenge_proven,
        facts={
            "reading_finished": reading_finished,
            "gradeable_total": len(gradeable_ids),
            "gradeable_attempted": len(latest),
            "wrong_answers": wrong_count,
            "reviewed_at": reviewed_at.isoformat() if reviewed_at else None,
            "skill_count": len(skill_ids),
        },
    )


# ---------------------------------------------------------------------------
# The explicit acts (D4 + Amendment 1) — idempotent, learner-initiated only.
# ---------------------------------------------------------------------------

def _ensure_row(db: Session, user_id: UUID, lesson_id: UUID) -> LessonProgress:
    row = (
        db.query(LessonProgress)
        .filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id)
        .first()
    )
    if row is None:
        # completed=False explicitly: the model default (True) predates the
        # state machine and serves the legacy complete endpoint.
        row = LessonProgress(user_id=user_id, lesson_id=lesson_id, completed=False)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def record_open(db: Session, user_id: UUID, lesson_id: UUID) -> None:
    """First-open act: unread → reading. Idempotent; never demotes anything."""
    _ensure_row(db, user_id, lesson_id)


def record_reading_finished(db: Session, user_id: UUID, lesson_id: UUID) -> None:
    """The learner explicitly says "I finished this lesson" (D4). Idempotent —
    the first timestamp is the historical fact and is never overwritten."""
    row = _ensure_row(db, user_id, lesson_id)
    if row.reading_finished_at is None:
        row.reading_finished_at = datetime.now(timezone.utc)
        db.commit()
    # A no-quiz lesson earns its quiz gate through this act — keep aggregates true.
    sync_legacy_completed(db, user_id, lesson_id)


def record_quiz_reviewed(db: Session, user_id: UUID, lesson_id: UUID) -> None:
    """The learner completed the wrong-answer review (Amendment 1 / OQ-1).
    Idempotent. Recording it before quiz_done is harmless: the derivation gates
    `reviewed` on quiz_done regardless of the timestamp's presence."""
    row = _ensure_row(db, user_id, lesson_id)
    if row.quiz_reviewed_at is None:
        row.quiz_reviewed_at = datetime.now(timezone.utc)
        db.commit()


def sync_legacy_completed(db: Session, user_id: UUID, lesson_id: UUID) -> None:
    """D7 migration bridge — the AGGREGATE pipeline (summary counts, resume
    advancement, framework-completed emails, achievements) still reads
    `LessonProgress.completed`, and deleting the frontend's setComplete call
    orphaned that write. This materializes `completed` FROM the canonical
    derivation at the only fact-write points (attempt recorded, reading
    finished) — server-side, deterministic, never client-driven, monotonic
    (never un-completes). Per-lesson surfaces must NOT read `completed`; it is
    an aggregate-only cache until each aggregate is individually migrated to
    the derivation. Remove this once they are."""
    state = derive(db, user_id, lesson_id)
    if LADDER.index(state.state) < LADDER.index(QUIZ_DONE):
        return
    row = _ensure_row(db, user_id, lesson_id)
    if not row.completed:
        row.completed = True
        row.completed_at = datetime.now(timezone.utc)
        db.commit()
        # Completion is completion regardless of which path flipped it. Flipping the bit
        # directly (without the side-effects `set_lesson_complete` ran) is what silently
        # killed spaced repetition + the timeline's "Completed …" entries for every
        # modern-path learner (day-transition gate, 2026-08-05) — the review schedule and
        # the Mentor OS event now live in ONE shared method both flip-paths call.
        from app.repositories.progress_repository import progress_repository
        progress_repository.record_completion_side_effects(db, user_id, lesson_id)
