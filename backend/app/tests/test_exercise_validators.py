# Praxis924 — unit tests for the deterministic (zero-token) exercise validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Every "broken" fixture below is a VERBATIM defect from the FastAPI Path 1 batch
# review (docs/curriculum/generator-improvements-backlog.md, B5/B6). These are
# regression tests for content that actually shipped, not invented edge cases.
#
# The false-positive tests matter as much as the detection tests: this gate runs
# inside generation, so a spurious rejection burns real LLM retries and can starve
# a slot to empty — a worse outcome than the flaw being caught.

from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, is_anchored_exercise_item, is_clean_exercise_item, questions_are_duplicates, validate_exercise_item, validate_question_anchoring

MCQ = "mcq"


def _item(question="Which decorator registers a GET route?", options=None,
          answer="@app.get()", objective="Understand routing"):
    return {
        "question": question,
        "options": options if options is not None else ["@app.get()", "@app.post()", "@app.put()"],
        "answer": answer,
        "objective": objective,
    }


# --------------------------------------------------------------------------
# Clean input must stay clean (false-positive guards)
# --------------------------------------------------------------------------

def test_clean_mcq_produces_no_findings():
    assert validate_exercise_item(MCQ, _item()) == []


def test_bare_decorator_options_are_not_flagged_as_invalid_python():
    """`@app.get('/items/')` is not standalone-parseable Python, but it is a
    perfectly normal option — a naive ast.parse gate would reject most MCQs."""
    item = _item(options=[
        "@app.get('/items/')", "@app.post('/items/')",
        "@app.put('/items/')", "@app.delete('/items/')",
    ], answer="@app.get('/items/')")
    assert validate_exercise_item(MCQ, item) == []


def test_decorator_and_def_on_one_line_is_not_flagged():
    """The model renders a two-line snippet inside one option string. That is a
    formatting artifact, not a syntax error."""
    item = _item(options=[
        "@app.get('/items/{item_id}') async def read_item(item_id: int):",
        "@app.get('/items/{item_id}') async def read_item(item_id: str):",
    ], answer="@app.get('/items/{item_id}') async def read_item(item_id: int):")
    assert validate_exercise_item(MCQ, item) == []


def test_one_line_class_bodies_are_not_flagged():
    """`class Cat(Animal): def speak(self): ...` is not standalone-parseable, but
    it is a one-line RENDERING of a valid class — the same formatting artifact as
    an inline decorator. Flagging it condemned whole correct MCQs in the OOP path,
    where every option is written this way."""
    item = _item(options=[
        "class Cat(Animal): def speak(self): return 'Meow!'",
        "class Cat(Animal): def speak(self): return super().speak() + ' - Meow!'",
        "class Vehicle: def __init__(self, t, c): self.t = t; self.c = c",
    ], answer="class Cat(Animal): def speak(self): return 'Meow!'")
    assert validate_exercise_item(MCQ, item) == []


def test_multiline_snippets_with_nested_defs_are_not_flagged():
    """Regression — the inline-decorator splitter used `\\s+`, which also ate the
    newline and indentation before a NESTED def, flattening a valid snippet to
    column 0 and manufacturing a SyntaxError. Every nested-function option in the
    variable-scope lessons was condemned this way."""
    snippet = (
        "def func():\n"
        "    x = 'outer'\n"
        "    def inner():\n"
        "        nonlocal x\n"
        "        x = 'inner'\n"
        "    inner()\n"
        "    return x"
    )
    item = _item(options=[snippet, "def other():\n    pass", "unrelated"], answer=snippet)
    assert validate_exercise_item(MCQ, item) == []


def test_bare_function_signatures_are_not_flagged():
    """A signature quoted without its colon is how prose refers to one, and some
    MCQs ask the learner to compare signatures directly."""
    item = _item(options=[
        "def calculate_area(shape, *dimensions)",
        "def calculate_area(shape, length, width)",
        "def calculate_area(**kwargs)",
    ], answer="def calculate_area(shape, *dimensions)")
    assert validate_exercise_item(MCQ, item) == []


def test_genuinely_malformed_one_liners_are_still_flagged():
    """The re-indenting must not become a blanket amnesty: a missing statement
    separator is a real defect and has to survive the normalization."""
    item = _item(options=[
        "class Vehicle: def __init__(self, t, c): self.t = t self.c = c",
        "instance_method def(self):",
        "ok_option",
    ], answer="class Vehicle: def __init__(self, t, c): self.t = t self.c = c")
    findings = validate_exercise_item(MCQ, item)
    assert any("not valid Python" in f["note"] for f in findings)


def test_non_mcq_kinds_are_ignored():
    assert validate_exercise_item("fill_blank", _item(options=["x", "x"])) == []


def test_distinct_questions_on_one_objective_are_not_duplicates():
    a = _item(question="Which decorator handles GET requests?", answer="@app.get()")
    b = _item(question="Which decorator handles DELETE requests?", answer="@app.delete()")
    assert not questions_are_duplicates(a, b)


# --------------------------------------------------------------------------
# A3 — byte-identical options (Lesson 3 · mcq.std.07)
# --------------------------------------------------------------------------

def test_identical_options_are_flagged():
    item = _item(options=[
        "@app.get('/users/{is_active: bool}')",
        "@app.get('/users/{is_active}') async def read_user(is_active: bool):",
        "@app.get('/users/{is_active}') async def read_user(is_active: boolean):",
        "@app.get('/users/{is_active}') async def read_user(is_active: bool):",
    ], answer="@app.get('/users/{is_active}') async def read_user(is_active: bool):")
    findings = validate_exercise_item(MCQ, item)
    assert any("same option twice" in f["note"] for f in findings)
    assert all(f["severity"] == "error" for f in findings)


