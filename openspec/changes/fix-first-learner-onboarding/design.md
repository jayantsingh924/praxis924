## Context

The 2026-12-20 audit ran three fresh learners through the live Docker stack via the same API calls the onboarding page makes. Observed state:

- **Skill graph:** `skill_nodes` holds 7 rows. `content_item_skills` tags 8 of 155 published lessons. The content pool format has no skill information, so every fresh or imported instance starts with an empty graph. `seed_rest_api_skills.py` and `seed_react_skills.py` exist but cover single paths and were not run here.
- **Goal engine:** `goal_path_service` and the engine `path_planner` map requirements to skill nodes. With no nodes, a Python-backend JD mapped 0 of 9 requirements. "Skill Enhancement → Python" mapped only to "Agentic AI", the one Python-adjacent node.
- **Three "first step" authorities:**
  - the goal path (`/goal-path/current`)
  - Resume/JourneyAuthority (`/learner/state`, which walks the domain tree by `order_index`)
  - the legacy roadmap (`users.roadmap_data`, built by `_build_and_save_roadmap`, which falls back to an LLM plan with no `lesson_id` when there is no track)

  All three Python domains have `order_index = 0`, so FastAPI wins the tie.
- **`onboarding_state.derive`:** returns `ready` from required facts plus `has_roadmap()` (the legacy blob). `journey_authority._from_resume` maps `track_start` to `START_TRACK`, which the frontend sends to `/onboarding`, whatever the onboarding state.
- **`PATCH /users/me`:** calls `_build_and_save_roadmap` synchronously when the track changes. For a JD learner, the final PATCH spent 11.5 s on an LLM roadmap that nothing uses.
- **`/diagnostic/plan`:** `complete = next_item is None`.
- **Frontend:** onboarding resume uses only the four facts. Welcome and language are local state. The target text is never persisted before submit. The register page maps every 401 to the "already have an account" message. Verify-email needs an auth token.

Constraints:
- Project conventions: thin routers → services → repositories; new tables via `create_all`, ALTERs via Alembic.
- The engine lives in private `praxis924-core`, and the public `app/engine/basic` must keep working.
- The product owner approves curriculum taxonomy.

## Goals / Non-Goals

**Goals:**
- Fix all twelve findings (F1–F12 in the proposal) so that re-running the audit walkthrough produces none of them.
- Make the goal path the one source of "what next" for a learner with an active goal.
- Make the skill graph portable (pool) and protected (CI gate), so the gap cannot silently return.

**Non-Goals:**
- Generating new lessons to fill unmapped requirements. Content gaps stay an admin workflow.
- Redesigning onboarding's visual language or Lucy's copy beyond the labels named in the specs.
- Removing the legacy roadmap page. It stays, as a projection.
- Paid-provider or LLM quality changes to JD extraction. Only its title output is touched.

## Decisions

### D1. Taxonomy as reviewed data, tagging by collection plus review
Each eligible technology gets an `app/curriculum_data/skills/<tech>.yaml` with skills, edges, and the paths or lessons each skill covers. A single idempotent `seed_skill_taxonomy` script loads all of them and tags lessons through the existing `skill_collections.tag_collection` (path-level), plus per-lesson overrides.
- **Alternative: the frozen automated LLM extractor.** Rejected. It was frozen for unreliable taxonomies, and the owner must approve.
- **Alternative: hand-tagging all 155 lessons in admin UI.** Too slow and not reproducible.
- An LLM may draft the YAML. The owner approves it before merge.

