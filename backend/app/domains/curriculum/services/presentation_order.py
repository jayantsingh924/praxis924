# Praxis924 — the single authority for exercise presentation order (Batch B).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# `order_index` is PRESENTATION ORDER — where an exercise appears in a lesson.
# It is not identity (`slot_key` is, see ADR-0010 decision 9) and it is not the
# planner's slot position. The three coincide for a freshly generated lesson,
# which is exactly what makes conflating them look correct in testing.
#
# Both persistence paths used to derive it independently and both were wrong for
# the same reason — they assumed the lesson's positions start at 0 and are
# contiguous:
#
#   _persist_exercises_step        passed the enumerate index (0, 1, 2, ...)
#   _persist_fill_exercises_step   passed existing_exercise_count + i
#
# On a lesson carrying legacy fill_blank/calculation exercises, the planner's
# mcq slots collide with positions those rows already hold — observed in
# production on 2026-07-18, where positions 3-6 each ended up with two rows.
#
# This module exists so a THIRD persistence path (Stage 3 revisions, bulk
# import, a future exercise kind) cannot reintroduce the same bug by deriving
# positions its own way. Nothing outside here should compute an `order_index`.

from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import Exercise


class PresentationOrderAllocator:
    """Hands out the next free `order_index` values for one lesson.

    Seeded once from `MAX(order_index)` over EVERY exercise in the lesson —
    including admin-authored ones (`slot_key` NULL), which occupy presentation
    positions just like planned ones even though regeneration ignores them.

    Allocation is lazy and in-memory after seeding: only actual inserts consume
    a position, so upserting ten slots where three are new advances the counter
    by three, contiguously. Updates never consume one, because an existing
    exercise keeps the position it already has — reordering is curation, and
    regeneration must not undo an admin's arrangement.
    """

    def __init__(self, db: Session, lesson_id: UUID):
        highest = (
            db.query(func.max(Exercise.order_index))
            .filter(Exercise.lesson_id == lesson_id)
            .scalar()
        )
        # A lesson with no exercises yet starts at 0, not 1.
        self._next = 0 if highest is None else int(highest) + 1

    def next(self) -> int:
        value = self._next
        self._next += 1
        return value


def allocate_presentation_order(db: Session, lesson_id: UUID) -> PresentationOrderAllocator:
    """The entry point every persistence path uses. See the module docstring for
    why no path should compute `order_index` itself."""
    return PresentationOrderAllocator(db, lesson_id)
