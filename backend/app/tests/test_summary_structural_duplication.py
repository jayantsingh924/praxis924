# Praxis924 — regression tests for the 2026-08-14 pilot finding: a regenerated Summary
# section reprinted the ENTIRE Key Points bullet list under its own `### Key Points`
# heading, and the LLM reviewer scored it 8/10 anyway. Deterministic structural checks in
# `llm_service` must catch this independent of what any LLM call returns.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from app.integrations.ai.llm_service import llm_service

# VERBATIM (trimmed) fixture from the Variables and Basic Syntax pilot draft.
DUPLICATED_SUMMARY = (
    "### Summary\n\n"
    "You can now **assign values** to variables and follow **naming rules**.\n\n"
    "### Key Points\n\n"
    "- **Variable Assignment:** Use the `=` operator to assign values to variables.\n"
    "- **Naming Rules:** Variable names must start with a letter or an underscore.\n"
    "- **Case Sensitivity:** Variable names are case-sensitive.\n"
)

CLEAN_SUMMARY = (
    "You can now assign values to variables, follow naming rules, and understand the "
    "basic structure of your code in Python. In the next lesson, we will explore data "
    "types and how to manipulate them effectively."
)


def test_summary_with_reproduced_heading_and_bullets_is_flagged():
    violation = llm_service._summary_structural_violation("Summary", DUPLICATED_SUMMARY)
    assert violation is not None


def test_clean_prose_only_summary_is_not_flagged():
    assert llm_service._summary_structural_violation("Summary", CLEAN_SUMMARY) is None


def test_the_same_bullets_are_fine_in_key_points_itself():
    """The check is Summary-specific — Key Points is SUPPOSED to be a bulleted list."""
    key_points = "### Key Points\n\n- **Variable Assignment:** Use `=`.\n- **Naming Rules:** ...\n"
    assert llm_service._summary_structural_violation("Key Points / Rules / Principles", key_points) is None


def test_score_section_dev_fallback_caps_a_violating_summary(monkeypatch):
    """No provider configured: score_section normally returns 8 (assume acceptable). A
    structural violation must still force it below SCORE_THRESHOLD (7) so the review loop
    runs an improve round instead of silently accepting the duplicate."""
    monkeypatch.setattr(llm_service, "nvidia_key", "")
    monkeypatch.setattr(llm_service, "groq_key", "")
    monkeypatch.setattr(llm_service, "gemini_key", "")
    monkeypatch.setattr(llm_service, "hf_token", "")
    monkeypatch.setattr(llm_service, "provider", None)

    clean_score = llm_service.score_section(section_label="Summary", content=CLEAN_SUMMARY)
    assert clean_score >= 7

    dup_score = llm_service.score_section(section_label="Summary", content=DUPLICATED_SUMMARY)
    assert dup_score < 7


def test_score_section_overrides_a_high_llm_score_when_structurally_duplicated(monkeypatch):
    """VERBATIM regression for the measured failure: the LLM reviewer scored the duplicated
    Summary 8/10. Even when `_run_llm` itself returns a high score, the deterministic
    override must still cap it below threshold."""
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")
    monkeypatch.setattr(llm_service, "_run_llm", lambda *a, **kw: "8")

    score = llm_service.score_section(section_label="Summary", content=DUPLICATED_SUMMARY)
    assert score <= llm_service._STRUCTURAL_VIOLATION_SCORE_CAP

    # A clean summary must NOT be penalized — the override only fires on an actual violation.
    clean_score = llm_service.score_section(section_label="Summary", content=CLEAN_SUMMARY)
    assert clean_score == 8


def test_improve_section_names_the_structural_defect_in_its_prompt(monkeypatch):
    """The retry must be told WHY it failed, or it can reproduce the same defect a different
    way (e.g. moving the duplicated list into prose instead of removing it)."""
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "Rewritten clean summary."

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    llm_service.improve_section(
        section_label="Summary", content=DUPLICATED_SUMMARY, source="", score=3,
        title="Variables and Basic Syntax",
    )
    assert "STRUCTURAL DEFECT" in captured["user"]
    assert "heading" in captured["user"].lower()


def test_improve_section_does_not_mention_structural_defect_when_absent(monkeypatch):
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "Rewritten clean summary."

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    llm_service.improve_section(
        section_label="Summary", content=CLEAN_SUMMARY, source="", score=6,
        title="Variables and Basic Syntax",
    )
    assert "STRUCTURAL DEFECT" not in captured["user"]
