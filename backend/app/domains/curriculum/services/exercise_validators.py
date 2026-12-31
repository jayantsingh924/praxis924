# Praxis924 — deterministic (zero-token) exercise validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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
import builtins
import keyword
import re

from app.domains.curriculum.models.content import ExerciseType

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
#
# DELIBERATELY NARROW, and it must stay that way: a lowercase module name followed
# by an Uppercase name. Attribute access is NOT a qualifier — `self.year` vs `year`
# and `self.parent_method()` vs `ChildClass.parent_method()` are exactly the
# distinctions an OOP lesson exists to teach, and collapsing them flagged a large
# batch of correct MCQs. That regression came from applying this to casefolded text,
# which erased the module-vs-class-vs-self distinction the pattern depends on; it is
# now applied BEFORE casefolding, and `_norm_equivalent` must keep that order.
_MODULE_QUALIFIER = re.compile(r"\b[a-z_][a-z0-9_]*\.(?=[A-Z])")

# 127.0.0.1 and localhost are the same host; an MCQ offering both as separate
# choices is ambiguous, not a test of anything.
_LOCALHOST = re.compile(r"\b(?:127\.0\.0\.1|localhost|0\.0\.0\.0)\b")

# A decorator glued to a def on ONE line is how the model renders a two-line
# snippet inside a single option string. That is a formatting artifact, not a
# syntax error, so it is normalized apart before parsing. The `(?<!async)` guard
# is load-bearing: without it the lookahead also matches the space INSIDE
# "async def", splitting the keyword pair and manufacturing a syntax error.
# `[^\S\n]+` (horizontal whitespace only) is load-bearing: with plain `\s+` this
# also matched the newline + indentation before a NESTED def, flattening a valid
# multi-line snippet to column 0 and manufacturing a SyntaxError. Every nested
# function in the variable-scope lessons was condemned that way.
_INLINE_DEF = re.compile(r"(?<=\S)(?<!async)[^\S\n]+(?=(?:async\s+)?def\s)")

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
    Strips module qualifiers and collapses equivalent localhost spellings.

    Order matters: the module-qualifier strip runs on ORIGINAL-case text, because
    it distinguishes a module (`uuid.`) from a class (`Car.`) and from attribute
    access (`self.`) purely by case. Casefolding first makes all three identical
    and silently turns this into "strip any dotted prefix"."""
    value = str(text or "")
    # In an import statement the dotted path IS the answer — `import abc.ABC` and
    # `import abc` are different statements (and the first is not even legal), so
    # the qualifier strip must not touch them.
    if not re.match(r"^\s*(?:import|from)\s", value):
        value = _MODULE_QUALIFIER.sub("", value)
    value = _LOCALHOST.sub("localhost", value)
    value = _norm_option(value)
    # Whitespace is insignificant in code (`x=1` == `x = 1`) but SIGNIFICANT in
    # literal output — an MCQ asking what a program prints may legitimately offer
    # 'Welcome - Alice' and 'Welcome -Alice' as distinct choices, which is exactly
    # the precision it is testing. Only collapse runs for prose-looking options.
    if re.search(r"[()\[\]{}=.:]", value):
        return re.sub(r"\s+", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _norm_question(text) -> str:
    """Normalization for near-duplicate question detection: drop punctuation and
    the filler words that differ between two phrasings of one question."""
    value = re.sub(r"[^\w\s]", " ", str(text or "").casefold())
    value = _QUESTION_FILLER.sub(" ", value)
    return re.sub(r"\s+", " ", value).strip()


_COMPOUND_HEADER = re.compile(
    r"^\s*(?:async\s+)?(?:class|def|if|elif|else|for|while|with|try|except|finally)\b"
)


def _split_header(line: str) -> tuple | None:
    """Split `class X: def f(): body` into (`class X:`, `def f(): body`).

    The header ends at the first colon OUTSIDE brackets and quotes — a naive
    search would stop at the colon in `def f(x: int):` or inside `{"a": 1}`.
    Returns None when the line is not a compound statement with a trailing body."""
    if not _COMPOUND_HEADER.match(line):
        return None
    depth, quote = 0, None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote and line[i - 1] != "\\":
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == ":" and depth == 0:
            head, body = line[: i + 1], line[i + 1:].strip()
            return (head.strip(), body) if body else None
    return None


def _explode_one_liner(text: str) -> str:
    """Re-indent a compound statement written on one line.

    `class Cat(Animal): def speak(self): return 'Meow!'` is not valid Python as
    written, but it is a rendering of a valid class, not a malformed one — the
    same formatting artifact already handled for `@decorator def f():`. Exploding
    it keeps genuinely broken bodies (`self.a = a self.b = b`, missing separator)
    flagged while letting correctly-written-but-inlined code through."""
    lines, indent, rest = [], 0, text.strip()
    while True:
        split = _split_header(rest)
        if not split:
            break
        head, rest = split
        lines.append("    " * indent + head)
        indent += 1
    if not lines:
        return text
    if rest:
        lines.append("    " * indent + rest)
    return "\n".join(lines)


def _parses_as_python(snippet: str) -> bool:
    """True when a code-ish option is plausibly valid Python.

    Bare decorators (`@app.get("/x")`) are accepted by appending a stub body —
    they are a normal way to write an option. A decorator followed by a `def` on
    the same line is split first. What remains and still fails to parse is a
    genuinely malformed snippet (e.g. `@app.get('/p/') return {'k': 'v'}`)."""
    raw = str(snippet or "").strip()
    text = _INLINE_DEF.sub("\n", raw)
    if not text:
        return True
    candidates = [raw, text] if raw != text else [text]
    # A bare signature — `def calculate_area(shape, *dimensions)` with no colon —
    # is the normal way to quote one in prose, and several MCQs ask the learner to
    # compare signatures. Complete it rather than calling it malformed.
    if re.match(r"^\s*(?:async\s+)?def\s+\w+\s*\(", raw) and not raw.rstrip().endswith(":"):
        candidates.append(f"{raw.rstrip()}:\n    pass")
    # One-line compound statements, re-indented. Computed from the RAW snippet:
    # `_INLINE_DEF` would already have moved the `def` in `class X: def f(): …`
    # onto its own line at column 0, destroying the nesting this reconstructs.
    exploded = "\n".join(_explode_one_liner(line) for line in raw.split("\n"))
    if exploded != raw:
        candidates.append(exploded)
        if exploded.rstrip().endswith(":"):
            candidates.append(f"{exploded}\n    pass")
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


# ══════════════════════════════════════════════════════════════════════════════
# Code-reference / answer-solution consistency (2026-08-17, found reviewing the
# first cognitive-angle diversity batch before publish — see project-plan.md)
# ══════════════════════════════════════════════════════════════════════════════
# Broader than `_looks_like_code`: a code OPTION is often a bare expression or a
# one-liner with no `return`/`def` at all (`x = 5`, `for num in range(5): ...`),
# and `_looks_like_code` requires one of a narrow keyword set. This only needs to
# answer "is there code here at all", not "is this a complete statement".
_CODE_HINT = re.compile(
    r"\b(?:def|for|while|if|elif|else|class|return|yield|import|print|break|"
    r"continue|lambda|with|try|except|finally|nonlocal|global|"
    r"console\.log|const|let|var|function|catch|throw)\b|[=!<>]=|->|:="
)


def _contains_code(text) -> bool:
    value = str(text or "")
    return bool(_CODE_HINT.search(value)) and bool(re.search(r"[(){}:=]", value))


# An OPTION that is itself a line of code: a call (`db.save(report)`), a decorator
# (`@app.get("/")`) or an assignment (`x = 5`), with an optional "A: " label. Anchored at the
# start so prose that only mentions a call ("The save() call is missing") does not count.
_CODE_LINE = re.compile(
    r"^\s*(?:[A-Za-z][:.)]\s+)?(?:@[A-Za-z_][\w.]*|(?:await\s+)?[A-Za-z_][\w.]*(?:\(|\s*=\s*\S))"
)


def _option_is_code(option) -> bool:
    value = str(option or "")
    return "`" in value or _contains_code(value) or bool(_CODE_LINE.match(value))


# "the following code snippet", "code below", "given code", etc. — the model is
# ABOUT to reference code it is supposed to show.
_CODE_REFERENCE_PHRASE = re.compile(
    r"\b(?:the\s+)?following\s+code|code\s+snippet|code\s+below|the\s+code\s+above|"
    r"given\s+code|provided\s+code|this\s+code",
    re.I,
)


def references_uncontained_code(item: dict) -> bool:
    """True when a question claims to show code ("In the following code snippet,
    what is wrong…") but no code actually appears anywhere in the item — neither
    the question text nor any option. Unanswerable as posed: the learner is asked
    about code they were never shown.

    Found reviewing real output: ~1/3 of a batch generated with the
    `spot_the_bug` / `compare_behavior` / `trace_execution` cognitive angles
    (`exercise_planner.COGNITIVE_ANGLES`) referenced "the following code" with no
    code anywhere — those angles ask the model to reason ABOUT a snippet without
    a hard requirement that the snippet be embedded, and the model sometimes
    complied with the question FORMAT while dropping the code itself. Checked
    against options too: "choose the correct snippet" style MCQs legitimately put
    the code IN the options, not the question stem, and that is not a defect."""
    question = str(item.get("question", "") or "")
    if not _CODE_REFERENCE_PHRASE.search(question):
        return False
    if "`" in question or "```" in question or _contains_code(question):
        return False
    options = item.get("options")
    if isinstance(options, list) and any(_option_is_code(o) for o in options):
        return False
    return True


# A decisive "nothing happens" conclusion in the solution's own reasoning. Narrow
# on purpose (one concrete contradiction shape, not general fact-checking of
# arbitrary code) — the same conservative philosophy as every other gate in this
# file: a false positive here burns a retry and can starve a slot.
_NOTHING_PRINTED_PHRASE = re.compile(
    r"nothing (?:is|will be|would be) printed|no output(?:\s+is\s+produced)?|"
    r"won'?t be printed|will not be printed|does(?:n'?t| not) print anything",
    re.I,
)
_NONE_LIKE_ANSWER = re.compile(r"^(?:none|nothing|no output|n/a|empty|blank)\b", re.I)


def has_answer_solution_contradiction(item: dict) -> str | None:
    """Deterministic cross-check: the stored `answer` must not contradict what
    the item's OWN `solution` explicitly concludes.

    Found reviewing real output: a `trace_execution` item's `solution` reasoned
    all the way to "the correct answer is that nothing is printed" (a `break`
    fired before the loop's `else` could run) while its `answer` field named an
    unrelated printed string — the graded correct choice disagreed with the
    item's own explanation AND the code's real behavior. Returns a short reason
    string when found, else None."""
    solution = str(item.get("solution", "") or "")
    answer = str(item.get("answer", "") or "").strip()
    if _NOTHING_PRINTED_PHRASE.search(solution) and answer and not _NONE_LIKE_ANSWER.match(answer):
        return "solution concludes nothing is printed but the stored answer is not a none/nothing option"
    return None


def validate_exercise_item(kind: str, item: dict, *, label: str = "") -> list:
    """Deterministic checks for ONE exercise. Returns finding dicts (possibly
    empty). Assumes `is_valid_exercise_item` already passed — this layer catches
    what answerability cannot see."""
    findings = []
    if not isinstance(item, dict) or kind != ExerciseType.mcq.value:
        return findings

    where = f" ({label})" if label else ""
    question = str(item.get("question", "") or "")[:100]

    if references_uncontained_code(item):
        findings.append(_finding(
            "exercise_code_reference", "error", "exercises",
            f"MCQ{where} references code ('the following code snippet', etc.) that is not "
            f"present anywhere in the question or its options: \"{question}\"",
        ))

    contradiction = has_answer_solution_contradiction(item)
    if contradiction:
        findings.append(_finding(
            "exercise_answer_consistency", "error", "exercises",
            f"MCQ{where} answer contradicts its own solution ({contradiction}): \"{question}\"",
        ))

    options = item.get("options")
    # 0. An MCQ with no options is unanswerable in the UI: the learner sees the question and
    #    zero choice buttons (exercise-item.tsx renders `ex.options ? shuffle(...) : []`).
    #    33 such rows shipped because every gate skipped None/short options — never again.
    if not isinstance(options, list) or len(options) < 2:
        n = len(options) if isinstance(options, list) else 0
        findings.append(_finding(
            "exercise_options", "error", "exercises",
            f"MCQ{where} has {n} option(s) — unanswerable in the UI (needs >= 2): \"{question}\"",
        ))
        return findings

    # 0b. The stored answer must be one of the options (the UI marks correct by comparing the
    #     picked option text to `answer`, trimmed + case-insensitive — same rule here).
    answer = str(item.get("answer", "") or "").strip().lower()
    if answer and not any(str(o).strip().lower() == answer for o in options):
        findings.append(_finding(
            "exercise_options", "error", "exercises",
            f"MCQ{where} answer is not one of its options — can never be answered correctly: \"{question}\"",
        ))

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

    # 3. The MARKED ANSWER must be parseable when it is code.
    #
    # Only the answer — NOT the distractors. A question like "which of these is the
    # correct way to define a function?" is *supposed* to offer `function def(x, y):`
    # as a wrong choice; malformed distractors are the pedagogy, not a defect.
    # Checking every option flagged ~10 sound syntax questions in Python Fundamentals
    # for doing exactly what they should. What is never acceptable is an answer that
    # is not valid code, because then the MCQ has no correct choice at all — which is
    # the defect this check was built for (`@app.get('/path/') return {'key': 'value'}`
    # shipped as a correct answer).
    answer = item.get("answer")
    if _looks_like_code(answer) and not _parses_as_python(answer):
        findings.append(_finding(
            "exercise_options", "error", "exercises",
            f"MCQ{where} has an answer that is not valid Python "
            f"({str(answer).strip()[:60]!r}): \"{question}\"",
        ))
    return findings


_CODE_SPAN = re.compile(r"`+([^`]+)`+")


def _code_spans(text) -> set:
    """Inline code literals in a question, normalized for whitespace only.

    These are the PAYLOAD of a code question — `5 % 2` and `5 // 2.0` differ in
    exactly the characters `_norm_question` strips as punctuation, leaving two
    questions whose surviving tokens are the identical boilerplate stem. Compared
    verbatim, they are unmistakably different questions."""
    return {re.sub(r"\s+", " ", s).strip() for s in _CODE_SPAN.findall(str(text or ""))}


def questions_are_duplicates(first: dict, second: dict) -> bool:
    """True when two exercises ask the same thing. Two independent signals:
    near-identical wording, OR the same answer for the same learning objective
    (which catches a genuine reword the text comparison misses — e.g. "which
    endpoint checks status?" vs "which path does the health check use?")."""
    # Different embedded code = different question, whatever the stem says. Checked
    # FIRST so it can veto both similarity signals: "what does `X` evaluate to?"
    # questions share a stem by design, and a whole lesson of them looks duplicated
    # to any text measure.
    code1, code2 = _code_spans(first.get("question")), _code_spans(second.get("question"))
    if code1 and code2 and code1 != code2:
        return False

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
    kept = against or []
    for other in kept:
        if questions_are_duplicates(item, other):
            return False
    if kind == ExerciseType.mcq.value and is_repetitive_answer_shape(item, kept):
        return False
    return True


# ══════════════════════════════════════════════════════════════════════════════
# Answer-shape diversity (2026-08-14 pilot finding)
# ══════════════════════════════════════════════════════════════════════════════
# Observed in the Strings and Text Manipulation pilot: 5 of 9 MCQs tested `.replace()`
# with a different string literal each time (`text.replace('Python', 'Java')`,
# `text.replace('www.python', 'docs.python')`, ...). `questions_are_duplicates` correctly
# treats these as DIFFERENT questions — the wording and literals genuinely differ — but a
# lesson asking the same method call five times is not five distinct checks of
# understanding, it is one check repeated with the details swapped. This is a distinct
# signal from "same question reworded" and needs its own check.

_STRING_OR_NUMBER_LITERAL = re.compile(r"'[^']*'|\"[^\"]*\"|(?<!\w)\d+(?!\w)")


def _looks_like_code_answer(text) -> bool:
    """True when an answer is a call/expression shape worth de-duplicating structurally
    (has both a dotted-or-bare call and at least one literal to blank out) — plain prose
    answers ('Option A', 'True') have no shape to collapse and must never be compared."""
    value = str(text or "")
    return bool(re.search(r"\w\s*\(", value)) and bool(_STRING_OR_NUMBER_LITERAL.search(value))


def answer_shape(text) -> str:
    """Collapses a code-shaped answer to its structural pattern by blanking string/number
    literals AND the receiver variable name — `text.replace('www.python', 'docs.python')`,
    `url.replace('a', 'b')`, and a bare `replace('c', 'd')` all collapse to the same
    `replace(_,_)` shape. The receiver is dropped deliberately: the VERBATIM pilot defect
    used a different receiver name (`text`, `url`, `website`, or none at all) for every one
    of five `.replace()` repeats — comparing shapes WITH the receiver would have missed all
    of them, since no two receivers matched."""
    value = _STRING_OR_NUMBER_LITERAL.sub("_", str(text or ""))
    value = re.sub(r"^\s*[A-Za-z_]\w*\.", "", value.strip())
    return re.sub(r"\s+", "", value)


def is_repetitive_answer_shape(item: dict, against: list, *, max_repeats: int = 2) -> bool:
    """True when `item`'s answer is the SAME structural operation (same method/call with
    only its literals changed) as `max_repeats` or more items already accepted for this
    lesson. Caps a lesson at testing one construct via this shape at most `max_repeats + 1`
    times — the first couple of variations are legitimate reinforcement; a 3rd, 4th, 5th
    repeat (observed: Strings and Text Manipulation, five near-identical `.replace()`
    questions) is padding, not additional coverage."""
    if not isinstance(item, dict):
        return False
    answer = item.get("answer")
    if not _looks_like_code_answer(answer):
        return False
    shape = answer_shape(answer)
    if not shape:
        return False
    count = sum(
        1 for kept in (against or [])
        if isinstance(kept, dict) and _looks_like_code_answer(kept.get("answer"))
        and answer_shape(kept.get("answer")) == shape
    )
    return count >= max_repeats


# ══════════════════════════════════════════════════════════════════════════════
# Hallucinated reference detection (2026-08-14 pilot finding; redesigned 2026-08-16)
# ══════════════════════════════════════════════════════════════════════════════
# Observed across all 3 pilot lessons: MCQs whose question or "correct" answer named a
# URL/domain/filename the lesson never actually mentioned — `docs.python`, `www.python`,
# `index.html`, `lexical_analysis.html` — none of which are real, none of which this
# lesson's content ever said. These are seed-grounded lessons (no research pack, no
# `_evidence_block()`), so the model was never told "never cite/name a source" at all;
# generate_exercises' anti-generic-question instruction was apparently read as license to
# invent a plausible-looking reference instead.
#
# ⚠️ v1 (2026-08-15) gated the `docs.<name>` shape on the QUESTION'S GRAMMATICAL CONTEXT
# ("visit", "official X documentation", "which website...") — and missed the very next
# regeneration round: "...specifically referencing how they relate to docs.python?" never
# matched any of those phrasings, so the exact same hallucination shipped to two exercises
# in a lesson otherwise reported clean. Context-gating is fragile because it enumerates
# PHRASINGS, and there are more of those than anyone will ever finish listing.
#
# v2 is TOKEN-FIRST instead: a citation-shaped token (`docs.python`, `www.python`,
# `index.html`, a bare `http://` URL) is suspicious regardless of the sentence around it,
# and is rejected whenever it is not grounded in `lesson_content` — UNLESS its first label
# is a known real code namespace (`os.path`, `sys.exit`, `datetime.date`, `self.x`), which is
# always allowed regardless of grounding. That allowlist is what keeps this from becoming the
# "broad dotted-token rejection" this module has always refused to do: `text.strip`,
# `user.profile`, `Order.customer` never match at all, because their first label is neither a
# known code namespace NOR a citation-flavored word — there is nothing to suspect in the
# first place. The ONLY tokens ever escalated to a groundedness check are (a) unambiguous
# URL/`www.`/known-file-extension shapes, or (b) a bare `<citation-word>.<name>` pair whose
# first label reads as an informational/web resource (`docs`, `wiki`, `guide`, `help`, …) —
# a shape essentially no real Python identifier or module coincidentally takes.
_KNOWN_FILE_EXTENSIONS = ("html", "htm", "pdf", "txt", "md", "json", "yaml", "yml", "csv", "rst")

_URL_TOKEN = re.compile(r"https?://\S+", re.I)
_WWW_TOKEN = re.compile(r"\bwww\.[\w.-]*\w\b", re.I)
_FILE_TOKEN = re.compile(r"\b[\w-]+\.(?:%s)\b" % "|".join(_KNOWN_FILE_EXTENSIONS), re.I)

# Words that describe an informational/web resource, never a real Python module or attribute
# name a lesson would legitimately reference bare. Deliberately a short, curated list, not a
# blanket "any word" — the whole point is that almost nothing real coincides with these.
_CITATION_FLAVORED_LABELS = frozenset({
    "docs", "doc", "documentation", "reference", "ref", "guide", "guides", "wiki",
    "help", "support", "blog", "forum", "tutorial", "tutorials", "resources", "resource",
    "manual", "handbook", "faq",
})

# Known real code namespaces — a bare `os.path`/`sys.exit`/`datetime.date`/`self.name` mention
# must NEVER be rejected just because it happens to be a two-label dotted token; these are
# legitimate references regardless of whether THIS lesson's content happens to repeat them.
_CODE_SAFE_FIRST_LABELS = frozenset({
    "os", "sys", "re", "json", "math", "random", "itertools", "functools", "collections",
    "pathlib", "subprocess", "threading", "socket", "string", "time", "datetime", "typing",
    "dataclasses", "enum", "abc", "io", "csv", "sqlite3", "urllib", "http", "logging", "uuid",
    "hashlib", "base64", "argparse", "shutil", "glob", "copy", "pickle", "unittest", "asyncio",
    "self", "cls",
})

# Any bare two-label dotted token — the shape a citation-flavored fake reference always takes
# (`docs.python`), and also the shape a real code namespace mention takes (`os.path`). Which
# one it is gets decided by the label sets above, never by this pattern alone. Used ONLY to
# scan a CANDIDATE exercise's own text for a suspicious token — never to extract "real"
# tokens from lesson_content (see `_MAXIMAL_DOTTED_CHAIN` below for why those must differ).
_DOTTED_TOKEN = re.compile(r"\b([a-zA-Z_][\w-]*)\.([a-zA-Z_][\w-]*)\b")

# The FULL run of dot-separated labels, not just the first two — used only when extracting
# what lesson_content ACTUALLY contains. `_DOTTED_TOKEN` alone would truncate "www.python.org"
# down to "www.python" as a side effect of matching (it only ever captures two labels), which
# then gets added to the grounding set and wrongly "grounds" a candidate answer of exactly
# `www.python` — the identical truncation bug fixed once already in `find_reference_defect`,
# reappearing here because this extraction step used the 2-label pattern too. `www.python` and
# `www.python.org` must stay two different tokens on BOTH sides of this check.
_MAXIMAL_DOTTED_CHAIN = re.compile(r"\b[a-zA-Z_][\w-]*(?:\.[a-zA-Z_][\w-]*)+\b")


def _reference_tokens(text: str) -> set:
    """Every URL/`www.`-domain/known-extension-file/dotted-chain token literally present in
    `text`, extracted with patterns that never truncate a longer real chain down to a shorter
    one — so a lesson that genuinely names `docs.python` (e.g. its own Main Explanation, or a
    3-label `docs.python.org`) grounds exactly that token, never a shorter prefix of it."""
    lowered = str(text or "").lower()
    tokens = set()
    for pattern in (_URL_TOKEN, _WWW_TOKEN, _FILE_TOKEN, _MAXIMAL_DOTTED_CHAIN):
        for m in pattern.finditer(lowered):
            tokens.add(m.group(0))
    return tokens


def _exercise_text(item: dict) -> str:
    """The COMPLETE exercise object as one string — question, options, answer, and solution.
    Checking only `answer` (the original v1 scope) missed the actual 2026-08-16 defect: both
    offending L2 items had a clean `answer` ('user_name') and the hallucinated reference sitting
    in the QUESTION instead. Every field a learner or a reviewer actually reads must be
    covered, not just the one the deterministic answerability gate happens to check."""
    if not isinstance(item, dict):
        return ""
    options = item.get("options")
    options_text = " ".join(str(o) for o in options) if isinstance(options, list) else str(options or "")
    return " ".join(str(item.get(f, "") or "") for f in ("question", "answer", "solution")) + " " + options_text


def find_reference_defect(item: dict, lesson_content: str = "") -> str | None:
    """Returns the offending token when `item` (question, options, answer, OR solution) names
    a URL, a `www.`/known-extension-file reference, or a bare citation-flavored dotted token
    (`docs.python`, `wiki.django`, …) that never appears anywhere in `lesson_content` — None
    when the item is clean or `lesson_content` is unavailable (fails open: no lesson_content
    means nothing to check against, not a rejection).

    TOKEN-FIRST, not context-gated (2026-08-16 redesign — see the module docstring above for
    why the earlier phrasing-gated version missed a real regeneration-round defect). A known
    code namespace (`os`, `sys`, `datetime`, `self`, …) as the first label is ALWAYS allowed,
    regardless of grounding — that is what keeps this from being a broad dotted-token ban.

    Membership is checked against the EXACT tokens extracted from `lesson_content`, not
    substring containment — plain `token in haystack` let `www.python` through as "grounded"
    merely because it is a text-prefix of the lesson's real `www.python.org`. `www.python` and
    `www.python.org` are different domains; one appearing does not ground the other."""
    if not isinstance(item, dict) or not str(lesson_content or "").strip():
        return None
    text = _exercise_text(item)
    real_tokens = _reference_tokens(lesson_content)
    for pattern in (_URL_TOKEN, _WWW_TOKEN, _FILE_TOKEN):
        for m in pattern.finditer(text):
            token = m.group(0)
            if token.lower() not in real_tokens:
                return token
    for m in _DOTTED_TOKEN.finditer(text):
        first = m.group(1).lower()
        if first in _CODE_SAFE_FIRST_LABELS or first not in _CITATION_FLAVORED_LABELS:
            continue
        token = m.group(0)
        if token.lower() not in real_tokens:
            return token
    return None


def is_referentially_clean(item: dict, lesson_content: str = "") -> bool:
    """Generation-time accept gate wrapping `find_reference_defect` (True = no defect)."""
    return find_reference_defect(item, lesson_content) is None
# Evidence anchoring (Phase 2 D4) — additive, deterministic, zero-token
# ══════════════════════════════════════════════════════════════════════════════
# Two checks, not one, and the reason matters.
#
# The design assumed token-overlap with the evidence would be enough. It is NOT: the
# observed baseline failure was "Which class is used to define typed request bodies?" ->
# `BaseModel`, and `BaseModel` appears in the evidence, so an overlap-only gate ADMITS the
# exact question it was written to reject. Measured before implementing, not after.
#
# So anchoring is a necessary condition, and a separate template check is what actually
# catches a recall question. Both are deterministic and reviewable; neither costs a token.
# The prompt has asked for this since before Phase 2 ("avoid questions like 'What is X?'")
# and been ignored, which is why this is a gate rather than more wording.

# Tokens that are SPECIFIC enough to count as an anchor: backticked code spans, decorators,
# dotted/underscored identifiers, and CamelCase names. Ordinary English words never qualify,
# so "which class is used" cannot anchor itself.
_ANCHOR_PATTERNS = (
    re.compile(r"`+([^`]+)`+"),                                    # `code spans`
    re.compile(r"@[A-Za-z_][\w.]*"),                               # @decorators
    re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*[._][A-Za-z0-9_]+\b"),    # a.b / a_b
    re.compile(r"\b[a-z]+[A-Z][A-Za-z0-9]*\b"),                    # camelCase
    re.compile(r"\b[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b"),            # CamelCase
)

# Multi-word CLI invocations, which none of the shape patterns above would catch.
_ANCHOR_COMMANDS = re.compile(
    r"\b(?:uv\s+(?:add|pip|run|sync)|pip\s+install|python\s+-m|uvicorn\s+\S+|"
    r"npm\s+(?:install|run)|docker\s+compose|alembic\s+\w+|git\s+\w+)", re.I,
)

# Question shapes that are pure identification: the answer is a name, and the question is
# answerable from the lesson TITLE without reading the lesson. This is the check that
# actually rejects the observed baseline question.
_RECALL_TEMPLATES = (
    re.compile(r"^\s*wh(?:at|ich)\s+(?:is|are)\s+(?:the\s+)?(?:purpose|role|meaning|"
               r"definition|use)\b", re.I),
    re.compile(r"^\s*wh(?:at|ich)\s+(?:is|are)\s+(?:a|an|the)?\s*[\w\s]{0,30}\?\s*$", re.I),
    re.compile(r"^\s*wh(?:at|ich)\s+(?:class|method|function|decorator|module|library|"
               r"keyword|type|object|component)\s+(?:is|are|do(?:es)?)\s+(?:used|use)\b", re.I),
    re.compile(r"^\s*wh(?:at|ich)\s+of\s+the\s+following\s+(?:is|are)\s+used\b", re.I),
    re.compile(r"^\s*what\s+does\s+\S+\s+stand\s+for\b", re.I),
)


def _anchor_tokens(text) -> set:
    """Specific tokens in `text` — the vocabulary that can anchor a question to evidence."""
    raw = str(text or "")
    found = set()
    for pattern in _ANCHOR_PATTERNS:
        for match in pattern.findall(raw):
            token = (match if isinstance(match, str) else match[0]).strip()
            if len(token) > 2:
                found.add(token)
    for match in _ANCHOR_COMMANDS.findall(raw):
        found.add(" ".join(match.split()).lower())
    return found


# Plain names in the lesson's own code (2026-12-20). `_anchor_tokens` only counts names
# with a dot, underscore or inner capital, so in simple code nothing the learner actually
# reads qualifies: a dictionary-comprehension lesson yielded only the syntax placeholders
# `key_expression`/`value_expression`, and "What does `squares = {x: x**2 ...}` print?",
# built on the lesson's own `squares`, was rejected (12 attempts across 4 slots). For the
# code pool only, a plain name now counts when it appears in CODE in the question or answer
# (a fenced block or a backtick span) AND in the lesson's code. Prose words never count, so
# "What does the continue statement do?" still cannot anchor itself.
_PLAIN_NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{3,}\b")
_CODE_STRINGS_AND_COMMENTS = re.compile(
    r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|#[^\n]*|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`'
)
_QUESTION_CODE = re.compile(r"```(?:\w+)?\n?(.*?)```|`([^`\n]+)`", re.S)
# Keywords and built-ins name the language, not the lesson's example. JavaScript/TypeScript
# words are listed by hand because they are not Python keywords.
_NOT_AN_EXAMPLE_NAME = frozenset(
    w.lower() for w in (
        *keyword.kwlist, *dir(builtins),
        "const", "function", "return", "console", "async", "await", "this", "null",
        "undefined", "typeof", "export", "import", "default", "class", "extends", "let",
        "var", "true", "false", "string", "number", "boolean", "void", "public", "private",
        "static", "interface", "type", "self", "main", "args", "kwargs",
    )
)


def _code_names(code, *, exclude: frozenset = frozenset()) -> set:
    """Plain names (4+ chars) used in `code`, without string/comment text, keywords,
    built-ins, or anything in `exclude` (the lesson title's own words)."""
    bare = _CODE_STRINGS_AND_COMMENTS.sub(" ", str(code or ""))
    return {
        name for name in _PLAIN_NAME.findall(bare)
        if name.lower() not in _NOT_AN_EXAMPLE_NAME and name.lower() not in exclude
    }


def _title_words(topic) -> frozenset:
    return frozenset(w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", str(topic or "")))


def _code_in(text) -> str:
    """Only the code in a question or answer: fenced blocks and backtick spans."""
    return "\n".join(a or b for a, b in _QUESTION_CODE.findall(str(text or "")))


# Fenced markdown code blocks — ```python ... ``` or bare ``` ... ``` — the ONLY thing
# `extract_lesson_code_blocks` pulls out of a lesson section; everything else (the
# surrounding prose) is discarded on purpose, see that function's docstring.
_FENCED_CODE_BLOCK = re.compile(r"```(?:\w+)?\n?(.*?)```", re.S)


def extract_lesson_code_blocks(lesson_content: str) -> str:
    """Fenced code blocks ONLY, extracted from the lesson's own worked examples —
    deliberately NOT the surrounding prose. Feeds the code-grounded anchor source
    below (2026-08-18, Phase A of the anchoring-relevance fix): a `predict_output`/
    `trace_execution`/`spot_the_bug` question is naturally ABOUT the lesson's own
    example code, not the research pack's prose, so it needs its OWN evidence pool
    to anchor against. Extracting only fenced code (not prose) is what keeps a
    plain keyword ('break', 'continue', 'for') from qualifying on its own — those
    words never match `_anchor_tokens`' patterns as bare English, only as part of
    a specific identifier shape (`even_numbers`, `num_list`) that genuinely
    appears in the example. This is still the SAME strict token-anchor mechanism
    as research evidence; only the SOURCE pool is different."""
    return "\n".join(_FENCED_CODE_BLOCK.findall(str(lesson_content or "")))


def validate_question_anchoring(item: dict, evidence: str, *, label: str = "",
                                topic: str = "", lesson_code_evidence: str = "") -> list:
    """Findings for ONE exercise, split into two INDEPENDENT checks with different
    preconditions:

    1. Recall-shape (`_RECALL_TEMPLATES`) — pure pattern-matching over the question text,
       needs no evidence at all, and runs REGARDLESS of whether `evidence` is present.
       ⚠️ Real bug, found 2026-08-16: this whole function used to return `[]` immediately
       whenever `evidence` was empty, which silently skipped the recall-shape check for
       EVERY seed-grounded lesson — 24 of 25 Learning Paths, since research packs are the
       exception not the rule. "Which function is used to read user input, as demonstrated
       in the lesson?" sailed straight through Basic Input and Output's generation with no
       gate applied at all. A title-answerable recall question is exactly as much a defect
       without retrieved evidence as with it.
    2. Evidence-token anchoring — genuinely CANNOT run without evidence to check against, so
       this half alone still returns early when there is NEITHER `evidence` NOR
       `lesson_code_evidence` to check against.

    `lesson_code_evidence` (2026-08-18, Phase A — anchoring-relevance fix): a SECOND,
    ADDITIVE anchor pool, distinct from `evidence`. Found reviewing Loop Control /
    Variable Scope after their research pack was corrected: a `predict_output` question
    tracing the lesson's OWN worked example legitimately shares no identifier with the
    research pack's prose about the same concept in the abstract — different concrete
    code, same idea — so 100% of attempts failed anchoring even against topically
    RELEVANT evidence. The caller passes this ONLY for cognitive angles whose evidence is
    intrinsically the lesson's own code (`exercise_planner.CODE_GROUNDED_ANGLES`) — this
    function has no opinion on angles, it just accepts a second pool when handed one.
    Deliberately NOT "lesson content" wholesale — see `extract_lesson_code_blocks`: only
    fenced code, so generic lesson vocabulary still cannot anchor anything on its own,
    exactly as before. A conceptual MCQ (no `lesson_code_evidence` passed) is completely
    unaffected — this is additive, not a loosening of the existing rule.

    `topic` should carry the lesson title + topic. Tokens already in it are **excluded** from
    counting as anchors, and that exclusion is what makes check 2 work. A question can name
    the marquee classes of its own subject ("...in FastAPI with Pydantic?" -> `BaseModel`) and
    still be pure recall: those tokens are in the lesson title, so the learner needs no
    evidence to produce them. Requiring an anchor the title does NOT already give is what
    separates "which class is used to define a request body" from "which decorator does the
    example use". Measured: template-matching alone was evaded on the first real run, because
    the model simply rephrased "is used to" as "must be inherited to" — a shape blacklist is a
    treadmill, whereas the information-content rule holds regardless of phrasing.
    """
    if not isinstance(item, dict):
        return []

    findings = []
    where = f" ({label})" if label else ""
    question = str(item.get("question", "") or "")
    answer = str(item.get("answer", "") or "")

    for template in _RECALL_TEMPLATES:
        if template.search(question):
            findings.append(_finding(
                "exercise_recall_shape", "error", "exercises",
                f"Generic identification question{where}: {question[:90]!r}. The answer is a "
                "name and the question is answerable from the lesson title alone. Ask what the "
                "lesson itself shows — a specific command, value, behaviour, or output.",
            ))
            break

    evidence_text = str(evidence or "")
    code_text = str(lesson_code_evidence or "")
    if not evidence_text.strip() and not code_text.strip():
        return findings

    free = _anchor_tokens(topic)
    # Two pools, checked together — a question anchored to EITHER the research evidence
    # OR the lesson's own worked example is anchored. Combined for the token-set diff so a
    # token appearing in one pool is not double-penalised by the other's absence.
    combined_text = "\n\n".join(s for s in (evidence_text, code_text) if s.strip())
    combined_tokens = _anchor_tokens(combined_text) - free
    item_tokens = _anchor_tokens(question + " " + answer) - free
    # Anchoring is tested by OCCURRENCE in the evidence, not by intersecting two extracted
    # token sets. The sets are extracted asymmetrically: a question writes `Item` in backticks
    # while the evidence shows it bare inside a code block, so set-intersection false-rejected
    # a perfectly well-anchored question. "Does this token appear in the evidence?" is both the
    # simpler test and the one that matches what anchoring actually means.
    low = combined_text.lower()
    anchored = any(tok in combined_text or tok.lower() in low for tok in item_tokens)
    if not anchored and code_text.strip():
        exclude = _title_words(topic)
        anchored = bool(_code_names(_code_in(question + "\n" + answer), exclude=exclude)
                        & _code_names(code_text, exclude=exclude))
    # If neither pool offers a token beyond the lesson's own vocabulary, there is nothing to
    # anchor to and the gate must not fire — same fail-open spirit as empty evidence.
    if combined_tokens and not anchored:
        source = ("the retrieved evidence or the lesson's own worked example" if code_text.strip()
                  else "the retrieved evidence")
        findings.append(_finding(
            "exercise_evidence_anchor", "error", "exercises",
            f"Question{where} is not anchored to {source}: {question[:90]!r} "
            "shares no specific token (identifier, decorator, command, code span) with it "
            "beyond the vocabulary the lesson title already supplies.",
        ))
    return findings


def evidence_anchor_candidates(evidence: str, *, topic: str = "", limit: int = 14,
                               lesson_code_evidence: str = "") -> list:
    """The concrete items a question could legitimately turn on, drawn from `evidence`
    PLUS `lesson_code_evidence` when the caller supplies it (code-grounded angles only —
    see `validate_question_anchoring`).

    This is the SAME extraction the gate checks against, exposed so the generation prompt can
    name the candidates instead of asking the model to invent them. Ordered longest-first, on
    the assumption that a longer token (`uv add "fastapi[standard]"`, `@app.put`) is a more
    specific thing to ask about than a short one.
    """
    free = _anchor_tokens(topic)
    combined = "\n\n".join(s for s in (str(evidence or ""), str(lesson_code_evidence or "")) if s.strip())
    tokens = _anchor_tokens(combined) - free
    # The plain names the gate also accepts from the lesson's code (see _code_names), so the
    # model is shown `squares`, not only syntax placeholders like `key_expression`.
    if str(lesson_code_evidence or "").strip():
        tokens |= _code_names(lesson_code_evidence, exclude=_title_words(topic))
    return sorted(tokens, key=lambda t: (-len(t), t))[:limit]


def is_anchored_exercise_item(item: dict, evidence: str, *, label: str = "",
                              topic: str = "", lesson_code_evidence: str = "") -> bool:
    """Generation-time accept gate for the anchoring layer. `evidence` empty no longer means
    an automatic True (2026-08-16 fix) — the recall-shape half of `validate_question_anchoring`
    applies regardless of evidence, so a seed-grounded slot CAN still fail this on a
    title-answerable recall question. Only the evidence-token-anchor half is skipped without
    evidence (or `lesson_code_evidence`), same as before. Note: same as the reference-defect
    gate, this remains a PREFERENCE across `_gen_one_valid_slot`'s retries, never a hard veto —
    an empty slot is still worse for a learner than a mediocre-but-valid recall question, so a
    base-valid fallback is kept if nothing manages to avoid recall shape either."""
    return not validate_question_anchoring(item, evidence, label=label, topic=topic,
                                           lesson_code_evidence=lesson_code_evidence)
