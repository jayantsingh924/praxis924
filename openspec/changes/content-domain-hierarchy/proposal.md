# Content Domain Hierarchy — insert a `Domain` level between Technology and Learning Path

## Status

**Phase 1 — design for review.** No code, no migration, no deploy. This proposal + `design.md` +
`tasks.md` are the blueprint to approve before any implementation begins.

## Why

The catalog is two structural levels — **Technology → Framework** (shown to users as "Learning
Path") → Lesson → Section → Exercise. For an ecosystem technology this conflates two different
things into one entity:

- **Specialization** — Python is not one subject. It is Core Language, Web Development, Data
  Science, AI, Automation, Testing, Deployment. These are distinct *knowledge domains*.
- **Progression** — within Web Development there is an ordered course: Flask → Django → FastAPI.

Today a "Learning Path" is forced to carry both. The result is visible in production right now:
the Python technology has **6 flat learning paths, 5 of them empty**, because the syllabus
generator has no place to express "these paths belong to the Web domain, those to Data Science."
The generator invented parallel paths with nowhere to group them.

This is a structural limit, not a content bug. It cannot be fixed by better prompts — the model
has no level to put a domain on.

## What changes

Insert one new entity, **`Domain`**, between Technology and Framework:

```
Technology → Domain → Framework (Learning Path) → Lesson → Section → Exercise
```

- **`Domain`** = a specialization inside one technology (Web Development, Data Science, …). New
  table, new CRUD, new admin/learner navigation level.
- **`Framework`** (Learning Path) re-parents from Technology to Domain: `Framework.technology_id`
  becomes `Framework.domain_id`.
- **Lesson, Section, Exercise are unchanged.** They key off `framework_id`, which keeps its own
  primary key — inserting a level above Framework does not touch them.

The AI curriculum generator gains a tier: for a technology, first design its **domains**, then the
**learning paths** within each domain, then the **lessons** within each path — core-before-
specialization ordering enforced.

## Scope

In: the `Domain` model + migration, repository/service/API changes to re-parent Framework, admin +
learner UI for the new level, the AI planner's domain tier, content-pool V1↔V2 import/export, and a
production data migration that moves every existing Framework into a default Domain (**zero data
loss**).

Out (explicitly deferred, noted in `design.md`): scoping a learner's `learning_track` to a domain
(stays a technology), adding `domain_id` to `ChatSession`, and giving the decoupled
`taxonomy_entries` table a domain tier. None are required for the hierarchy to work.

## The one non-negotiable

**No data loss.** Production holds real (if small) content and 22 accounts. Every existing
Framework, Lesson, Exercise, and learner `ExerciseAttempt` must survive. The migration is
expand/contract with a verified backup, exactly like the exercise-identity migrations that shipped
this cycle — never a drop-and-recreate.

See `design.md` for the full architecture, ER model, migration strategy, API/UI/AI changes,
risks, and the phased rollout. See `tasks.md` for the implementation breakdown.
