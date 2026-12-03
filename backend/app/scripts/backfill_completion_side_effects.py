# Praxis924 — backfill the completion side-effects orphaned between 2026-07-31 and the
# record_completion_side_effects fix (commit 7481213).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Recreate DERIVED data only — nothing is invented (owner ruling, 2026-08-05).

Between the Completion State Machine contract (2026-07-31, frontend setComplete deleted)
and commit 7481213, the modern completion path flipped `LessonProgress.completed` without
creating the first spaced-repetition ReviewSchedule or emitting the LESSON_COMPLETED
timeline event. `completed_at` is the truth that survived; both artifacts derive from it:

  * ReviewSchedule.next_review_date = completed_at.date() + SPACED_INTERVALS[0]
    (a date already in the past means the review is due NOW — that is honest, the
    learner really did complete the lesson that long ago)
  * the LESSON_COMPLETED event's occurred_at = completed_at
    (never "now" — a migration that stamps today's date onto yesterday's completion
    would fabricate history, Article V; written via mentor_events.emit, the log's
    single writer, which grew an occurred_at parameter for exactly this case)

Idempotent by construction: rows are only created where none exist for
(user_id, lesson_id) [schedule] / (user_id, lesson_id, event_type) [event], so a second
run reports and changes nothing. DRY-RUN IS THE DEFAULT; nothing is written without
--execute.

Usage (inside the backend container):
    python -m app.scripts.backfill_completion_side_effects            # dry-run report
    python -m app.scripts.backfill_completion_side_effects --execute  # apply
"""
import argparse
import sys
from datetime import timedelta

from sqlalchemy import and_

from app.core.database import SessionLocal
from app.domains.mentor.models.learner_event import LearnerEvent
from app.domains.learning.models.progress import LessonProgress, ReviewSchedule, SPACED_INTERVALS
from app.domains.mentor.services.mentor_events import mentor_events, LESSON_COMPLETED, CONTEXTUAL


def find_gaps(db):
    """Every completed LessonProgress row missing its schedule and/or its event."""
    completions = (
        db.query(LessonProgress)
        .filter(LessonProgress.completed.is_(True), LessonProgress.completed_at.isnot(None))
        .all()
    )
    missing_schedule, missing_event = [], []
    for lp in completions:
        has_schedule = db.query(ReviewSchedule.id).filter(
            ReviewSchedule.user_id == lp.user_id, ReviewSchedule.lesson_id == lp.lesson_id
        ).first() is not None
        has_event = db.query(LearnerEvent.id).filter(and_(
            LearnerEvent.user_id == lp.user_id,
            LearnerEvent.lesson_id == lp.lesson_id,
            LearnerEvent.event_type == LESSON_COMPLETED,
        )).first() is not None
        if not has_schedule:
            missing_schedule.append(lp)
        if not has_event:
            missing_event.append(lp)
    return completions, missing_schedule, missing_event


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true",
                        help="Apply the changes. Without this flag: report only.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        completions, missing_schedule, missing_event = find_gaps(db)
        learners = {lp.user_id for lp in missing_schedule} | {lp.user_id for lp in missing_event}
        lessons = {lp.lesson_id for lp in missing_schedule} | {lp.lesson_id for lp in missing_event}

        print(f"mode                : {'EXECUTE' if args.execute else 'DRY-RUN (no writes)'}")
        print(f"completed rows      : {len(completions)}")
        print(f"learners affected   : {len(learners)}")
        print(f"lessons affected    : {len(lessons)}")
        print(f"reviews to create   : {len(missing_schedule)}")
        print(f"events to create    : {len(missing_event)}")

        if not args.execute:
            print("\nDry-run only. Re-run with --execute to apply.")
            return 0

        for lp in missing_schedule:
            db.add(ReviewSchedule(
                user_id=lp.user_id, lesson_id=lp.lesson_id, interval_index=0,
                next_review_date=lp.completed_at.date() + timedelta(days=SPACED_INTERVALS[0]),
            ))
        db.commit()
        # Events go through the SINGLE WRITER (mentor_events.emit) — the append-only
        # log's guard test rejects any direct LearnerEvent construction, migrations
        # included; emit grew an occurred_at parameter for exactly this case.
        for lp in missing_event:
            mentor_events.emit(
                db, user_id=lp.user_id, lesson_id=lp.lesson_id,
                event_type=LESSON_COMPLETED, mode=CONTEXTUAL,
                payload={"backfilled": True, "source": "backfill_completion_side_effects"},
                occurred_at=lp.completed_at,
            )
        print(f"\nApplied: {len(missing_schedule)} schedules, {len(missing_event)} events.")

        # Self-verify idempotency immediately: the same scan must now find nothing.
        _, again_schedule, again_event = find_gaps(db)
        print(f"re-scan (must be 0) : reviews={len(again_schedule)}, events={len(again_event)}")
        return 0 if not again_schedule and not again_event else 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
