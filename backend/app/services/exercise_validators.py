# Praxis924 — deterministic (zero-token) exercise validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Backlog B6. `is_valid_exercise_item` (content_generation) answers only "can this
# be answered at all?" — a non-blank answer that matches an option. That gate
# passes plenty of broken MCQs: two byte-identical options, four options that are
# all invalid Python, or two options that are the same answer written two ways
# (so the learner has no single correct choice). Those are NOT LLM problems and
# must not be paid for with LLM calls — they are 100% machine-detectable.
#
# Two call sites, one module:
#   1. generation  — `is_clean_exercise_item` gates a freshly generated item, so a
#      dirty item is rejected and the slot RETRIES (see `_gen_one_valid_slot`).
#   2. review      — `ExerciseQualityValidator` (lesson_validators) reports the
#      same findings against already-persisted lessons.
#
# Every check is conservative by design: a false positive here burns real LLM
# retries and can starve a slot to empty, which is worse than the flaw it catches.

import ast
import re

from app.models.content import ExerciseType

# Word-set (Jaccard) overlap above which two questions are the same question
# reworded. Deliberately measured on TOKENS, not characters: character similarity
# rates "which decorator handles GET requests?" and "…handles DELETE requests?" at
# ~0.89 because only one short word differs — but that word is the entire point of
# the question. Token overlap scores that pair 0.6 and leaves it alone.
#
# 0.8 is a high-precision setting: it catches near-verbatim rewordings only. Looser
# rewordings are caught by the independent same-answer signal below, so this
# threshold never has to be lowered into false-positive territory.
QUESTION_SIMILARITY_THRESHOLD = 0.8

# Filler that varies between rewordings of one question and carries no meaning.
_QUESTION_FILLER = re.compile(
    r"\b(in|for|your|the|a|an|of|to|is|are|would|you|use|used|using|which|what|"
    r"following|correct|correctly|fastapi|application|app)\b"
)

# Module qualifiers differ by import style (`from uuid import UUID` vs `import uuid`),
# so `UUID` and `uuid.UUID` are the SAME answer — an MCQ offering both has two
# correct options. Only stripped for equivalence testing, never for display.
_MODULE_QUALIFIER = re.compile(r"\b[a-z_][a-z0-9_]*\.(?=[A-Za-z_])")

# 127.0.0.1 and localhost are the same host; an MCQ offering both as separate
# choices is ambiguous, not a test of anything.
_LOCALHOST = re.compile(r"\b(?:127\.0\.0\.1|localhost|0\.0\.0\.0)\b")

# A decorator glued to a def on ONE line is how the model renders a two-line
# snippet inside a single option string. That is a formatting artifact, not a
# syntax error, so it is normalized apart before parsing. The `(?<!async)` guard
# is load-bearing: without it the lookahead also matches the space INSIDE
# "async def", splitting the keyword pair and manufacturing a syntax error.
_INLINE_DEF = re.compile(r"(?<=\S)(?<!async)\s+(?=(?:async\s+)?def\s)")

# Only snippets that TRY to be a complete statement are syntax-checked. A bare
# `@app.get()` is a legitimate option even though it is not standalone Python.
_STATEMENT_KEYWORD = re.compile(r"(?:^|\s)(?:return|def|async\s+def|yield|raise|import)\b")


def _finding(validator: str, severity: str, area: str, note: str) -> dict:
    """Matches `lesson_validators._finding` so both layers emit one finding shape."""
    return {"validator": validator, "severity": severity, "area": area, "note": note}


def _norm_option(text) -> str:
    """Display-preserving normalization: case, whitespace, and quote style only."""
    return re.sub(r"\s+", " ", str(text or "")).strip().strip("`").replace("'", '"').casefold()


def _norm_equivalent(text) -> str:
    """Aggressive normalization for 'are these two options the same answer?'.
    Strips module qualifiers and collapses equivalent localhost spellings."""
    value = _norm_option(text)
    value = _LOCALHOST.sub("localhost", value)
    value = _MODULE_QUALIFIER.sub("", value)
    return re.sub(r"\s+", "", value)


def _norm_question(text) -> str:
    """Normalization for near-duplicate question detection: drop punctuation and
    the filler words that differ between two phrasings of one question."""
    value = re.sub(r"[^\w\s]", " ", str(text or "").casefold())
    value = _QUESTION_FILLER.sub(" ", value)
    return re.sub(r"\s+", " ", value).strip()


