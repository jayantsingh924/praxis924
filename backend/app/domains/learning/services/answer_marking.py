# Praxis924 — marks a learner's quiz answer on the server, against the question they saw.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The browser grades too, for instant feedback, but its verdict is never what gets saved: the
lesson score is built from these attempts, so the server has to know they are right.

`exercise` below is an Exercise or an ExerciseRevision; both carry the same content fields.
"""
import json
import re

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.domains.curriculum.models.content import Exercise, ExerciseRevision, ExerciseType
from app.domains.curriculum.services.content_localization import correct_option_index
from app.domains.curriculum.services.exercise_content_hash import content_hash

_NUMBER = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


class QuestionChangedError(AppException):
    """The question was replaced and no copy of the version the learner saw was kept."""

    def __init__(self):
        super().__init__("QUESTION_CHANGED", "This question has just been updated. Please reload and answer it again.",
                         status_code=409)


def question_as_shown(db: Session, exercise: Exercise, version: str | None) -> Exercise | ExerciseRevision:
    """What the learner was looking at. `version` is the content hash the page was served with;
    an older client sends none and is marked against today's question."""
    if not version or version == content_hash(exercise):
        return exercise
    revision = db.query(ExerciseRevision).filter(
        ExerciseRevision.exercise_id == exercise.id, ExerciseRevision.content_hash == version).first()
    if revision is None:
        raise QuestionChangedError()
    return revision


def _options(exercise) -> list[str]:
    try:
        parsed = json.loads(exercise.options or "[]")
    except ValueError:
        return []
    return [str(o) for o in parsed] if isinstance(parsed, list) else []


def _number(text: str) -> float | None:
    found = _NUMBER.match(re.sub(r"[^0-9.eE+-]", "", text))
    return float(found.group()) if found else None


def is_correct(exercise, answer: str | None, option_index: int | None = None) -> bool:
    """Multiple choice is marked by the option's POSITION when it is sent, because its text may be
    on screen in another language. A typed number may be off by 1%, as rounding is not a mistake."""
    key = (exercise.answer or "").strip()
    given = (answer or "").strip()
    if not key:
        return False
    if exercise.exercise_type == ExerciseType.mcq:
        options = _options(exercise)
        if option_index is None:
            option_index = correct_option_index(options, given)
        right = correct_option_index(options, key)
        if right is None or option_index is None:
            return bool(given) and given.lower() == key.lower()
        return option_index == right
    if not given:
        return False
    if given.lower() == key.lower():
        return True
    a, b = _number(given), _number(key)
    return a is not None and b is not None and abs(a - b) <= max(1e-6, abs(b) * 0.01)
