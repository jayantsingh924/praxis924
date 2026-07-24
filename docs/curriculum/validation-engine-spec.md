# Curriculum Validation Engine — v1 spec

> **Bounded on purpose.** v1 consolidates ONLY the checks already proven across FastAPI Paths 1–4 —
> the ones I kept re-writing as throwaway scripts (`verify_p4.py`, `cont4.py`, `tblrefs.py`,
> `continuity.py`). It is NOT a platform project and must not try to solve future problems.
>
> Goal, verbatim: *"take the checks we already repeat by hand and by script, and consolidate them into
> one reusable, blueprint-driven validator."*

## The one rule: verify, don't judge

A validator states a fact against the blueprint. It does not have opinions.

- ✅ Good: `expected table 'tasks', found 'task' in op.add_column → FAIL`
- ❌ Bad: `"this lesson doesn't feel continuous"` — that is a judgement; if we ever want it, it is
  **advisory**, never a gate, and in v1 we do not build it at all.

**No LLM in v1.** Everything is deterministic or a bounded regex heuristic. The LLM-advisory tier exists
in the architecture but is deliberately empty in v1 — per the authority model, the LLM is a component,
never authority ([[llm-reviewers-flag-never-mutate]]).

## Three severities

| Severity | Meaning | Authority | Blocks freeze? |
|---|---|---|---|
| **GATE** | deterministic, correct by construction | **machine** | yes |
| **WARN** | high-confidence heuristic | **human** decides | no |
| **ADVISORY** | educational observation | none | never |

## Anti-feature-creep filter (the load-bearing discipline)

When a new issue appears, the first question is NOT "add it to the validator?" — it is **"is this a
repeatable pattern that could occur in ANY framework?"**. If no → manual review, leave the engine
alone. If yes → validator candidate. A validator earns its place by recurring, not by being possible.
Grow the engine only when a new path *proves* a new repeatable check.

## v1 checks

**GATE (deterministic):**
1. `syntax` — every ```python block parses (dedented).
2. `fence` — no section wrapped in an outer ```markdown fence.
3. `exercises` — `exercise_validators` clean (duplicate/equivalent options, unparseable answers,
   duplicate questions). Reuses the existing gate.
4. `tables` — every table name used (Alembic `op.*_column`, `__tablename__`, `table_name = '...'`,
   psql `\d`) is in the blueprint's `expected_tables`. (This is the check that caught Path 4's
   `task`→`tasks` drift.)

**WARN (heuristic):**
5. `cco_presence` — each name in the blueprint's `ccos` appears at least once; a CCO that never
   appears is likely renamed or dropped.
6. `server_default` — a SQLAlchemy `Column(..., nullable=False, default='...')` with no
   `server_default` (the CLAUDE.md gotcha: the DB-level default must be on the model too).
7. `patch_optional` — a field in a `*Update` (PATCH) model with a non-`None` literal default
   (an omitted PATCH field must mean "unchanged").

**ADVISORY (structural summary, no LLM):**
8. `continuity` — does the path reference its predecessor (`prev_ref`) and carry the capstone name?
   Presence counts only. Informational.

## Blueprint inputs (the specification the engine validates against)

Per path, a small structured object — this IS the machine-readable half of the blueprint's
Critical Continuity Objects:

```python
PathBlueprint(
    slug="database-evolution-with-alembic",
    expected_tables={"tasks"},
    ccos=["Task", "TaskCreate", "TaskUpdate", "TaskResponse", "TaskRepository", "get_db", "priority"],
    prev_ref="Path 3",
    capstone_name="Task",
)
```

CCOs move from free-text prose (the seed capstone) into structured data the engine can enforce —
closing the loop between "blueprint = specification" and "generator = implementation".

## Where it runs

`python -m app.scripts.validate_curriculum --framework <id>` → a report grouped by severity, exit
non-zero if any GATE fails. Slots into the workflow between generate and structural review:

```
Blueprint → Generate → Validation Engine (gate/warn/advisory) → Structural Review → Domain Review → Freeze
```

## v1.1 candidate checks (observed, NOT yet built — awaiting recurrence)

The evidence pipeline: `observed → repeated → evidence → validator`. A pattern seen ONCE is logged here,
not added. It graduates to a real check only when a second path (or a different framework) reproduces it.

| Candidate | First observed | Status |
|---|---|---|
| **DB-backend drift** — `DATABASE_URL`/engine silently switches backend (e.g. Path 5 L1 used `sqlite:///` after Paths 3–4 established PostgreSQL). Repeatable across any framework. | FastAPI Path 5 L1 (2026-07-24) | **1 occurrence — candidate.** Hand-patched for now; build the check only if it recurs. |
| **Deprecated-import drift** — e.g. `sqlalchemy.ext.declarative` vs `sqlalchemy.orm`. Seen in Paths 3, 4, 5 but always hand-patched; framework-specific, so weigh whether it belongs in a generic engine or a per-framework rule pack. | Paths 3–5 | watching |

## v2 architecture direction (design ONLY after cross-framework evidence — NOT built)

v1 is deliberately frozen (bugfix-only) until at least one non-Python framework runs through it. When
that evidence exists, the intended shape is **Universal Core + Framework Adapters**, NOT per-framework
validators:

```
Validation Engine
├── Universal Core        (fence, exercise validity, CCO presence/drift, table/name consistency —
│                          framework-agnostic; already the bulk of v1)
├── Framework Adapter     (exposes a framework's semantics to the core, one per framework)
│     ├── FastAPI         (python-syntax via ast, SQLAlchemy/Pydantic patterns — the parts of v1
│     │                    that are Python-specific move HERE)
│     ├── ASP.NET         (C#/EF Core/attribute semantics)
│     └── …
└── Advisory Layer
```

"Adapter", not "rule-pack": the engine stays one engine; an adapter merely teaches the core how to read
a framework. The cross-framework run (ASP.NET Core, Controllers) is the experiment that produces the
evidence for this split — its measurable success criteria: universal gates still useful · framework
gaps correctly identified as gaps (not false positives) · false-positive rate very low · methodology
survives. Do not design v2 before that data exists (stabilize before expanding).

## Explicit non-goals for v1

No LLM judging. No "dozens of checks." No new domains beyond what Paths 1–4 exercised. No auto-fixing
(the engine reports; hand-patch scripts fix). Grow it only when a new path proves a new repeatable check.
