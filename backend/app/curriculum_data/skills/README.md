# Canonical skill taxonomy

**Status: approved by the product owner on 2026-12-20.** OpenSpec `fix-first-learner-onboarding`, task 1.1, design Q1.

The goal engine plans a learner's journey from these skills:
- It maps each JD, syllabus or technology requirement to a skill.
- It finds the lessons tagged to that skill.

A lesson with no skill is invisible to every goal. A requirement with no skill is shown as "not on Praxis yet". Before this draft, 8 of 155 published lessons were tagged.

## Files

| File | Holds |
|---|---|
| `_shared.yaml` | Technology-independent skills: REST API, Testing, SQL, Git… Lessons from several technologies attach to the same node, so mastery transfers (INV-SK1) |
| `python.yaml`, `javascript.yaml`, `dotnet.yaml`, `aws.yaml` | Skills specific to one technology |

## Naming rule (important)

The engine's matcher (`praxis924_engine/roadmap/matching.py::_best_skill`) is strict. A requirement maps to a skill only in these cases:
- the skill **name equals** the requirement label or a JD term, or
- **every word of the skill name** appears in the label.

So names use the words a job description uses:
- "Testing" catches "Unit Testing" and "Integration Testing".
- "REST API" catches "REST API Development".
- "Python" catches "Python".

Internal concept names like "Input Modeling" never match a JD. `aliases` cover abbreviations and tool names: OOP, pytest, JWT, Alembic. Aliases need matcher support (task 1.6). Until that lands, only names match.

## Entry format

```yaml
- slug: testing                 # stable forever: learner evidence is keyed by it
  name: Testing                 # JD vocabulary (see rule above)
  description: ...
  level: foundation             # foundation | intermediate | professional (fresher ordering)
  status: active                # active = has lessons; planned = no lessons yet (honest gap)
  aliases: [pytest, unit testing]
  prerequisites: [python]       # skill slugs; edges drive path ordering
  covers:                       # what TEACHES this skill
    - path: testing-the-task-api            # every published lesson of the path
    - lesson: best-practices-and-code-review/automated-quality-gates-in-ci-cd   # <path-slug>/<lesson-slug>; unique (one lesson)
  ratified: ADR-0022            # optional: a frozen node; see "Ratified nodes" below
```

A lesson may teach more than one skill. Each published lesson in an onboarding-eligible technology must appear under at least one skill. The coverage gate enforces this (task 3.1).

## Ratified nodes (ADR 0022)

The REST skills from `seed_rest_api_skills.py` and the React skills from `seed_react_skills.py` are frozen evidence identities. They are owner-locked and were accepted in production on 2026-07-27. They appear here **unchanged** and are marked `ratified: ADR-0022`:
- their slug, name and edges between ratified nodes
- their lesson mapping, as a superset of the script's

`test_skill_taxonomy_yaml.py` enforces this. Those scripts stay the source of truth for their exercises' `skill_id`. `seed_skill_taxonomy` runs them first. This file only adds aliases, levels, extra lesson tags, and edges from new nodes (for example `javascript` → `ui-composition`).

JD vocabulary reaches the ratified nodes in two ways:
- through **aliases** ("hooks" → `effect-synchronization`, "pydantic" → `input-modeling`)
- through **umbrella** skills that tag the same lessons ("REST API", "React")

The ratified `error-handling` sits after `response-modeling` in the REST chain. Python's language-level exceptions are therefore a separate skill, `exception-handling`, so a fresher is never routed through FastAPI first.

## Pre-existing nodes

Four nodes already in the database have no lessons: `angular`, `collaboration`, `cloud-engineering` and `retrieval-augmented-generation`. They are kept as `planned`. None is deleted, because `learner_skill_state` and demand events may reference them.
