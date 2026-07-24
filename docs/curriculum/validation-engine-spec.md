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

| Severity | Meaning | Blocks freeze? |
|---|---|---|
| **GATE** | deterministic, correct by construction | yes |
| **WARN** | high-signal regex heuristic | no — human decides |
| **ADVISORY** | informational structural summary | no |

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

## Explicit non-goals for v1

No LLM judging. No "dozens of checks." No new domains beyond what Paths 1–4 exercised. No auto-fixing
(the engine reports; hand-patch scripts fix). Grow it only when a new path proves a new repeatable check.
