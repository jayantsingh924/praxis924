# Praxis924 — lesson-quality review-run data access.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The ONLY module that reads/writes LessonReviewRun (same services-vs-
# repositories split as content/progress/user). Rows are append-only history:
# `save` always inserts, never overwrites a prior run.

from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import LessonReviewRun

VALID_REVIEW_RUN_STATUSES = {"open", "acknowledged", "dismissed"}


class ReviewRepository:
    def save(
        self, db: Session, *, lesson_id: UUID, generation_run_id: Optional[UUID], result: dict,
    ) -> LessonReviewRun:
        """Persist one computed ReviewResult (from `lesson_review.compute_review`)
        as a NEW LessonReviewRun row."""
        run = LessonReviewRun(
            lesson_id=lesson_id,
            generation_run_id=generation_run_id,
            overall_score=result.get("overall_score"),
            accuracy_score=result.get("accuracy_score"),
            pedagogy_score=result.get("pedagogy_score"),
            completeness_score=result.get("completeness_score"),
            beginner_score=result.get("beginner_score"),
            finding_count=result.get("finding_count", 0),
            error_count=result.get("error_count", 0),
            gap_count=result.get("gap_count", 0),
            prompt_version=result.get("prompt_version", "v1"),
            review_model=result.get("review_model"),
            review_provider=result.get("review_provider"),
            validator_results=result.get("validator_results", []),
            ai_review=result.get("ai_review", {}),
            review_duration_ms=result.get("review_duration_ms"),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return run

    def list_for_lesson(self, db: Session, lesson_id: UUID) -> list:
        """A lesson's review history, newest first."""
        return (
            db.query(LessonReviewRun)
            .filter(LessonReviewRun.lesson_id == lesson_id)
            .order_by(LessonReviewRun.created_at.desc())
            .all()
        )

    def get(self, db: Session, run_id: UUID) -> Optional[LessonReviewRun]:
        return db.query(LessonReviewRun).filter(LessonReviewRun.id == run_id).first()

    def update_status(self, db: Session, run: LessonReviewRun, status: str) -> LessonReviewRun:
        run.status = status
        db.add(run)
        db.commit()
        db.refresh(run)
        return run


review_repository = ReviewRepository()