# --------------------------------------------------------------------------
# A4 — one answer written two ways (Lesson 3 · mcq.std.04)
# --------------------------------------------------------------------------

def test_module_qualified_duplicate_answer_is_flagged():
    """`UUID` and `uuid.UUID` are the same answer under different imports, so the
    MCQ has two correct options and no right choice."""
    item = _item(options=[
        "@app.get('/items/{item_uuid}') async def read_item(item_uuid: UUID):",
        "@app.get('/items/{item_uuid}') async def read_item(item_uuid: uuid.UUID):",
        "@app.get('/items/{item_uuid}') async def read_item(item_uuid: str):",
    ], answer="@app.get('/items/{item_uuid}') async def read_item(item_uuid: uuid.UUID):")
    findings = validate_exercise_item(MCQ, item)
    assert any("same answer written differently" in f["note"] for f in findings)


def test_attribute_access_is_not_a_module_qualifier():
    """Regression — the module-qualifier rule (`uuid.UUID` == `UUID`) must NOT
    collapse attribute access. `self.year = year` and `year = self.year` are
    opposite assignments, and telling them apart IS the lesson. Applying the rule
    to casefolded text erased the module/class/self distinction and flagged a
    large batch of correct OOP MCQs across Python Fundamentals."""
    cases = [
        ("self.year = year", "year = self.year"),
        ("self.model = new_model", "model = new_model"),
        ("salary", "self.salary"),
        ("self.parent_method()", "ChildClass.parent_method()"),
        ("Car.make(my_car)", "make(my_car)"),
        ("@property def height(self): return self._height",
         "@height.property def height(self): return self._height"),
    ]
    for first, second in cases:
        item = _item(options=[first, second, "unrelated_option"], answer=first)
        findings = validate_exercise_item(MCQ, item)
        assert not any("same answer written differently" in f["note"] for f in findings), \
            f"{first!r} and {second!r} are different answers and must not be merged"


def test_literal_output_options_differing_only_in_spacing_are_distinct():
    """Regression — whitespace is insignificant in code but significant in printed
    output. An MCQ asking what a program prints may legitimately offer
    'Welcome - Alice' and 'Welcome -Alice'; that spacing IS the thing tested."""
    item = _item(
        question="What does the program print?",
        options=["Welcome - Alice", "Welcome -Alice", "Welcome Alice"],
        answer="Welcome - Alice",
    )
    findings = validate_exercise_item(MCQ, item)
    assert not any("same answer written differently" in f["note"] for f in findings)


def test_code_options_ignore_insignificant_spacing():
    """The converse still holds: `x = 1` and `x=1` are one answer."""
    item = _item(options=["x = 1", "x=1", "y = 2"], answer="x = 1")
    findings = validate_exercise_item(MCQ, item)
    assert any("same answer written differently" in f["note"] for f in findings)


def test_module_qualifier_equivalence_still_works():
    """The narrowing must not lose the true positives it was built for: a
    lowercase module followed by an Uppercase name."""
    for first, second in [("uuid.UUID", "UUID"), ("fastapi.FastAPI()", "FastAPI()")]:
        item = _item(options=[first, second, "something_else"], answer=first)
        findings = validate_exercise_item(MCQ, item)
        assert any("same answer written differently" in f["note"] for f in findings), \
            f"{first!r} and {second!r} are one answer under different imports"


def test_localhost_and_loopback_ip_are_treated_as_one_answer():
    item = _item(
        question="What URL shows the interactive docs?",
        options=[
            "http://127.0.0.1:8000/docs", "http://localhost:8000/docs",
            "http://127.0.0.1:8080/docs", "http://localhost:8080/docs",
        ],
        answer="http://127.0.0.1:8000/docs",
    )
    findings = validate_exercise_item(MCQ, item)
    assert any("same answer written differently" in f["note"] for f in findings)


# --------------------------------------------------------------------------
# A6 — options that are not valid Python (Lesson 5 · mcq.std.03)
# --------------------------------------------------------------------------

def test_unparseable_answer_is_flagged():
    """The shipped defect this check exists for: the MARKED ANSWER is not valid
    code, so the MCQ has no correct choice at all."""
    item = _item(
        question="Which is the correct way to return a dictionary?",
        options=[
            "@app.get('/path/') return {'key': 'value'}",
            "return {'key': 'value'} @app.get('/path/')",
            "@app.get('/path/') => {'key': 'value'}",
            "@app.get('/path/') { return {'key': 'value'} }",
        ],
        answer="@app.get('/path/') return {'key': 'value'}",
    )
    findings = validate_exercise_item(MCQ, item)
    assert any("not valid Python" in f["note"] for f in findings)


def test_malformed_distractors_are_not_flagged():
    """A syntax question is SUPPOSED to offer invalid code as wrong choices.
    Checking every option condemned ~10 sound questions in Python Fundamentals
    for doing exactly what a syntax question should do."""
    item = _item(
        question="Which of the following is the correct way to define a function?",
        options=[
            "def my_function(x, y):",
            "function def(x, y):",
            "function_name def(x, y):",
            "def multiply(value) return value * 2",
        ],
        answer="def my_function(x, y):",
    )
    assert validate_exercise_item(MCQ, item) == []


# --------------------------------------------------------------------------
# B5 — duplicate questions inside one lesson
# --------------------------------------------------------------------------