### D2. Pool carries taxonomy and tags
`<tech>/skills.json` plus a `skills` list on each lesson and a `skill` on each exercise, in the canonical JSON v2 pool (see the content-pool spec; changed during implementation from the deprecated Markdown pool's `skills.yaml` and front-matter). Import is idempotent by slug. This is what fixes "fresh instance has no graph" permanently. The seed in D1 then becomes a one-time backfill that also writes the pool.

### D3. Coverage gate
`ci_content_gate.py` fails on untagged published lessons in eligible technologies, and on taxonomy skills with zero lessons that are not marked `planned`. Startup logs the coverage summary. The publish action warns, and the lesson appears in Content Gaps as untagged. Publishing is not hard-blocked, because admins publish in bulk during generation.

### D4. One authority: goal path first, Resume as fallback
`learner_state` / JourneyAuthority, when the learner has an active goal:
1. The next action is the first *pending* action of the goal path that points at a lesson.
2. Lesson-ladder logic (read → quiz → practice) still applies within that lesson.
3. Resume's track walk is used only when there is no active goal.

`_build_and_save_roadmap` becomes a projection of the goal path into weeks, sized by the weekly-commitment band. The LLM fallback is removed for learners, so every task has a `lesson_id`.
- **Alternative: make Resume authoritative and derive the goal path from it.** Rejected, because the goal path is the only one that knows the JD and the evidence.

### D5. Ready means goal computed
`onboarding_state.derive` → `ready` iff the required facts are present and an active goal exists whose path was computed (`goal.path_computed_at` or an equivalent existing marker). `has_roadmap()` is no longer part of readiness.

`journey_authority`: emit `START_TRACK` only if the onboarding state is not `ready`. For a ready learner with an empty path, emit a new act `EMPTY_JOURNEY`. It maps to card `empty_journey` → href `/goal`, which renders the honest empty state with links.

### D6. Deterministic ordering and fresher bias
- An Alembic data migration backfills a unique `order_index` per sibling domain, with fundamentals first for each technology. Admin create/reorder assigns `max + 1`.
- Ordering everywhere adds `slug` as a final tiebreaker.
- In the path planner, when `experience_level = fresher`, required skills are topologically ordered by skill edges, then Foundation-level lessons come first. The edges from D1 encode "fundamentals before FastAPI".

### D7. Onboarding PATCH does no LLM work
`PATCH /users/me` no longer calls `_build_and_save_roadmap`. A track change clears `roadmap_data`, and the roadmap is projected on demand from the goal path (D4). The Profile track change keeps working because the projection is cheap and has no LLM. Finish = one `POST /goal-path/intent` (idempotent, D8) plus a profile re-read.

### D8. Idempotent goal creation and readable titles
`POST /goal-path/intent` upserts. If an active goal with the same `goal_type` and the same normalised source text (hash) or the same `technology_slug` exists, it returns that goal. A different intent archives the previous active goal and creates a new one, which is the current replace semantics.

The frontend disables Done while the request is in flight. JD extraction returns a `role_title`. Fallback: the first sentence truncated to 80 characters at a word boundary.

### D9. Onboarding progress stored server-side
Add `onboarding_progress` (JSON) to the user: `{welcome_seen, language_confirmed, target_text_draft}`. This needs an Alembic ALTER. It is written through the existing `PATCH /users/me` allowlist. Resume order:
1. welcome
2. language
3. first missing fact
4. target step if the goal needs target text and no goal exists
5. completion

The target draft is capped at 20 k characters. It is learner content, so it is included in GDPR export/delete and is never sent to Langfuse unredacted.

### D10. Track eligibility
`GET /content/technologies` gains `published_lesson_count`. The onboarding filter uses `ONBOARDING_MIN_TRACK_LESSONS` (default 5) server-side via `?eligible_for=onboarding`, so the rule lives in one place.

### D11. Diagnostic status
`status = complete` if `assessed_count > 0` and no skill has items left unassessed. `nothing_to_assess` if no skill needing assessment has items. Otherwise `in_progress`. `complete = (status == "complete")`. The panel switches on `status`.

### D12. Auth fixes
- **Verify link:** the confirm endpoint gets a public variant `POST /auth/verify-email` that trusts the signed token (`sub` plus `email` binding, type, expiry). It needs no session, because the token is the proof, and it is rate-limited per IP.
- **Signed-in with a different `sub`:** the page shows the "another account" message.
- **Register page:** special-cases the 401 whose `error.code` is `EMAIL_UNVERIFIED`. The backend adds that code, and the message is unchanged.
- **SMTP:** a startup check in `main.py` lifespan, gated by `REQUIRE_SMTP_IN_PRODUCTION` (default true).

## Risks / Trade-offs

- **[The taxonomy is a curriculum decision and can be wrong]** → The owner approves the YAML. The mapping regression fixtures (skill-graph-coverage spec) catch regressions, and Content Gaps shows unmapped demand.
- **[Changing JourneyAuthority affects every existing learner's dashboard]** → It applies only when an active goal exists. Snapshot-test `/learner/state` for the existing seeded walkthrough learners (`seed_walkthrough_learners.py`) before and after. Release behind `JOURNEY_GOAL_AUTHORITY` (default on in dev, then on in prod after a check).
- **[Removing the LLM roadmap leaves learners with an empty goal path with no roadmap at all]** → That is intended and honest. The D5 empty state gives them actions. The skill graph (D1) makes this rare.
- **[Engine logic in private core diverges from `engine/basic`]** → Both engines must pass the same contract tests in `test_engine_contracts.py`, extended for ordering and mapping.
- **[Domain `order_index` backfill changes the library browse order]** → This is desirable. Fundamentals first is the intended order. Announce it in CHANGELOG.
- **[The target-text draft stores learner PII]** → It is covered by export/delete. Retention follows the goal.

## Migration Plan

1. Alembic: `users.onboarding_progress` JSON nullable, and a domain `order_index` data backfill.
2. Deploy the backend with the taxonomy seed. Run `seed_skill_taxonomy` once per environment, which is idempotent, then export the pool so the repo pool carries tags.
3. Enable the CI gate after step 2 is merged. Otherwise CI fails on the current data.
4. Frontend deploys after the backend, since it needs the `status` field, `published_lesson_count` and the `EMPTY_JOURNEY` act.
5. **Rollback:** the `JOURNEY_GOAL_AUTHORITY` flag off restores Resume authority. The taxonomy and tags are additive. The SMTP gate can be relaxed by flag.

## Open Questions

- **Q1 (owner):** approve the per-technology skill lists. Draft lists will be prepared as part of task 1.
- **Q2 (owner):** the AWS and .NET thresholds. With the default of 5, AWS (1 lesson) is hidden from onboarding and .NET (6) stays. Confirm.
- **Q3:** whether the engine path planner changes land in `praxis924-core` first, or whether the public basic engine leads. Default: core first, basic mirrors.
