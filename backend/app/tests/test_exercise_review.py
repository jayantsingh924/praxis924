# Praxis924 — unit tests for the exercise answer review (backlog B7).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Two things must hold, and the second matters more than the first:
#   1. A confidently-wrong answer gets flagged and its slot regenerated.
#   2. An audit that fails, returns junk, or cannot regenerate NEVER costs the
#      lesson an exercise. The audit only upgrades quality; degrading to pre-B7
#      behaviour is the correct failure mode, dropping content is not.

import app.domains.curriculum.workflows.generation_workflow as gw


def _slot(key="mcq.std.00", objective="Understand routing"):
    return {"slot_key": key, "kind": "mcq", "kind_label": "multiple-choice (MCQ)",
            "objective": objective}


def _item(question="Which decorator registers a GET route?", answer="@app.get()"):
    return {"question": question, "options": ["@app.get()", "@app.post()"], "answer": answer}


def _run(monkeypatch, slot_results, *, verdicts, replacement=object(), autoregenerate=True):
    """Drive `_review_exercises_step` with the audit and regeneration stubbed.

    `autoregenerate` defaults to True here so the mutation path is exercised; the
    SHIPPED default is False (advisory) and is asserted separately below."""
    monkeypatch.setattr(gw.settings, "EXERCISE_AUDIT_AUTOREGENERATE", autoregenerate)
    monkeypatch.setattr(gw, "_audit_exercises_step", lambda *a, **k: verdicts)
    calls = []

    def fake_gen(slot, **kwargs):
        calls.append((slot, kwargs))
        return None if replacement is None else replacement

    monkeypatch.setattr(gw, "_gen_one_valid_slot", fake_gen)
    out = gw._review_exercises_step(
        slot_results, title="Routing", topic="FastAPI", source="",
        lesson_content="lesson body", asked=[], accepted=[i for _s, its in slot_results for i in its],
    )
    return out, calls


def test_audit_is_advisory_by_default(monkeypatch):
    """Backlog B10 — the shipped default must NOT let an LLM verdict rewrite
    content. This reviewer has confidently flagged correct exercises as wrong;
    acting on that would replace good content with regenerated content."""
    from app.core.config import settings
    assert settings.EXERCISE_AUDIT_AUTOREGENERATE is False, \
        "The audit must ship advisory-only until reviewer reliability is measured."

    original = _item()
    out, calls = _run(
        monkeypatch, [(_slot(), [original])],
        verdicts=[{"index": 0, "verdict": "wrong", "note": "Confidently incorrect verdict."}],
        replacement=_item(question="Should never be used."),
        autoregenerate=False,
    )
    assert out[0][1] == [original]   # unchanged
    assert calls == []               # nothing regenerated


def test_flagged_slot_is_regenerated(monkeypatch):
    original, replacement = _item(), _item(question="Which decorator handles DELETE?")
    slot_results = [(_slot(), [original])]
    out, calls = _run(
        monkeypatch, slot_results,
        verdicts=[{"index": 0, "verdict": "wrong", "note": "Flask syntax, not FastAPI."}],
        replacement=replacement,
    )
    assert out[0][1] == [replacement]
    assert len(calls) == 1


def test_unflagged_slots_are_left_untouched(monkeypatch):
    keep, drop_me = _item(), _item(question="Which decorator handles POST?")
    slot_results = [(_slot("mcq.std.00"), [keep]), (_slot("mcq.std.01"), [drop_me])]
    out, calls = _run(
        monkeypatch, slot_results,
        verdicts=[{"index": 1, "verdict": "ambiguous", "note": "Two correct options."}],
        replacement=_item(question="Replacement question?"),
    )
    assert out[0][1] == [keep]          # untouched
    assert out[1][1] != [drop_me]       # replaced
    assert [c[0]["slot_key"] for c in calls] == ["mcq.std.01"]


