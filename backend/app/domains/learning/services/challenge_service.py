# Praxis924 — coding-challenge lifecycle: persist-once generation, grading, attempts.
#
# Cost model: the question list is generated ONCE per lesson and persisted; each full
# problem is generated ONCE on first open (any learner) and persisted. Every later
# request is a plain DB read — LLM spend is ~O(lessons), not O(learners × visits).
# Generation is strict: an unavailable/quota'd provider raises ServiceUnavailableError
# (503, retryable) instead of persisting placeholder junk.
#
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError, ServiceUnavailableError
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem
from app.domains.identity.models.user import User
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.integrations.ai.llm_service import llm_service

logger = logging.getLogger("Praxis924.Challenges")


def _advisory_lock(db: Session, key: str) -> None:
    """Serialize first-time generation across concurrent requests (transaction-scoped).
    Without this, two learners opening the same lesson at once would both call the LLM
    and insert duplicate question sets."""
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 42))"), {"key": key})


def _lesson_source(item: ContentItem, cap: int = 3000) -> str:
    parts = [s.content.strip() for s in sorted(item.sections, key=lambda s: s.order_index) if s.content]
    return "\n\n".join(parts)[:cap]


def get_or_create_challenges(db: Session, item: ContentItem) -> list[LessonChallenge]:
    """Return the lesson's persisted question list, generating it on first request."""
    rows = challenge_repository.list_for_lesson(db, item.id)
    if rows:
        return rows

    _advisory_lock(db, f"challenges:{item.id}")
    # Another request may have generated while we waited on the lock.
    rows = challenge_repository.list_for_lesson(db, item.id)
    if rows:
        return rows

    summaries = llm_service.generate_challenge_list(
        title=item.title, topic=item.topic or "", source=_lesson_source(item),
        level=getattr(item.level, "value", item.level) or "basic",
        strict=True,
    )
    if not summaries:
        raise ServiceUnavailableError(
            "The AI provider is unavailable or out of quota — couldn't prepare challenge "
            "questions. Nothing was saved; try again shortly."
        )
    return challenge_repository.create_many(db, item.id, summaries)


def get_or_generate_challenge(db: Session, item: ContentItem, challenge_id: UUID) -> LessonChallenge:
    """Return a challenge with its full problem, generating + persisting it on first open."""
    row = challenge_repository.get(db, challenge_id)
    if not row or row.lesson_id != item.id:
        raise ResourceNotFoundError("Challenge not found")
    if row.is_generated:
        return row

    _advisory_lock(db, f"challenge:{challenge_id}")
    db.refresh(row)
    if row.is_generated:
        return row

    problem = llm_service.generate_coding_challenge(
        title=item.title, topic=item.topic or "", source=_lesson_source(item),
        level=getattr(item.level, "value", item.level) or "basic",
        focus_title=row.title, focus_difficulty=row.difficulty, focus_hint=row.blurb,
        strict=True,
    )
    if not problem:
        raise ServiceUnavailableError(
            "The AI provider is unavailable or out of quota — couldn't generate this "
            "challenge. Nothing was saved; try again shortly."
        )
    return challenge_repository.save_full_problem(db, row, problem)


def regenerate_challenges(db: Session, item: ContentItem) -> list[LessonChallenge]:
    """Admin-triggered fresh generation of the lesson's ENTIRE challenge list, discarding
    the persisted set (and any learner attempts against it, via cascade). Use when the
    existing questions are unsatisfactory — otherwise get_or_create_challenges already
    serves the persisted set at no LLM cost."""
    summaries = llm_service.generate_challenge_list(
        title=item.title, topic=item.topic or "", source=_lesson_source(item),
        level=getattr(item.level, "value", item.level) or "basic",
        strict=True,
    )
    if not summaries:
        raise ServiceUnavailableError(
            "The AI provider is unavailable or out of quota — couldn't regenerate challenge "
            "questions. The existing set was left untouched."
        )
    challenge_repository.delete_for_lesson(db, item.id)
    return challenge_repository.create_many(db, item.id, summaries)


