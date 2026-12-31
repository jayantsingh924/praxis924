# Praxis924 — deterministic (zero-token) lesson validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Layer 1 of the independent lesson-quality review (see
# openspec/specs/lesson-quality-review): pure-Python checks that run against a
# lesson's persisted sections/exercises BEFORE any AI review call. No DB access,
# no LLM calls — callers pass a loaded lesson (or any duck-typed object with
# `.sections` and `.exercises`) and get back a plain list of finding dicts.
#
# Pluggable by design: each validator is a small callable appended to
# `VALIDATORS`; adding a 5th check never requires editing `run_validators`.

import json
import re
from typing import Protocol

from app.core.markdown_fences import problems as fence_problems
from app.domains.curriculum.services.content_generation import SECTION_PLAN, is_valid_exercise_item
from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, validate_exercise_item

# Reading-time sanity bounds (ReadingTimeValidator). A "section" here is one of
# the four SECTION_PLAN parts; bounds are deliberately loose — this flags only
# clearly-broken output (a one-liner or a runaway wall), not stylistic length.
MIN_SECTION_WORDS = 30
MAX_SECTION_WORDS = 2500
WORDS_PER_MINUTE = 200
MAX_LESSON_MINUTES = 40

# Duplicate detection thresholds: short fragments (headings, TL;DR labels)
# legitimately repeat, so only substantial blocks count.
_MIN_DUP_PARAGRAPH_CHARS = 80
_MIN_DUP_SENTENCE_CHARS = 60

# The Summary stands right under the Key Points on the Remember page. Before this rule, most of
# them printed the same list a second time.
MAX_SUMMARY_WORDS = 120


def summary_problems(content: str) -> list[str]:
    """Why this Summary is not a short recap in plain sentences. Empty when it is."""
    text = content or ""
    notes = [f"has a {what}" for what, pattern in (
        ("heading", r"^\s*#{1,6}\s"), ("list", r"^\s*(?:[-*+]|\d+[.)])\s"), ("code block", r"^\s*(?:```|~~~)"),
    ) if re.search(pattern, text, flags=re.MULTILINE)]
    if (words := len(text.split())) > MAX_SUMMARY_WORDS:
        notes.append(f"is {words} words long (at most {MAX_SUMMARY_WORDS})")
    return notes


def _finding(validator: str, severity: str, area: str, note: str) -> dict:
    """One validator finding. severity: "error" | "warning"; area is a stable
    slug ("duplication" | "exercises" | "gap" | "structure" | "length") used by
    the review layer to compute error/gap counts."""
    return {"validator": validator, "severity": severity, "area": area, "note": note}


def _section_label(section_type) -> str:
    value = getattr(section_type, "value", section_type)
    for stype, label, _instr in SECTION_PLAN:
        if stype.value == value:
            return label
    return str(value)


def _strip_code_blocks(text: str) -> str:
    return re.sub(r"```.*?```", " ", text or "", flags=re.DOTALL)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().casefold()


def _sections_of(lesson) -> list:
    """(label, content) for every non-empty section, in order."""
    out = []
    for s in getattr(lesson, "sections", []) or []:
        content = (getattr(s, "content", None) or "").strip()
        if content:
            out.append((_section_label(getattr(s, "section_type", "")), content))
    return out


class Validator(Protocol):
    name: str

    def __call__(self, lesson) -> list: ...


class DuplicateContentValidator:
    """Flags paragraphs duplicated verbatim across sections (error) and
    near-duplicate sentences — identical after whitespace/punctuation
    normalization — appearing in more than one section (warning)."""

    name = "duplicate_content"

    def __call__(self, lesson) -> list:
        findings = []
        seen_paragraphs: dict = {}   # normalized paragraph -> first section label
        seen_sentences: dict = {}    # normalized sentence -> first section label
        flagged_sentences = set()

        for label, content in _sections_of(lesson):
            prose = _strip_code_blocks(content)
            for para in prose.split("\n\n"):
                norm = _normalize(para)
                if len(norm) < _MIN_DUP_PARAGRAPH_CHARS:
                    continue
                first = seen_paragraphs.get(norm)
                if first and first != label:
                    findings.append(_finding(
                        self.name, "error", "duplication",
                        f"Paragraph in '{label}' repeats content from '{first}': "
                        f"\"{para.strip()[:120]}…\"",
                    ))
                else:
                    seen_paragraphs.setdefault(norm, label)

            for sentence in re.split(r"(?<=[.!?])\s+", prose):
                norm = re.sub(r"[^\w\s]", "", _normalize(sentence))
                if len(norm) < _MIN_DUP_SENTENCE_CHARS:
                    continue
                first = seen_sentences.get(norm)
                if first and first != label and norm not in flagged_sentences:
                    flagged_sentences.add(norm)
                    findings.append(_finding(
                        self.name, "warning", "duplication",
                        f"Sentence in '{label}' nearly duplicates one in '{first}': "
                        f"\"{sentence.strip()[:120]}…\"",
                    ))
                else:
                    seen_sentences.setdefault(norm, label)
        return findings


