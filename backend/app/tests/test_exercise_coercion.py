# Praxis924 — unit tests for exercise-output coercion.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The model is asked for a bare JSON array but frequently wraps it in an object
# ({"exercises": [...]}, {"questions": [...]}). Left unhandled, the wrapper was read as a
# single question-less item and the slot was silently dropped — which cost ~half the
# exercises on some lessons. These pin the unwrap so that regression cannot return quietly.

from app.integrations.ai.llm_service import LLMService

_coerce = LLMService._coerce_exercise_items


def test_bare_array_passes_through():
    items = _coerce([{"question": "q1", "answer": "a"}, {"question": "q2", "answer": "b"}])
    assert [i["question"] for i in items] == ["q1", "q2"]


def test_object_wrapped_under_exercises_key():
    items = _coerce([{"exercises": [{"question": "q1", "answer": "a"}]}])
    assert len(items) == 1 and items[0]["question"] == "q1"


def test_top_level_dict_wrapper():
    items = _coerce({"questions": [{"question": "q1", "answer": "a"}]})
    assert len(items) == 1 and items[0]["question"] == "q1"


def test_singular_exercise_key_variant():
    items = _coerce([{"exercise": [{"question": "q1", "answer": "a"}, {"question": "q2", "answer": "b"}]}])
    assert len(items) == 2


def test_empty_and_non_list_inputs():
    assert _coerce([]) == []
    assert _coerce(None) == []
    assert _coerce("nonsense") == []


def test_real_items_are_not_reunwrapped():
    # An item that legitimately has a question must be kept even if it also has list-valued
    # fields (e.g. options) — we must not mistake it for a wrapper.
    items = _coerce([{"question": "q1", "options": ["a", "b"], "answer": "a"}])
    assert len(items) == 1 and items[0]["options"] == ["a", "b"]