def regenerate_challenge(db: Session, item: ContentItem, challenge_id: UUID) -> LessonChallenge:
    """Admin-triggered fresh generation of ONE challenge's full problem, overwriting the
    persisted version. Use when that specific problem is unsatisfactory."""
    row = challenge_repository.get(db, challenge_id)
    if not row or row.lesson_id != item.id:
        raise ResourceNotFoundError("Challenge not found")

    problem = llm_service.generate_coding_challenge(
        title=item.title, topic=item.topic or "", source=_lesson_source(item),
        level=getattr(item.level, "value", item.level) or "basic",
        focus_title=row.title, focus_difficulty=row.difficulty, focus_hint=row.blurb,
        strict=True,
    )
    if not problem:
        raise ServiceUnavailableError(
            "The AI provider is unavailable or out of quota — couldn't regenerate this "
            "challenge. The existing version was left untouched."
        )
    return challenge_repository.save_full_problem(db, row, problem)


def full_problem_text(row: LessonChallenge) -> str:
    """The complete problem as shown to the learner — what the grader must judge against."""
    parts = [f"# {row.title} ({row.difficulty})", row.description]
    for i, ex in enumerate(row.examples or [], 1):
        if isinstance(ex, dict):
            line = f"Example {i}: Input: {ex.get('input', '')} -> Output: {ex.get('output', '')}"
            if ex.get("explanation"):
                line += f" ({ex['explanation']})"
            parts.append(line)
    if row.constraints:
        parts.append("Constraints: " + "; ".join(str(c) for c in row.constraints))
    return "\n\n".join(p for p in parts if p)


def grade_attempt(
    db: Session, *, user: User, item: ContentItem, challenge_id: UUID,
    code: str, is_submit: bool,
) -> dict:
    """AI-grade a submission against the FULL persisted problem, record the attempt,
    and roll a passing submission up into per-question + lesson-level progress."""
    row = challenge_repository.get(db, challenge_id)
    if not row or row.lesson_id != item.id or not row.is_generated:
        raise ResourceNotFoundError("Challenge not found")

    result = llm_service.grade_code(challenge=full_problem_text(row), code=code)

    challenge_repository.record_attempt(
        db, user_id=user.id, challenge_id=row.id, lesson_id=item.id,
        code=code, is_submit=is_submit,
        passed=result["passed"], feedback=result["feedback"], scores=result.get("scores"),
    )
    if is_submit and result["passed"]:
        progress_repository.set_challenge_passed(db, user.id, item.id)
        # Mentor OS: a passing Submit on a skill-linked challenge is non-MCQ mastery
        # evidence (the signal INV-17 needs). Only passes are emitted in Phase A — the LLM
        # judge's failing verdict is noisier and CHALLENGE_PARAMS is calibrated for the
        # confidence of a pass (design D4). Untagged challenge ⇒ no evidence (INV-F / D22).
        # Best-effort, mirroring progress_repository.record_attempt's mastery hook: the
        # attempt above is already committed and is the source of truth; learner_skill_state
        # is a rebuildable projection, so a failure here must never cost the submission.
        if row.skill_id is not None:
            try:
                _emit_mastery_evidence(db, user_id=user.id, row=row)
            except Exception:  # noqa: BLE001 - the attempt is the source of truth; state rebuilds
                logger.exception(
                    "Challenge mastery evidence failed for user=%s challenge=%s (reconciles on replay)",
                    user.id, row.id,
                )
                db.rollback()

    solved = (is_submit and result["passed"]) or challenge_repository.has_solved(db, user.id, row.id)
    return {**result, "solved": solved}


def _emit_mastery_evidence(db: Session, *, user_id: UUID, row: LessonChallenge) -> None:
    """Apply one passing Submit as challenge-grade evidence through the single sanctioned
    writer (ADR 0019 INV-A). `is_first_attempt_on_item` mirrors the exercise hook's
    semantics: prior <= 1 because the just-recorded attempt is already counted. Runs are
    excluded — only a Submit is a graded observation (matches has_solved)."""
    from app.domains.learning.repositories.mastery_repository import mastery_repository

    prior_submits = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.user_id == user_id,
            ChallengeAttempt.challenge_id == row.id,
            ChallengeAttempt.is_submit.is_(True),
        )
        .count()
    )
    mastery_repository.apply_attempt_evidence(
        db, user_id=user_id, skill_id=row.skill_id, correct=True,
        at=datetime.now(timezone.utc), is_challenge=True,
        is_first_attempt_on_item=(prior_submits <= 1),
    )
