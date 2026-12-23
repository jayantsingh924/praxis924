# Praxis924 — Curriculum Validation Engine v1 (verify, don't judge).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Consolidates the checks proven across FastAPI Paths 1-4 (previously throwaway
# scripts: verify_p4.py, cont4.py, tblrefs.py, continuity.py) into ONE reusable,
# blueprint-driven validator. Deterministic GATES + regex WARNINGS + a structural
# ADVISORY summary. NO LLM — the LLM-advisory tier is deliberately empty in v1.
# See docs/curriculum/validation-engine-spec.md.

import ast
import json
import re
from dataclasses import dataclass, field

from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, validate_exercise_item

GATE, WARN, ADVISORY = "gate", "warn", "advisory"


@dataclass
class PathBlueprint:
    """The machine-readable half of a path's blueprint — its Critical Continuity
    Objects as structured data the engine can enforce, not free-text prose."""
    slug: str
    expected_persistence_objects: set = field(default_factory=set)
    ccos: list = field(default_factory=list)          # names that must appear (presence check)
    prev_ref: str | None = None                       # e.g. "Path 3" (continuity advisory)
    capstone_name: str | None = None                  # e.g. "Task"


@dataclass
class Finding:
    check: str
    severity: str
    lesson: str          # "L3" or "-" for whole-path
    note: str


def _finding(check, severity, lesson, note):
    return Finding(check, severity, lesson, note)


# ---- content helpers -------------------------------------------------------

def _python_blocks(content: str) -> list:
    """Every ```python fenced block, dedented to column 0 so it can be parsed."""
    out = []
    for m in re.finditer(r"```python\n(.*?)```", content or "", re.DOTALL):
        block = m.group(1)
        lines = block.split("\n")
        indents = [len(l) - len(l.lstrip()) for l in lines if l.strip()]
        d = min(indents) if indents else 0
        out.append("\n".join(l[d:] if len(l) >= d else l for l in lines))
    return out


# Table name appears in exactly these contexts; anything else named `task`/`tasks`
# in prose ("the Task table") is not a code reference and is ignored.
_TABLE_REF = re.compile(
    r"op\.\w+_column\('([a-z_]+)'"
    r"|__tablename__\s*=\s*'([a-z_]+)'"
    r"|table_name\s*=\s*'([a-z_]+)'"
    r"|\\d ([a-z_]+)\b"
)


def _table_refs(content: str) -> set:
    refs = set()
    for m in _TABLE_REF.finditer(content or ""):
        refs.add(next(g for g in m.groups() if g))
    return refs


# ---- checks (each returns list[Finding]) -----------------------------------

def check_syntax(lessons) -> list:
    out = []
    for label, content in lessons:
        for block in _python_blocks(content):
            try:
                ast.parse(block)
            except SyntaxError as e:
                snippet = (block.split("\n")[e.lineno - 1] if e.lineno else "")[:60]
                out.append(_finding("syntax", GATE, label,
                                    f"Python block does not parse ({e.msg}): {snippet!r}"))
            except Exception:
                pass  # non-SyntaxError from ast on pathological input is not a content defect
    return out


def check_fence(lessons) -> list:
    out = []
    for label, content in lessons:
        c = (content or "").strip()
        if c.startswith("```markdown") or (c.startswith("```") and c.endswith("```")):
            out.append(_finding("fence", GATE, label,
                                "Section is wrapped in an outer ``` fence (renders as a code block)."))
    return out


def check_exercises(exercises_by_lesson) -> list:
    out = []
    for label, items in exercises_by_lesson:
        for it in items:
            for f in validate_exercise_item("mcq", it, label=it.get("slot_key") or ""):
                out.append(_finding("exercises", GATE, label, f["note"]))
        for f in find_duplicate_questions(items):
            out.append(_finding("exercises", GATE, label, f["note"]))
    return out


def check_tables(lessons, expected_persistence_objects) -> list:
    out = []
    for label, content in lessons:
        for t in _table_refs(content):
            if t not in expected_persistence_objects:
                exp = ", ".join(sorted(expected_persistence_objects)) or "(none)"
                out.append(_finding("tables", GATE, label,
                                    f"table '{t}' is not a declared table (expected: {exp})"))
    return out


