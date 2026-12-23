## 1. Skill taxonomy and tagging (F2: unblocks F1, F3, F4)

- [x] 1.1 Draft `app/curriculum_data/skills/{python,javascript,dotnet,aws}.yaml` (skills, edges, path → skill coverage) using JD/syllabus vocabulary. Get owner approval (design Q1)
- [x] 1.2 Write idempotent `app/scripts/seed_skill_taxonomy.py`. It loads the YAML, upserts global skill nodes and edges by slug, and tags lessons via `skill_collections.tag_collection` plus per-lesson overrides
- [x] 1.3 Reconcile with `seed_rest_api_skills.py` and `seed_react_skills.py`. **Changed during implementation:** they are ratified (ADR 0022, production-accepted 2026-07-27), so they are KEPT, not retired. The YAML mirrors their slugs, names, edges and lesson mapping (`ratified: ADR-0022`, enforced by `test_skill_taxonomy.py`), and `seed_skill_taxonomy` runs them first
- [x] 1.4 Run the seed on the dev DB. Verify 100% of published lessons in eligible technologies are tagged (SQL check recorded in the PR)
- [x] 1.5 Tests: the seed is idempotent (run twice → no new rows), and every YAML path slug resolves to an existing path
- [x] 1.6 Matcher alias support. Store taxonomy `aliases` per skill (a `skill_nodes.aliases` JSON column via Alembic, loaded by the seed). Make `_skill_terms` and `_best_skill` in core `roadmap/matching.py` (and the basic engine) treat aliases like names, so "OOP", "pytest", "JWT" and "Alembic" map. Add a contract test
- [x] 1.7 Mark `status: planned` skills in the DB (`skill_nodes.status` or an equivalent) so the coverage gate (3.1) and the goal page can tell a planned gap from a missing tag

> Done 2026-12-20:
> - The taxonomy is approved: 56 skills (38 active, 18 planned).
> - The dev DB seed tagged 155/155 published lessons and 1033 exercises. 258 exercises stay untagged because their lesson teaches several skills (Constitution D22, never guessed).
> - The second seed run changed nothing.
> - The audit JD now maps 13/13 requirements, with 79 path actions and 5 honest content gaps (it was 0/9 and 0).
> - The Python fresher's path starts in Python Basics.
> - Tests: backend suite 1655 passed, core engine suite 118 passed, taxonomy tests 12 passed.
> - The dev DB is unstamped (create_all), so the three columns were added with `ADD COLUMN IF NOT EXISTS`. Production goes through migration `c3e8f1a2b4d6`.

## 2. Content pool carries skills (F2)

