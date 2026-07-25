# Onboarding a curriculum to Mentor OS

Mentor OS is **live for `Building REST APIs with FastAPI`** (the reference implementation,
activated 2026-07-25). Every future curriculum is now an **incremental onboarding task**, not an
architectural one: the engine (mastery → assertion → diagnosis → planner → Lucy presence) and the
schema are done. Onboarding a framework = give the engine **evidence** to reason over.

See [ADR 0018 + Amendment 1](../decisions/0018-mentor-os-skill-graph-schema.md) for the model and
[[mentor-os-skill-model-canonical-vs-framework]] for the invariants.

## What "activating a path" means (the 5 pieces)
1. **Canonical skills** — transferable competencies (global, `framework_id NULL`). **Reuse existing
   ones.** New ones are rare (INV-SK1) — only for a genuinely new transferable competency.
2. **Prerequisite edges** — the canonical→canonical DAG (add only if a new canonical skill was added).
3. **Lesson → skill** (`content_item_skills`) — which lessons teach each canonical skill.
4. **Exercise → skill** (`exercises.skill_id`) — the assessed evidence; this is what feeds mastery.
5. Then **real attempts** flow automatically: `progress_repository._update_mastery` reads
   `exercises.skill_id` and calls `apply_attempt_evidence` — no wiring per framework.

## Steps for a NEW framework (e.g. Django, Express, ASP.NET)
The common case is **pure evidence mapping onto existing canonical skills** — a learner's Django
"create a resource" lesson strengthens the SAME `http-api-design` node as FastAPI's, so mastery
transfers (the moat).

1. **Author the mapping** (curriculum design → human authority; Claude drafts, PO approves —
   [[curriculum-claude-builds-human-designs]]). For each lesson/exercise, pick the canonical skill it
   teaches/assesses. First ask *"is this evidence for a canonical skill we already have?"* — almost
   always yes (INV-SK1). Only propose a new canonical skill for a truly new transferable competency.
2. **Write a seed module** modelled on
   [`app/scripts/seed_rest_api_skills.py`](../../backend/app/scripts/seed_rest_api_skills.py):
   `upsert_canonical_skill` for any new skills (rare), then `tag_lesson_skill` +
   `set_exercise_skill` for the framework's evidence. Idempotent; keyed by slug/slot_key.
3. **Run it** against the target DB (content must be imported first).

## Activation commands (dev / one-time per DB)
```bash
# schema (one-time; already applied on any DB migrated to head)
docker compose up -d --build backend
docker compose exec backend alembic upgrade head          # adds exercises.skill_id + canonical schema

# map the curriculum
docker compose exec backend python -m app.scripts.seed_rest_api_skills   # → per-framework seed

# verify: a learner with attempts gets a real plan (not warming_up)
curl -s "$API/mentor/presence?surface=dashboard" -H "Authorization: Bearer $TOKEN"
```
Data-safety: the migration is a guarded, additive ALTER; the seed only writes skill/evidence rows
and `exercises.skill_id` (nullable) — **never** learner data ([[production-data-safety-rule]]).

## Verified reference (FastAPI, dev)
5 canonical skills (`input-modeling → http-api-design → response-modeling → error-handling →
rest-resource-design`), 60 exercises tagged. A demo learner
(`mentor-demo@example.com`) shows Lucy live on the dashboard: named focus, milestone celebration,
and a continuity thread. Deterministic proof: `app/tests/test_mentor_playthrough.py`.

## Still deferred (by design, not blocking)
- **Proactive push producers** (revision-due, inactivity, …) + flipping `PROACTIVE_ENABLED` — Phase B,
  gated by the (built, off) Restraint Gate.
- **LLM prose layer** — today Lucy's text is deterministic seeds; the natural-language phrasing layer
  (ADR 0020) is a later step.
- **Presence card on `/learn` and `/progress`** — the app-wide floating launcher already covers every
  page; adding the full card there is coordinated with the Learner-Experience redesign.