def check_cco_presence(lessons, ccos) -> list:
    blob = " ".join(c for _l, c in lessons)
    out = []
    for name in ccos:
        if blob.count(name) == 0:
            out.append(_finding("cco_presence", WARN, "-",
                                f"CCO '{name}' never appears — likely renamed or dropped."))
    return out


_MODEL_DEFAULT = re.compile(r"Column\([^)]*nullable=False[^)]*\bdefault=")


def check_server_default(lessons) -> list:
    out = []
    for label, content in lessons:
        for m in _MODEL_DEFAULT.finditer(content or ""):
            frag = (content[m.start():m.start() + 70]).replace("\n", " ")
            if "server_default" not in frag:
                out.append(_finding("server_default", WARN, label,
                                    f"NOT NULL Column uses only a Python default= (add server_default): {frag[:60]!r}"))
    return out


# Capture ONLY the indented class body: consecutive indented-or-blank lines after
# the class header, stopping at the first column-0 line. A greedy DOTALL match ran
# past the class into surrounding module code (e.g. `tasks: List[Task] = []`) and
# false-flagged it as a PATCH field.
_UPDATE_MODEL = re.compile(r"class \w*Update\(BaseModel\):\n((?:[ \t]+[^\n]*\n|[ \t]*\n)*)")
_FIELD_DEFAULT = re.compile(r"^[ \t]+(\w+)\s*:\s*[^=\n]+=\s*(.+?)\s*(?:#.*)?$", re.MULTILINE)


def check_patch_optional(lessons) -> list:
    out = []
    for label, content in lessons:
        # Operate on DEDENTED python blocks: markdown list indentation gives module
        # code a base indent, so "column 0" is not the real class-body boundary until
        # the block is dedented. Without this, `tasks: List[Task] = []` (a module
        # variable) was captured as a PATCH field.
        for block in _python_blocks(content):
            for mb in _UPDATE_MODEL.finditer(block):
                for mf in _FIELD_DEFAULT.finditer(mb.group(1)):
                    fieldname, default = mf.group(1), mf.group(2).strip()
                    if default != "None":
                        out.append(_finding("patch_optional", WARN, label,
                                            f"PATCH model field '{fieldname}' defaults to {default} — "
                                            f"an omitted field should default to None (unchanged)."))
    return out


def check_continuity(lessons, blueprint) -> list:
    blob = " ".join(c for _l, c in lessons)
    out = []
    if blueprint.prev_ref:
        n = blob.count(blueprint.prev_ref)
        out.append(_finding("continuity", ADVISORY, "-",
                            f"references {blueprint.prev_ref!r}: {n} time(s)"
                            + ("" if n else " — no explicit bridge to the previous path")))
    if blueprint.capstone_name:
        out.append(_finding("continuity", ADVISORY, "-",
                            f"capstone '{blueprint.capstone_name}' mentioned {blob.count(blueprint.capstone_name)} time(s)"))
    return out


# ---- orchestrator ----------------------------------------------------------

def validate(lessons, exercises_by_lesson, blueprint: PathBlueprint) -> list:
    """Run every v1 check. `lessons` = [(label, joined_section_text)];
    `exercises_by_lesson` = [(label, [item dicts])]. Returns a flat Finding list."""
    findings = []
    findings += check_syntax(lessons)
    findings += check_fence(lessons)
    findings += check_exercises(exercises_by_lesson)
    findings += check_tables(lessons, blueprint.expected_persistence_objects)
    findings += check_cco_presence(lessons, blueprint.ccos)
    findings += check_server_default(lessons)
    findings += check_patch_optional(lessons)
    findings += check_continuity(lessons, blueprint)
    return findings