def test_reworded_question_is_detected_as_duplicate():
    """Lesson 2 · mcq.std.03 vs mcq.std.07 — different strings, one question.
    The pre-existing exact-match guard let this through."""
    a = _item(question="What URL path would you visit to access the OpenAPI schema "
                       "for your FastAPI application?", answer="/openapi.json")
    b = _item(question="What is the URL path to access the automatically generated "
                       "OpenAPI schema for your FastAPI application?", answer="/openapi.json")
    assert questions_are_duplicates(a, b)


def test_questions_differing_only_in_embedded_code_are_not_duplicates():
    """Regression — a lesson of "what does `X` evaluate to?" questions shares one
    stem by design, and the operators that distinguish them are stripped as
    punctuation. `5 % 2` and `5 // 2.0` are different questions with different
    answers; treating them as duplicates flagged much of Python Fundamentals."""
    stem = "What will be the result of the following expression in Python: `{}`?"
    pairs = [("5 % 2", "5 // 2.0"), ("2 + 3 * 4", "2 + 3 * 4 - 5 ** 2"), ("3 + 2.0", "10 // 3.0")]
    for a, b in pairs:
        first = _item(question=stem.format(a), answer="x", objective="Arithmetic")
        second = _item(question=stem.format(b), answer="y", objective="Arithmetic")
        assert not questions_are_duplicates(first, second), f"`{a}` and `{b}` differ"


def test_identical_embedded_code_still_duplicates():
    """The code-span veto must not become blanket amnesty for code questions:
    the SAME expression asked twice is still a duplicate."""
    stem = "What will be the result of the following expression in Python: `5 % 2`?"
    reworded = "In Python, what is the result of the expression `5 % 2`?"
    first = _item(question=stem, answer="1", objective="Arithmetic")
    second = _item(question=reworded, answer="1", objective="Arithmetic")
    assert questions_are_duplicates(first, second)


def test_same_answer_and_objective_is_detected_as_duplicate():
    """Lesson 6 · mcq.std.01 vs mcq.std.05 — wording differs too much for text
    similarity, but the answer and the objective are identical."""
    a = _item(question="Which endpoint would you use to check the current status of the Task API?",
              answer="/health", objective="Implement health check and version endpoints")
    b = _item(question="Which path does the health check endpoint use in the Task API?",
              answer="/health", objective="Implement health check and version endpoints")
    assert questions_are_duplicates(a, b)


def test_same_answer_under_different_objectives_is_not_a_duplicate():
    """Guard on the answer-based signal: the same answer can legitimately serve
    two different objectives, so the objective must match too."""
    a = _item(question="Which command starts the server?", answer="uvicorn main:app --reload",
              objective="Run a FastAPI application")
    b = _item(question="Which flag enables auto-reload during development?",
              answer="uvicorn main:app --reload", objective="Set up a local dev environment")
    assert not questions_are_duplicates(a, b)


def test_find_duplicate_questions_reports_each_repeat_once():
    items = [
        _item(question="Which command installs FastAPI and Uvicorn?", answer="pip install fastapi uvicorn"),
        _item(question="Which decorator handles POST requests?", answer="@app.post()"),
        _item(question="Which command installs FastAPI and Uvicorn together?", answer="pip install fastapi uvicorn"),
    ]
    findings = find_duplicate_questions(items)
    assert len(findings) == 1
    assert findings[0]["area"] == "exercises"


# --------------------------------------------------------------------------
# The generation-time accept gate
# --------------------------------------------------------------------------

def test_is_clean_accepts_a_sound_item():
    assert is_clean_exercise_item(MCQ, _item(), against=[])


def test_is_clean_rejects_a_defective_item():
    assert not is_clean_exercise_item(MCQ, _item(options=["same", "same", "other"]), against=[])


def test_is_clean_rejects_a_duplicate_of_an_accepted_item():
    kept = _item(question="What URL path serves the OpenAPI schema?", answer="/openapi.json")
    candidate = _item(question="What is the URL path to access the OpenAPI schema?",
                      answer="/openapi.json")
    assert not is_clean_exercise_item(MCQ, candidate, against=[kept])


# ---- Release-gate rules: optionless / answerless MCQs are student-facing broken ----

def test_mcq_without_options_is_flagged():
    """33 optionless MCQs shipped (options column None) — the UI renders zero choice
    buttons. Every gate must now catch this."""
    for options in (None, [], ["only-one"]):
        item = {"question": "Which line is correct?", "options": options, "answer": "x"}
        notes = [f["note"] for f in validate_exercise_item("mcq", item, label="mcq.std.00")]
        assert any("unanswerable" in n for n in notes), f"options={options!r} not flagged"


def test_mcq_answer_must_be_an_option():
    item = {"question": "Pick one", "options": ["a", "b", "c", "d"], "answer": "e"}
    notes = [f["note"] for f in validate_exercise_item("mcq", item)]
    assert any("not one of its options" in n for n in notes)
    ok = {"question": "Pick one", "options": ["a", "b", "c", "d"], "answer": " A "}
    assert not any("not one of its options" in f["note"] for f in validate_exercise_item("mcq", ok))


# ---- P0 2.4: MCQ anchoring gate — the information-content rule, not a shape blacklist ----
#
# The rule was evaded on its first real run because the model rephrased "is used to" as "must
# be inherited to" — a template blacklist is a treadmill. These tests prove the actual
# mechanism (does the question turn on a token the evidence supplies beyond the lesson's own
# title/topic vocabulary?) rejects a rephrased recall question that a shape-only check would
# miss, while accepting a genuinely evidence-anchored one. Both fixtures below deliberately
# avoid every phrase in `_RECALL_TEMPLATES` — the template check firing is not the point being
# tested here.

