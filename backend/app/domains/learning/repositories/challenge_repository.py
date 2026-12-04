# Praxis924 — DB access for persisted coding challenges + attempts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.learning.models.challenge import LessonChallenge, ChallengeAttempt
from app.domains.curriculum.models.content import Exercise

logger = logging.getLogger("Praxis924.Challenge")


class ChallengeRepository:
    # ── Challenges ─────────────────────────────────────────────────────────

    def resolve_lesson_skill(self, db: Session, lesson_id: UUID) -> UUID | None:
        """The canonical skill a lesson's challenges are evidence for: the modal non-NULL
        `exercises.skill_id` among the lesson's exercises (the *assessed* edge — a challenge
        is an assessed artifact, so it attributes where the graded signal already lives, not
        via `content_item_skills`). Ties break deterministically: lowest exercise
        `order_index` first, then skill id. One aggregate query, no N+1. Returns None when
        the lesson has no skill-tagged exercises — the challenge then stays untagged and
        emits no evidence (ADR 0019 INV-F / D22)."""
        row = (
            db.query(Exercise.skill_id)
            .filter(Exercise.lesson_id == lesson_id, Exercise.skill_id.isnot(None))
            .group_by(Exercise.skill_id)
            .order_by(
                func.count(Exercise.id).desc(),
                func.min(Exercise.order_index).asc(),
                Exercise.skill_id.asc(),
            )
            .first()
        )
        return row[0] if row else None

    def list_for_lesson(self, db: Session, lesson_id: UUID) -> list[LessonChallenge]:
        return (
            db.query(LessonChallenge)
            .filter(LessonChallenge.lesson_id == lesson_id)
            .order_by(LessonChallenge.order_index)
            .all()
        )

    def get(self, db: Session, challenge_id: UUID) -> LessonChallenge | None:
        return db.query(LessonChallenge).filter(LessonChallenge.id == challenge_id).first()

    def create_many(self, db: Session, lesson_id: UUID, summaries: list[dict]) -> list[LessonChallenge]:
        # Derived here (not passed in) so first-time generation and regenerate_challenges
        # attribute identically — regeneration re-derives the same skill by construction,
        # which is what makes lesson-derived attribution regeneration-stable (design D3).
        skill_id = self.resolve_lesson_skill(db, lesson_id)
        rows = [
            LessonChallenge(
                lesson_id=lesson_id,
                order_index=i,
                title=s["title"],
                difficulty=s.get("difficulty", "Easy"),
                topics=s.get("topics", []),
                blurb=s.get("blurb", ""),
                skill_id=skill_id,
            )
            for i, s in enumerate(summaries)
        ]
        db.add_all(rows)
        db.commit()
        for row in rows:
            db.refresh(row)
        return rows

    def delete_for_lesson(self, db: Session, lesson_id: UUID) -> None:
        """Remove all persisted challenges for a lesson (and their attempts, via cascade)."""
        db.query(LessonChallenge).filter(LessonChallenge.lesson_id == lesson_id).delete()
        db.commit()

    def save_full_problem(self, db: Session, row: LessonChallenge, problem: dict) -> LessonChallenge:
        """Fill a summary row with its generated full problem (idempotent flip to is_generated)."""
        row.description = problem.get("description", "")
        row.starting_code = problem.get("starting_code", "")
        row.examples = problem.get("examples", [])
        row.constraints = problem.get("constraints", [])
        row.hints = problem.get("hints", [])
        row.follow_up = problem.get("follow_up")
        # The generator may refine difficulty/topics for the focused problem.
        if problem.get("difficulty"):
            row.difficulty = problem["difficulty"]
        if problem.get("topics"):
            row.topics = problem["topics"]
        row.is_generated = True
        db.commit()
        db.refresh(row)
        return row

    # ── Attempts / per-user stats ──────────────────────────────────────────

    def record_attempt(
        self, db: Session, *, user_id: UUID, challenge_id: UUID, lesson_id: UUID,
        code: str, is_submit: bool, passed: bool, feedback: str, scores: dict | None,
    ) -> ChallengeAttempt:
        attempt = ChallengeAttempt(
            user_id=user_id, challenge_id=challenge_id, lesson_id=lesson_id,
            code=code, is_submit=is_submit, passed=passed, feedback=feedback, scores=scores,
        )
        db.add(attempt)
        db.commit()
        db.refresh(attempt)

        # canonical-analytics-events — only a real Submit counts as "challenge_submitted"
        # (a Run is a dry-run, not a submission). Best-effort, matching the pattern at
        # the other four emission call sites.
        if is_submit:
            try:
                from app.domains.administration.services.analytics_events_service import analytics_events, CHALLENGE_SUBMITTED
                analytics_events.emit(
                    db, user_id=user_id, event_type=CHALLENGE_SUBMITTED,
                    lesson_id=lesson_id, payload={"passed": passed},
                )
            except Exception:  # noqa: BLE001 - the submission is the source of truth
                logger.exception("analytics challenge_submitted emit failed for user=%s", user_id)
        return attempt

    def stats_for_user(self, db: Session, user_id: UUID, lesson_id: UUID) -> dict[UUID, dict]:
        """Per-challenge stats for the list view: {challenge_id: {solved, attempts}}.
        Solved = at least one passing submission (Run attempts don't count as solved)."""
        rows = (
            db.query(
                ChallengeAttempt.challenge_id,
                func.count(ChallengeAttempt.id),
                func.bool_or(ChallengeAttempt.passed & ChallengeAttempt.is_submit),
            )
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.lesson_id == lesson_id,
            )
            .group_by(ChallengeAttempt.challenge_id)
            .all()
        )
        return {cid: {"attempts": count, "solved": bool(solved)} for cid, count, solved in rows}

    def attempts_for_user(
        self, db: Session, user_id: UUID, challenge_id: UUID, limit: int = 10,
    ) -> list[ChallengeAttempt]:
        return (
            db.query(ChallengeAttempt)
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.challenge_id == challenge_id,
            )
            .order_by(ChallengeAttempt.created_at.desc())
            .limit(limit)
            .all()
        )

    # ── Topic Practice (read-only discovery; add-topic-practice) ───────────

    def eligible_counts_by_skill(self, db: Session) -> dict[UUID, int]:
        """{skill_id: eligible challenge count} across the platform. Eligible ≡ the D6
        gates: lesson published AND problem generated. Untagged (skill_id NULL) rows are
        excluded by the grouping filter — NULL-tolerance by construction."""
        from app.domains.curriculum.models.content import ContentItem, ContentStatus
        rows = (
            db.query(LessonChallenge.skill_id, func.count(LessonChallenge.id))
            .join(ContentItem, ContentItem.id == LessonChallenge.lesson_id)
            .filter(
                LessonChallenge.skill_id.isnot(None),
                LessonChallenge.is_generated.is_(True),
                ContentItem.status == ContentStatus.published,
            )
            .group_by(LessonChallenge.skill_id)
            .all()
        )
        return {skill_id: count for skill_id, count in rows}

    def eligible_for_skill(self, db: Session, skill_id: UUID) -> list[tuple]:
        """The skill's eligible challenges with their lesson identity, base-ordered
        deterministically; per-caller S4 ordering happens in the service."""
        from app.domains.curriculum.models.content import ContentItem, ContentStatus
        return (
            db.query(LessonChallenge, ContentItem.id, ContentItem.title)
            .join(ContentItem, ContentItem.id == LessonChallenge.lesson_id)
            .filter(
                LessonChallenge.skill_id == skill_id,
                LessonChallenge.is_generated.is_(True),
                ContentItem.status == ContentStatus.published,
            )
            .order_by(ContentItem.id, LessonChallenge.order_index, LessonChallenge.id)
            .all()
        )

    def stats_for_user_by_challenges(
        self, db: Session, user_id: UUID, challenge_ids: list[UUID],
    ) -> dict[UUID, dict]:
        """Bulk per-caller stats across arbitrary challenges (the cross-lesson analogue of
        stats_for_user): {challenge_id: {attempts, solved}}. One query, no N+1."""
        if not challenge_ids:
            return {}
        from sqlalchemy import case
        # `case`, not bool_or: unit tests run on SQLite, which lacks bool_or (the older
        # stats_for_user predates that constraint and is Postgres-only in practice).
        solved_expr = func.max(
            case((ChallengeAttempt.passed.is_(True) & ChallengeAttempt.is_submit.is_(True), 1), else_=0)
        )
        rows = (
            db.query(ChallengeAttempt.challenge_id, func.count(ChallengeAttempt.id), solved_expr)
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.challenge_id.in_(challenge_ids),
            )
            .group_by(ChallengeAttempt.challenge_id)
            .all()
        )
        return {cid: {"attempts": count, "solved": bool(solved)} for cid, count, solved in rows}

    def solved_counts_by_skill(self, db: Session, user_id: UUID) -> dict[UUID, int]:
        """{skill_id: distinct eligible challenges the caller has solved} — one query."""
        from app.domains.curriculum.models.content import ContentItem, ContentStatus
        rows = (
            db.query(LessonChallenge.skill_id, func.count(func.distinct(LessonChallenge.id)))
            .join(ChallengeAttempt, ChallengeAttempt.challenge_id == LessonChallenge.id)
            .join(ContentItem, ContentItem.id == LessonChallenge.lesson_id)
            .filter(
                LessonChallenge.skill_id.isnot(None),
                LessonChallenge.is_generated.is_(True),
                ContentItem.status == ContentStatus.published,
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.passed.is_(True),
                ChallengeAttempt.is_submit.is_(True),
            )
            .group_by(LessonChallenge.skill_id)
            .all()
        )
        return {skill_id: count for skill_id, count in rows}

    def has_solved(self, db: Session, user_id: UUID, challenge_id: UUID) -> bool:
        return db.query(
            db.query(ChallengeAttempt)
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.challenge_id == challenge_id,
                ChallengeAttempt.passed.is_(True),
                ChallengeAttempt.is_submit.is_(True),
            )
            .exists()
        ).scalar()

    def has_passed_submit_for_lesson(self, db: Session, user_id: UUID, lesson_id: UUID) -> bool:
        """True iff the learner has a server-graded, PASSING Submit on any challenge of
        this lesson — the only evidence that may set `LessonProgress.challenge_passed`."""
        return db.query(
            db.query(ChallengeAttempt)
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.lesson_id == lesson_id,
                ChallengeAttempt.passed.is_(True),
                ChallengeAttempt.is_submit.is_(True),
            )
            .exists()
        ).scalar()


challenge_repository = ChallengeRepository()
