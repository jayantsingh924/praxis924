# Praxis924 — unit tests for the exercise cardinality contract (owner ruling, 2026-08-15;
# retry budget raised to 2 bounded rounds 2026-08-16 after Round 5 measured it as the real
# bottleneck — the redesigned reference validator caught every single hallucinated reference,
# but a lone bounded replacement attempt wasn't enough headroom against how persistently the
# model reproduced the same defect class on an unguided retry).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# "10 interactive exercises" is the lesson's product/UI contract, not a soft target. Before
# this fix, a slot that failed all its generation attempts simply left the lesson with fewer
# exercises than planned — measured on the real 2026-08-14/15 Python Basics pilot regenerations
# (9 -> 8 -> 8/7/6 across successive rounds) — and the run still reported `generated`. Three
# things must hold:
#   1. A slot still empty gets up to TWO bounded replacement rounds — never unlimited.
#   2. Each replacement is told, via structured context, what defect(s) and which specific
#      forbidden reference(s) were already rejected for THAT slot, accumulated across rounds.
#   3. If the lesson still falls short after both rounds, the run FAILS
#      (ExerciseCardinalityError) rather than silently shipping fewer exercises than promised.

import pytest

import app.domains.curriculum.workflows.generation_workflow as gw
from app.domains.curriculum.services.content_generation import ExerciseCardinalityError


def _slot(key):
    return {"slot_key": key, "kind": "mcq", "kind_label": "multiple-choice (MCQ)", "objective": "obj"}


def _item(q="Q?", a="A"):
    return {"question": q, "answer": a, "options": [a, "other"]}


def _slot_results(filled_keys, empty_keys):
    results = [(_slot(k), [_item(q=k)]) for k in filled_keys]
    results += [(_slot(k), []) for k in empty_keys]
    return results


def _common_kwargs(n):
    return dict(
        title="Title", topic="Topic", lesson_content="body", pinned_version=None,
        content_id="lesson-1", total_slots=n,
    )


def test_a_slot_filled_on_the_first_replacement_round_stops_there(monkeypatch):
    """Round 2 must not even run once every slot is filled."""
    calls = []

    def fake_gen(slot, **kwargs):
        calls.append(slot["slot_key"])
        return _item(q="replacement") if slot["slot_key"] == "mcq.std.01" else None

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results(["mcq.std.00"], ["mcq.std.01"])
    asked, accepted = [], [_item(q="mcq.std.00")]

    out = gw._fill_missing_exercise_slots_or_fail(
        slot_results, slot_sources=["", ""], slot_evidences=[False, False],
        asked=asked, accepted=accepted, **_common_kwargs(2),
    )
    assert calls == ["mcq.std.01"]   # one call — round 2 never fires
    assert out[1][1] == [_item(q="replacement")]
    assert accepted[-1] == _item(q="replacement")


def test_a_slot_filled_only_on_the_second_round_still_succeeds(monkeypatch):
    """The core new behavior: round 1 fails for a slot, round 2 succeeds — must not raise."""
    call_count = {"mcq.std.01": 0}

    def fake_gen(slot, **kwargs):
        if slot["slot_key"] != "mcq.std.01":
            return None
        call_count["mcq.std.01"] += 1
        return _item(q="replacement") if call_count["mcq.std.01"] >= 2 else None

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results([], ["mcq.std.01"])

    out = gw._fill_missing_exercise_slots_or_fail(
        slot_results, slot_sources=[""], slot_evidences=[False],
        asked=[], accepted=[], **_common_kwargs(1),
    )
    assert call_count["mcq.std.01"] == 2
    assert out[0][1] == [_item(q="replacement")]


def test_a_slot_still_empty_after_both_replacement_rounds_fails_the_run(monkeypatch):
    """The core contract: a stubborn slot must not silently reduce the lesson's exercise
    count — it must fail the whole run instead, even after both bounded rounds."""
    monkeypatch.setattr(gw, "_gen_one_valid_slot", lambda slot, **kw: None)
    slot_results = _slot_results(["mcq.std.00"], ["mcq.std.01"])

    with pytest.raises(ExerciseCardinalityError, match="mcq.std.01"):
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=["", ""], slot_evidences=[False, False],
            asked=[], accepted=[], **_common_kwargs(2),
        )


def test_replacement_is_bounded_to_exactly_two_calls_per_slot(monkeypatch):
    """Never an unlimited retry loop that could burn the whole run's LLM budget on one
    stubborn slot — exactly `_MAX_REPLACEMENT_ROUNDS` (2) calls, then stop."""
    call_count = {"n": 0}

    def fake_gen(slot, **kw):
        call_count["n"] += 1
        return None

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results([], ["mcq.std.00"])

    with pytest.raises(ExerciseCardinalityError):
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=[""], slot_evidences=[False],
            asked=[], accepted=[], **_common_kwargs(1),
        )
    assert call_count["n"] == gw._MAX_REPLACEMENT_ROUNDS == 2


def test_no_missing_slots_never_calls_the_generator_again(monkeypatch):
    def _fail_if_called(*a, **k):
        raise AssertionError("must not be called when nothing is missing")

    monkeypatch.setattr(gw, "_gen_one_valid_slot", _fail_if_called)
    slot_results = _slot_results(["mcq.std.00", "mcq.std.01"], [])

    out = gw._fill_missing_exercise_slots_or_fail(
        slot_results, slot_sources=["", ""], slot_evidences=[False, False],
        asked=[], accepted=[], **_common_kwargs(2),
    )
    assert out == slot_results


