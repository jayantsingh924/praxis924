# Praxis924 — the Validation Engine must have TEETH, not just say PASS.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Each test feeds a KNOWN defect (a real one from the FastAPI paths) through the
# engine and asserts the right check fires at the right severity — and that clean
# input stays clean (no false positives).

from app.domains.curriculum.services.curriculum_validation import GATE, WARN, PathBlueprint, validate

BP = PathBlueprint(
    slug="test", expected_persistence_objects={"tasks"},
    ccos=["Task", "TaskRepository"], prev_ref="Path 3", capstone_name="Task",
)


def _run(lessons, exercises=None):
    return validate(lessons, exercises or [], BP)


def _fires(findings, check, severity):
    return any(f.check == check and f.severity == severity for f in findings)


# --------------------------------------------------------------------------
# GATE checks
# --------------------------------------------------------------------------

def test_table_drift_is_a_gate_failure():
    """The Path 4 bug: a migration against `task` when the table is `tasks`."""
    lessons = [("L1", "```python\nop.add_column('task', sa.Column('priority', sa.String()))\n```")]
    findings = _run(lessons)
    assert _fires(findings, "tables", GATE)


def test_correct_table_name_passes():
    lessons = [("L1", "```python\nop.add_column('tasks', sa.Column('priority', sa.String()))\n```")]
    assert not _fires(_run(lessons), "tables", GATE)


def test_broken_python_is_a_gate_failure():
    lessons = [("L1", "```python\ndef f(:\n    pass\n```")]
    assert _fires(_run(lessons), "syntax", GATE)


def test_valid_python_passes():
    lessons = [("L1", "```python\ndef f():\n    return 1\n```")]
    assert not _fires(_run(lessons), "syntax", GATE)


def test_markdown_fence_wrap_is_a_gate_failure():
    """The Path 3 artifact: a whole section wrapped in ```markdown."""
    lessons = [("L1", "```markdown\n# A lesson\nsome text\n```")]
    assert _fires(_run(lessons), "fence", GATE)


def test_duplicate_exercise_is_a_gate_failure():
    dup = {"question": "Which command installs FastAPI?", "answer": "pip install fastapi",
           "options": ["pip install fastapi", "npm i"], "objective": "install", "slot_key": "mcq.std.00"}
    dup2 = {**dup, "slot_key": "mcq.std.01",
            "question": "Which command is used to install FastAPI?"}
    findings = _run([("L1", "text")], [("L1", [dup, dup2])])
    assert _fires(findings, "exercises", GATE)


# --------------------------------------------------------------------------
# WARN checks
# --------------------------------------------------------------------------

def test_missing_cco_warns():
    """`TaskRepository` is a declared CCO; if it never appears it likely drifted."""
    findings = _run([("L1", "This lesson only mentions Task, never the repository.")])
    assert _fires(findings, "cco_presence", WARN)
    assert not any(f.check == "cco_presence" and "'Task'" in f.note for f in findings)  # Task IS present


def test_model_only_python_default_warns():
    """The CLAUDE.md gotcha: a NOT NULL column with only a Python default."""
    lessons = [("L1", "```python\npriority = Column(String, nullable=False, default='medium')\n```")]
    assert _fires(_run(lessons), "server_default", WARN)


def test_server_default_passes():
    lessons = [("L1", "```python\npriority = Column(String, nullable=False, server_default='medium')\n```")]
    assert not _fires(_run(lessons), "server_default", WARN)


def test_patch_model_non_none_default_warns():
    """A PATCH field defaulting to a value instead of None."""
    block = ("```python\nclass TaskUpdate(BaseModel):\n"
             "    title: str | None = None\n"
             "    priority: str | None = 'medium'\n```")
    assert _fires(_run([("L1", block)]), "patch_optional", WARN)


def test_patch_model_none_default_passes():
    block = ("```python\nclass TaskUpdate(BaseModel):\n"
             "    title: str | None = None\n"
             "    priority: str | None = None\n```")
    assert not _fires(_run([("L1", block)]), "patch_optional", WARN)


def test_module_variable_is_not_a_patch_field():
    """Regression: a module-level `tasks: List[Task] = []` after a TaskUpdate class
    (both base-indented under a markdown list) must NOT be read as a PATCH field."""
    block = ("```python\n"
             "   class TaskUpdate(BaseModel):\n"
             "       title: Optional[str] = None\n\n"
             "   tasks: List[Task] = []\n"
             "```")
    assert not _fires(_run([("L1", block)]), "patch_optional", WARN)


# --------------------------------------------------------------------------
# A fully clean path produces no gates or warns
# --------------------------------------------------------------------------

def test_clean_path_has_no_gates_or_warns():
    lessons = [
        ("L1", "We build on Path 3. The Task model and TaskRepository are unchanged.\n"
               "```python\nop.add_column('tasks', sa.Column('priority', sa.String()))\n```"),
    ]
    findings = _run(lessons)
    assert not [f for f in findings if f.severity in (GATE, WARN)]