TOPIC = "FastAPI Request Bodies with Pydantic BaseModel"

EVIDENCE = (
    "```python\n"
    "class Item(BaseModel):\n"
    "    name: str\n"
    "\n"
    "@app.put(\"/items/{item_id}\", response_model=Item)\n"
    "def update_item(item_id: int, item: Item):\n"
    "    return item\n"
    "```\n"
    "The `response_model=Item` keyword argument on `@app.put` tells FastAPI which schema to "
    "use for validating and serializing the response body."
)


def test_rephrased_recall_question_is_still_rejected_for_lacking_an_anchor():
    """Every specific token in this question/answer pair (FastAPI, Pydantic, BaseModel) is
    already in TOPIC's own vocabulary, so it is answerable from the lesson title alone — pure
    recall wearing a shape the template blacklist would never catch ("must be inherited to",
    not "is used to"). It does NOT matter that "BaseModel" also happens to appear in EVIDENCE —
    the gate excludes anything already supplied by the topic before checking for an anchor."""
    item = {
        "question": "Which class must be inherited to define a request body in FastAPI with Pydantic?",
        "answer": "BaseModel",
    }
    # Confirm this fixture genuinely evades the shape blacklist — otherwise the test would be
    # proving the wrong mechanism caught it.
    from app.domains.curriculum.services.exercise_validators import _RECALL_TEMPLATES
    assert not any(t.search(item["question"]) for t in _RECALL_TEMPLATES), \
        "fixture must evade the template blacklist to test the anchoring rule, not the templates"

    findings = validate_question_anchoring(item, EVIDENCE, topic=TOPIC)
    assert any(f["validator"] == "exercise_evidence_anchor" for f in findings)
    assert not is_anchored_exercise_item(item, EVIDENCE, topic=TOPIC)


def test_genuinely_evidence_anchored_question_is_accepted():
    """`response_model` and `@app.put` are specific tokens the evidence supplies that are NOT
    already in TOPIC — a learner needs the evidence, not just the lesson title, to answer this."""
    item = {
        "question": "What does the `response_model` keyword argument do on the `@app.put` route "
                     "shown in the example?",
        "answer": "Tells FastAPI which schema to use for validating and serializing the response.",
    }
    findings = validate_question_anchoring(item, EVIDENCE, topic=TOPIC)
    assert findings == []
    assert is_anchored_exercise_item(item, EVIDENCE, topic=TOPIC)


def test_anchoring_gate_does_not_apply_to_seed_grounded_slots():
    """Empty evidence (a seed-grounded slot, not research-grounded): the EVIDENCE-TOKEN half
    of the gate must fail OPEN — it only applies when there is evidence to anchor to at all.
    This fixture evades the recall-shape templates too (see the constant assertion in
    `test_rephrased_recall_question_is_still_rejected_for_lacking_an_anchor`), so `[]` here is
    specifically proof that the evidence-anchor check does not fire without evidence — NOT
    proof the recall-shape check is skipped (that's covered by the tests below, Round 8)."""
    item = {"question": "Which class must be inherited to define a request body?", "answer": "BaseModel"}
    assert validate_question_anchoring(item, "", topic=TOPIC) == []


# --------------------------------------------------------------------------
# Round 8 (2026-08-16): recall-shape must fire REGARDLESS of evidence — real bug found
# rescanning Basic Input and Output, whose seed-grounded generation had NO recall-shape
# gate applied at all (the whole function used to return [] on empty evidence, before even
# reaching the template check).
# --------------------------------------------------------------------------

def test_recall_shape_question_is_rejected_even_with_no_evidence():
    """VERBATIM regression: Basic Input and Output's generation produced 'Which function is
    used in Python to read user input as demonstrated in the lesson?' with NO research pack
    (evidence="") — before this fix, `validate_question_anchoring` returned [] immediately on
    empty evidence and never even reached the recall-template check."""
    item = {
        "question": "Which function is used in Python to read user input as demonstrated in the lesson?",
        "answer": "input()",
    }
    findings = validate_question_anchoring(item, "", topic="Basic Input and Output")
    assert any(f["validator"] == "exercise_recall_shape" for f in findings)
    assert not is_anchored_exercise_item(item, "", topic="Basic Input and Output")


def test_recall_shape_question_variant_is_also_rejected_with_no_evidence():
    item = {
        "question": "Which function is used to inspect the type of a variable at runtime in "
                     "Python as demonstrated in the lesson?",
        "answer": "type()",
    }
    findings = validate_question_anchoring(item, "", topic="Type Conversion and Inspection")
    assert any(f["validator"] == "exercise_recall_shape" for f in findings)


def test_a_genuinely_lesson_grounded_question_with_no_evidence_is_still_accepted():
    """The fix must not turn into a blanket rejection of all seed-grounded questions — a
    question that turns on a concrete value/behavior (not a bare 'which function does X') must
    still pass with no evidence at all, exactly as before."""
    item = {
        "question": "What does `input()` return before any conversion is applied?",
        "answer": "A string",
    }
    findings = validate_question_anchoring(item, "", topic="Basic Input and Output")
    assert findings == []
    assert is_anchored_exercise_item(item, "", topic="Basic Input and Output")