def test_enforce_false_never_raises_even_when_slots_stay_empty(monkeypatch):
    """Dev-fallback mode (no LLM provider configured) generates the SAME deterministic
    placeholder text for every slot by design, so it can never fill 10 distinct slots —
    that path was never subject to the cardinality contract and must keep degrading
    gracefully, exactly as it did before this fix (real regression: this exact scenario
    broke `test_dev_fallback_mode_generates_deterministic_placeholder_without_crashing`
    and 6 other pre-existing tests on first implementation)."""
    monkeypatch.setattr(gw, "_gen_one_valid_slot", lambda slot, **kw: None)
    slot_results = _slot_results(["mcq.std.00"], ["mcq.std.01"])

    out = gw._fill_missing_exercise_slots_or_fail(
        slot_results, slot_sources=["", ""], slot_evidences=[False, False],
        asked=[], accepted=[], enforce=False, **_common_kwargs(2),
    )
    assert out[1][1] == []  # still empty, but no exception


def test_error_message_names_the_missing_slots_and_the_shortfall_count(monkeypatch):
    monkeypatch.setattr(gw, "_gen_one_valid_slot", lambda slot, **kw: None)
    slot_results = _slot_results(
        ["mcq.std.00", "mcq.std.01"], ["mcq.std.02", "mcq.std.03"],
    )
    with pytest.raises(ExerciseCardinalityError) as exc_info:
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=["", "", "", ""], slot_evidences=[False] * 4,
            asked=[], accepted=[], **_common_kwargs(4),
        )
    msg = str(exc_info.value)
    assert "2/4" in msg
    assert "mcq.std.02" in msg and "mcq.std.03" in msg


# --------------------------------------------------------------------------
# Structured rejection context — accumulated across rounds, passed to the retry
# --------------------------------------------------------------------------

def test_rejection_context_from_round_1_is_passed_into_round_2(monkeypatch):
    """The defect(s) and forbidden reference(s) a slot's round-1 attempt hit must reach its
    round-2 attempt as `rejection_context` — this is the whole point of the redesign: an
    UNGUIDED retry is what let the model reproduce the same hallucinated-reference habit
    every time in Round 5."""
    seen_contexts = []

    def fake_gen(slot, *, rejection_context=None, rejection_log=None, **kw):
        seen_contexts.append(rejection_context)
        if rejection_log is not None:
            rejection_log.append({"defect_category": "ungrounded_reference", "reference": "docs.python"})
        return None  # always fails, forcing round 2

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results([], ["mcq.std.00"])

    with pytest.raises(ExerciseCardinalityError):
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=[""], slot_evidences=[False],
            asked=[], accepted=[], **_common_kwargs(1),
        )

    assert len(seen_contexts) == 2
    assert seen_contexts[0] is None  # round 1: nothing to report yet
    assert seen_contexts[1]["forbidden_references"] == ["docs.python"]
    assert seen_contexts[1]["defect_categories"] == ["ungrounded_reference"]


def test_rejection_context_accumulates_distinct_forbidden_references_without_duplicates(monkeypatch):
    seen_contexts = []

    def fake_gen(slot, *, rejection_context=None, rejection_log=None, **kw):
        seen_contexts.append(rejection_context)
        if rejection_log is not None:
            # Same reference reported twice in one round (e.g. it appears in both the
            # question and an option) must not duplicate in the accumulated context.
            rejection_log.append({"defect_category": "ungrounded_reference", "reference": "www.python"})
            rejection_log.append({"defect_category": "ungrounded_reference", "reference": "www.python"})
        return None

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results([], ["mcq.std.00"])

    with pytest.raises(ExerciseCardinalityError):
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=[""], slot_evidences=[False],
            asked=[], accepted=[], **_common_kwargs(1),
        )
    assert seen_contexts[1]["forbidden_references"] == ["www.python"]


def test_rejection_context_is_per_slot_not_shared_across_slots(monkeypatch):
    """Slot A's forbidden references must never leak into slot B's retry prompt."""
    seen = {}

    def fake_gen(slot, *, rejection_context=None, rejection_log=None, **kw):
        key = slot["slot_key"]
        seen.setdefault(key, []).append(rejection_context)
        if rejection_log is not None:
            rejection_log.append({
                "defect_category": "ungrounded_reference",
                "reference": "docs.python" if key == "mcq.std.00" else "www.python",
            })
        return None

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    slot_results = _slot_results([], ["mcq.std.00", "mcq.std.01"])

    with pytest.raises(ExerciseCardinalityError):
        gw._fill_missing_exercise_slots_or_fail(
            slot_results, slot_sources=["", ""], slot_evidences=[False, False],
            asked=[], accepted=[], **_common_kwargs(2),
        )

    assert seen["mcq.std.00"][1]["forbidden_references"] == ["docs.python"]
    assert seen["mcq.std.01"][1]["forbidden_references"] == ["www.python"]

def test_a_retry_inside_one_slot_is_told_why_the_last_attempt_was_rejected(monkeypatch):
    """Without this the same slot failed the same way 9 times in a row (2026-12-30)."""
    seen = []
    replies = [
        {"question": "What is wrong in the following code snippet?", "options": ["Nothing", "All of it"],
         "answer": "Nothing"},
        {"question": "Which call stores a report?", "options": ["db.save(report)", "db.drop(report)"],
         "answer": "db.save(report)"},
    ]

    def fake_step(*args, rejection_context=None, **kwargs):
        seen.append(rejection_context)
        return [dict(replies[len(seen) - 1])]

    monkeypatch.setattr(gw, "_gen_exercises_step", fake_step)
    item = gw._gen_one_valid_slot(
        _slot("mcq.std.02"), title="T", topic="", source="", lesson_content="body", asked=[],
    )
    assert item["question"] == replies[1]["question"]
    assert seen[0] is None
    assert seen[1]["defect_categories"][0].startswith("missing_code")
