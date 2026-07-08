# Praxis924 — DB access for persisted coding challenges + attempts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.challenge import LessonChallenge, ChallengeAttempt


class ChallengeRepository:
    # ── Challenges ─────────────────────────────────────────────────────────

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
        rows = [
            LessonChallenge(
                lesson_id=lesson_id,
                order_index=i,
                title=s["title"],
                difficulty=s.get("difficulty", "Easy"),
                topics=s.get("topics", []),
                blurb=s.get("blurb", ""),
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


challenge_repository = ChallengeRepository()
