# Praxis924 — unit tests for the deterministic (zero-token) lesson validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
from types import SimpleNamespace

import pytest

from app.core import markdown_fences
from app.domains.curriculum.models.content import SectionType
from app.domains.curriculum.services.lesson_validators import MIN_SECTION_WORDS, run_validators

_SECTION_TYPES = [
    SectionType.main_explanation,
    SectionType.practical_explanation,
    SectionType.key_principles,
    SectionType.summary,
]


def _words(n: int, seed: str) -> str:
    return " ".join(f"{seed}{i}" for i in range(n))


def _section(section_type, content):
    return SimpleNamespace(section_type=section_type, content=content)


def _mcq(question="Which decorator registers a route?", options=None, answer="@app.get"):
    return SimpleNamespace(
        exercise_type="mcq",
        question=question,
        options=json.dumps(options if options is not None else ["@app.get", "@app.run", "@route"]),
        answer=answer,
    )


def _clean_lesson():
    """Four distinct, adequately-sized, structured sections + a valid MCQ."""
    sections = []
    for i, stype in enumerate(_SECTION_TYPES):
        body = _words(MIN_SECTION_WORDS + 20, f"s{i}w")
        if stype != SectionType.summary:
            body = f"### Heading {i}\n{body}\n\n- point one for section {i}\n- point two for section {i}\n"
        sections.append(_section(stype, body))
    return SimpleNamespace(sections=sections, exercises=[_mcq()])


def test_clean_lesson_produces_no_findings():
    assert run_validators(_clean_lesson()) == []


def test_duplicate_paragraph_across_sections_is_flagged():
    lesson = _clean_lesson()
    duplicated = (
        "This exact paragraph explains the concept in a fairly long and detailed way, "
        "long enough to clear the duplicate-detection threshold comfortably."
    )
    lesson.sections[0].content += f"\n\n{duplicated}"
    lesson.sections[1].content += f"\n\n{duplicated}"
    findings = run_validators(lesson)
    dup = [f for f in findings if f["validator"] == "duplicate_content" and f["severity"] == "error"]
    assert len(dup) == 1
    assert dup[0]["area"] == "duplication"


def test_mcq_answer_not_in_options_is_flagged():
    lesson = _clean_lesson()
    lesson.exercises = [_mcq(answer="not-an-option")]
    findings = run_validators(lesson)
    ex = [f for f in findings if f["validator"] == "exercise_answers"]
    assert len(ex) == 1
    assert ex[0]["severity"] == "error"
    assert ex[0]["area"] == "exercises"


def test_blank_answer_is_flagged():
    lesson = _clean_lesson()
    lesson.exercises = [SimpleNamespace(exercise_type="fill_blank", question="Fill it", options=None, answer="  ")]
    findings = run_validators(lesson)
    assert any(f["validator"] == "exercise_answers" for f in findings)


def test_missing_section_is_flagged_as_gap():
    lesson = _clean_lesson()
    lesson.sections = lesson.sections[:3]  # drop Summary
    findings = run_validators(lesson)
    gaps = [f for f in findings if f["validator"] == "markdown_structure" and f["area"] == "gap"]
    assert len(gaps) == 1
    assert "Summary" in gaps[0]["note"]


def test_wall_of_prose_is_flagged():
    lesson = _clean_lesson()
    # Long single-paragraph prose: no headings, no lists, no code fences.
    lesson.sections[0].content = _words(400, "prose") + "."
    findings = run_validators(lesson)
    assert any(
        f["validator"] == "markdown_structure" and f["area"] == "structure" for f in findings
    )


@pytest.mark.parametrize("text, broken", [
    ("1. Add:\n\n   ```csharp\n   using A;\n\n   class B {}\n   ```\n\nDone.", False),
    ("1. Add:\n\n   ```csharp\n   using A;\n\nclass B {}\n   ```\n\nDone.", True),   # left of its list item
    ("```python\nx = 1", True),
    ("```markdown\n# Title\n\n```python\nx = 1\n```\n```", True),                     # the whole section wrapped
    ("````markdown\n```python\nx = 1\n```\n````", False),                              # a sample, fenced properly
])
def test_broken_code_fences_are_found(text, broken):
    assert bool(markdown_fences.problems(text)) is broken


def test_only_a_wrapped_section_is_unwrapped():
    assert markdown_fences.unwrap("```markdown\n# T\n\n```python\nx = 1\n```\n```\n") == "# T\n\n```python\nx = 1\n```"
    for text in (None, "# T", "```markdown\n# A sample\n```\n\nText\n\n```python\nx = 1\n```"):
        assert markdown_fences.unwrap(text) == text


def test_too_thin_section_is_flagged():
    lesson = _clean_lesson()
    lesson.sections[3].content = "Tiny."
    findings = run_validators(lesson)
    thin = [f for f in findings if f["validator"] == "reading_time"]
    assert len(thin) == 1
    assert thin[0]["severity"] == "warning"
    assert thin[0]["area"] == "length"


@pytest.mark.parametrize("text, broken", [
    ("Validation comes first, so the route only sees **good data** and `int` values.", False),
    ("### Summary\nText.", True),
    ("You learned:\n\n- **Routes**: again", True),
    ("Steps:\n1. Install it", True),
    ("Run:\n```bash\npip install x\n```", True),
    (_words(121, "w"), True),
])
def test_a_summary_is_a_short_recap_not_a_second_list(text, broken):
    lesson = _clean_lesson()
    lesson.sections[3].content = text
    assert bool([f for f in run_validators(lesson) if f["validator"] == "summary"]) is broken
