# Praxis924 — semantic exclusion checker for generated lesson sections.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# ADR 0013 clause 4: a lesson's exclusions bind its sections, and enforcement is SEMANTIC,
# not lexical. A raw keyword grep over-reports — it flags a tool named once in passing, and
# it flags `Union` in a lesson that must say `Union[X, None]` to define `Optional`. This
# module classifies each occurrence by its surrounding context so a reviewer sees only the
# occurrences that plausibly TEACH an excluded topic, not every string match.
#
# It is an assist, not an oracle. TEACHING hits are surfaced for human judgement; the other
# classes are reported as notes. It never blocks generation.

from __future__ import annotations

import re
from dataclasses import dataclass


# Lines that acknowledge a boundary rather than teach — the model naming the excluded topic
# to say it is out of scope. These are compliant, not violations.
_BOUNDARY_MARKERS = (
    "excluded", "not covered", "beyond this", "beyond the scope", "out of scope",
    "reserved for", "later lesson", "another lesson", "is the only", "not covered here",
    "won't cover", "will not cover", "outside the scope",
)

# Phrasings that introduce a term as an incidental example rather than a subject of instruction.
_INCIDENTAL_MARKERS = (
    "such as", "like ", "e.g.", "for example", "tools like", "checkers (", "including",
    "among others", "etc.",
)

# Signals a term IS the subject being taught: a heading about it, a fenced example of it, or
# imperative instruction to use it.
_TEACHING_MARKERS = (
    "###", "```", "step ", "run ", "install", "how to", "let's", "we will", "you can use",
    "to use", "workflow",
)


@dataclass
class ExclusionHit:
    term: str
    section_type: str
    line_no: int
    line: str
    classification: str  # TEACHING | INCIDENTAL | DEFINITIONAL | BOUNDARY_ACK

    @property
    def is_violation(self) -> bool:
        return self.classification == "TEACHING"


def _named_incidentally(term: str, line: str) -> bool:
    """True when the term is offered as an example rather than instructed: inside
    parentheses, or right after an 'e.g.'/'such as'/'like' lead-in. This must win over
    teaching markers — 'Run a static checker (e.g., mypy)' teaches *static checking*, and
    only names mypy in passing, so the mypy exclusion is not violated."""
    low = line.lower()
    m = re.search(rf"\(([^)]*\b{re.escape(term.lower())}\b[^)]*)\)", low)
    if m:
        return True
    idx = low.find(term.lower())
    if idx > 0:
        lead = low[max(0, idx - 24):idx]
        if any(mark in lead for mark in ("e.g.", "such as", "like ", "including", "for example")):
            return True
    return False


def _classify(term: str, line: str, occurrences_in_section: int) -> str:
    low = line.lower()
    if any(m in low for m in _BOUNDARY_MARKERS):
        return "BOUNDARY_ACK"
    # `Optional[X]` is `Union[X, None]` — naming Union to define an in-scope concept.
    if term.lower() == "union" and ("optional" in low or "none" in low):
        return "DEFINITIONAL"
    # A parenthetical / 'e.g.' mention is incidental even if the sentence is imperative.
    if _named_incidentally(term, line):
        return "INCIDENTAL"
    if any(m in low for m in _TEACHING_MARKERS):
        return "TEACHING"
    if any(m in low for m in _INCIDENTAL_MARKERS):
        return "INCIDENTAL"
    # A term the section returns to repeatedly is being taught even without a heading;
    # a lone mention with no teaching marker is incidental.
    return "TEACHING" if occurrences_in_section >= 3 else "INCIDENTAL"


def check_section(section_type: str, content: str, exclusions: list[str]) -> list[ExclusionHit]:
    """Classify every occurrence of every excluded term in one section's Markdown."""
    hits: list[ExclusionHit] = []
    lines = (content or "").splitlines()
    for raw_term in exclusions or []:
        # Match on the first token of a multi-word exclusion phrase ("mypy and other static
        # type checkers" -> "mypy"); the phrase is the human-readable directive, the token is
        # what actually appears in prose.
        token = re.split(r"[ (]", raw_term.strip())[0]
        if not token:
            continue
        # A token containing an uppercase letter is a type identifier (Generic, Protocol,
        # TypedDict, Union, TypeVar) and MUST match case-sensitively — otherwise `Generic`
        # flags the ordinary English word "generic", and `Union` flags "union". An all-lower
        # token (mypy) is a distinctive tool name and matches case-insensitively.
        flags = 0 if any(c.isupper() for c in token) else re.IGNORECASE
        pat = re.compile(rf"\b{re.escape(token)}\b", flags)
        total = sum(1 for ln in lines if pat.search(ln))
        for i, ln in enumerate(lines, 1):
            if pat.search(ln):
                hits.append(ExclusionHit(
                    term=token, section_type=section_type, line_no=i, line=ln.strip(),
                    classification=_classify(token, ln, total),
                ))
    return hits


def summarize(hits: list[ExclusionHit]) -> dict:
    """Roll hits up into a pass/flag verdict. Passes when nothing is classified TEACHING."""
    violations = [h for h in hits if h.is_violation]
    by_class: dict[str, int] = {}
    for h in hits:
        by_class[h.classification] = by_class.get(h.classification, 0) + 1
    return {
        "passes": not violations,
        "violations": violations,
        "counts": by_class,
        "total_hits": len(hits),
    }