def _parses_as_python(snippet: str) -> bool:
    """True when a code-ish option is plausibly valid Python.

    Bare decorators (`@app.get("/x")`) are accepted by appending a stub body —
    they are a normal way to write an option. A decorator followed by a `def` on
    the same line is split first. What remains and still fails to parse is a
    genuinely malformed snippet (e.g. `@app.get('/p/') return {'k': 'v'}`)."""
    text = _INLINE_DEF.sub("\n", str(snippet or "").strip())
    if not text:
        return True
    candidates = [text]
    # A block header with no body (`async def read_item(x: int):`) is how a
    # signature is quoted as an option — complete it before parsing.
    if text.rstrip().endswith(":"):
        candidates.append(f"{text}\n    pass")
    # A decorator with no function under it: give it one before parsing.
    if text.lstrip().startswith("@"):
        candidates.append(f"{text}\ndef _praxis_stub():\n    pass")
    for candidate in candidates:
        try:
            ast.parse(candidate)
            return True
        except SyntaxError:
            continue
        except Exception:
            # Anything ast raises that is not a SyntaxError (e.g. a recursion or
            # value error on pathological input) is not evidence of bad content.
            return True
    return False


def _looks_like_code(text: str) -> bool:
    value = str(text or "")
    return bool(_STATEMENT_KEYWORD.search(value)) and bool(re.search(r"[(){}\[\]@=]", value))


def validate_exercise_item(kind: str, item: dict, *, label: str = "") -> list:
    """Deterministic checks for ONE exercise. Returns finding dicts (possibly
    empty). Assumes `is_valid_exercise_item` already passed — this layer catches
    what answerability cannot see."""
    findings = []
    if not isinstance(item, dict) or kind != ExerciseType.mcq.value:
        return findings

    options = item.get("options")
    if not isinstance(options, list):
        return findings

    where = f" ({label})" if label else ""
    question = str(item.get("question", "") or "")[:100]

    # 1. Byte-identical options — the learner literally sees the same choice twice.
    seen: dict = {}
    for option in options:
        key = _norm_option(option)
        if not key:
            continue
        if key in seen:
            findings.append(_finding(
                "exercise_options", "error", "exercises",
                f"MCQ{where} lists the same option twice ({str(option).strip()[:60]!r}): \"{question}\"",
            ))
        seen.setdefault(key, option)

    # 2. Distinct spellings of ONE answer — two correct choices, no right answer.
    equivalent: dict = {}
    for option in options:
        key = _norm_equivalent(option)
        if not key:
            continue
        first = equivalent.get(key)
        if first is not None and _norm_option(first) != _norm_option(option):
            findings.append(_finding(
                "exercise_options", "error", "exercises",
                f"MCQ{where} has two options that are the same answer written differently "
                f"({str(first).strip()[:40]!r} / {str(option).strip()[:40]!r}) — "
                f"there is no single correct choice: \"{question}\"",
            ))
        equivalent.setdefault(key, option)

    # 3. Options that try to be code but are not parseable Python.
    broken = [o for o in options if _looks_like_code(o) and not _parses_as_python(o)]
    if broken:
        findings.append(_finding(
            "exercise_options", "error", "exercises",
            f"MCQ{where} has {len(broken)} option(s) that are not valid Python "
            f"({str(broken[0]).strip()[:60]!r}): \"{question}\"",
        ))
    return findings


def questions_are_duplicates(first: dict, second: dict) -> bool:
    """True when two exercises ask the same thing. Two independent signals:
    near-identical wording, OR the same answer for the same learning objective
    (which catches a genuine reword the text comparison misses — e.g. "which
    endpoint checks status?" vs "which path does the health check use?")."""
    q1, q2 = _norm_question(first.get("question")), _norm_question(second.get("question"))
    if q1 and q2:
        if q1 == q2:
            return True
        t1, t2 = set(q1.split()), set(q2.split())
        union = t1 | t2
        if union and len(t1 & t2) / len(union) >= QUESTION_SIMILARITY_THRESHOLD:
            return True

    a1, a2 = _norm_option(first.get("answer")), _norm_option(second.get("answer"))
    o1, o2 = _norm_question(first.get("objective")), _norm_question(second.get("objective"))
    return bool(a1 and a1 == a2 and o1 and o1 == o2)


def find_duplicate_questions(items: list) -> list:
    """Pairwise duplicate scan across one lesson's exercises."""
    findings = []
    for i, item in enumerate(items):
        for earlier in items[:i]:
            if questions_are_duplicates(item, earlier):
                findings.append(_finding(
                    "exercise_duplicates", "error", "exercises",
                    f"Exercise asks the same thing as an earlier one: "
                    f"\"{str(item.get('question', ''))[:100]}\" duplicates "
                    f"\"{str(earlier.get('question', ''))[:100]}\"",
                ))
                break
    return findings


def is_clean_exercise_item(kind: str, item: dict, *, against: list | None = None) -> bool:
    """Generation-time accept gate: True when an item has no deterministic defect
    and duplicates nothing already kept for this lesson. `against` is the list of
    accepted items so far (dicts with question/answer/objective)."""
    if validate_exercise_item(kind, item):
        return False
    for kept in against or []:
        if questions_are_duplicates(item, kept):
            return False
    return True