def load_path(db, framework_id):
    """(lessons, exercises_by_lesson) for a framework, ordered by lesson."""
    from app.domains.curriculum.models.content import ContentItem
    lessons, exercises_by_lesson = [], []
    items = (db.query(ContentItem)
             .filter(ContentItem.framework_id == framework_id)
             .order_by(ContentItem.order_index, ContentItem.slug).all())
    for ci in items:
        label = f"L{ci.order_index + 1}"
        lessons.append((label, "\n\n".join(s.content or "" for s in ci.sections)))
        exs = []
        for e in sorted(ci.exercises, key=lambda x: x.order_index):
            opts = e.options
            if isinstance(opts, str):
                try:
                    opts = json.loads(opts)
                except Exception:
                    opts = None
            exs.append({"question": e.question, "answer": e.answer, "options": opts,
                        "objective": e.objective, "slot_key": e.slot_key})
        exercises_by_lesson.append((label, exs))
    return lessons, exercises_by_lesson


# ---- the machine-readable blueprints (structured CCOs) ---------------------

BLUEPRINTS = {
    "getting-started-with-fastapi": PathBlueprint(
        slug="getting-started-with-fastapi",
        expected_persistence_objects=set(), ccos=[], prev_ref=None, capstone_name="Task",
    ),
    "building-rest-apis-with-fastapi": PathBlueprint(
        slug="building-rest-apis-with-fastapi",
        expected_persistence_objects=set(),
        ccos=["Task", "TaskCreate", "TaskUpdate"],
        prev_ref="Path 1", capstone_name="Task",
    ),
    "persistence-with-postgresql-and-sqlalchemy": PathBlueprint(
        slug="persistence-with-postgresql-and-sqlalchemy",
        expected_persistence_objects={"tasks"},
        ccos=["Task", "TaskCreate", "TaskUpdate", "TaskResponse", "TaskRepository", "get_db"],
        prev_ref="Path 2", capstone_name="Task",
    ),
    "database-evolution-with-alembic": PathBlueprint(
        slug="database-evolution-with-alembic",
        expected_persistence_objects={"tasks"},
        # get_db is a Path 3 CCO; Path 4 is migration-focused and needn't re-mention it.
        ccos=["Task", "TaskCreate", "TaskUpdate", "TaskResponse", "TaskRepository", "priority"],
        prev_ref="Path 3", capstone_name="Task",
    ),
    # Path 5 (not generated yet) — declared ahead so it is its first customer.
    "securing-the-task-api-with-jwt-authentication": PathBlueprint(
        slug="securing-the-task-api-with-jwt-authentication",
        expected_persistence_objects={"tasks", "users"},
        ccos=["User", "Task", "TaskRepository", "UserRepository", "get_current_user",
              "UserCreate", "UserLogin", "Token", "TokenData", "pwd_context", "oauth2_scheme",
              "access_token"],
        prev_ref="Path 4", capstone_name="Task",
    ),
    # Path 6 — per-user ownership: the user_id FK deferred from Path 5. Both tables persist;
    # the load-bearing new CCOs are the FK (user_id) and the bidirectional relationship
    # (back_populates), on top of Path 5's auth (get_current_user).
    "relationships-and-ownership": PathBlueprint(
        slug="relationships-and-ownership",
        expected_persistence_objects={"tasks", "users"},
        ccos=["Task", "User", "user_id", "get_current_user", "TaskRepository", "back_populates"],
        prev_ref="Path 5", capstone_name="Task",
    ),
    # First CROSS-FRAMEWORK path (ASP.NET Core, C#). The universal checks run; the
    # Python/SQLAlchemy-specific gates find nothing (no ```python, no Alembic) — that
    # coverage gap IS the experiment. Canonical entity is TodoItem (C# reserves `Task`).
    "getting-started-with-aspnet-core-web-api": PathBlueprint(
        slug="getting-started-with-aspnet-core-web-api",
        expected_persistence_objects=set(),
        ccos=["TodoItem", "TodoItemsController"],
        prev_ref=None, capstone_name="TodoItem",
    ),
    # First CONCEPT (language) course. No application, no API — the Canonical Learning
    # Objects are language concepts and the continuity artifact is playground.js. The
    # engine is almost incidental here (its Python gates find nothing); the real test is
    # whether the METHODOLOGY survives a concept-centric course.
    "javascript-basics": PathBlueprint(
        slug="javascript-basics",
        expected_persistence_objects=set(),
        ccos=["let", "const", "function"],
        prev_ref=None, capstone_name="playground",
    ),
    # JS Path 2 — data & composition (React prerequisites). Continues playground.js.
    "working-with-data": PathBlueprint(
        slug="working-with-data",
        expected_persistence_objects=set(),
        ccos=["map", "filter", "for...of"],
        prev_ref="Path 1", capstone_name="playground",
    ),
    # React Path 1 — first UI-thinking course. Continuity artifact is a COMPONENT TREE, so the
    # CCOs are the pinned component names (must persist + grow) plus React's core objects. The
    # Python gates find nothing (JSX is not ```python) — presence + continuity are the real teeth.
    # prev_ref is None: it is the first React path; the map()-from-JS-Path-2 bridge is verified by
    # hand in review, not via a generic prev_ref count. ProfileCard is the recurring tree anchor.
    "components-and-rendering": PathBlueprint(
        slug="components-and-rendering",
        expected_persistence_objects=set(),
        ccos=["ProfileCard", "StatsCard", "ActionButton", "useState", "props"],
        prev_ref=None, capstone_name="ProfileCard",
    ),
    # FastAPI Path 7 — testing the owned Task API. The suite grows on the SAME project; CCOs are
    # the testing objects (fixtures, overrides) plus the continuing entities they prove.
    "testing-the-task-api": PathBlueprint(
        slug="testing-the-task-api",
        expected_persistence_objects={"tasks", "users"},
        ccos=["TestClient", "conftest", "dependency_overrides", "get_db", "auth_headers",
              "create_task", "Task"],
        prev_ref="Path 6", capstone_name="Task",
    ),
    # FastAPI Path 8 — production patterns on the same tested API. CCOs are the cross-cutting
    # objects; contract stability + green-suite invariants are verified in review (not regex-able).
    "advanced-fastapi-production-patterns": PathBlueprint(
        slug="advanced-fastapi-production-patterns",
        expected_persistence_objects={"tasks", "users"},
        ccos=["settings", "middleware", "BackgroundTasks", "UploadFile", "lifespan", "Task"],
        prev_ref="Path 7", capstone_name="Task",
    ),
    # React Path 3 — effects & data fetching. Same tree, now on live data; CCOs are the effect
    # objects plus the anchor component the fetched data renders through.
    "effects-and-data-fetching": PathBlueprint(
        slug="effects-and-data-fetching",
        expected_persistence_objects=set(),
        ccos=["useEffect", "cleanup", "fetch", "loading", "ProfileCard"],
        prev_ref="Path 2", capstone_name="ProfileCard",
    ),
    # React Path 2 — interactivity: state, controlled forms, lifting state up. Continues the
    # Path 1 component tree (adds ProfileForm) and pins the interaction handlers onChange/onSubmit.
    "state-forms-and-lifting-state": PathBlueprint(
        slug="state-forms-and-lifting-state",
        expected_persistence_objects=set(),
        ccos=["App", "ProfileCard", "ProfileForm", "useState", "onChange", "onSubmit"],
        prev_ref="Path 1", capstone_name="ProfileCard",
    ),
    # GenAI F1 — first path of the GenAI domain (GDDD v1.1.0; blueprint FROZEN v1.0
    # 2026-08-05, docs/curriculum/blueprints/f1-llm-and-prompt-foundations.md). Concept-
    # centric foundations path: the continuity artifact is an evolving PROGRAM (the
    # ResearchAssistant CLI), no persistence. CCOs pin the capstone objects plus the code
    # stabilizers (MODEL_ID/client/ask/PRICING — the curriculum is model-independent, the
    # constants only keep code examples stable across lessons).
    "llm-and-prompt-foundations": PathBlueprint(
        slug="llm-and-prompt-foundations",
        expected_persistence_objects=set(),
        ccos=["ResearchAssistant", "AssistantConfig", "Conversation", "Message",
              "MODEL_ID", "client", "ask", "PRICING"],
        prev_ref=None, capstone_name="ResearchAssistant",
    ),
}
