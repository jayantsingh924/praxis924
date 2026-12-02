# Praxis924 — unit tests for content-pool (de)serialization helpers (no DB needed).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from app.domains.curriculum.services.pool_service import parse_lesson_markdown, parse_quiz_yaml, _strip_leading_heading


def test_strip_leading_heading():
    assert _strip_leading_heading("## Heading\n\nbody text") == "body text"
    assert _strip_leading_heading("no heading here") == "no heading here"
    assert _strip_leading_heading("") == ""


def test_parse_lesson_markdown_canonical():
    md = (
        "---\n"
        "title: Decorators\n"
        "technology: Python\n"
        "framework: Python Core\n"
        "level: advanced\n"
        "order: 15\n"
        "---\n\n"
        "# Decorators\n\n"
        "## Main Explanation\n\nWraps functions.\n\n"
        "## Summary\n\nDone.\n"
    )
    fm, sections = parse_lesson_markdown(md)
    assert fm["title"] == "Decorators"
    assert fm["level"] == "advanced"
    assert fm["order"] == 15
    assert "Wraps functions." in sections["main_explanation"]
    assert sections["summary"].strip() == "Done."


def test_parse_lesson_unknown_heading_folds_into_main():
    md = (
        "---\ntitle: X\n---\n"
        "# X\n\n## Concept\n\nA.\n\n## Random Heading\n\nB.\n"
    )
    _, sections = parse_lesson_markdown(md)
    # "Concept" is aliased to main_explanation; the unknown heading is folded in too.
    assert "A." in sections["main_explanation"]
    assert "Random Heading" in sections["main_explanation"]
    assert "B." in sections["main_explanation"]


def test_parse_quiz_yaml():
    y = (
        "topic: T\nlevel: basic\nexercises:\n"
        "  - type: mcq\n    question: \"Q?\"\n    options: [\"a\", \"b\"]\n"
        "    answer: \"a\"\n    solution: \"because\"\n"
    )
    ex = parse_quiz_yaml(y)
    assert len(ex) == 1
    assert ex[0]["type"] == "mcq"
    assert ex[0]["options"] == ["a", "b"]
    assert ex[0]["answer"] == "a"


def test_parse_quiz_yaml_empty():
    assert parse_quiz_yaml("topic: T\nlevel: basic\n") == []
