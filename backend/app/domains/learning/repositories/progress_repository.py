# Praxis924 — learner progress data access (completion, attempts, summary).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from datetime import datetime, timedelta, date, timezone
from uuid import UUID
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.learning.models.progress import LessonProgress, ExerciseAttempt, ReviewSchedule, SPACED_INTERVALS
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.curriculum.services.exercise_revisions import current_revision_id

logger = logging.getLogger("Praxis924.Progress")


class ProgressRepository:
    def get_lesson(self, db: Session, user_id: UUID, lesson_id: UUID) -> Optional[LessonProgress]:
        return (
            db.query(LessonProgress)
            .filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id)
            .first()
        )

    def set_lesson_complete(self, db: Session, user_id: UUID, lesson_id: UUID, completed: bool) -> LessonProgress:
        row = self.get_lesson(db, user_id, lesson_id)
        now = datetime.now(timezone.utc)
        if not row:
            row = LessonProgress(
                user_id=user_id, lesson_id=lesson_id,
                completed=completed, completed_at=now if completed else None,
            )
            db.add(row)
        else:
            row.completed = completed
            row.completed_at = now if completed else None
        db.commit()
        db.refresh(row)
        if completed:
            self.record_completion_side_effects(db, user_id, lesson_id)
        return row

    def record_completion_side_effects(self, db: Session, user_id: UUID, lesson_id: UUID) -> None:
        """EVERYTHING that happens because a lesson was just completed, in one place:
        the first spaced-repetition schedule + the Mentor OS LESSON_COMPLETED event.

        Day-transition gate finding (2026-08-05): these used to live inline in
        `set_lesson_complete` only — the legacy endpoint the Completion State Machine
        contract removed from the frontend on 2026-07-31. The modern completion path
        (`lesson_state_service.sync_legacy_completed`, run after every attempt) flipped
        `completed` directly and never came through here, so spaced repetition and the
        timeline's "Completed …" entries were silently dead for every learner completing
        lessons the normal way. Verified empirically: completed=t, 0 review rows,
        0 events. Both flip-paths now call this one method — a third path some day must
        do the same, which is why it is public and named for the fact, not the caller."""
        self._ensure_review_schedule(db, user_id, lesson_id, reset=False)
        # Best-effort: completion is the source of truth; the event is re-derivable.
        try:
            from app.domains.mentor.services import mentor_events
            mentor_events.mentor_events.emit(
                db, user_id=user_id, event_type=mentor_events.LESSON_COMPLETED,
                mode=mentor_events.CONTEXTUAL, lesson_id=lesson_id, payload={},
            )
        except Exception:  # noqa: BLE001 - completion is the source of truth
            logger.exception("lesson_completed emit failed for user=%s lesson=%s", user_id, lesson_id)
            db.rollback()

        # The "third path" this method's own docstring predicted
        # (canonical-analytics-events) — a SEPARATE log from the Mentor OS event just
        # above (see analytics_event.py's module docstring for why two logs, not one).
        # analytics_events.emit is ALREADY best-effort internally (swallows and logs,
        # returns None on failure); wrapped again here anyway, matching the
        # mentor_events call just above, so a future bug inside emit() itself still
        # can't take completion down with it.
        try:
            from app.domains.administration.services.analytics_events_service import analytics_events, LESSON_COMPLETED
            analytics_events.emit(db, user_id=user_id, event_type=LESSON_COMPLETED, lesson_id=lesson_id)
        except Exception:  # noqa: BLE001 - completion is the source of truth
            logger.exception("analytics lesson_completed emit failed for user=%s lesson=%s", user_id, lesson_id)

    def _ensure_review_schedule(self, db: Session, user_id: UUID, lesson_id: UUID, reset: bool = False):
        """Create a ReviewSchedule entry (or leave existing untouched unless reset=True)."""
        existing = db.query(ReviewSchedule).filter(
            ReviewSchedule.user_id == user_id, ReviewSchedule.lesson_id == lesson_id
        ).first()
        if existing and not reset:
            return existing
        # UTC everywhere: timestamps are stored via utcnow(), so schedule dates
        # must use the same clock or due dates drift by a day on non-UTC servers.
        next_date = datetime.now(timezone.utc).date() + timedelta(days=SPACED_INTERVALS[0])
        if not existing:
            entry = ReviewSchedule(
                user_id=user_id, lesson_id=lesson_id,
                interval_index=0, next_review_date=next_date,
            )
            db.add(entry)
        else:
            existing.interval_index = 0
            existing.next_review_date = next_date
            existing.last_reviewed_at = None
        db.commit()

    def set_challenge_passed(self, db: Session, user_id: UUID, lesson_id: UUID) -> LessonProgress:
        row = self.get_lesson(db, user_id, lesson_id)
        if not row:
            row = LessonProgress(user_id=user_id, lesson_id=lesson_id, completed=False, challenge_passed=True)
            db.add(row)
        else:
            row.challenge_passed = True
        db.commit()
        db.refresh(row)
        return row

    def completed_lesson_ids(self, db: Session, user_id: UUID) -> list[str]:
        rows = (
            db.query(LessonProgress.lesson_id)
            .filter(LessonProgress.user_id == user_id, LessonProgress.completed.is_(True))
            .all()
        )
        return [str(r[0]) for r in rows]

    def record_attempt(self, db: Session, *, user_id: UUID, exercise_id: UUID,
                       lesson_id: Optional[UUID], is_correct: bool, answer: Optional[str],
                       source: str = "practice", revision_id: Optional[UUID] = None) -> ExerciseAttempt:
        """`source` marks WHICH KIND of event this is (ADR 0032): "practice" (the learner
        studied, then answered), "diagnostic" (Praxis asked to find out what they already
        know) or "recall" (the quick recall under the reading). The first two flow through the
        same mastery single writer — the marker keeps them distinguishable without a second
        stream; a recall is not evidence and moves no mastery. Default preserves every existing caller."""
        # Snapshot what the learner actually answered against (Stage 3). Resolved
        # from the exercise's live content, creating the revision if this is the
        # first attempt against it — which is how the exercises that predate
        # Stage 3 acquire snapshots without anyone fabricating their history.
        #
        # Best-effort on purpose: a failure here must not cost the learner their
        # answer. An attempt with a NULL revision degrades to "question no longer
        # available"; a 500 loses the submission outright.
        # `revision_id` is given only when the learner saw an older version of the question.
        try:
            revision_id = revision_id or current_revision_id(db, exercise_id)
        except Exception:  # noqa: BLE001 - the attempt matters more than the snapshot
            logger.exception("Could not resolve a revision for exercise %s", exercise_id)
            db.rollback()

        att = ExerciseAttempt(
            user_id=user_id, exercise_id=exercise_id, lesson_id=lesson_id,
            is_correct=is_correct, answer=answer, exercise_revision_id=revision_id,
            source=source,
        )
        db.add(att)
        db.commit()
        db.refresh(att)

        # Mentor OS (ADR 0019): update skill mastery from this attempt. Best-effort and
        # isolated — learner_skill_state is a rebuildable projection, so a failure never
        # costs the attempt (already committed) and reconciles later by replay. No-op while
        # exercises are untagged (skill_id NULL → nothing written; ADR 0019 INV-F / D22).
        try:
            self._update_mastery(db, att)
        except Exception:  # noqa: BLE001 - the attempt is the source of truth; state rebuilds
            logger.exception("Mastery update failed for attempt %s (reconciles on replay)", att.id)
            db.rollback()

        # canonical-analytics-events — best-effort, wrapped like the mastery update above.
        try:
            from app.domains.administration.services.analytics_events_service import analytics_events, EXERCISE_ATTEMPTED
            analytics_events.emit(
                db, user_id=user_id, event_type=EXERCISE_ATTEMPTED,
                lesson_id=lesson_id, exercise_id=exercise_id, payload={"is_correct": is_correct},
            )
        except Exception:  # noqa: BLE001 - the attempt is the source of truth
            logger.exception("analytics exercise_attempted emit failed for attempt user=%s", user_id)
        return att

    def _update_mastery(self, db: Session, att: ExerciseAttempt) -> None:
        """Single-writer hook (ADR 0019 INV-A): resolve the attempt's skill and apply BKT
        evidence. An untagged exercise (skill_id NULL) updates no state (D22 / INV-F)."""
        from app.domains.curriculum.models.content import Exercise
        from app.domains.learning.repositories.mastery_repository import mastery_repository
        if att.exercise_id is None or att.source == "recall":
            return
        skill_id = db.query(Exercise.skill_id).filter(Exercise.id == att.exercise_id).scalar()
        if skill_id is None:
            return
        prior = (
            db.query(func.count(ExerciseAttempt.id))
            .filter(ExerciseAttempt.user_id == att.user_id, ExerciseAttempt.exercise_id == att.exercise_id,
                    ExerciseAttempt.evidence())
            .scalar() or 0
        )
        mastery_repository.apply_attempt_evidence(
            db, user_id=att.user_id, skill_id=skill_id, correct=att.is_correct,
            at=att.created_at, is_challenge=False, is_first_attempt_on_item=(prior <= 1),
        )

    def summary(self, db: Session, user_id: UUID) -> dict:
        completed = (
            db.query(func.count(LessonProgress.id))
            .filter(LessonProgress.user_id == user_id, LessonProgress.completed.is_(True))
            .scalar() or 0
        )
        total = (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.status == ContentStatus.published)
            .scalar() or 0
        )
        # Aggregate in SQL — loading every attempt row (with its answer text)
        # into memory scales linearly with a learner's lifetime activity.
        total_attempts, correct = (
            db.query(
                func.count(ExerciseAttempt.id),
                func.count(ExerciseAttempt.id).filter(ExerciseAttempt.is_correct.is_(True)),
            )
            .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.quizzed())
            .one()
        )
        total_attempts = total_attempts or 0
        correct = correct or 0

        # Activity days = any day with a completion or an attempt (distinct dates in SQL).
        completion_days = (
            db.query(func.date(LessonProgress.completed_at))
            .filter(
                LessonProgress.user_id == user_id,
                LessonProgress.completed.is_(True),
                LessonProgress.completed_at.isnot(None),
            )
            .distinct()
            .all()
        )
        attempt_days = (
            db.query(func.date(ExerciseAttempt.created_at))
            .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.studied(),
                    ExerciseAttempt.created_at.isnot(None))
            .distinct()
            .all()
        )
        days = {d for (d,) in completion_days if d} | {d for (d,) in attempt_days if d}

        return {
            "lessons_completed": completed,
            "lessons_total": total,
            "completion_pct": round(100 * completed / total) if total else 0,
            "exercises_attempted": total_attempts,
            "exercises_correct": correct,
            "accuracy_pct": round(100 * correct / total_attempts) if total_attempts else 0,
            "active_days": len(days),
            "streak_days": self._streak(days),
        }

    def leaderboard_summaries(self, db: Session, user_ids: list[UUID]) -> dict[UUID, dict]:
        """Completion + streak for many users at once, in a fixed 4 queries no
        matter how many ids are passed — the batched shape the leaderboard needs.

        Deliberately narrower than `summary()`: no accuracy/attempt counts, since
        the leaderboard never renders them and each would add a full scan per
        call. Calling `summary()` in a loop instead is the N+1 this exists to kill.
        """
        if not user_ids:
            return {}

        total = (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.status == ContentStatus.published)
            .scalar() or 0
        )
        completed_by_user = dict(
            db.query(LessonProgress.user_id, func.count(LessonProgress.id))
            .filter(LessonProgress.user_id.in_(user_ids), LessonProgress.completed.is_(True))
            .group_by(LessonProgress.user_id)
            .all()
        )

        # Activity days per user — same definition as summary(): any day with a
        # completion or an attempt. Distinct in SQL so a heavy user's history
        # doesn't come back row-by-row.
        completion_days = (
            db.query(LessonProgress.user_id, func.date(LessonProgress.completed_at))
            .filter(
                LessonProgress.user_id.in_(user_ids),
                LessonProgress.completed.is_(True),
                LessonProgress.completed_at.isnot(None),
            )
            .distinct()
            .all()
        )
        attempt_days = (
            db.query(ExerciseAttempt.user_id, func.date(ExerciseAttempt.created_at))
            .filter(ExerciseAttempt.user_id.in_(user_ids), ExerciseAttempt.studied(),
                    ExerciseAttempt.created_at.isnot(None))
            .distinct()
            .all()
        )
        days_by_user: dict[UUID, set] = {uid: set() for uid in user_ids}
        for uid, day in [*completion_days, *attempt_days]:
            if day and uid in days_by_user:
                days_by_user[uid].add(day)

        return {
            uid: {
                "lessons_completed": completed_by_user.get(uid, 0),
                "lessons_total": total,
                "completion_pct": round(100 * completed_by_user.get(uid, 0) / total) if total else 0,
                "streak_days": self._streak(days_by_user[uid]),
            }
            for uid in user_ids
        }

    def framework_progress(self, db: Session, user_id: UUID) -> list[dict]:
        """Per-framework (course) completion breakdown for a user, across published
        lessons only — one row per framework that has at least one published lesson."""
        rows = (
            db.query(
                Framework.id,
                Framework.name,
                Technology.name,
                func.count(ContentItem.id),
                func.count(LessonProgress.id).filter(LessonProgress.completed.is_(True)),
            )
            .join(ContentItem, ContentItem.framework_id == Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .join(Technology, Domain.technology_id == Technology.id)
            .outerjoin(
                LessonProgress,
                (LessonProgress.lesson_id == ContentItem.id) & (LessonProgress.user_id == user_id),
            )
            .filter(ContentItem.status == ContentStatus.published)
            .group_by(Framework.id, Framework.name, Technology.name)
            .order_by(Technology.name, Framework.name)
            .all()
        )
        return [
            {
                "framework_id": fid,
                "framework_name": fname,
                "technology_name": tname,
                "lessons_completed": completed,
                "lessons_total": total,
                "completion_pct": round(100 * completed / total) if total else 0,
            }
            for fid, fname, tname, total, completed in rows
        ]

    def get_review_queue(self, db: Session, user_id: UUID) -> list:
        """Return (ReviewSchedule, ContentItem) pairs due today or overdue."""
        today = datetime.now(timezone.utc).date()
        return (
            db.query(ReviewSchedule, ContentItem)
            .join(ContentItem, ReviewSchedule.lesson_id == ContentItem.id)
            .filter(
                ReviewSchedule.user_id == user_id,
                ReviewSchedule.next_review_date <= today,
                ContentItem.status == ContentStatus.published,
            )
            .order_by(ReviewSchedule.next_review_date)
            .all()
        )

    def mark_reviewed(self, db: Session, user_id: UUID, lesson_id: UUID, remembered: bool) -> ReviewSchedule:
        """Advance or reset the spaced-repetition schedule for one lesson."""
        row = db.query(ReviewSchedule).filter(
            ReviewSchedule.user_id == user_id, ReviewSchedule.lesson_id == lesson_id
        ).first()
        if not row:
            row = ReviewSchedule(user_id=user_id, lesson_id=lesson_id, interval_index=0)
            db.add(row)
        new_idx = min(row.interval_index + 1, len(SPACED_INTERVALS) - 1) if remembered else 0
        row.interval_index = new_idx
        row.next_review_date = datetime.now(timezone.utc).date() + timedelta(days=SPACED_INTERVALS[new_idx])
        row.last_reviewed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
        return row

    def list_users_with_streak_at_risk(self, db: Session) -> list[UUID]:
        """Users who were active yesterday (so their streak includes at least
        yesterday) but have no activity yet today — i.e. the streak lapses if
        today ends with nothing recorded. Bounded to yesterday's active users
        rather than scanning every learner's full history."""
        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)

        def active_user_ids(day: date) -> set[UUID]:
            completions = (
                db.query(LessonProgress.user_id)
                .filter(LessonProgress.completed.is_(True), func.date(LessonProgress.completed_at) == day)
                .distinct()
            )
            attempts = (
                db.query(ExerciseAttempt.user_id)
                .filter(func.date(ExerciseAttempt.created_at) == day, ExerciseAttempt.studied())
                .distinct()
            )
            return {uid for (uid,) in completions.all()} | {uid for (uid,) in attempts.all()}

        active_yesterday = active_user_ids(yesterday)
        active_today = active_user_ids(today)
        return list(active_yesterday - active_today)

    @staticmethod
    def _streak(days: set) -> int:
        """Consecutive days of activity ending today (or yesterday)."""
        if not days:
            return 0
        today = datetime.now(timezone.utc).date()
        if today in days:
            cur = today
        elif (today - timedelta(days=1)) in days:
            cur = today - timedelta(days=1)
        else:
            return 0
        count = 0
        while cur in days:
            count += 1
            cur -= timedelta(days=1)
        return count


progress_repository = ProgressRepository()
