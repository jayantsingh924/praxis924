# Praxis924 — unit tests for the deterministic (zero-token) exercise validators.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Every "broken" fixture below is a VERBATIM defect from the FastAPI Path 1 batch
# review (docs/curriculum/generator-improvements-backlog.md, B5/B6). These are
# regression tests for content that actually shipped, not invented edge cases.
#
# The false-positive tests matter as much as the detection tests: this gate runs
# inside generation, so a spurious rejection burns real LLM retries and can starve
# a slot to empty — a worse outcome than the flaw being caught.

from app.services.exercise_validators import (
    find_duplicate_questions,
    is_clean_exercise_item,
    questions_are_duplicates,
    validate_exercise_item,
)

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