- [x] 2.1 `serialize_pool`: emit `<tech>/skills.yaml` and a `skills:` front-matter list per lesson
- [x] 2.2 `import_pool`: upsert the taxonomy by slug, tag imported lessons, and report `unknown_skills` without aborting
- [x] 2.3 Extend `validate_pool.py` to check the skills.yaml schema and front-matter slugs
- [x] 2.4 Re-export `content_pool_sample` so the repo pool carries the taxonomy and tags
- [x] 2.5 Tests: export → import into an empty DB preserves skills and tags. An unknown slug is reported and the import succeeds
  - Done 2026-12-23. **Changed during implementation:** the tasks named the legacy Markdown pool (`pool_service.serialize_pool`/`import_pool`, front-matter, skills.yaml), whose routes are deprecated. The real pool (`content_pool_sample`, the private core pool, CCSS sync, the CI gate) is canonical JSON v2, so the work is there: `<tech>/skills.json` (`schema_version` 1, skills + edges, prerequisite closure, merged across domains), lesson `skills: [slug]`, exercise `skill: slug|null`, all optional so older pools import unchanged. One module, `curriculum/services/pool_skills.py`, used by `serialize_db_lesson`, `export_content_pool`, CCSS `_merge_into_pool` and `import_content_pool`. Import creates missing nodes/edges only, never renames a node, removes a tag or clears an exercise skill; unknown slugs → `unknown_skills`, import continues. Tags are outside `content_hash._LESSON_FIELDS`: the tagged dev DB stays 163/163 in_sync with the core pool. Validation in `pool_skills.validate_pool`, wired into `validate_pool.py` and `ci_content_gate.py` ([skills] findings). Writers now emit LF on Windows. 2.4: sample re-exported via a scratch sqlite (import → taxonomy seed → tag both lessons and their exercises `python` → export); the approved taxonomy YAML was not changed. The private core pool is NOT re-exported yet (it has someone else's uncommitted changes); it validates clean because it carries no tags. Tests: `test_pool_skills.py` (17).

## 3. Coverage gate (F2 regression guard)

- [x] 3.1 `ci_content_gate.py`: fail on untagged published lessons in eligible technologies, and on taxonomy skills with zero lessons not marked `planned`. Print the offenders
- [x] 3.2 Startup coverage summary log line per technology (skills / tagged / untagged)
- [x] 3.3 Admin Content Gaps lists untagged published lessons. Publishing an untagged lesson shows a warning
- [x] 3.4 Mapping regression fixtures (Python backend JD, Python fresher, JavaScript, certification syllabus), each with a recorded LLM extraction. Assert ≥70% mapped and ≥5 actions
- [x] 3.5 Wire the gate into CI after 1.4/2.4 are merged
  - Done 2026-12-23. One definition in `learning/services/skill_coverage.py`, read by the gate, the startup log, Content Gaps and publish. Eligible = taxonomy `onboarding_eligible: true`. An active skill counts as uncovered only where its curriculum is present (a covered path exists, or its technology for a skill with no covers), so the 2-lesson sample is not failed for paths it does not ship; `planned` is never a finding. Gate: imports the pool, then runs the approved taxonomy seed exactly as a deploy does, then reports `[coverage]` (and seed `[taxonomy]` warnings); it now prints counts by kind and up to 200 findings (was 50), and imports the challenge model the seed needs. Sample pool: PASSED. Core pool (read-only, scratch DB): 0 coverage findings (162/162 tagged after the seed); its 16 pre-existing [sections]/[exercises] findings are unrelated. Startup (dev): `python* skills=26 tagged=118 untagged=0 … uncovered active skills=0`. Publish never blocks: `ContentOut.warnings` carries the untagged note, shown as an amber banner on the lesson and framework pages; Content Gaps has an "Untagged lessons" section. 3.4: `test_goal_mapping_regression.py` with recorded extractions in `app/tests/fixtures/goal_mapping/` (the audit JD from walk-jd-f0a5f1, 9 requirements; a certification syllabus recorded on the dev stack), planned against the real taxonomy seeded onto a curriculum with the real path slugs; passes on the basic AND core engines. 3.5: already wired, because the checks live inside `ci_content_gate.py`, which ci.yml runs on `content_pool_sample`. The private core pool has no CI in this repo. Tests: `test_skill_coverage.py` (11), mapping regression (4).

## 4. Deterministic ordering and fresher bias (F3)

- [x] 4.1 Alembic data migration: unique sibling `order_index` for domains (fundamentals first per technology). Admin create/reorder assigns `max+1`
- [x] 4.2 Add `slug` as the final tiebreaker in every domain/framework/lesson ordering query (`roadmap.py`, resume walk, library)
- [x] 4.3 Path planner (core plus `engine/basic`): topological order by skill edges, with Foundation-level lessons first for `experience_level = fresher`. Within a skill, keep lesson `order_index` order: the re-run showed "Conditional Logic" before "Getting Started with Python", interleaving two paths. Put `content_gap` actions after learnable actions, not first (the JD path currently opens with 3 content gaps)
- [x] 4.4 Extend `test_engine_contracts.py`: stable order across two runs, and the fresher's Python first action comes from "Python Basics"

> Done 2026-12-20. Migration `d5f2a9c7e1b3` (domains always renumbered, fundamentals first; paths and lessons only in groups with a tie, so gaps still match the pool). The importer and content sync share `content_order.pool_ranks`, so a re-import cannot bring ties back and tied pool lessons do not show as drift. Admin create appends on a clash, and path reorder keeps `order_index` in step with `display_order`. 4.3: the planner is inherited by core, so the fix is in `goal_path_service` only: full transitive topological order, curriculum key per lesson, Foundation first for freshers, content gaps last. Added: a shared skill is learned in ONE technology (goal tech, else track, else the tech covering most skills); without it a Python fresher started on an ASP.NET lesson. Dev DB: SQL applied directly (unstamped); 7 paths and 9 lessons renumbered.

## 5. Single first-step authority (F1, F3)

- [x] 5.1 JourneyAuthority / `learner_state`: with an active goal, the next action is the first pending goal-path lesson action, with the lesson ladder applied. Resume walk only without a goal. Behind the `JOURNEY_GOAL_AUTHORITY` flag
- [x] 5.2 Emit `START_TRACK` only when the onboarding state ≠ `ready`. Add the `EMPTY_JOURNEY` act for a ready learner with no lesson action
- [x] 5.3 `_build_and_save_roadmap` → a projection of the goal path into weeks, sized by the commitment band. Remove the learner LLM fallback. Every task has a published `lesson_id`
- [x] 5.4 Frontend `journey-service.ts`: map `empty_journey` → `/goal`. Assert in a unit test that no act other than `start_track` routes to `/onboarding`
- [x] 5.5 Dashboard and `/goal` empty-journey card: "not on Praxis yet" list plus ≥1 working action (nearest track / mock interview / Lucy). No "all caught up"
- [x] 5.6 Tests: for a Python fresher, `/goal-path/current` path[0], `/learner/resume` and `/roadmap` week-1 task 1 are the same lesson id. A ready JD learner with an empty path never gets `start_track`
- [x] 5.7 Snapshot `/learner/state` for the `seed_walkthrough_learners` learners before and after, and review the diffs

> Done 2026-12-20. Flag `JOURNEY_GOAL_AUTHORITY` (default true) in config, compose and .env.example. New act `empty_journey` / reason `NO_LESSONS_FOR_GOAL` (vocabulary test amended). 6.1 was pulled in, because removing the LLM roadmap would otherwise leave goal learners stuck at `awaiting_roadmap`. 5.7 snapshot on the dev DB: 93 learners, 36 changed, all of them goal learners; every legacy learner is unchanged. 5.5 reuses `LessonsNotReady` (Lucy + mock interview + goal links). Order inside the path (Conditional Logic before Getting Started) is task 4.

## 6. Onboarding readiness, speed and idempotency (F6, F8)

- [x] 6.1 `onboarding_state.derive`: `ready` iff facts are present and an active goal with a computed path exists. Drop `has_roadmap()` from readiness. Update its tests
- [x] 6.2 `PATCH /users/me`: stop calling `_build_and_save_roadmap`. A track change clears `roadmap_data` only
- [x] 6.3 `POST /goal-path/intent` upsert: the same goal_type plus source-text hash or technology returns the existing goal. A different intent replaces it
- [x] 6.4 JD extraction returns `role_title`. Goal title = role_title, else the first sentence truncated to ≤80 characters at a word boundary
- [x] 6.5 Frontend finish: a single in-flight guard on Done, one intent call, a profile re-read, and named progress stages ("Reading your job description…", "Matching it to lessons…")
- [x] 6.6 Latency test on the dev stack: technology finish ≤5 s, JD finish ≤15 s (p95 over 5 runs). Record the numbers in the PR

> Group 6 done 2026-12-20. 6.2 deviation: a learner who has or had a goal only gets the roadmap cleared on a track change; a learner who never had a goal keeps a DB-only track rebuild (no LLM), because legacy readiness and the Profile track switch still rely on a saved track roadmap. 6.3 compares the stored normalised JD text (no hash column needed) or `technology:<slug>`. 6.4 deviation: the title is derived deterministically (`readable_title`: line, else first sentence, cut at a word boundary, max 80 chars) instead of an LLM `role_title`, so the engine contract and the Langfuse-managed prompt stay unchanged. 6.5: two refs guard Done and the build; finish = PATCH + one intent + profile re-read (no roadmap generate); named stages. 6.6 on the dev stack, 5 runs each, fresh learners: technology max 0.22 s (median 0.17 s), JD max 5.78 s (median 5.54 s). Test users `walk-lat-*@example.com` (10) to delete in 10.4.

## 7. Onboarding resume, target draft, labels and tracks (F5, F7, F8, F9)

- [x] 7.1 Alembic: `users.onboarding_progress` JSON (`welcome_seen`, `language_confirmed`, `target_text_draft`). Add it to the PATCH allowlist, GDPR export/delete, and Langfuse redaction
- [x] 7.2 Onboarding page: persist `welcome_seen`/`language_confirmed`. Persist the target draft on blur and on a debounced pause (≥40 characters, ≤20k). Restore it on load
- [x] 7.3 Resume order: welcome → language → first missing fact → target step → completion. Redirect a `ready` learner to `/goal` unless redo was started from Profile
- [x] 7.4 Labels: "Done" on whichever step finishes for this goal. Dot count = this learner's step count, with the current dot highlighted
- [x] 7.5 `GET /content/technologies?eligible_for=onboarding` with `published_lesson_count` and the `ONBOARDING_MIN_TRACK_LESSONS` filter (config.py + docker-compose.yml + .env.example). The picker shows lesson counts
- [x] 7.6 Frontend tests: refresh keeps the JD draft, a returning JD learner lands on the target step, a Skill Enhancement commitment step shows "Done", and a thin track is hidden
  - Done 2026-12-20. Migration `e7a3c5b9d2f4`; PATCH merges `onboarding_progress` key by key (unknown keys dropped, draft ≤20k → 422). Redo clears the draft but keeps `welcome_seen`/`language_confirmed`, so a redo starts at goal, not the welcome. Langfuse needed no change: the draft never reaches an LLM, and calls outside a trace are already redacted. Step rules moved to `frontend/src/app/onboarding/onboarding-steps.ts` (a Next page cannot export helpers); 7.6 is covered by the pure spec `e2e/onboarding-steps.spec.ts` plus backend `test_onboarding_progress.py` (refresh keeps draft, thin track hidden), not a browser run. Dev DB: AWS (1 lesson) is no longer offered; javascript, dotnet and python are.

## 8. Diagnostic truthfulness (F4)

- [x] 8.1 `/diagnostic/plan`: add `status` (`in_progress` | `complete` | `nothing_to_assess`), with `complete = status == "complete"`. Same in the no-goal branch (`nothing_to_assess`)
- [x] 8.2 `diagnostic-panel.tsx`: switch on `status`. "All set" only for `complete`, and a "Praxis can't check these skills yet" message for `nothing_to_assess`
- [x] 8.3 Tests: zero items → `nothing_to_assess`/false; all assessed → `complete`/true
  - Done 2026-12-21. `assessed_count` now counts every required skill the Assertion Policy can speak about; before, it counted only listed skills, and an assessed skill leaves the list, so it was always 0 and a real `complete` was impossible to tell apart. The plan also returns `unassessable` (skill names with no items). No goal → `nothing_to_assess`, `complete: false` (the old test pinned `true`; amended with this rationale). Panel: `complete` shows "All set" only right after the learner's last answer; `nothing_to_assess` shows "Praxis can't check X yet" on /goal only (`showIdleStatus`), the dashboard stays quiet; `onPending` reads `status === "in_progress"`. /goal keeps the panel mounted once it has reported, so the refresh after the last answer does not unmount the "All set" card. Checked and NOT a bug: one diagnostic answer already moves the Assertion Policy off UNKNOWN (strong or weak), so a skill leaving the check after one answer is correct. Tests: new `test_diagnostic_status.py` (5).

## 9. Auth and email (F10, F11, F12)

- [x] 9.1 Public `POST /auth/verify-email` (token-bound, rate-limited). The verify page works signed out, shows "another account" on a `sub` mismatch, and its CTA goes to the journey or onboarding
- [x] 9.2 The login 401 for an unverified email carries `error.code = EMAIL_UNVERIFIED`. The register page shows a check-inbox screen with resend for it
- [x] 9.3 `REQUIRE_SMTP_IN_PRODUCTION` (default true) in config.py, docker-compose.yml (incl. prod) and .env.example. The lifespan startup aborts in production without `SMTP_HOST`, or warns when the flag is false
- [x] 9.4 Tests: signed-out verify succeeds, `sub` mismatch is rejected, the unverified register path shows the verify screen, and the production SMTP gate aborts or warns per flag
  - Done 2026-12-22. `POST /auth/verify-email` (public, IP-metered with the register budget) and `POST /auth/verify-email/resend` (public, same reply for every address, mails only an active unverified account). Signed in as another account → 409 `VERIFY_OTHER_ACCOUNT` and nothing changes. Login 401 for an unverified email → `EMAIL_UNVERIFIED`, only after the password matched. Both /register and /login show a shared `CheckInbox` (resend, 30 s cooldown). The verify page CTA goes to /login signed out, /onboarding if not ready, /dashboard if ready. SMTP gate: `app/core/startup_checks.py::check_smtp`, first step of the lifespan; prod inherits the flag from docker-compose.yml (docker-compose.prod.yml only overrides images and logging). Tests: backend `test_auth_verify_public.py` (rate-limit case skips without Redis); frontend `e2e/auth-verify-flow.spec.ts` (API mocked, service workers blocked). ⚠ Before the next prod deploy, confirm the prod host's .env sets SMTP_HOST, or the backend will refuse to start.

## 10. Acceptance: the audit must not reproduce

- [x] 10.1 Turn the audit walkthrough into `app/scripts/first_learner_walkthrough.py`. It registers fresh learners for: JD Interview Prep, Python fresher, JavaScript, certification, abandon-and-resume, and double-submit. It asserts every scenario in the four new and modified specs, and cleans up its users
- [x] 10.2 Run it on the rebuilt dev stack. All checks must pass, and the output is attached to the PR
- [x] 10.3 Manual browser pass as a first-time learner (register → onboarding → dashboard → goal → first lesson) on desktop and mobile width. Note any copy issues
- [x] 10.4 Delete the audit's leftover dev users (`walk-*@example.com`, `lf-trace-*@example.com`)
- [x] 10.5 Update CHANGELOG and the onboarding/journey docs. Run `openspec validate fix-first-learner-onboarding`
  - Done 2026-12-23.
    - **10.1:** `app/scripts/first_learner_walkthrough.py` runs inside the backend container. It registers fresh `walk-*@example.com` learners over HTTP and covers 10 scenarios: platform (coverage, SMTP gate, tracks), auth, skipped onboarding, Python fresher, JavaScript, JD, certification, abandon-and-resume, double submit, and an off-catalog JD (empty journey). It deletes its learners and clears only the loopback register/verify throttles. It refuses production.
    - **10.2:** the first run found two real bugs, both fixed with regression tests:
      - (a) Picking a track during onboarding saved a DB track roadmap, so a learner who had answered every fact was `ready` before pressing Done, with no goal. The rebuild now runs only after onboarding (a Profile track switch).
      - (b) Two Done requests at once created two active goals. `create_from_intent` now takes a per-learner PostgreSQL advisory transaction lock.

      Final run: **68 passed, 0 failed, 1 skipped**. The skip is `EMAIL_UNVERIFIED`, because the dev stack has `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN` off; it is covered by `test_auth_verify_public.py`. The double-submit scenario was re-run 3× and passed each time. Output: `acceptance-walkthrough-2026-12-23.txt`. Timings: technology finish 0.17 s, JD 8.5 s, syllabus 7.4 s.
    - **10.3:** Playwright drove the real UI as a new learner on desktop and on iPhone SE width: register → Lucy → language → intent → track (lesson counts shown, AWS hidden) → experience → commitment ("Done", 4 dots) → completion → dashboard → /goal. Revisiting /onboarding redirects to /goal. The JD flow was run too.
      - Found a third bug: after a refresh the JD field was empty, although the draft was saved. The page restored it once from the stale persisted store user. It now reads the draft from a fresh `getProfile()`.
      - Copy notes, fixed on 2026-12-23 after the owner asked:
        - The /goal skills heading follows the goal type: "What this track covers" (technology), "What this exam covers" (certification), and "What this role needs" otherwise.
        - On a phone the beta banner is one line ("Praxis is in Beta." + Dismiss). It used to take five lines at 320px.
        - The phone header uses the bottom nav's names ("Home", not "Dash…"), with a tighter icon gap.
      - Left as is: a new learner's primary step is the skill check (ADR 0032), so the first lesson comes after it.
    - **10.4:** deleted 27 dev accounts through the app's delete path (progress cascades, Langfuse traces queued): `walk-*@example.com`, `lf-trace-*`, `new-learner@example.com`, and the Gmail test address. The seeded `walk-*@praxis924.test` learners stay.
    - **10.5:** CHANGELOG (Unreleased › Fixed), `docs/plans/onboarding-contract.md`, `docs/plans/journey-authority-contract.md` and `docs/features/content-pool.md` amended. The spec deltas now match what was built: content-pool is JSON v2 `skills.json`, and readiness keeps saved-roadmap readiness only for never-had-a-goal accounts, with a new scenario that a track picked during onboarding does not make the learner ready. `openspec validate --strict`: valid.