def test_failed_regeneration_keeps_the_original(monkeypatch):
    """An audited-but-imperfect exercise beats an empty slot. Critically, the
    ORIGINAL must be returned — `_upsert_slot_exercise` skips empty slots, so
    returning nothing would silently leave the prior row in place anyway."""
    original = _item()
    out, _calls = _run(
        monkeypatch, [(_slot(), [original])],
        verdicts=[{"index": 0, "verdict": "wrong", "note": "Wrong answer."}],
        replacement=None,
    )
    assert out[0][1] == [original]


def test_empty_verdicts_skip_regeneration_entirely(monkeypatch):
    original = _item()
    out, calls = _run(monkeypatch, [(_slot(), [original])], verdicts=[])
    assert out[0][1] == [original]
    assert calls == []


def test_slots_with_no_item_are_ignored(monkeypatch):
    """Verdict indices address FILLED slots only — an empty slot must not shift
    the mapping and cause a good exercise to be regenerated in its place."""
    good = _item()
    slot_results = [(_slot("mcq.std.00"), []), (_slot("mcq.std.01"), [good])]
    out, calls = _run(
        monkeypatch, slot_results,
        verdicts=[{"index": 0, "verdict": "wrong", "note": "Bad."}],
        replacement=_item(question="Replacement?"),
    )
    assert out[0][1] == []                              # still empty
    assert [c[0]["slot_key"] for c in calls] == ["mcq.std.01"]  # the filled slot


def test_audit_failure_is_non_fatal(monkeypatch):
    """`_audit_exercises_step` swallows provider errors: a quota blip must not
    fail a lesson whose exercises are already valid."""
    def boom(*_a, **_k):
        raise RuntimeError("provider down")

    monkeypatch.setattr(gw.llm_service, "review_exercises", boom)
    assert gw._audit_exercises_step.__wrapped__(
        "Routing", "FastAPI", "body", [_item()],
    ) == []


class _FakeLLM:
    """Minimal stand-in for the parsing path of `review_exercises`. The method
    builds its provider table eagerly, so every `_query_*` attribute must exist
    even when the unforced `_chat` path is the one taken."""

    available = True

    def __init__(self, payload):
        self.payload = payload

    def _chat(self, *_a, **_k):
        return self.payload

    _query_openai = _query_openrouter = _query_nvidia = _chat
    _query_groq = _query_gemini = _query_huggingface = _chat

    _safe_json_dict = staticmethod(lambda out: out if isinstance(out, dict) else {})


def _review(payload, exercises=None):
    from app.integrations.ai.llm_service import LLMService
    fake = _FakeLLM(payload)
    return LLMService.review_exercises(
        fake, title="T", topic="FastAPI", lesson_content="body",
        exercises=exercises or [_item(), _item(question="Second?")],
    )


def test_verdicts_are_parsed(monkeypatch):
    out = _review({"verdicts": [{"index": 1, "verdict": "wrong", "note": "Nope."}]})
    assert out == [{"index": 1, "verdict": "wrong", "note": "Nope."}]


def test_out_of_range_and_unknown_verdicts_are_dropped():
    out = _review({"verdicts": [
        {"index": 99, "verdict": "wrong", "note": "Out of range."},
        {"index": 0, "verdict": "excellent", "note": "Not a rejection verdict."},
        {"index": "x", "verdict": "wrong", "note": "Unparseable index."},
        {"index": 0, "verdict": "ambiguous", "note": "Real."},
    ]})
    assert out == [{"index": 0, "verdict": "ambiguous", "note": "Real."}]


def test_wrapped_array_is_recovered():
    """House pitfall: the model renames or wraps the array. A single list-valued
    key is unambiguous, so recover it rather than discarding the whole audit."""
    out = _review({"results": [{"index": 0, "verdict": "wrong", "note": "Found."}]})
    assert out == [{"index": 0, "verdict": "wrong", "note": "Found."}]


def test_unusable_output_returns_none_not_empty():
    """None means 'keep everything'; [] means 'audited, all clean'. Collapsing
    the two would let a failed audit read as a passing one."""
    assert _review({"nothing": "useful", "other": []}) is None
