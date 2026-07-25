# Checklist — Deploy Mentor OS to production

**Goal:** land the (already-built, dormant-by-default) Mentor OS engine + Lucy presence in
production safely. Landing the *code* and *activating a curriculum* are two separate, deliberately
decoupled steps — this checklist covers both, in order.

> ⚠️ **The dormancy guarantee is the whole safety story.** With zero skill-tagged content, every
> learner reads `warming_up: True` from `GET /mentor/presence` and nothing else changes — no new
> writes to any existing table, no new learner-facing surface beyond an inert card. Everything below
> up to "Activate a curriculum" ships with **zero behavioral change** for every current learner.

---

## Part A — Ship the (dormant) engine

1. **Merge to `main`.** CI (`ci.yml`) runs the full backend suite + `check_migration_drift.sh` +
   the migration-guard/schema-freeze contract tests — all Mentor OS-specific contracts
   (`test_mastery_repository`'s single-writer AST check, `test_skill_graph`/`test_skill_canonical`,
   `test_mentor_playthrough`) run there.
2. **CD** (`deploy.yml`) SSHes in, `git reset --hard`, `docker compose up -d --build`, runs
   migrations, health-checks — the standard path, nothing Mentor-OS-specific to configure.
   ⚠️ Same trap as always: CD triggers on *any* push to `main`, including a docs-only one — hold
   commits if you're mid-observation-window on something else.
3. **The 5 Mentor OS migrations run in order** (`f4b8a2c1d3e5` → `a2c4e6f8b1d3` → `b3d5f7a9c1e2` →
   `c4e6a8b0d2f4` → `d5a7c9e1b3f6`). All five are `has_table`/column-introspection-guarded — safe
   under the create_all-before-migration race (CLAUDE.md's standing gotcha). CD's
   `preflight_migration_check.py` aborts before running if the DB is unstamped; no special
   Mentor-OS handling needed.
4. **Post-deploy smoke test** (safe on real prod data — read-only, uses your own account):
   ```
   TOKEN=$(curl -s -X POST https://<domain>/api/v1/auth/token -H "Content-Type: application/json" \
     -d '{"email":"<you>","password":"<pw>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
   curl -s "https://<domain>/api/v1/mentor/presence?surface=dashboard" -H "Authorization: Bearer $TOKEN"
   ```
   Expect `{"warming_up": true, "today_focus": [], ...}` for everyone — confirms the route is live
   and correctly dormant. A `500` here is the one thing to actually investigate before Part B.

## Part B — Activate a curriculum (deliberate, reviewed, NOT automatic)

Do this **only** when a curriculum's canonical-skill taxonomy has been drafted and product-owner
approved (see [curriculum onboarding runbook](mentor-os-curriculum-onboarding.md) — the process,
not just the commands). Nothing in Part A does this for you.

1. `docker compose exec backend python -m app.scripts.<framework>_skills` — the seed for that
   curriculum (idempotent; safe to re-run).
2. **If any learners already have attempt history predating the tagging** (true for any curriculum
   that's been live a while, e.g. the shipped FastAPI V1):
   `docker compose exec backend python -m app.scripts.backfill_mastery_state` — idempotent,
   replay-only, **never modifies `exercise_attempts`**. Read its report (learners/attempts/
   skills/failures) before trusting the rollout.
3. **Verify on one real account** before declaring the curriculum live — same smoke test as Part
   A.4, now expecting `warming_up: false` for a learner with attempts on that curriculum.

## Rollback

- **Code-level:** the standard CD rollback (redeploy the previous `main` SHA). Mentor OS's own
  tables are additive and untouched by a code-only rollback.
- **Schema-level (rare — only if a migration itself needs undoing):** every migration has a real,
  guarded `downgrade()`. ⚠️ **One documented edge case:** the newest migration
  (`d5a7c9e1b3f6`, canonical-skill schema) restores `skill_nodes.framework_id` to `NOT NULL` on
  downgrade — this **fails with an explicit constraint-violation error** (not silent corruption) if
  any canonical skill rows exist (`framework_id IS NULL`), which they will after Part B. If you ever
  need to downgrade past this migration, the canonical skill rows must be removed or reassigned
  first; do not attempt on a database with real learner `learner_skill_state` rows referencing them
  without a data-migration plan.
- **Curriculum-level (the common case — "this curriculum's tagging is wrong"):** re-run the seed
  script with corrected mappings (idempotent, updates in place — see `upsert_canonical_skill`/
  `tag_lesson_skill`/`set_exercise_skill`). No migration involved; `learner_skill_state` self-heals
  on the next attempt or via `backfill_mastery_state`.
- **Full kill switch:** there isn't a feature flag to hide the presence card app-wide today (only
  the Restraint Gate's `PROACTIVE_ENABLED` gates *pushes*, which are already off). If you need to
  hide the dashboard card without a redeploy, that's a frontend-only follow-up (env-gate
  `<LucyPresence>`'s render) — not built, because nothing has needed it yet.

## What to watch after go-live

- **Logs**: `daily_plan_generated` / `mastery_milestone` / `lesson_completed` emit failures now log
  via `logger.exception` (Praxis924.Mentor / Praxis924.Progress loggers) — a spike here means Mentor
  OS's event log is silently falling behind reality; investigate before it affects Lucy's continuity
  narration.
- **Planner cost**: measured (dev, 5-skill graph) at ~40 queries / ~100ms on a cold cache-miss
  (once per learner per UTC day), ~2 queries / ~2ms warm. Bounded by the *canonical* skill-graph
  size, which is designed to stay small (INV-SK1) even as frameworks are added — but if it's ever
  onboarded to dozens of canonical skills with deep prerequisite chains, re-measure before assuming
  this still holds.
- **`/admin/analytics`** already surfaces the orphaned-attempt count (per ADR 0010) — no new
  Mentor-OS-specific dashboard exists yet; that's tracked as future work, not a gap in this release.