def test_evidence_token_anchor_check_still_requires_evidence_alongside_recall_shape():
    """Both checks are independent: a question that is BOTH recall-shaped AND (if evidence
    were present) unanchored must report the recall-shape finding without evidence, and gain
    the evidence-anchor finding too once evidence is supplied."""
    item = {"question": "Which class is used to define a request body?", "answer": "BaseModel"}
    no_evidence = validate_question_anchoring(item, "", topic=TOPIC)
    assert any(f["validator"] == "exercise_recall_shape" for f in no_evidence)
    assert not any(f["validator"] == "exercise_evidence_anchor" for f in no_evidence)


# --------------------------------------------------------------------------
# Phase A — code-grounded anchoring (2026-08-18): `lesson_code_evidence` is a SECOND,
# ADDITIVE anchor pool for angles whose evidence is intrinsically the lesson's own worked
# example (predict_output/trace_execution/spot_the_bug), found regenerating Loop Control /
# Variable Scope — their research pack's prose about `break`/`continue` shares no identifier
# with a question tracing the lesson's OWN example, even once the pack was topically correct.
# --------------------------------------------------------------------------

LOOP_CONTROL_CODE = (
    "```python\n"
    "numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]\n"
    "even_numbers = []\n"
    "for num in numbers:\n"
    "    if num % 2 == 0:\n"
    "        even_numbers.append(num)\n"
    "        continue\n"
    "    if num == 9:\n"
    "        break\n"
    "else:\n"
    "    print(\"All numbers processed.\")\n"
    "print(\"Even numbers:\", even_numbers)\n"
    "```\n"
)


def test_predict_output_question_anchors_to_lesson_code_with_no_research_evidence():
    """The exact case that motivated this fix: no research evidence at all (evidence=""),
    but the question traces the lesson's own worked example — `even_numbers` is a specific
    token (underscored identifier) that genuinely appears in the code, not generic
    vocabulary like a bare 'break' or 'continue'."""
    item = {
        "question": "What will `even_numbers` hold after this loop runs?",
        "answer": "[2, 4, 6, 8]",
    }
    findings = validate_question_anchoring(item, "", topic="Loop Control",
                                           lesson_code_evidence=LOOP_CONTROL_CODE)
    assert findings == []
    assert is_anchored_exercise_item(item, "", topic="Loop Control",
                                     lesson_code_evidence=LOOP_CONTROL_CODE)


def test_trace_execution_question_anchors_to_lesson_code_alongside_research_evidence():
    """Both pools present (a research-grounded lesson): anchoring to EITHER is sufficient.
    Here the question only matches the lesson's own code, not EVIDENCE (FastAPI fixture) —
    proof the two pools are genuinely OR'd, not silently requiring both."""
    item = {
        "question": "In this loop, what does `even_numbers` contain when the loop exits?",
        "answer": "[2, 4, 6, 8]",
    }
    findings = validate_question_anchoring(item, EVIDENCE, topic="Loop Control",
                                           lesson_code_evidence=LOOP_CONTROL_CODE)
    assert findings == []


def test_bare_keywords_in_code_do_not_themselves_count_as_anchors():
    """The critical non-regression: `break`/`continue` appear in LOOP_CONTROL_CODE as
    plain Python keywords, with no surrounding punctuation — `_anchor_tokens` requires a
    SPECIFIC shape (dotted/underscored identifier, decorator, CamelCase, command), which a
    bare keyword never has. A purely conceptual question with no specific identifier of
    its own must still fail to anchor even against code that DOES contain one
    (`even_numbers`) — the presence of code is not a blanket pass; the question itself
    must reference something specific from it."""
    item = {"question": "What does the continue statement do in a loop?",
            "answer": "Skips to the next iteration"}
    findings = validate_question_anchoring(item, "", topic="Loop Control",
                                           lesson_code_evidence=LOOP_CONTROL_CODE)
    assert any(f["validator"] == "exercise_evidence_anchor" for f in findings)
    assert not is_anchored_exercise_item(item, "", topic="Loop Control",
                                         lesson_code_evidence=LOOP_CONTROL_CODE)


def test_no_evidence_and_no_lesson_code_fails_open_same_as_before():
    """Neither pool present at all (a seed-grounded slot on a non-code-grounded angle,
    where the caller never passes lesson_code_evidence) — nothing to anchor to, so the
    evidence-token half must stay silent exactly as it did before this fix
    (see test_anchoring_gate_does_not_apply_to_seed_grounded_slots)."""
    item = {"question": "What does the continue statement do in a loop?",
            "answer": "Skips to the next iteration"}
    assert validate_question_anchoring(item, "", topic="Loop Control") == []


def test_unrelated_lesson_code_does_not_anchor_a_question_about_something_else():
    """The code pool is not a blanket pass — a question about a DIFFERENT concept than
    what the code shows must still fail to anchor, same as unrelated research evidence
    would. `nonlocal`/`inner_function` never appear in LOOP_CONTROL_CODE."""
    item = {
        "question": "What keyword lets `inner_function` modify a variable from `outer_function`?",
        "answer": "nonlocal",
    }
    findings = validate_question_anchoring(item, "", topic="Loop Control",
                                           lesson_code_evidence=LOOP_CONTROL_CODE)
    assert any(f["validator"] == "exercise_evidence_anchor" for f in findings)
    assert not is_anchored_exercise_item(item, "", topic="Loop Control",
                                         lesson_code_evidence=LOOP_CONTROL_CODE)


def test_research_evidence_anchor_still_works_unchanged_when_no_lesson_code_supplied():
    """Non-regression for every non-code-grounded angle: identical to
    test_genuinely_evidence_anchored_question_is_accepted, just asserting the new optional
    kwarg's default ("") behaves exactly like not passing it at all."""
    item = {
        "question": "What does the `response_model` keyword argument do on the `@app.put` route "
                     "shown in the example?",
        "answer": "Tells FastAPI which schema to use for validating and serializing the response.",
    }
    findings = validate_question_anchoring(item, EVIDENCE, topic=TOPIC, lesson_code_evidence="")
    assert findings == []


