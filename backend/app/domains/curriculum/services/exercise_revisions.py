# Praxis924 — creating and resolving exercise content snapshots (Stage 3, Commit 3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# One function does the work, called from two places, and the split matters:
#
#   * Generation persistence calls it because content just changed — proactive.
#   * Attempt recording calls it because a learner just read the content —
#     lazily, for the 500+ exercises that predate this table and would otherwise
#     never acquire a revision until someone regenerated their lesson.
#
# The lazy call is NOT a backfill and the distinction is the whole point. A
# backfill would link OLD attempts to TODAY's content, asserting that current
# content is what past learners answered against — a fabrication. Creating a
# revision when a learner submits records what that learner is reading right
# now, which is simply true.

import logging
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import Exercise, ExerciseRevision
from app.domains.curriculum.services.exercise_content_hash import CONTENT_HASH_VERSION, content_hash

logger = logging.getLogger("Praxis924.Revisions")


def get_or_create_revision(db: Session, exercise: Exercise) -> ExerciseRevision | None:
    """Return the revision matching this exercise's current content, creating it
    if absent. Returns None only if the exercise has no id yet (never flushed).

    Does NOT commit — the caller owns the transaction, because both call sites
    are already inside one (a DBOS step's unit of work, or an attempt write).

    Idempotent by content hash, which is what makes task 3.7 hold: regenerating
    a lesson with byte-identical content re-enters here, finds the existing row,
    and creates nothing.
    """
    if exercise.id is None:
        return None

    digest = content_hash(exercise)
    existing = (
        db.query(ExerciseRevision)
        .filter(
            ExerciseRevision.exercise_id == exercise.id,
            ExerciseRevision.content_hash == digest,
        )
        .first()
    )
    if existing is not None:
        return existing

    revision = ExerciseRevision(
        exercise_id=exercise.id,
        lesson_id=exercise.lesson_id,
        slot_key=exercise.slot_key,
        exercise_type=exercise.exercise_type,
        question=exercise.question,
        options=exercise.options,
        answer=exercise.answer,
        solution=exercise.solution,
        objective=exercise.objective,
        content_hash=digest,
        hash_version=CONTENT_HASH_VERSION,
    )
    db.add(revision)
    try:
        # Flush rather than commit: surfaces a unique-constraint collision here,
        # where it can be resolved, instead of at the caller's commit where the
        # whole unit of work would fail.
        db.flush()
    except IntegrityError:
        # Two concurrent writers raced on (exercise_id, content_hash) — the DB
        # constraint did its job. The other writer's row is equally valid since
        # both describe identical content, so adopt it.
        db.rollback()
        logger.info("Revision race on exercise %s; reusing the winner's row", exercise.id)
        return (
            db.query(ExerciseRevision)
            .filter(
                ExerciseRevision.exercise_id == exercise.id,
                ExerciseRevision.content_hash == digest,
            )
            .first()
        )
    return revision


# What every surface shows for an attempt with no snapshot. One constant, because
# three surfaces render it and they must not drift into three different phrasings.
UNAVAILABLE_QUESTION = "(question no longer available)"


def resolve_attempt_content(db: Session, attempt) -> dict | None:
    """What the learner actually saw when they made this attempt, or None.

    Reads the attempt's revision and nothing else. It deliberately does NOT fall
    back to the exercise's current content: for any exercise regenerated since
    the attempt, live content is a different question, and there is no way to
    tell from the data which attempts those are. Showing it would mean telling a
    learner "here is the question you got wrong" about a question they never
    saw — worse than admitting the record is gone.

    None means "no snapshot exists", which is the permanent state of every
    attempt recorded before Stage 3. Callers render UNAVAILABLE_QUESTION.
    """
    revision_id = getattr(attempt, "exercise_revision_id", None)
    if revision_id is None:
        return None
    revision = db.query(ExerciseRevision).filter(ExerciseRevision.id == revision_id).first()
    if revision is None:
        return None
    return {
        "question": revision.question,
        "options": revision.options,
        "answer": revision.answer,
        "solution": revision.solution,
        "objective": revision.objective,
    }


def current_revision_id(db: Session, exercise_id: UUID) -> UUID | None:
    """The revision an attempt against `exercise_id` should reference right now.

    Resolves through the exercise's live content rather than a stored "current"
    pointer: a pointer column would be a second source of truth to keep in sync,
    and drift there means attempts silently referencing the wrong snapshot.
    """
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        return None
    revision = get_or_create_revision(db, exercise)
    return revision.id if revision is not None else None
