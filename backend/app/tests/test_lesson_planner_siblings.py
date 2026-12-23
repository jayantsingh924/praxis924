# Praxis924 — unit tests for the sibling-path context handed to the lesson planner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The sibling list is prompt context, not a validator, so nothing downstream fails when it
# goes missing — the planner just quietly starts teaching a neighbour's capability again.
# These tests pin the one thing that would otherwise be invisible: that the names actually
# reach the rendered prompt.

from app.engine.basic.prompts_langfuse import LESSON_PLANNER
from app.integrations.ai.llm_service import LLMService


def _rendered(monkeypatch, siblings):
    """Run plan_lessons far enough to capture the user prompt, without an LLM call."""
    svc = LLMService.__new__(LLMService)
    captured = {}

    def _fake_run_prompt(self, spec, **kwargs):
        captured["user"] = spec.render_user(**kwargs)
        return "[]"

    # `available` is a read-only property, so both patches go on the class.
    monkeypatch.setattr(LLMService, "available", True)
    monkeypatch.setattr(LLMService, "_run_prompt", _fake_run_prompt)
    svc.plan_lessons(
        technology="Python",
        domain="Core Python",
        path="File Input/Output and Persistence",
        siblings=siblings,
    )
    return captured["user"]


def test_sibling_names_reach_the_prompt(monkeypatch):
    user = _rendered(monkeypatch, ["Working with Data", "Object-Oriented Programming"])
    assert "- Working with Data" in user
    assert "- Object-Oriented Programming" in user


def test_no_siblings_renders_a_placeholder_not_an_empty_block(monkeypatch):
    # An empty list must not leave a bare heading followed by nothing — a dangling
    # "Other Learning Paths in this Domain:" with no entries reads as a truncated prompt.
    user = _rendered(monkeypatch, [])
    assert "- (none)" in user


def test_siblings_omitted_entirely_is_safe(monkeypatch):
    user = _rendered(monkeypatch, None)
    assert "- (none)" in user


def test_template_still_carries_the_siblings_placeholder():
    # Guards the failure mode that motivated this: the endpoint computes the list, the
    # service formats it, and a prompt edit silently drops it on the floor.
    assert "{siblings}" in LESSON_PLANNER.user_template
