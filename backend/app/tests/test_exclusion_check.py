# Praxis924 — unit tests for the semantic exclusion checker (ADR 0013 clause 4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The cases here are the exact ones the Function Annotations golden sample produced. They pin
# the taught-vs-named distinction: a raw grep would fail all three; the checker must pass the
# two legitimate uses and flag only genuine teaching.

from app.domains.curriculum.services.exclusion_check import check_section, summarize


def _classes(hits):
    return {(h.term, h.classification) for h in hits}


def test_definitional_union_is_not_a_violation():
    # Union named to define Optional — in scope, must not be flagged.
    content = "`Optional[X]` is shorthand for `X | None` (or `Union[X, None]` in older syntax)."
    hits = check_section("main_explanation", content, ["Union"])
    assert ("Union", "DEFINITIONAL") in _classes(hits)
    assert summarize(hits)["passes"]


def test_boundary_declaration_is_not_a_violation():
    content = "> **Note:** `Optional` is the only `Union` form covered; general `Union[X, Y]` is excluded."
    hits = check_section("main_explanation", content, ["Union"])
    assert all(h.classification == "BOUNDARY_ACK" for h in hits)
    assert summarize(hits)["passes"]


def test_incidental_tool_mention_is_not_a_violation():
    content = "Annotations are declarative. Tools like type checkers (mypy, pyright) consume them."
    hits = check_section("main_explanation", content, ["mypy"])
    assert ("mypy", "INCIDENTAL") in _classes(hits)
    assert summarize(hits)["passes"]


def test_teaching_an_excluded_topic_IS_a_violation():
    # A worked subsection teaching mypy — the thing the exclusion exists to stop.
    content = (
        "### Tooling workflow\n"
        "1. Add annotations to your functions.\n"
        "2. Run `mypy yourfile.py` to catch type errors.\n"
        "3. Integrate mypy into CI so every commit is checked.\n"
    )
    hits = check_section("key_principles", content, ["mypy"])
    summary = summarize(hits)
    assert not summary["passes"]
    assert any(h.classification == "TEACHING" for h in summary["violations"])


def test_english_word_generic_does_not_match_the_Generic_type():
    # "generic utilities" is ordinary English, not typing.Generic — a case-insensitive
    # match flagged it once and would have failed clean lessons across the whole run.
    content = "- Writing generic utilities that handle arbitrary objects is common."
    hits = check_section("main_explanation", content, ["Generic"])
    assert hits == []
    assert summarize(hits)["passes"]


def test_capitalized_Generic_type_still_matches():
    content = "### Generic classes\nUse `Generic[T]` to parameterize a class."
    hits = check_section("main_explanation", content, ["Generic"])
    assert hits and any(h.classification == "TEACHING" for h in hits)


def test_parenthetical_eg_tool_mention_is_incidental_not_teaching():
    # "Run ..." is imperative, but the excluded tool is only an (e.g., ...) example.
    content = "> **Tip:** Run a static checker (e.g., `mypy`, pyright) in CI to catch errors."
    hits = check_section("key_principles", content, ["mypy"])
    assert ("mypy", "INCIDENTAL") in _classes(hits)
    assert summarize(hits)["passes"]


def test_no_exclusions_means_no_hits():
    hits = check_section("summary", "Anything at all, mypy Union TypeVar.", [])
    assert hits == []
    assert summarize(hits)["passes"]


def test_absent_term_produces_nothing():
    hits = check_section("summary", "A clean section about Optional and Any.", ["TypeVar", "Protocol"])
    assert hits == []
    assert summarize(hits)["passes"]