class ExerciseAnswerValidator:
    """Every exercise must be answerable: a non-blank answer, and for MCQs the
    answer must match one of its own options. Reuses `is_valid_exercise_item`
    (the same gate the generation pipeline applies before persisting)."""

    name = "exercise_answers"

    def __call__(self, lesson) -> list:
        findings = []
        for ex in getattr(lesson, "exercises", []) or []:
            kind = getattr(getattr(ex, "exercise_type", ""), "value", getattr(ex, "exercise_type", ""))
            options = getattr(ex, "options", None)
            if isinstance(options, str):
                try:
                    options = json.loads(options)
                except Exception:
                    options = None
            item = {
                "question": getattr(ex, "question", None),
                "answer": getattr(ex, "answer", None),
                "options": options,
            }
            if not is_valid_exercise_item(str(kind), item):
                question = (getattr(ex, "question", "") or "")[:120]
                findings.append(_finding(
                    self.name, "error", "exercises",
                    f"{kind} exercise is unanswerable (blank answer or answer not in options): \"{question}\"",
                ))
        return findings


class ExerciseQualityValidator:
    """Backlog B6 — defects `ExerciseAnswerValidator` cannot see, because an
    exercise can be perfectly *answerable* and still be broken: two identical
    options, two options that are one answer written two ways, options that are
    not parseable Python, or a question already asked earlier in the lesson."""

    name = "exercise_quality"

    def __call__(self, lesson) -> list:
        findings = []
        items = []
        for ex in getattr(lesson, "exercises", []) or []:
            kind = getattr(getattr(ex, "exercise_type", ""), "value", getattr(ex, "exercise_type", ""))
            options = getattr(ex, "options", None)
            if isinstance(options, str):
                try:
                    options = json.loads(options)
                except Exception:
                    options = None
            item = {
                "question": getattr(ex, "question", None),
                "answer": getattr(ex, "answer", None),
                "options": options,
                "objective": getattr(ex, "objective", None),
            }
            findings.extend(
                validate_exercise_item(str(kind), item, label=getattr(ex, "slot_key", "") or "")
            )
            items.append(item)
        findings.extend(find_duplicate_questions(items))
        return findings


class MarkdownStructureValidator:
    """All four SECTION_PLAN sections must exist with non-empty content (gap),
    and long sections must be scannable — sub-headings, lists, or code fences,
    per the formatting guide used by `llm_service.generate_section` (warning).
    A broken code fence is an error: the learner sees code as running text."""

    name = "markdown_structure"

    # Prose longer than this with zero structure reads as a "wall of text".
    _WALL_OF_PROSE_CHARS = 800

    def __call__(self, lesson) -> list:
        findings = []
        present = {label for label, _content in _sections_of(lesson)}
        for _stype, label, _instr in SECTION_PLAN:
            if label not in present:
                findings.append(_finding(
                    self.name, "error", "gap",
                    f"Section '{label}' is missing or empty.",
                ))

        for label, content in _sections_of(lesson):
            findings.extend(
                _finding(self.name, "error", "structure", f"Section '{label}': {note}.") for note in fence_problems(content)
            )
            if len(content) < self._WALL_OF_PROSE_CHARS:
                continue
            has_heading = bool(re.search(r"^#{1,6}\s+\S", content, flags=re.MULTILINE))
            has_list = bool(re.search(r"^\s*(?:[-*+]\s+|\d+\.\s+)\S", content, flags=re.MULTILINE))
            has_code = "```" in content
            if not (has_heading or has_list or has_code):
                findings.append(_finding(
                    self.name, "warning", "structure",
                    f"Section '{label}' is a wall of prose — no sub-headings, lists, or code blocks.",
                ))
        return findings


class ReadingTimeValidator:
    """Sanity bounds on length: a section far too thin to teach anything, one
    far too long to read, or a whole lesson beyond a reasonable sitting."""

    name = "reading_time"

    def __call__(self, lesson) -> list:
        findings = []
        total_words = 0
        for label, content in _sections_of(lesson):
            words = len(_strip_code_blocks(content).split())
            total_words += words
            if words < MIN_SECTION_WORDS:
                findings.append(_finding(
                    self.name, "warning", "length",
                    f"Section '{label}' is only {words} words — likely too thin.",
                ))
            elif words > MAX_SECTION_WORDS:
                findings.append(_finding(
                    self.name, "warning", "length",
                    f"Section '{label}' is {words} words — beyond the {MAX_SECTION_WORDS}-word sanity bound.",
                ))
        minutes = total_words / WORDS_PER_MINUTE
        if minutes > MAX_LESSON_MINUTES:
            findings.append(_finding(
                self.name, "warning", "length",
                f"Whole lesson is ~{minutes:.0f} min of reading (> {MAX_LESSON_MINUTES} min).",
            ))
        return findings


class SummaryValidator:
    """The Summary connects the lesson's ideas; the Key Points above it already list them."""

    name = "summary"

    def __call__(self, lesson) -> list:
        label = _section_label("summary")
        return [_finding(self.name, "warning", "duplication", f"Section '{label}' {note}.")
                for name, content in _sections_of(lesson) if name == label for note in summary_problems(content)]


# Appending here is the ONLY change needed to add a new check.
VALIDATORS: list = [
    DuplicateContentValidator(),
    ExerciseAnswerValidator(),
    ExerciseQualityValidator(),
    MarkdownStructureValidator(),
    ReadingTimeValidator(),
    SummaryValidator(),
]


def run_validators(lesson) -> list:
    """Run every registered validator against a loaded lesson. Zero LLM calls,
    zero DB access. Returns a flat list of finding dicts (possibly empty)."""
    findings = []
    for validator in VALIDATORS:
        findings.extend(validator(lesson))
    return findings
