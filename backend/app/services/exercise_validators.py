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


def validate_exercise_item(kind: str, item: dict, *, label: str = "") -> list:
    """Deterministic checks for ONE exercise. Returns finding dicts (possibly
    empty). Assumes `is_valid_exercise_item` already passed — this layer catches
    what answerability cannot see."""
    findings = []
    if not isinstance(item, dict) or kind != ExerciseType.mcq.value:
        return findings

    where = f" ({label})" if label else ""
    question = str(item.get("question", "") or "")[:100]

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
    for kept in against or []:
        if questions_are_duplicates(item, kept):
            return False
    return True


# ══════════════════════════════════════════════════════════════════════════════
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


def validate_question_anchoring(item: dict, evidence: str, *, label: str = "",
                                topic: str = "") -> list:
    """Findings for ONE exercise against the evidence that grounded it.

    Returns `[]` when `evidence` is empty — a seed-grounded slot has nothing to anchor to,
    so the check simply does not apply and existing behaviour is untouched.

    `topic` should carry the lesson title + topic. Tokens already in it are **excluded** from
    counting as anchors, and that exclusion is what makes this gate work. A question can name
    the marquee classes of its own subject ("...in FastAPI with Pydantic?" -> `BaseModel`) and
    still be pure recall: those tokens are in the lesson title, so the learner needs no
    evidence to produce them. Requiring an anchor the title does NOT already give is what
    separates "which class is used to define a request body" from "which decorator does the
    example use". Measured: template-matching alone was evaded on the first real run, because
    the model simply rephrased "is used to" as "must be inherited to" — a shape blacklist is a
    treadmill, whereas the information-content rule holds regardless of phrasing.
    """
    if not isinstance(item, dict) or not str(evidence or "").strip():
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
                "evidence actually shows — a command, decorator, parameter, or behaviour.",
            ))
            break

    free = _anchor_tokens(topic)
    evidence_text = str(evidence)
    evidence_tokens = _anchor_tokens(evidence) - free
    item_tokens = _anchor_tokens(question + " " + answer) - free
    # Anchoring is tested by OCCURRENCE in the evidence, not by intersecting two extracted
    # token sets. The sets are extracted asymmetrically: a question writes `Item` in backticks
    # while the evidence shows it bare inside a code block, so set-intersection false-rejected
    # a perfectly well-anchored question. "Does this token appear in the evidence?" is both the
    # simpler test and the one that matches what anchoring actually means.
    low = evidence_text.lower()
    anchored = any(tok in evidence_text or tok.lower() in low for tok in item_tokens)
    # If the evidence itself offers no token beyond the lesson's own vocabulary, there is
    # nothing to anchor to and the gate must not fire — same fail-open spirit as empty evidence.
    if evidence_tokens and not anchored:
        findings.append(_finding(
            "exercise_evidence_anchor", "error", "exercises",
            f"Question{where} is not anchored to the retrieved evidence: {question[:90]!r} "
            "shares no specific token (identifier, decorator, command, code span) with it "
            "beyond the vocabulary the lesson title already supplies.",
        ))
    return findings


def evidence_anchor_candidates(evidence: str, *, topic: str = "", limit: int = 14) -> list:
    """The concrete items in `evidence` a question could legitimately turn on.

    This is the SAME extraction the gate checks against, exposed so the generation prompt can
    name the candidates instead of asking the model to invent them. Ordered longest-first, on
    the assumption that a longer token (`uv add "fastapi[standard]"`, `@app.put`) is a more
    specific thing to ask about than a short one.
    """
    free = _anchor_tokens(topic)
    tokens = _anchor_tokens(evidence) - free
    return sorted(tokens, key=lambda t: (-len(t), t))[:limit]


def is_anchored_exercise_item(item: dict, evidence: str, *, label: str = "",
                              topic: str = "") -> bool:
    """Generation-time accept gate for the anchoring layer. True when `evidence` is empty,
    so a seed-grounded slot is never rejected by a check that cannot apply to it."""
    return not validate_question_anchoring(item, evidence, label=label, topic=topic)