def test_extract_lesson_code_blocks_pulls_only_fenced_code_not_prose():
    from app.domains.curriculum.services.exercise_validators import extract_lesson_code_blocks
    lesson_content = (
        "### Understanding break and continue\n\n"
        "In Python, break and continue are essential for managing loop execution.\n\n"
        + LOOP_CONTROL_CODE +
        "\nMore prose about break and continue here."
    )
    extracted = extract_lesson_code_blocks(lesson_content)
    assert "even_numbers" in extracted
    assert "essential for managing loop execution" not in extracted
    assert "More prose" not in extracted


# --------------------------------------------------------------------------
# Answer-shape diversity (2026-08-14 Python Basics pilot finding — Strings and
# Text Manipulation drafted 5 near-identical `.replace()` questions)
# --------------------------------------------------------------------------

from app.domains.curriculum.services.exercise_validators import answer_shape, is_repetitive_answer_shape  # noqa: E402


def test_replace_calls_with_different_literals_collapse_to_the_same_shape():
    assert answer_shape("text.replace('Python', 'Java')") == answer_shape(
        "text.replace('www.python', 'docs.python')"
    )


def test_third_repeat_of_the_same_answer_shape_is_rejected():
    """VERBATIM defect: Strings and Text Manipulation's pilot draft asked `.replace()` five
    times with only the string literals changed. The first two are legitimate reinforcement;
    the third is padding, not additional coverage."""
    accepted = [
        {"answer": "text.replace('Python', 'Java')"},
        {"answer": "text.replace('www.python', 'docs.python')"},
    ]
    third = _item(
        question="Which expression replaces 'www.python' with 'docs.python' in `url`?",
        options=["url.replace('www.python', 'docs.python')", "url.swap('www.python', 'docs.python')"],
        answer="url.replace('www.python', 'docs.python')",
    )
    assert is_repetitive_answer_shape(third, accepted)
    # is_clean_exercise_item must reject it even though it is otherwise a perfectly valid,
    # non-duplicate-worded MCQ — the shape repeat is its own defect.
    assert not is_clean_exercise_item(MCQ, third, against=accepted)


def test_two_repeats_of_a_shape_are_still_allowed():
    """Only the 3rd+ repeat is rejected — some reinforcement of one construct is fine."""
    accepted = [{"answer": "text.replace('Python', 'Java')"}]
    second = {"answer": "text.replace('www.python', 'docs.python')"}
    assert not is_repetitive_answer_shape(second, accepted)


def test_plain_prose_answers_are_never_shape_compared():
    """'True'/'Option A'-style answers have no call shape to collapse — must never false-positive."""
    accepted = [{"answer": "True"}, {"answer": "False"}, {"answer": "Option A"}]
    assert not is_repetitive_answer_shape({"answer": "Option B"}, accepted)


def test_different_methods_are_not_treated_as_the_same_shape():
    accepted = [{"answer": "text.replace('a', 'b')"}, {"answer": "text.replace('c', 'd')"}]
    assert not is_repetitive_answer_shape({"answer": "text.strip()"}, accepted)


# --------------------------------------------------------------------------
# Hallucinated reference detection (2026-08-14 Python Basics pilot finding —
# MCQs citing `docs.python`, `www.python`, `index.html`, `lexical_analysis.html`,
# none of which the lesson ever mentioned, as if they were real facts)
# --------------------------------------------------------------------------

from app.domains.curriculum.services.exercise_validators import find_reference_defect, is_referentially_clean  # noqa: E402

LESSON_CONTENT = (
    "Visit python.org to download the installer. Run `python --version` to verify, then "
    "`python hello.py` to run your first script."
)


def test_www_domain_never_mentioned_in_the_lesson_is_rejected():
    """VERBATIM defect: Getting Started with Python's pilot draft answered 'www.python' to a
    documentation question — a domain this lesson never named."""
    item = {"question": "Which file should you check to ensure PATH was set?", "answer": "www.python"}
    assert find_reference_defect(item, LESSON_CONTENT) == "www.python"
    assert not is_referentially_clean(item, LESSON_CONTENT)


