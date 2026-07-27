> **Before starting (owner-set preconditions, 2026-07-26):**
> 1. Gate LX signed off — this change is queued *behind* LX, which stays Priority #1.
> 2. The parallel Builder session's work is merged/closed and the working tree is clean.
>    `backend/app/api/v1/content.py` and `frontend/src/services/content-service.ts` were both
>    dirty from another stream on 2026-07-26 and are exactly where this change lands — two
>    concurrent streams on those files will conflict.
> 3. Branch from `main`, not from `docs/knowledge-system` (merged in PR #24).
>
> **Run this checklist immediately before `/opsx:apply`** (owner, 2026-07-26) — it exists to stop
> hidden drift between the approved spec and the code it lands on:
> - `git status` clean, or only intentionally-modified files present.
> - `git diff` on `backend/app/api/v1/content.py` and
>   `frontend/src/services/content-service.ts` shows no unrelated pending change — both were
>   actively edited by the LX stream and are where this change lands.
> - The working branch is rebased/merged onto the latest `main`, so the spec is applied against
>   shipped LX behaviour, not a pre-LX snapshot.
> - Re-read this change's `design.md` D2 before writing the resolver — if LX or curriculum work
>   changed how lessons map to skills, the modal-assessed-skill assumption must be re-checked,
>   not assumed.
>
> The last bullet matters more than it looks: semantic drift is the real risk here, not merge
> conflicts. A clean merge that lands D2's assumption on a changed skill-tagging model would be
> silently wrong.
>
> **Ship as THREE commits, not one** (one OpenSpec change, three reviewable units — easier
> review, and each is independently revertable):
> - **Commit 1 — Schema + migrations:** §1. Both columns are inert on deploy; nothing behaves
>   differently yet.
> - **Commit 2 — Evidence pipeline:** §2 + §3 + §4 (resolver → emission → assertion wiring).
>   This is the commit that changes learner-model behaviour; keep it isolated so a rollback is
>   surgical.
> - **Commit 3 — Mentor integration, backfill, tests, close-out:** §5 + §6 + §7 + §8 + §9.
>
> Do not squash across these boundaries.
>
> ---
>
> **Handoff contract (owner, 2026-07-26).** The architecture discussion behind this change is
> **closed**. Implement it exactly as specified:
> - **Do not reopen design decisions** unless implementation exposes a *real* limitation — the
>   repo's standing rule (`project-plan.md` §6: "no architecture redesign without a demonstrated
>   limitation"). If one appears, stop and report it; do not design around it silently.
> - **Do not expand scope.** The non-goals in `proposal.md` are binding: no Practice UI, no Topic
>   Practice, no Interview Mode, no leaderboard/contests/XP, no deterministic judge, no richer
>   per-signal evidence, no variant generation.
> - **Do not redesign** the skill-attribution approach (D2), the evidence-emission point (D4), or
>   the assertion wiring (D5) — each has its alternatives and rationale recorded in `design.md`.
>
> **Report back when implementation is complete** (the work is not finished without this):
> 1. Every file changed, grouped by the three commits.
> 2. Migration details — what the Alembic revision does, and the result of running it.
> 3. Test results, including the new evidence-path tests (§6) and confirmation of §9.4 (zero
>    regression in quiz evidence).
> 4. Task completion status against this file.
> 5. **Any deviation from the approved spec**, with the reason — a silent deviation is worse than
>    a flagged one.
> 6. **Any limitation discovered** during implementation, especially anything that invalidates a
>    `design.md` decision.
> 7. Attribution coverage from §7.3, and an explicit production-readiness recommendation.

## 1. Schema

- [x] 1.1 Add `skill_id` to `LessonChallenge` in `app/models/challenge.py` — nullable UUID FK → `skill_nodes.id`, `ondelete="SET NULL"`, `index=True`, mirroring `Exercise.skill_id`
- [x] 1.2 Add `non_mcq_attempts` to `LearnerSkillState` in `app/models/learner_state.py` — Integer, `nullable=False`, `default=0` **and** `server_default="0"` (both, so `create_all` and Alembic build the same schema per CLAUDE.md)
- [x] 1.3 Generate the Alembic revision for both ALTERs (`alembic revision --autogenerate`), review the generated SQL, and confirm it contains no unintended drops
- [x] 1.4 Apply the migration locally and verify `alembic upgrade head` is a clean no-op on re-run

## 2. Skill resolution

- [x] 2.1 Add a skill-resolution helper (modal non-NULL `exercises.skill_id` for a lesson, ties broken by lowest `order_index`, returns `None` when the lesson has no tagged exercises) — one query, not N+1
- [x] 2.2 Unit-test the resolver: single skill, multiple skills (modal wins), tie (deterministic), no tagged exercises → `None`
- [x] 2.3 Populate `skill_id` in `challenge_repository.create_many` so both first-time generation and `regenerate_challenges` attribute identically
- [x] 2.4 Test that regenerating a lesson's challenge list re-derives the same `skill_id` on the new rows

## 3. Evidence emission

- [x] 3.1 In `challenge_service.grade_attempt`, when `is_submit and result["passed"]` and the challenge has a `skill_id`, call `mastery_repository.apply_attempt_evidence(..., is_challenge=True, correct=True)`
- [x] 3.2 Wrap the call in try/except with `db.rollback()` and `logger.exception`, mirroring `progress_repository.record_attempt`'s mastery hook — the attempt is already committed and must survive
- [x] 3.3 Increment `non_mcq_attempts` inside `apply_attempt_evidence` when `is_challenge=True`
- [x] 3.4 Verify `CHALLENGE_PARAMS` is the parameter set actually used on this path (it is selected by `is_challenge`; today only tests reach it)

## 4. Assertion policy wiring

- [x] 4.1 Derive `has_non_mcq_evidence` from `state.non_mcq_attempts > 0` at every `assertion_service.classify` call site — no change to `classify` itself
- [x] 4.2 Test the cap: MCQ-only evidence never reaches the Mastery rung and stays `provisional=True`
- [x] 4.3 Test the lift: with challenge evidence plus thresholds satisfied, the Mastery rung is reachable and `provisional` is `False`

## 5. Mentor recommendation

- [x] 5.1 Extend focus-item resolution in `mentor_delivery` to optionally attach a challenge for the focus skill, filtered to `ContentItem.status == published` **and** `is_generated == True`, ordered deterministically, batched like `_attach_lessons` (no N+1)
- [x] 5.2 Add the optional challenge reference to the presence response schema
- [x] 5.3 Test that a draft-lesson challenge and an ungenerated challenge are both excluded, and the focus item still carries its lesson link

## 6. Tests for the previously untested path

- [x] 6.1 Create `app/tests/test_challenge_evidence.py` — this subsystem has no direct test coverage today; these are its first
- [x] 6.2 Test: passing Submit on a skill-linked challenge moves `learner_skill_state` and increments `non_mcq_attempts`
- [x] 6.3 Test: passing Submit on an **unlinked** challenge writes no state and raises nothing (the `NULL`-tolerance contract)
- [x] 6.4 Test: failing Submit records the attempt but applies no evidence, positive or negative
- [x] 6.5 Test: a Run records no attempt and applies no evidence
- [x] 6.6 Test: an exception inside evidence application still returns the verdict and leaves the attempt committed
- [x] 6.7 Run the full backend suite and confirm no regression in existing mastery/mentor tests

## 7. Backfill and verification

- [x] 7.1 Extend `app/scripts/seed_rest_api_skills.py` to backfill `skill_id` on existing `lesson_challenges` using the §2 resolver, keeping the script idempotent as it already is
- [x] 7.2 Run the backfill against a local DB restored from a production-shaped dump; record how many challenges got attributed and how many stayed `NULL`

### ⛔ Coverage gate — STOP here and report before continuing

- [x] 7.3 Compute attribution coverage (`attributed / total lesson_challenges`) and report the raw numbers, not just the ratio
- [x] 7.4 **Decision point — this is a product gate, not an engineering one.** The wire can be technically correct and still deliver ~zero learner impact if almost nothing is tagged.
  - **≥ 60% coverage** → proceed to 7.5
  - **< 60% coverage** → PAUSE and escalate to the owner. The blocker is skill-tagging coverage of the curriculum, not this change. Shipping is still defensible (the code is inert where untagged), but it must be an explicit owner decision, not a silent one
  - **GATE FIRED (< 60%) → escalated → owner ruled SHIP INERT, 2026-07-27** (see Implementation record below)
- [x] 7.5 Manually verify end to end: submit a passing solution on a tagged lesson → skill state moves; submit on an untagged lesson → nothing written
- [x] 7.6 Confirm no learner-facing API response shape changed for existing endpoints (this slice ships no UI)

## 8. Close-out

- [x] 8.1 Update `docs/project-plan.md` — flip this item's checkbox and bump its "Last reconciled" date, per the repo's maintenance rule
- [x] 8.2 Add a CHANGELOG entry describing the wire-up and stating plainly that historical `challenge_attempts` are not replayed
- [x] 8.3 Note in the change record that regeneration still cascade-deletes learner attempts (ADR 0010-class defect, deliberately NOT fixed here) so it is not mistaken for resolved
- [x] 8.4 Run `openspec validate add-challenge-skill-evidence --strict` and archive via `/opsx:archive` once deployed
  *(validate --strict: green; DEPLOYED 2026-07-27 — merge `7f531a2`, migration `fa7bd293c9c0` at head, prod backfill run (0/12 attributed, ship-inert as ruled), acceptance: `docs/ops/production-acceptance-2026-07-27.md`; archived same day)*

## 9. Success criteria

Objectively verifiable after deployment. "Done" means every line below is checked with evidence,
not asserted.

- [x] 9.1 A passing Submit on a skill-linked challenge measurably moves that learner's `learner_skill_state` row (record before/after `p_known`)
      *(live: no row / prior 0.25 → 0.8786 = exactly `bkt_update(P_L0, True, CHALLENGE_PARAMS)`; `non_mcq_attempts` 0→1)*
- [x] 9.2 The Mastery rung is reachable — a learner with challenge evidence plus satisfied thresholds classifies above Firm, and their assertion reports `provisional=False`
      *(live: 1 challenge pass + 2 first-try MCQs → `state=strong rung=mastery provisional=False`)*
- [x] 9.3 Mentor presence returns a challenge reference for at least one weak skill, and that reference resolves to a published, generated challenge
      *(live: weak Input Modeling learner's `/mentor/presence` focus item carried `challenge_id` → "Basic Task Model", published + generated)*
- [x] 9.4 **Zero regression in quiz evidence** — existing mastery/mentor tests pass unchanged, and MCQ-only learners still classify exactly as they did before this change
      *(full suite: 671 passed locally, the 31 failures reproduce on clean `main` (env-specific); PR #28 CI green on clean Linux; `classify_state` untouched)*
- [x] 9.5 Challenge attribution coverage is measured and recorded as a number (§7.3), whatever that number turns out to be
      *(pre-e2e dev DB: 0 attributed / 0 total; post-e2e dev DB: 6/12 = 50%; structural bound: 6/146 lessons skill-tagged)*
- [x] 9.6 A passing Submit on an untagged challenge writes no learner state and raises no error
      *(live: 4 submits incl. 1 pass on an untagged challenge → zero `learner_skill_state` rows written, verdicts returned normally)*

---

## Implementation record (2026-07-27)

- **Branch/PR:** `feat/challenge-skill-evidence`, PR #28 (CI green). Three commits per the
  handoff contract: schema+migration `fa7bd293c9c0` → evidence pipeline → mentor
  integration + backfill + tests (15 new; full suite zero regressions — the 31 local
  failures reproduce on clean `main`, Windows-env-specific).
- **Coverage gate (§7.4) fired as designed:** local prod-shaped DB had **0 lesson_challenges**
  (they generate lazily on first learner open) and only **6/146 lessons (4.1%)** have
  skill-tagged exercises, so platform coverage cannot approach 60%. **Owner decision
  2026-07-27: ship inert** — the blocker is curriculum skill-tagging coverage, a separate
  deliverable; the code is a NULL-safe no-op wherever content is untagged. Sequenced next:
  React P3 release → deploy this change → curriculum skill-tagging expansion lights it up.
- **E2E verification (2026-07-27, rebuilt dev stack, real LLM judge):** challenge generation
  on a tagged lesson auto-attributed all 6 challenges to `input-modeling`; a passing Submit
  moved `p_known` 0.25→0.8786 (exact CHALLENGE_PARAMS value) and set `non_mcq_attempts=1`;
  with two first-try MCQs on top the live assertion read `strong/mastery/provisional=False`
  — the first Mastery-rung classification the platform has ever produced. An untagged
  lesson's challenges stayed NULL; 4 submits there (incl. a pass) wrote zero learner state.
  A weak learner's `/mentor/presence` returned the published+generated challenge for their
  weak skill. Learner-facing response shapes unchanged (list/grade keys identical; presence
  fields additive). Backfill idempotent: re-run reported 6/12 (50%) on the dev rows. E2E
  users purged from the dev DB afterwards (house practice).
- **⚠️ Regeneration still cascade-deletes learner `challenge_attempts`**
  (`challenge_attempts.challenge_id` is `ondelete="CASCADE"`) — the exact ADR 0010-class
  defect fixed for exercises, **deliberately NOT fixed here** (out of scope, design.md D3 /
  Risks). Deriving `skill_id` makes regeneration keep *attribution*; it does NOT make
  regeneration safe for attempt history. Do not mistake this change for having resolved it.
- **Historical `challenge_attempts` are NOT replayed** into mastery state — evidence begins
  at the wire-up (proposal, stated deliberately).
- **Post-implementation self-review (2026-07-27, adversarial reviewer over the full diff):**
  pipeline verified clean (failure isolation, resolver determinism, no N+1, NULL tolerance,
  single-writer intact, migration downgrade order, additive-only shapes). One real finding,
  **outside this change's scope and deliberately not patched here**: the **mixed-evidence
  rebuild gap** — `rebuild_and_persist` replays MCQ attempts only, so running
  `backfill_mastery_state.py` on a learner with real challenge evidence would overwrite it
  and leave `non_mcq_attempts` stale (INV-B violation for the case this wire activates).
  Tracked as a High blocker in `docs/backlog.md`; entangled with Open Question #2 (owner
  call). The release window itself never runs that script. Optional follow-up noted: a
  schema-freeze test for `PresenceItemOut` (house-convention consistency, not required).
- **Deviation log:** `assertion_service.classify` had zero production call sites, so the
  derivation landed in `mastery_repository.get_state_view` (per proposal's Impact list),
  which now exposes `rung`/`provisional` on `StateView`; §7.2 ran against the CCSS-synced
  dev DB (no local prod dump exists); evidence emission passes
  `is_first_attempt_on_item=(prior submits ≤ 1)`, mirroring the exercise hook.