def test_fabricated_filename_never_mentioned_in_the_lesson_is_rejected():
    """VERBATIM defect: Variables and Basic Syntax's pilot draft cited 'lexical_analysis.html'
    as if it were the lesson's own source — it was never mentioned anywhere in the lesson."""
    item = {
        "question": "Which practice improves readability, as described in lexical_analysis.html?",
        "answer": "Adding comments to explain complex logic",
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "lexical_analysis.html"


def test_a_url_the_lesson_actually_taught_is_never_rejected():
    """python.org IS in LESSON_CONTENT (genuinely taught as the download site) — must pass."""
    item = {"question": "Which website should you visit to download Python?", "answer": "python.org"}
    assert find_reference_defect(item, LESSON_CONTENT) is None
    assert is_referentially_clean(item, LESSON_CONTENT)


def test_ordinary_dotted_code_identifiers_are_never_flagged():
    """A bare dotted attribute/method mention (not a www./URL/known-file-extension shape)
    must never be treated as a hallucinated reference — false positives here burn a retry."""
    item = {"question": "Which call removes whitespace?", "answer": "self.name.strip()"}
    assert find_reference_defect(item, LESSON_CONTENT) is None


def test_reference_check_fails_open_with_no_lesson_content():
    """No lesson_content means nothing to check against — must not reject anything."""
    item = {"question": "Which file?", "answer": "index.html"}
    assert find_reference_defect(item, "") is None


def test_truncated_domain_is_not_grounded_by_a_longer_real_one():
    """VERBATIM regression, round 2 of the 2026-08-14 pilot: 'www.python' still shipped as a
    correct answer because a naive substring check treated it as 'grounded' merely for being
    a text-prefix of the lesson's real 'www.python.org' link. The two are different domains —
    a truncated fragment must still be rejected even when a longer real one is present."""
    content = "Visit [python.org](https://www.python.org/) to download the installer."
    item = {"question": "Which website should you visit?", "answer": "www.python"}
    assert find_reference_defect(item, content) == "www.python"


def test_the_full_real_domain_the_lesson_actually_links_is_accepted():
    content = "Visit [python.org](https://www.python.org/) to download the installer."
    item = {"question": "Which URL is the official Python site?", "answer": "www.python.org"}
    assert find_reference_defect(item, content) is None


# --------------------------------------------------------------------------
# TOKEN-FIRST `docs.<name>` rule, v2 (2026-08-16 redesign)
# --------------------------------------------------------------------------
# v1 (2026-08-15) gated detection on the QUESTION'S phrasing ("visit", "official X
# documentation", "which website..."). It missed the very next regeneration round:
# "...specifically referencing how they relate to docs.python?" reads nothing like any of
# those phrasings and shipped to TWO exercises (mcq.std.08/09) in a lesson otherwise
# reported clean — a real production miss, not a hypothetical. v2 drops the phrasing gate
# entirely: a citation-flavored token is suspicious no matter what sentence surrounds it,
# and the false-positive risk is handled by a first-label allowlist instead of a context
# requirement, which is the whole reason `os.path`/`sys.exit` stay safe below.

def test_bare_docs_hostname_in_a_documentation_question_is_rejected():
    """VERBATIM regression: Getting Started with Python's round-3 draft answered
    'docs.python' to a documentation question — never taught."""
    item = {
        "question": "Which website should you visit to access the official Python "
                     "documentation for installation?",
        "answer": "docs.python",
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_referencing_how_they_relate_to_docs_python_is_rejected():
    """VERBATIM regression, round 4 (2026-08-16): the exact phrasing that slipped past v1's
    context gate. mcq.std.08's actual question text from the Variables and Basic Syntax
    draft — no "visit", no "official X documentation", no "which website" anywhere in it,
    and v1 let it straight through."""
    item = {
        "question": "In the lesson, which of the following variable names would be considered "
                     "valid according to the naming rules discussed, specifically referencing "
                     "how they relate to the content on docs.python?",
        "answer": "user_name",
        "options": ["user-name", "user_name", "1user", "user@name"],
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_how_they_relate_to_docs_python_is_rejected():
    """VERBATIM regression, round 4: mcq.std.09's actual question text — a second, shorter
    phrasing of the same defect in the SAME lesson, confirming this is not one unlucky
    sentence but a recurring shape v1 could not generalize to."""
    item = {
        "question": "Which of the following variable names is valid according to the naming "
                     "rules discussed in the lesson, specifically referencing how they relate "
                     "to docs.python?",
        "answer": "user_name",
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_based_on_docs_python_is_rejected():
    item = {"question": "Based on docs.python, which command installs a package?", "answer": "pip"}
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_according_to_docs_python_is_rejected():
    item = {"question": "According to docs.python, what is the file extension?", "answer": ".py"}
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_using_docs_python_is_rejected():
    item = {"question": "Using docs.python, name the interactive shell command.", "answer": "python"}
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_a_hallucinated_reference_hiding_in_the_solution_field_is_also_caught():
    """The redesign checks the COMPLETE exercise object — question, options, answer, AND
    solution/explanation — not just the answer field. A clean question/answer pair with the
    hallucination tucked into the explanation must still be rejected."""
    item = {
        "question": "Which command verifies your Python installation?",
        "answer": "python --version",
        "options": ["python --version", "python -v", "python check", "python verify"],
        "solution": "As explained on docs.python, this command prints the installed version.",
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_a_hallucinated_reference_hiding_in_an_option_is_also_caught():
    item = {
        "question": "Which of these is a valid way to check your Python version?",
        "answer": "python --version",
        "options": ["python --version", "see docs.python", "python -v", "python check"],
    }
    assert find_reference_defect(item, LESSON_CONTENT) == "docs.python"


def test_ordinary_dotted_code_identifiers_are_never_caught_regardless_of_question_context():
    """os.path/sys.exit/datetime.date/self.x must NEVER be flagged — the whole reason the
    rule is first-label-allowlisted rather than a blanket dotted-token ban. Checked inside a
    documentation-flavored question on purpose: the allowlist, not the sentence, is what
    protects these."""
    for question, answer in [
        ("Which website's official documentation should you visit to learn about "
         "the module used here: `os.path`?", "os.path"),
        ("According to the documentation, which call exits the program: `sys.exit`?", "sys.exit"),
        ("Referring to the reference docs, which class represents a date: "
         "`datetime.date`?", "datetime.date"),
        ("Which attribute, `self.name`, stores the instance's name?", "self.name"),
    ]:
        item = {"question": question, "answer": answer}
        assert find_reference_defect(item, LESSON_CONTENT) is None, f"false positive on {answer!r}"


def test_ordinary_dotted_code_identifiers_never_caught_as_bare_prose_mentions_either():
    """Not just inside a call — a BARE mention with no parentheses (`os.path`, no `.join(...)`
    after it) must also pass, since the allowlist check has nothing to do with call syntax."""
    item = {"question": "Which module provides os.path for filesystem paths?", "answer": "os"}
    assert find_reference_defect(item, LESSON_CONTENT) is None


def test_non_citation_dotted_identifiers_are_never_flagged_even_off_allowlist():
    """A dotted token whose first label is NEITHER a known code namespace NOR a
    citation-flavored word (`text.strip`, `user.profile`, `Order.customer`) is never even
    escalated to a groundedness check — there is nothing about the shape alone to suspect."""
    for question, answer in [
        ("Which method removes whitespace: `text.strip`?", "text.strip"),
        ("Which attribute holds the linked profile: `user.profile`?", "user.profile"),
        ("Which attribute is the customer on an order: `Order.customer`?", "Order.customer"),
    ]:
        item = {"question": question, "answer": answer}
        assert find_reference_defect(item, LESSON_CONTENT) is None, f"false positive on {answer!r}"


def test_docs_hostname_the_lesson_actually_taught_is_accepted():
    """If a lesson's own content genuinely named 'docs.python' (e.g. a real research-
    grounded pack, or its own Main Explanation), it must pass — grounding, not the mere
    shape, is what matters, and this holds regardless of question phrasing now too."""
    content = LESSON_CONTENT + " See docs.python for the full reference."
    for question in [
        "Which website has the full official documentation?",
        "Referencing how it relates to docs.python, what is the file extension?",
    ]:
        item = {"question": question, "answer": "docs.python"}
        assert find_reference_defect(item, content) is None


# --- Plain names from the lesson's own code (2026-12-20) -------------------------------
# What the workflow passes: the lesson's fenced blocks, already extracted (no fences).
DICT_COMP_CODE = (
    "# {key_expression: value_expression for item in iterable}\n"
    "squares = {x: x**2 for x in range(5)}\n"
    "print(squares)  # shows the squares\n"
)
DICT_TOPIC = "Python dictionary comprehensions basics Python dictionary comprehensions"


def test_plain_name_from_lesson_code_anchors_a_code_question():
    """The measured false reject: the question reuses the lesson's own `squares`."""
    item = {"question": "What does this print?\n```python\nsquares = {x: x**2 for x in range(3)}\nprint(squares)\n```",
            "answer": "{0: 0, 1: 1, 2: 4}"}
    assert is_anchored_exercise_item(item, "", topic=DICT_TOPIC, lesson_code_evidence=DICT_COMP_CODE)


def test_plain_name_in_prose_does_not_anchor():
    """Only code in the question counts; the word in a sentence is not the lesson's code."""
    item = {"question": "What are squares used for in mathematics?", "answer": "Areas"}
    assert not is_anchored_exercise_item(item, "", topic=DICT_TOPIC, lesson_code_evidence=DICT_COMP_CODE)


def test_new_code_with_only_keywords_and_builtins_does_not_anchor():
    """Fresh code sharing only `print`/`range`/`for` with the lesson is not the lesson's code."""
    item = {"question": "What does this print?\n```python\ncubes = {n: n**3 for n in range(3)}\nprint(cubes)\n```",
            "answer": "{0: 0, 1: 1, 2: 8}"}
    assert not is_anchored_exercise_item(item, "", topic=DICT_TOPIC, lesson_code_evidence=DICT_COMP_CODE)


def test_plain_names_skip_comments_strings_keywords_builtins_and_title_words():
    from app.domains.curriculum.services.exercise_validators import _code_names, _title_words
    code = "# remember the mapping\ngreeting = 'hello mapping'\nfor word in words:\n    print(len(greeting))\n"
    assert _code_names(code, exclude=_title_words("Python words")) == {"greeting", "word"}


def test_plain_names_never_relax_the_research_evidence_pool():
    """Without lesson code (every non-code angle), plain names do nothing: unchanged gate."""
    item = {"question": "What does this print?\n```python\nsquares = [1]\n```", "answer": "[1]"}
    findings = validate_question_anchoring(item, DICT_COMP_CODE, topic=DICT_TOPIC, lesson_code_evidence="")
    assert any(f["validator"] == "exercise_evidence_anchor" for f in findings)


def test_candidates_show_the_lesson_codes_plain_names():
    from app.domains.curriculum.services.exercise_validators import evidence_anchor_candidates
    hints = evidence_anchor_candidates("", topic=DICT_TOPIC, lesson_code_evidence=DICT_COMP_CODE)
    assert "squares" in hints
    assert "print" not in hints and "range" not in hints
    assert "dictionary" not in hints

import pytest  # noqa: E402


@pytest.mark.parametrize("options", [
    ["A: report.save()", "B: db.save(report)", "C: persist_report(report)"],   # real rejected item
    ["x = 5", "x == 5"],
    ["@DBOS.step()", "@DBOS.workflow()"],
])
def test_code_reference_is_satisfied_by_plain_code_options(options):
    from app.domains.curriculum.services.exercise_validators import references_uncontained_code
    assert not references_uncontained_code({"question": "Which code snippet is correct?", "options": options})


@pytest.mark.parametrize("options", [
    ["It prints nothing", "It raises an error"],
    ["The save() call is missing", "The report is empty"],
])
def test_code_reference_with_prose_options_is_still_rejected(options):
    from app.domains.curriculum.services.exercise_validators import references_uncontained_code
    assert references_uncontained_code({"question": "What is wrong in the following code snippet?", "options": options})
