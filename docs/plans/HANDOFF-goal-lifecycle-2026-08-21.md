# Handoff — Goal lifecycle, journey authority, content supply, diagnostic (2026-08-20/21)

**Nothing here is committed.** This working tree also contains other sessions' changes; the
grouping below exists so this work can be committed without dragging theirs along.

## What shipped

| Slice | Verification |
| --- | --- |
| Goal-to-Path P0 (relevance / personalization / adaptation) | tests + **browser** (4 actions -> 1 after 8 real attempts) |
| Goal creation flow (`/analyze` -> review -> build) | tests + **browser** |
| `needs_assessment` (no evidence != weak evidence) | tests + **browser** |
| One active goal / one active journey (+ `goal_type` from onboarding) | tests + **browser** |
| Onboarding reset (destination cleared, evidence kept) | tests + **browser** (incl. Profile UI) |
| `GET /roadmap` no longer self-generates (the reset leak) | tests + **browser** |
| Journey Authority — the goal owns `/journey`, Continue, Mission | tests + **browser** (110-lesson track journey -> 4 goal actions) |
| LLM requirement extraction | tests (stubbed) + **one real-provider run** |
| Content coverage, demand queue, "Not modelled yet" | tests + **browser** |
| Canonical skill creation + reuse-first admin pipeline | tests + **browser** (one tagged lesson -> three learners' journeys) |
| Diagnostic evidence contract + session (ADR 0032) | tests + **browser** |
| Diagnostic evidence -> Today's Mission | tests + **browser** |

**Backend: 1481 passed, 6 skipped. Frontend: builds clean.**

## Test-verified only (NOT browser-verified)

- **Real-model extraction quality beyond one JD.** One live run on a React JD returned 5 of 6
  requirements mapped correctly (the 6th, Kubernetes Operators, is genuinely unmodelled).
  Everything else about extraction is proved with a stubbed provider, on purpose — CI must not
  depend on someone else's rate limiter.
- **Legacy-learner journey branch.** Covered by tests; never exercised in a browser against a
  learner who predates goals.

## Two legs the final E2E did NOT complete

Do not describe either as verified:

1. **Onboarding -> outcome** — the wizard driver stalled in the final run; the learner reached
   a goal via `/goal` instead. Verified separately earlier, not end-to-end.
2. **draft -> generate -> publish** — the admin-created draft was deliberately empty, so the
   lesson page correctly offered no Publish. The supply loop was proved through the
   reuse-first route (tagging an existing published lesson) instead.

## START HERE (next session) — Learner happy-path UX pass, NOT GREEN

**Read this section first, then continue ONLY the pending items below. Do not redesign the
architecture.** `Intent -> GoalTarget -> Goal Path Engine -> Journey Authority -> Diagnostic ->
Mentor OS` is settled and correct; `learning_track` and `roadmap_data` must not become
authoritative again. What is missing is that the UI does not yet *tell the learner the story*
the backend is already computing.

The owner tested the real flow and reported: after submitting a JD the learner lands on the
Dashboard showing an unrelated mission, `/goal` shows a generic "Interview Prep" label for a
job-switch goal, and 15+ "Not covered by Praxis yet" rows overwhelm the page.

### DONE in this pass (deployed 2026-08-22)

1. `covered_skills` added to `GoalPathSummary` (a duplicate declaration briefly broke the
   build; fixed). Frontend builds and is deployed.
2. Onboarding completion CTA is now **"See my path" -> `/goal`** (dashboard only on failure),
   and the build button says **"Understanding your role…"** for JD intents.
3. `/goal` leads with a **"What Praxis understood"** section: target, why you're here,
   `N required · N Praxis can teach · N not covered yet`, and the skill chips.
4. Intent-specific labels (`job_switch` -> "Moving into a new role"), replacing the raw enum.
5. Backend coherence fixes shipped earlier the same day: mission recommendations are scoped to
   the goal's skills (the "Effective Code Review Practices" leak), `/journey` never shows the
   legacy "Map my road" empty state for a goal journey, and goal titles skip JD section
   headers ("Position Summary").

⚠️ **Items 2–5 have NOT been seen in a browser.** The owner's screenshots predate their
deploy, so the stale-mission fix in particular is still unproven in the UI.

### The owner's UX verdict (2026-08-22) — the page informs, it does not DECIDE

> "Dashboard ne learner ko information de di hai, decision nahi diya."

A first-time learner must understand four things in five seconds, in this order:

```
1. My goal          Applied AI Full Stack Engineer II (AWS)   (from the JD you shared)
2. What Praxis understood   4 skills it can teach — named
                            16 others not covered yet — COLLAPSED, not dumped
3. What Praxis does not know yet   "We don't know what you already know."
4. My next action   [ Start assessment ]        <- ONE primary CTA
```

Two concrete confusions from the real screen, both worth fixing at the source:

- **"Start here · 4 actions" led with three `Validate …` items** on a brand-new goal. The
  learner's reaction is *"I haven't studied anything — validate what?"*. Validate actions are
  correct given prior evidence, but on a FRESH goal they must not be the first thing shown;
  they belong after the assessment, when the learner knows why they exist.
- **18 skill chips + "16 not covered yet"** makes the page read as a data dump. Keep the
  covered skills visible and the uncovered ones behind a disclosure.

⚠️ **"Preparing for interviews" on a job-switch goal is probably a DATA bug, not a label bug.**
`job_switch` already maps to "Moving into a new role", so a goal showing the interview label
almost certainly has `goal_type = "interview_prep"` stored. The likely cause: `/goal`'s "Build
my path" calls `createFromJd`, which does **not** send `goal_type`, so the service falls back
to `user.goal` — the profile answer, which may be stale or from a different intent.
**Check the stored `goal_type` before touching any copy**; changing the label alone would hide
this.

### The acceptance criterion (owner, 2026-08-22)

A fresh learner pastes a JD and, **without any developer explaining anything**, understands
within 5–10 seconds:

> "Praxis ko mera target samajh aa gaya hai. Ab ye mujhse kuch questions pooch kar decide
> karega ki mujhe kya padhna hai."

If that feeling is not there, it is **not green** — regardless of how many tests pass. Judge
every screen by one question: *does the learner know why they are here and what to do next?*

### Item 0 + Item 1 — GREEN (2026-08-22/24)

**Item 0 — explicit intent beats the stale profile answer.** Root cause was not the fallback:
`/goal`'s build never sent `goal_type`, so `create_from_jd` inherited `user.goal` — an
onboarding answer from another day. That is why a job-switch goal read "Preparing for
interviews"; the DB genuinely held `interview_prep`. The review step now has a
**"Why are you doing this?"** picker, the client always sends the confirmed intent, and the
fallback survives for callers that truly have none. Pinned by
`test_explicit_intent_always_beats_the_stale_profile_answer`. Verified live: profile stayed
`interview_prep` while the new goal was created as `job_switch`.

**Item 1 — the dashboard asks before it recommends.** The SAME `DiagnosticPanel` `/goal` uses
is mounted on the dashboard (no second surface, no duplicate state machine); it reports
whether anything is pending, and `<MissionLine />` is withheld while it is. Skills are named,
not counted. Browser-verified end to end: `needs_assessment 4 -> 3 -> 2 -> 1`, CTA disappears,
**Today's Mission appears and belongs to the goal path**, survives refresh, no legacy/track
lesson leaks in.

> It stops at **1, not 0, and that is correct**: the last required skill has NO diagnostic
> items (`NO_ITEMS` — the skill exists, no exercise is tagged to it), so it cannot honestly be
> assessed and correctly stays `needs_assessment`. **`1 remaining` is not `1 assessable`.**
> Manufacturing a second goal just to watch the number reach 0 would be artificial
> verification. That skill is already surfaced as supply demand by Content Coverage.

**Two real defects fixed while closing Item 1** (both found by tests/browser, not by review):

1. *A gate with no exit.* Straight after a diagnostic, thin evidence puts skills in
   `needs_validation`, whose action carries no lesson — so a lesson-only mission went empty at
   exactly the moment the learner finished answering. `mission_composer` now surfaces the goal
   path's own first `validate` action instead of inventing one.
2. *A best-effort helper rolling back its caller.* `_invalidate_daily_plan` called bare
   `db.rollback()` on failure, which can discard work the caller had already done. Now scoped
   to `db.begin_nested()`.

**A test-quality trap worth remembering:** `test_answer_is_refused_once_the_skill_is_no_longer_unknown`
started failing (200 instead of 422) with no product change. Cause: the test wrote evidence at
a frozen `NOW` while the endpoint uses the real clock, and one day of decay took certainty from
0.875 to 0.179 — under `CERTAINTY_UNKNOWN`, so the skill legitimately read as UNKNOWN. The
guard and the fixture were both correct; the test measured **decay**, not the guard. It now
writes evidence on the endpoint's clock and asserts its own premise first. **Do not "fix" a
date-dependent failure by weakening the assertion.**

> ⚠️ Open product question, deliberately NOT decided: *should thin evidence expire into UNKNOWN
> overnight, letting the diagnostic re-ask a skill the learner just proved?* That is a Mentor
> OS / decay decision (`assessed once != forever known`), not a diagnostic-contract one.

**Playwright note:** headed runs render in a fixed 1280x1000 canvas because the scripts pass
`viewport` to `newContext`. For a genuinely maximized window use
`launch({headless:false, args:["--start-maximized"]})` **with** `newContext({viewport: null})` —
`--start-maximized` alone does nothing while a viewport is set.

### Item 2 — GREEN (2026-08-24)

`/goal` now reads as four beats: **my goal -> what Praxis understood -> what Praxis doesn't
know yet -> ONE next action.** Four stat tiles became a single honest line
(`N required · N Praxis can teach · N not covered yet`); the uncovered requirements moved into
a collapsed disclosure (honest, one click away, no longer drowning the page); and while
anything is unassessed the diagnostic panel is the ONLY call to action — the lesson list is
withheld, because offering lessons *and* an assessment gives the learner two answers to "what
now?", and the lesson list is the less honest one (a plan built without evidence).

**The part that mattered more than the layout:** the screen was showing a *wrong*
understanding. An AWS / Applied-AI JD listed `.NET` and `C#` as required skills. A probe with
the LLM mocked proved the model was innocent — the deterministic literal matcher produced them:

```
JD contains '.net' / 'c#' -> False
LITERAL PASS ONLY:  .NET  terms=['net']   ← "Kuber-net-es"
                    C#    terms=['c']     ← matches any prose
```

`_norm` stripped the punctuation that *is* those names' identity. Fixed by a shared
`services/term_matching.py` with two rules — **boundaries, not substrings** and **punctuation is
identity** (`.NET`/`C#`/`C++` matched raw) — now used by BOTH the JD extractor and admin
candidate matching, because this same substring bug had already shipped once before
(`"rag"` inside `"storage"`, which put a wrong lesson on every journey needing that skill).
No minimum-length hack: a genuine `.NET` JD still yields `.NET`, and that is pinned.

Verified in the browser on the same JD: `4 skills required · .NET · C#` became
`2 skills required · Error Handling · HTTP API Design`. Tests: `test_term_matching.py` plus JD
regressions in `test_onboarding_journey_intent.py`. Full suite **1501 passed**.

### Item 3 — GREEN (2026-08-25)

Final headed walkthrough of the happy path **Goal (JD) -> What Praxis understood -> Assessment
-> Mission -> Journey**, on a fresh learner, entering at `/goal` directly (see "Why it is
unverified" below for why the walkthrough does not drive the onboarding wizard itself — that
gap is unchanged and still explicitly open, not folded into this GREEN).

Screenshots: `/goal` empty state -> paste JD -> review (intent chip + detected skills) ->
"What Praxis understood" (target, why-you're-here, 3 required/3 covered/1 gap, skill chips) ->
diagnostic panel answering all 3 questions -> Dashboard (Today's Mission, no competing card) ->
`/journey` (goal-ordered timeline: Error Handling -> HTTP API Design -> REST Resource Design,
"Today" + Continue). Each screen alone answers "what is my goal, what did Praxis understand,
what's missing, what do I do now" inside the 5-10 second bar — confirmed by reading each
screenshot cold, not by having built it.

**Two coherence defects surfaced by the walkthrough (both are the same defect class as Item
1's "gate with no exit": two authorities disagreeing about the same learner on one screen), both
fixed and re-verified against a rebuilt frontend container:**

1. **Dashboard showed two contradictory primary cards.** "Today's Mission - 1 item" (goal-aware,
   correct) sat directly above "Start your track - Let's pick where you're starting - Begin"
   (the LEGACY track-based `journey_authority.for_journey` act, which has no concept of an
   active goal and falls back to `start_track` for anyone with no track lesson touched yet).
   One card says Praxis already has a plan; the other asks the learner to pick a starting point
   from scratch. Fixed in `dashboard/page.tsx` by reusing the same `current_journey.kind ===
   "goal"` signal `/journey`'s `goalFirst` already reads: the legacy card stays silent when a
   goal owns the journey, exactly like the roadmap-weeks suppression `/journey` already had.
2. **`/journey`'s "The whole journey" section claimed the goal had zero coverage while the
   timeline six lines above it was already showing three covered skills.** `buildExplorer(goalFirst
   ? [] : weeks, ...)` unconditionally empties the legacy exhaustive-road explorer for any
   goal-first learner, so `!hasRoad` was true regardless of real coverage, and `GoalJourneyEmpty`
   ("Praxis has your destination, but none of the skills it needs have published lessons yet")
   fired even when coverage existed. Fixed by gating that fallback on `mission.items.length` too
   — a real coverage signal already fetched on the page — and rendering nothing (not a second,
   differently-shaped truth) when coverage exists but this legacy widget has nothing goal-aware
   to add.

Both are frontend-only; no migration. Rebuilt+restarted the frontend container and re-ran the
same walkthrough end-to-end after each fix (screenshots overwritten each run — the ones in the
scratchpad reflect the final, fixed state). `tsc --noEmit` clean on both touched files.

**Browser-automation warning (unchanged):** four Playwright drivers failed on `/onboarding` for
reasons that were never product defects — see "Why it is unverified" below. This walkthrough
deliberately entered at `/goal` (reachable directly, no wizard gate) rather than attempting a
fifth wizard driver.

### Addendum (2026-08-26) — GREEN — owner ran the actual wizard, found real coherence defects

**Status: GREEN**, closed in TWO passes — the second pass found a real defect the first
pass's automated check had a false pass on. Five items total: track split, JD extraction,
redo stale mission (all three closed pass 1), a suspected SPA race that root-caused to a
test-harness bug (pass 1), and — pass 2 below — the Dashboard "Continue Learning" card
genuinely showing stale legacy-track activity over an active goal, a real product defect,
fixed with a regression-matching browser check both ways (goal-first suppressed, legacy
learner unaffected).

### Pass 2 (2026-08-26, same day) — the Dashboard STILL leaked, and pass 1's CHECK 3 was a false pass

The owner reviewed a fresh screenshot pair — `/goal` correctly showing the new Interview Prep
goal, `/dashboard` still showing **"Building REST APIs with FastAPI"** as the primary card —
and correctly refused to accept "learning_track cleared" as proof the leak was gone. Re-ran
against the exact same test learner from pass 1 (`owner-walk-7n99ov@...`, real prior FastAPI
activity, now on an active Interview Prep goal) and confirmed the leak was real:
`GET /learner/state` returned `resume.next_action = {act: "finish_reading", lesson_id:
<Pydantic lesson>, off_journey: true}` — the raw LEGACY, track-based Journey Authority
output, unaware of the active goal.

**Root cause, found by reading the render branches, not guessed:** `dashboard/page.tsx`'s
`card` gate (`!(goalFirst && act === "start_track")`) only ever suppressed ONE specific
legacy act. The page's THIRD render branch — the actual "Continue Learning" card
(`lstate?.resume.current_lesson ? (...)`) — used `lstate.resume.next_action` **directly, with
no `card`/`goalFirst` gate on it at all**, so any OTHER legacy act (`finish_reading`,
`continue_lesson`, etc.) rendered unconditionally, goal or no goal. `MissionLine` (the actual
"Today's Mission" line, which DOES route through `mission_composer`'s goal-aware override)
was correct the whole time — this was a **second, independent widget on the same page reading
a different, ungated authority**, exactly the "two current worlds" pattern the owner named.

Pass 1's `CHECK 3 — dashboard mentions the old FastAPI/Pydantic lesson AFTER redo: false ✅
PASS` was a **false pass**: that walkthrough's redone learner had touched the FastAPI lesson
in the SAME run only moments earlier and the resume act had not yet re-settled to
`finish_reading` by the time the check ran (and/or the specific browser session's timing
happened not to trigger it) — the underlying code defect was present regardless and the
check simply didn't exercise the exact state the owner's manual screenshot did.

**Fix** (`frontend/src/app/(dashboard)/dashboard/page.tsx`): the `card` gate now suppresses
the legacy card for **every** act when `goalFirst` (`!(goalFirst && act === "start_track")`
→ `!goalFirst`), and the "Continue Learning" branch gained the same `&& !goalFirst` guard it
never had. Historical evidence is untouched — nothing about `exercise_attempts`,
`learner_skill_state`, or lesson progress changed; only which widget is allowed to claim
"this is today's guidance" when a goal owns the journey. `MissionLine` already carried that
job correctly for a goal-first learner and continues to.

**Verified both directions, live, against the rebuilt Docker image:**
- The exact reproducing learner (`owner-walk-7n99ov`, active Interview Prep goal, real old
  FastAPI activity): Dashboard now shows "No evidence yet. I'll begin finding patterns after
  your first lesson." + the goal's own Error Handling/HTTP API Design assessment prompt — no
  FastAPI/Pydantic text anywhere on the page.
- A fresh, genuinely-legacy learner (Skill Enhancement facts set directly, no GoalTarget row,
  `current_journey.kind == "legacy"`) with the same touched lesson: Dashboard still shows the
  real Continue-Learning card — confirms the fix suppresses only goal-first learners, not
  everyone.

`docker compose build frontend` clean both times (debug pass + final). Backend untouched this
pass; `test_journey_authority_goal_first.py` + `test_dashboard_assessment_gate.py` re-run
clean (17 passed) as a sanity check since they cover adjacent contracts.

Item 3's GREEN was scoped to entering at `/goal` directly, explicitly excluding the wizard
(automation had failed 4x, see "Why it is unverified" below). The owner then ran the real
wizard by hand and found it does **not** hold together end to end — this does NOT reopen
Item 3 (which stands, still correctly scoped), it is new ground under the OPEN item below.
Three findings, all root-caused from code (not guessed), two fixed:

1. **FIXED — LLM requirement extraction can name a skill the JD never mentioned.**
   `.NET`/`C#` reappeared on an AWS/Applied-AI JD after the earlier substring-matching fix
   (`term_matching.py`) — because this was never that bug. The LLM pass (`_llm_requirements`)
   is prompted to give aliases "FROM THE JOB DESCRIPTION", but nothing verified that promise;
   the model can hallucinate a plausible-for-the-role label with invented "evidence". Fixed in
   `goal_path_service.extract_requirements` — every LLM candidate is now dropped unless
   `any_term_matches(aliases, jd_text)` finds at least one alias for real in the JD (same
   `term_matching` module, same boundary rule, applied to the LLM path this time). Test:
   `test_llm_candidate_with_ungrounded_aliases_is_dropped`.
2. **FIXED — `learning_track` was a universally-required onboarding fact.** Onboarding forced
   every intent through "Which track should we build around? Python / .NET / JavaScript" —
   including Interview Prep / Job Switch / Certification, whose destination is the JD/target
   text at step 5, not a pre-declared technology (Mentor OS derives the technologies FROM the
   JD, same split as `GoalPathService.INTENT_SOURCE`). Fixed: `onboarding_state.required_facts(user)`
   now returns `learning_track` as required ONLY for `goal == "skill_enhancement"`; role/exam
   goals' required set is `(goal, experience_level, weekly_commitment)`. Onboarding page
   (`onboarding/page.tsx`) skips the track step (1→3 forward, 3→1 back) for any non-technology
   goal — `NEEDS_TRACK = {"skill_enhancement"}`, mirroring the existing `NEEDS_TARGET_TEXT`
   skip pattern for step 5. `learning_track` stays a legitimate REQUIRED destination for a
   technology-learning goal — this is NOT a retirement of the field, see the owner's
   correction in-session: technology-learning is a first-class Mentor OS mode, not legacy.
   `_build_and_save_roadmap` already fails open on an empty track (falls to
   `_generate_llm_roadmap`), and `/journey`'s `goalFirst` gate already hides the legacy
   roadmap view for a goal-first learner, so no roadmap/mission code needed to change.
   Tests: `test_learning_track_is_required_only_for_a_technology_goal`, updated
   `test_one_answer_is_in_progress_not_nothing`.
3. **MECHANISM FOUND, NOT YET BROWSER-VERIFIED — stale dashboard mission survives redo
   onboarding.** `learner_state._track_lesson_ids(db, tech_slug)` returns `None` ("do not
   scope") when the track is empty, so the legacy `resume()` reads activity across ALL
   tracks — meaning a learner mid-redo (or one whose new track's domain overlaps an old
   touched lesson) can have their Dashboard mission item 1 resurface a stale lesson from
   before the reset, via `mission_composer`'s `journey["kind"]==KIND_GOAL and not
   is_on_journey(...)` override only firing when the stale lesson isn't already coincidentally
   "on" the new goal's path. Not fixed this pass — needs a live redo-onboarding run to confirm
   which branch actually fires before touching it; do not patch this from the mechanism alone.

**L1 verified**: `test_onboarding_state.py` + `test_goal_path_p0.py` + `test_onboarding_journey_intent.py`
+ `test_onboarding_reset.py` + `test_term_matching.py` + `test_learner_initialization_pipeline.py`
— 55 passed. Frontend `tsc --noEmit` NOT run this pass (no `node_modules` in this environment) —
run it before the next freeze.

See the automation history below before reusing/extending the Playwright drivers on this page.

### Headed run RESULT (2026-08-26, rebuilt Docker images, 5th driver — succeeded)

Ran the exact scenario: fresh learner → Skill Enhancement/Python onboarding → touch a
FastAPI lesson (creates real activity) → Dashboard confirmed showing that lesson → Redo
onboarding → Interview Preparation → **track step skipped** → experience → commitment →
paste the AWS JD (`.NET`/`C#` incident JD) → Done → `/goal` → Dashboard.

1. **Track split — PASS.** "Which track should we build around?" never rendered for
   Interview Prep; the wizard went goal → experience directly. DB confirms:
   `goal='interview_prep', learning_track=''` on the profile row.
2. **JD extraction — PASS, confirmed at API AND UI.** `GET /goal-path/current` for the real
   learner returned `Error Handling` + `HTTP API Design` (mapped) + `Kubernetes` (correctly
   unmapped) — no `.NET`, no `C#`. The `/goal` page's "What Praxis understood" panel showed
   exactly that: target, "Preparing for interviews", 2 required chips, 1 collapsed
   uncovered requirement. Matches the owner's 5-10-second acceptance bar for the Interview
   Prep mode.
3. **Redo stale mission — PASS.** `goal_targets` shows the old `skill_enhancement` goal
   correctly `archived` and the new `interview_prep` goal `active`; the Dashboard after
   redo does not mention the old FastAPI/Pydantic lesson anywhere in the page text.

### "See my path -> /goal empty state" — pass 1: a real script bug WAS found and fixed here.
### Pass 3 below found a SEPARATE, real product race the script fix did not cover — read both.

A suspected 4th defect ("See my path sometimes lands on `/goal`'s empty 'Add a goal' state
even though the goal was created correctly") was raised after the first headed run and, per
the owner's instruction, investigated to conclusion rather than deferred — root-causing a
race is not optional just because the first read looked backend-clean.

**Root cause, with evidence, not a guess:** `authEpoch` was a red herring — it only bumps on
`clearAuth()` (logout); nothing in the onboarding-completion path touches it, so there is no
epoch/token staleness for `/goal`'s `load()` to race against. The real cause was in the
**verification script itself**: both walkthrough drivers waited for the "Understanding your
role…" spinner to clear with `page.waitForSelector("text=...", { state: "detached" })`
BEFORE waiting for "See my path" to become visible. Playwright's `state: "detached"`
resolves the instant a selector does not currently match — **including when it was never
attached yet at call time** — so on a slow LLM extraction call the wait resolved trivially
before the spinner had even rendered, and the script clicked "See my path" (or, in one
driver's fallback branch, hard-navigated to `/goal`) before `buildJourney()`'s network
round-trip had returned. That single 404 was `/goal-path/current` genuinely being asked
before the goal existed — a race in the TEST HARNESS, not in the product's state
synchronization.

**Proof, not assertion:** instrumented `/goal`'s `load()` with a temporary
`console.log(performance.now())` (captured via Playwright's `page.on("console")`) and
network-timestamped every `/goal-path/intent` and `/goal-path/current` call
(`page.on("request"/"response")`, monotonic `process.hrtime.bigint()` clock). With the
flawed `state: "detached"` pre-wait removed and only a direct
`seeMyPath.waitFor({ state: "visible" })` kept (the real target state, not a proxy for it),
**5/5 repro runs** showed `/goal-path/intent` returning 200 with the new goal, followed
immediately by `/goal`'s `load()` firing and succeeding on the first call — no 404, no empty
state, every time. Then re-ran the full 3-check owner walkthrough once more end-to-end with
the same fix applied: **all three checks (track split, JD extraction, redo stale mission)
passed on a single continuous run, including "What Praxis understood" rendering correctly
on the very first `/goal` load** — no hard-reload needed, unlike the earlier flawed-driver
run.

**No product code was changed for this item** — `/goal`'s `load()` and
`onboarding/page.tsx`'s completion flow were already correct; a debug `console.log` was
added to `load()` to gather evidence and then fully reverted (confirmed clean before the
final rebuild). Both scratchpad Playwright drivers were fixed so a 6th driver does not
reintroduce the same false reading.

**Frontend build**: `docker compose build frontend` (Next.js production build, which
type-checks — `typescript.ignoreBuildErrors` is OFF per CLAUDE.md) — clean, twice (once with
the debug log, once after reverting it). `node_modules`/bare `tsc --noEmit` still unavailable
natively in this environment; the Docker build is the equivalent gate and was used instead,
consistent with "prove it, don't trust it" — bundle-grepped to confirm each rebuild actually
shipped before testing against it.

Screenshots: `A1`-`A5` (Skill Enhancement pass + pre-redo Dashboard), `B1`-`B7` (redo +
Interview Prep + JD + post-redo Dashboard), `RECHECK-goal-fresh-login` (proves the goal
renders correctly on a clean load, isolating the SPA-staleness defect above from the JD
extraction itself).

### Pass 3 (2026-08-26, same day) — the owner's OWN manual repro showed `/goal`'s empty
state again, on a screenshot that could not be explained by the test-harness bug above. The
owner explicitly refused "backend has the goal, frontend just needs a look" without fresh
reproduction, and was right to: this was a THIRD, distinct cause, real, and fixed.

**Reproduced from a genuinely fresh learner** (no redo involved — a first-time Interview
Prep + JD completion is the minimal repro), instrumented at the network level
(`page.on("request"/"response")`, monotonic clock, every `/goal-path/*` AND `/users/me` call
timestamped). One run out of several showed:

```
[10934ms] clicking Done
[REQ 20208ms] -> POST /goal-path/intent        <- fired 9.3s AFTER the click, not ~80ms
CHECKPOINT (probe fired once "See my path" was already visible+clickable):
  onboarding_state: {"state": "ready", ...}
  GET /goal-path/current: 404 "No active goal has been set yet"
[RES 22930ms] <- 200 /goal-path/intent          <- the goal is created HERE, 2.7s later
```

**Root cause, confirmed by reading `onboarding_state.py` + `users.py` + `onboarding/page.tsx`
together, not guessed:** `onboarding_state.state === "ready"` PREDATES the Goal Engine. It is
derived purely from `has_roadmap(user)` (the LEGACY `roadmap_data` column non-empty) plus the
four required onboarding facts — it has **zero** dependency on whether a `GoalTarget` exists.
`finish()`'s FIRST call, `authService.updateProfile({...goal, learning_track, ...})`, sends
all four required facts in ONE PATCH — and a track change inside that PATCH triggers
`_build_and_save_roadmap()` **synchronously, inside the request** (`users.py`), which can
build a full LLM-based legacy roadmap right there. So `onboarding_state` can already read
"ready" the instant THIS FIRST PATCH returns — **before `buildRoadmap()` (called on the very
next line) has even started `buildJourney()`**, the call that actually creates the
`GoalTarget`. The completion screen's `obState === "ready" ? <SeeMyPath/> : ...` branch had
no way to know the difference, so on a slow/cold LLM extraction call there is a real window —
observed here as wide as ~2.7s — where "See my path" is visible and clickable while the goal
genuinely does not exist yet. A learner clicking during that window, or a page reload/deep
link landing on `/goal` at that moment, gets the honest-but-wrong empty state. This is NOT
the same bug as the test-harness `state:"detached"` issue above (that one made a SCRIPT click
early; this one is a real gap in what the PRODUCT treats as "safe to show the button").

**Fix** (`frontend/src/app/onboarding/page.tsx`, one line): the completion screen's readiness
check is now `obState === "ready" && !loading`. `loading` is already `true` for the entire
duration of `finish()` — including the full `await buildRoadmap()` (which includes
`buildJourney()`) — and only flips `false` in `finish()`'s `finally`, after everything has
resolved one way or another. This costs no new state and introduces no timer: it uses the
REAL async lifecycle already tracked for the button-disable behavior earlier in the same
flow, now also gating the completion screen. While `loading` is still true, the existing
"Building your journey…" pending screen (`ONBOARDING_PENDING.buildingTitle`/`buildingBody`,
already implemented, previously unreachable in this window) shows instead — no new UI was
built.

**Verified**: rebuilt the frontend, ran the same fresh-learner repro **5 times** against the
fixed build — `/goal-path/intent` resolved fast each time in this environment (LLM cache
hits), so the race window itself did not visibly reopen, but the fix is deterministic BY
CONSTRUCTION (it gates on the actual async scope of `buildJourney()`, not on a timing
assumption), not by luck — the same class of proof the earlier `_invalidate_daily_plan`
transaction fix used. `docker compose build frontend` clean. Backend untouched this pass;
`test_onboarding_state.py` + `test_goal_path_p0.py` + `test_onboarding_journey_intent.py` +
`test_onboarding_reset.py` re-run clean (50 passed) as a sanity check.

**Lesson for next time this area gets touched:** `onboarding_state` answers "has the LEGACY
roadmap finished building", not "has the GOAL been created" — any future UI that branches on
`obState === "ready"` to decide whether goal-path data is safe to read has the same latent
gap unless it also accounts for the operation that actually creates the `GoalTarget`.

### Pass 4 (2026-08-27) — the SAME leak, on the owner's OWN real account, in TWO MORE spots
Pass 2's dashboard fix only closed ONE of at least three places the raw legacy Journey
Authority reached the Dashboard. The owner's own account (`testingjayant@gmail.com`, real
usage history, not a scripted repro) showed it after Pass 2 shipped:

```
MENTOR NOTES
1 lesson completed in Building REST APIs with FastAPI.
Level 1 · 175 XP.

[position tile] BUILDING REST APIS WITH FASTAPI · 1/7
```

...while `/goal` correctly showed an active, freshly-redone Interview Prep goal
(`goal_targets`: newest row `active`, three older `interview_prep` rows correctly
`archived` — confirmed directly in Postgres, not inferred from the UI).

**Root cause:** `dashboard/page.tsx` reads legacy per-track data in (at least) three places,
and Pass 2 only gated one of them (the "Continue Learning" card):
1. `LucyMentorHome`'s `facts.scopeName` / `facts.currentLessonName` — sourced straight from
   `lstate.progress[0]` (path-scoped) and `lstate.resume.current_lesson` — **not gated**.
2. The "Today's Progress" position tile (`LESSONS`/path-name + `N/M`) — same
   `lstate.progress[0]`, **not gated**.
3. `progressMeaning(lstate.progress[0])`, the one-line restatement below the tiles — same
   source, **not gated**.
All three are DIFFERENT render sites reading the SAME underlying `progress[0]` /
`current_lesson` fields Pass 2 already knew were legacy-track-scoped and off-journey-unaware
— Pass 2 just hadn't swept every consumer of them on the page.

**Fix** (`dashboard/page.tsx`): one `positionProgress` value, computed once — for a goal-first
learner (`goalFirst`) it is `lstate.progress.find(p => p.scope === "platform")` (the honest,
track-agnostic "N/M lessons" the backend already computes) instead of the path-scoped
`progress[0]`; for a legacy learner it is unchanged (`progress[0]`, same as before). One
`mentorCurrentLesson` value, `null` when `goalFirst`. Every one of the three sites above now
reads `positionProgress`/`mentorCurrentLesson` instead of the raw `lstate` fields directly, so
a fourth consumer added later on this page inherits the gate for free rather than needing its
own copy of the check.

**What deliberately did NOT change:** the "Recently" activity feed (`LucyTimeline`) still
shows `Completed "Request Bodies with Pydantic"` — verified in the fix screenshot below. This
is correct per the owner's own explicit rule ("historical evidence stays, it just may not
pose as the current mission") — a HISTORY list is not a "what should I do today" surface, so
it was never in scope to gate, and doesn't need to be.

**Verified with a REAL completed lesson + real XP** (not just page-visit activity, so the
`hasActivity`/`progress[0].completed > 0` branch genuinely fires, matching the owner's actual
account shape): marked a Pydantic lesson complete via `/progress/lessons/{id}/complete`,
created an Interview Prep goal via `/goal-path/intent`, logged in fresh. Dashboard now shows
`MENTOR NOTES: "1 lesson completed. 1-day streak. Level 1 · 100 XP."` (no track name),
position tile `LESSONS 1/153` (platform-wide, not `BUILDING REST APIS WITH FASTAPI 1/7`), and
`Recently: Completed "Request Bodies with Pydantic"` still present and correct. `docker
compose build frontend` clean. Backend untouched;
`test_journey_authority_goal_first.py` + `test_dashboard_assessment_gate.py` re-run clean (17
passed) as a sanity check for the adjacent contract.

**Any future Dashboard change must check ALL of: the Continue card (Pass 2), Mentor Notes
facts, the position tile, and `progressMeaning` — not just one of them** — before calling a
goal-first coherence fix complete.

### Pass 5 (2026-08-27) — the owner correctly refused another single-card patch and demanded
a full data-flow trace of `/goal`, `/journey`, `/dashboard` together. Two more real backend
leaks were found this way, in ONE function, both in `mission_composer.py` — not in any of the
four frontend spots Passes 2/4 already fixed.

**The trace** (per the owner's exact request — which service/function produced each surface,
goal-derived or legacy-derived, and whether it falls back to track/last-completed data):

| Surface | Backend source | Goal-aware? |
|---|---|---|
| `/goal` | `goal_path_service.build_path` | ✅ always was |
| `/learner/state.journey` | `current_journey._from_goal` (goal skills only) | ✅ correct |
| `/learner/state.progress[0]` | legacy, path-scoped | Fixed Pass 4 (frontend falls back to platform scope) |
| `/learner/state.resume.next_action` | legacy Journey Authority, overridden in `mission_composer` | ✅ (Pass 1 slice) |
| **Today's Mission item 1 (continue)** | `mission_composer` — goal override already existed | ✅ correct |
| **Today's Mission items 2-3 (recommendations)** | `observation_engine.recommendations()` filtered by `_in_universe` | ❌ **leaked — fixed this pass** |
| **Today's Mission items 4+ (reviews)** | `ReviewSchedule` filtered by `_track_lesson_ids(db, track)` | ❌ **leaked — fixed this pass** |

Both leaks live in `mission_composer.compose()`, and both feed `mission.items`, which
`JourneyStory` (`journey-story.tsx`: `const items = mission?.items ?? []`) renders as the
CURRENT CHAPTER's "Today" steps on `/journey` — a THIRD render site neither Pass 2 nor Pass 4
touched, because it isn't in `dashboard/page.tsx` at all.

**Leak 1 — unattributed recommendations bypass goal scope entirely.**
`_in_universe(skill_id)`: `if not goal_skills: return scope.allows(skill_id)` else `return
not skill_id or str(skill_id) in goal_skills` — the `not skill_id or` clause let ANY
recommendation with no skill attached straight through, goal or no goal. That rule is safe
for `track_scope` (a track has no boundary an unattributed item could cross) but wrong for a
goal (which IS a boundary) — reproduced as "Response Modeling" and "Effective Code Review
Practices" on a learner whose goal needed neither. Fixed: `return bool(skill_id) and
str(skill_id) in goal_skills` — unattributed is now excluded, not defaulted to allowed.

**Leak 2 — due reviews scoped by track, and a role goal has no track.** Items 4+ used
`learner_state._track_lesson_ids(db, track)`, which returns `None` ("do not scope") whenever
`track` is empty — true for EVERY Interview Prep / Job Switch / Certification goal by
construction (Pass 1's own fix: `NEEDS_TRACK` only includes `skill_enhancement`). `None` was
read downstream as "show reviews from every track this learner has ever touched" — so a
learner who redid onboarding from Skill Enhancement into Interview Prep, with an old FastAPI
lesson due for review, saw it resurface under the NEW goal's journey chapter. Fixed: when
`journey["kind"] == KIND_GOAL`, reviews are scoped to `journey["lesson_ids"]` (cast from the
goal path's string ids to `UUID`, matching `ContentItem.id`'s type — a silent str/UUID
mismatch here would have excluded every review instead of just the out-of-goal ones, so the
cast is deliberate and commented in the code).

**Regression tests** (`test_journey_authority_goal_first.py`, alongside the existing
`test_mission_recommendations_never_leave_the_goal_universe`, which used an ATTRIBUTED
out-of-goal skill and a set track — neither test covered the unattributed case or the
empty-track case actually reproduced):
- `test_unattributed_recommendation_does_not_bypass_goal_scope`
- `test_reviews_are_scoped_to_the_goal_not_the_empty_track`

**Verified**: 83 backend tests across all six affected files pass. `docker compose build
backend` clean, bundle-grepped to confirm shipped. Live re-check of the exact repro user
(real completed FastAPI lesson, active Interview Prep goal, empty track): `/mentor/mission`
now returns exactly one item (the goal's own continue action); `/learner/state.journey`
returns only `Error Handling / HTTP API Design / REST Resource Design`; the `/journey` page
screenshot shows the chapter as "Error Handling. Today: Validation, Response Models & Error
Handling." with the upcoming stops `HTTP API Design` / `REST Resource Design` and nothing
else — no RAG/FastAPI/Response-Modeling/Code-Review text anywhere on the page.

**Frontend was NOT touched this pass** — both leaks were backend-only (`mission_composer.py`,
one function). Passes 2 and 4's frontend fixes stand unchanged.

### Pass 6 (2026-08-27) — bidirectional context-switching proof (the owner's final bar) + a
5th leak found and closed while running it

The owner's closing condition was explicit: not another single-direction repro, but **one
learner, multiple switches, in both directions** — `Python → Interview Prep → JavaScript →
a second, different JD` — each transition verified via `/goal`, `/learner/state.journey`,
`/mentor/mission`, AND real browser screenshots of Dashboard/Journey/Goal. The rule under
test: *the most recently selected context is current; everything earlier is evidence, never
active content.*

**4 cycles, one learner** (`bidirectional_switch_test.js`, scratchpad):
- **A — Skill Enhancement / Python** (+ a real completed FastAPI lesson)
- **B — Redo → Interview Prep / AWS JD** (the original incident's exact shape)
- **C — Redo → Skill Enhancement / JavaScript** (+ a real completed React lesson) — proves
  the fix is not JD-specific: switching BETWEEN two technology goals also isolates correctly
- **D — Redo → Job Switch / a DIFFERENT JD** (Frontend Engineer) — proves a THIRD, freshly
  different context on top of two prior ones still isolates, not just a single A→B swap

Each cycle asserted both presence (the new goal's own title/skills) and absence (every prior
cycle's title/skills/lessons) across `/goal-path/current`, `/learner/state.journey`, and
`/mentor/mission`. **All 4 cycles passed** — confirmed at API level and with real browser
screenshots of Dashboard + Journey + Goal for every cycle (`SWITCH-{A,B,C,D}-*.png`,
scratchpad). Cycle C's Dashboard screenshot is worth noting on its own: "Recently" correctly
shows BOTH `Completed "Your First Component"` (today, current) and `Completed "Request
Bodies with Pydantic" [PYTHON]` (tagged, historical) side by side — exactly the "evidence
stays, tagged as history, never posing as current" behavior the owner asked for, rendered
natively rather than something built to satisfy the test.

**A 5th leak was found reading Cycle D's OWN journey screenshot, not from a fresh
complaint** — the "Next up" sidebar (`/journey`'s right rail, `ScheduleService`/7-day
projection) said `Friday: Request Bodies with Pydantic` under the NEW Frontend Engineer
goal. Traced to `journey_scheduler.py` — a FOURTH module (distinct from `dashboard/page.tsx`,
`mission_composer.py`) that had never been swept for this leak class:
1. Its due-reviews query had **zero scoping of any kind** — not by track, not by goal, every
   `ReviewSchedule` row for the learner, always. Fixed: when a goal owns the journey, the
   query is filtered to `ContentItem.id IN (journey.lesson_ids)`, same source of truth as
   `mission_composer`'s review fix and the Continue-card gate.
2. `_roadmap_sequence()` (priority 2-5, the curriculum-order queue) read `user.roadmap_data`
   unconditionally — the legacy track roadmap, with no goal awareness at all. Fixed:
   suppressed entirely for a goal-first learner, matching the exact precedent `/journey`'s
   Fold 2 already set for the same field (`buildExplorer(goalFirst ? [] : weeks, ...)`).

Regression test: `test_goal_first_projection_excludes_out_of_goal_reviews_and_legacy_roadmap`
(`test_journey_scheduler.py`) — builds a learner with an old out-of-goal review AND a legacy
roadmap sequence, both provably live before any goal exists, then creates a goal and asserts
both are gone from the projection afterward. `test_journey_scheduler.py` full file: 8 passed
(1 new + 7 existing, no regressions — none of the existing tests set an active goal, so none
exercised this branch before). Backend rebuilt, bundle-grepped to confirm shipped, then the
full 4-cycle switching test re-run against the fix: still 4/4, and Cycle D's "Next up" now
correctly reads `Friday: Your First Component` (a real React lesson on the CURRENT goal) —
screenshot re-captured, not just re-asserted.

**Running tally of leak sites found and closed across Passes 2, 4, 5, 6, all the same class
(a surface reading legacy per-track/per-history data with no concept of an active goal):**
Dashboard Continue card · Dashboard Mentor Notes + position tile + progressMeaning ·
Mission Composer recommendations (unattributed bypass) · Mission Composer due reviews ·
Journey Scheduler due reviews · Journey Scheduler legacy roadmap sequence. **Six sites, four
modules, two languages.** Nothing suggests a 7th is likely, but nothing ruled it out either —
the honest position is "swept every surface exercised by this session's testing", not
"proven exhaustive".

**Owner's closing classification (2026-08-27): Context switching / stale-data isolation —
GREEN.** 4/4 bidirectional cycles, browser-verified, a 5th leak caught and closed inside the
same verification pass, regression-tested. Explicit scope of that GREEN, in the owner's own
words: **"'No possible leak exists anywhere in the application' proven nahi hua. Lekin tested
flows mein current-vs-history boundary ab correctly behave kar rahi hai."** — i.e. GREEN
covers the flows this session actually drove (technology↔technology, technology↔role,
role↔role, all via Redo Onboarding), not an exhaustive claim over every surface that could
theoretically read learner history. Preserve that distinction in any future summary of this
work — it is the same discipline that caught `.NET`/`C#`, the stale mission, the transaction
rollback bug, and the diagnostic time-decay test in earlier passes, and weakening it to a
blanket "no leaks" would undo the reason those were findable at all.

### Pass 7 (2026-08-27) — Journey is now the Goal Path's own full-target rendering, not a
generic curriculum projection

**The owner's re-diagnosis, and it was right**: closing leaks (Passes 2/4/5/6) proved the
journey stopped LEAKING old data — it never proved the journey represented the FULL target.
`/goal-path/current` already computed the complete JD/target contract (proven / teachable /
content gap / unmapped) via `goal_path_service.build_path()`; `/journey` simply never read it
— it rendered `learner_state.journey` (a generic, capped, editorial projection built for a
learner with no destination) even for a learner with an active goal. A Deloitte-shaped JD
with 20+ competencies produced a clean-but-narrow journey (`.NET`/`Agentic AI`/`C#`) with no
visible trace of the rest of the target.

**Canonical backend test first** (per the owner's explicit instruction — a fixture proves the
contract before any more screenshots), `test_goal_full_roadmap_reconstruction.py`: one
Deloitte-shaped JD, one learner, all four buckets (already-proven / teachable / content-gap /
unmapped) asserted in one pass, INCLUDING that `current_journey.resolve()`'s `paths` carries
all three mapped buckets (not just "learn"). **Passed on the first run** — the backend
classification contract was already correct; the gap was entirely in `/journey` reading the
wrong source.

**Fix — new `GoalJourneyPath` component** (`frontend/src/domains/learning/components/goal-journey-path.tsx`),
wired into `journey/page.tsx` as a THIRD render branch (deliberately separate from the
existing capped Fold 1/Fold 2, which stand untouched for `KIND_LEGACY` learners — "don't
break the existing green journey" was explicit): when `current_journey.kind === "goal"`, the
page fetches `GET /goal-path/current` directly (the same call `/goal` makes — one source, two
renderers, never a second derivation) and renders the COMPLETE, deliberately un-capped,
scrollable requirement list:
- Header: goal-type label ("Your interview preparation" / "Your learning path" / etc.) + the
  goal's own title, "Praxis analysed this target against your existing evidence and
  curriculum" framing, and a summary line (required / already proven / teachable now /
  content gaps / not mapped yet).
- One row per required skill, **ordered by `goalPath.gaps`** (written by `build_path()` in
  canonical skill order, one entry per mapped skill, before the skip/validate/content_gap/
  learn branch — so it IS the master order; no second ordering was invented client-side,
  which is exactly the kind of drift this whole arc has been root-causing all week), each
  looked up in `path`/`skipped` by `skill_slug` for its actual outcome:
  - already proven → a checkmark row, its reason line, never re-offered as a lesson.
  - teachable now → lesson count + a clickable list of the real lessons.
  - **content gap → a dashed marker + "Praxis needs a lesson for this... added to the admin
    content queue... will appear here automatically — no need to redo onboarding."**
  - unmapped requirements → a labelled chip section at the end, never silently dropped.
- Footer: explicitly states the page is live (proving a skill removes it from teaching,
  published lessons enter automatically) — answering the owner's requirement that a learner
  never needs to redo onboarding to pick up new content.

**Verified end-to-end** with the full Deloitte-shaped JD (React, Python, REST API, RAG
Evaluation, Agentic AI, AWS Bedrock, Angular, NodeJS, C#, .NET, Java, SQL, LangChain,
LangGraph, PyTorch, TensorFlow, FinOps, SonarQube, MLflow, LangSmith, DevSecOps, SRE — the
owner's actual example): backend correctly resolved 8 mapped requirements (6 teachable, 2
content gaps: Agentic AI, C#) + 3 unmapped (Angular, AWS, AWS Bedrock Fundamentals) not
present as canonical skills yet. Screenshot shows the full page exactly matching the owner's
mockup shape: title, summary counts, every skill as its own row with real lesson links or the
content-gap message, unmapped chips at the bottom. Re-ran the Pass 6 bidirectional 4-cycle
switching test afterward — still 4/4, and confirmed the SAME component correctly renders a
`skill_enhancement` (technology) goal too ("Improve JavaScript skills", 7 skills, all
teachable) — one component, two goal shapes, no special-casing needed because both are
`GoalTarget`s under one contract.

**Scope discipline honored**: Dashboard and the admin content-generation workflow were
explicitly NOT touched this pass, per the owner's instruction to close Journey first. The old
Fold 1 (`JourneyStory`)/Fold 2 (`JourneyExplorer`) code paths are now UNREACHABLE for any
goal-first learner (their internal `goalFirst`-conditioned branches, e.g. `GoalJourneyEmpty`,
are dead code for that population but left in place rather than stripped under time pressure
— low-risk, flagged here rather than silently cleaned up).

**Not yet run**: the Playwright suite (`journey-editorial.spec.ts`'s two new content-gap
tests, and any new `/journey`-goal-path spec the owner asks for) — this environment has no
`node_modules`/Playwright test runner installed natively; verification here was via
standalone Node+Playwright scripts (same pattern as every other browser check this session)
plus a Docker production build (which does type-check `.tsx`/`.ts` under `src/`, though NOT
the `e2e/` spec files, which live outside that tree). If a real `npm test`/Playwright run is
available in a follow-up session, run it once before the next freeze.

### Pass 8 (2026-08-27) — the real Playwright suite, installed and run (closing Pass 7's gap)

`cd frontend && npm install` (node/npm ARE available natively in this environment; only
`node_modules` was missing) + `npx playwright install chromium` got the actual project
runner working — no more standalone scratchpad scripts standing in for it. Backend rebuilt
with `GIT_COMMIT` baked in (`GIT_COMMIT=$(git rev-parse --short HEAD) docker compose build
backend`) so `assertRunningBuild()`'s version gate (CLAUDE.md's testing-policy: acceptance
specs refuse to run against a backend reporting `git_commit: "unknown"`) passes for real,
not bypassed.

**New spec, semantic not visual** (`e2e/journey-goal-path.spec.ts`) — every assertion reads
the REAL `GET /goal-path/current` response first (the expected value) and then checks
`/journey` reflects it, per the owner's explicit instruction not to screenshot-compare:

1. Every mapped requirement (proven/teachable/content-gap) and every unmapped requirement
   from the live API appears on the page EXACTLY once — no duplicate, no silent drop; the
   page's own summary counts must match the API's numbers verbatim.
2. A teachable requirement's REAL lesson is a real clickable link to `/learn/lessons/{id}`.
3. A content-gap requirement stays visible, is labelled "Content gap", names the admin
   queue, and states the no-redo-onboarding promise.
4. Unmapped requirements render under their own labelled section.
6. Refreshing `/journey` renders byte-identical Goal Journey content (scoped to the
   component's own `data-testid`, not the whole `<body>` — see the fix below).
7. Changing the goal (JD -> a second, different JD) replaces the journey; the first JD's
   distinctive requirements do not survive into the second.
8. A skill proven via REAL exercise attempts (`POST /progress/exercises/{id}/attempt`, the
   same endpoint every learner's practice session uses — never a DB write) reads as
   `already_strong` and its lesson is no longer offered as a fresh "learn" link.

(Scenario 5 — "every requirement accounted for, no duplicate, no missing" — is folded into
Scenario 1's assertions rather than a separate test, since it is the same read verified the
same way.)

**Two real bugs found and fixed while getting this to pass — both in the TEST, not the
product, but worth recording so the next person doesn't reintroduce them:**
- `makeLearner`'s emails used the `@praxis924.test` domain (copied from
  `support/learner.ts`'s convention) — Pydantic's email validator rejects `.test` as an
  IANA-reserved special-use TLD (`422: "special-use or reserved name"`). Switched this
  spec's emails to `@goalwalk.example.com` (the domain already used throughout this
  session's manual verification). **Does not affect the shared `support/learner.ts` helper**
  — out of scope for this pass; if other specs using `.test` addresses are ever seen
  registering successfully, it means they use a different, already-seeded credential path,
  not live registration.
- Scenario 6 initially compared the whole `<body>`'s text before/after a reload and failed
  on unrelated transient UI (a one-shot "Today's mission…" toast present on first paint,
  gone on reload) — nothing to do with the Goal Journey itself. Fixed by adding
  `data-testid="goal-journey-path"` to the component's root and scoping the comparison to
  it — the same "assert on a marker tied to the real state, not incidental DOM" discipline
  `journey-authority.spec.ts` already uses for `[data-journey-primary]`.

**Result: 7/7 passed** (`npx playwright test e2e/journey-goal-path.spec.ts --project=desktop`,
~42s). Also re-ran `journey-editorial.spec.ts` (16/16, both projects, including Pass 7's two
new content-gap tests) and `journey-authority.spec.ts` (the Continue-card contract, an
entirely separate surface) as a regression sweep: **1 unrelated pre-existing failure** —
`journey authority: exactly one primary control at every rung`, in the lesson-READING page's
"Finish Reading" button, nothing to do with `/journey` or this arc. Confirmed via `git
status`: `frontend/src/app/(dashboard)/learn/lessons/[lessonId]/page.tsx` is modified by
ANOTHER session's in-progress work (already on the MUST-NOT-commit list) — not touched by
any change in this handoff, and not something this pass can or should fix.

**Environment note for the next session**: `frontend/node_modules` now exists in this
checkout (from `npm install`) — it was previously absent. It is git-ignored, so this does
not affect what gets committed; mentioned here only so a future "why does npm install take
0s now" doesn't read as suspicious.

### Pass 9 (2026-08-28) — Dashboard verified for a goal-first learner (D1-D7 held, ONE real
gap found and fixed); STEP 10 (real Content-Gap admin queue) is next, not started

**No redesign — this was explicitly a verification pass** against the frozen Dashboard
contract (D1-D7, `dashboard-ia-runtime.spec.ts`), scoped to the one thing not previously
proven: does the contract still hold for a learner whose journey is a GOAL, not a track.

**Could not run the existing `dashboard-ia-runtime.spec.ts` as-is** — it depends on 5
deterministic learners seeded by `seed_walkthrough_learners.py`, which were never seeded in
this checkout's dev DB. The script REFUSED to run (`REFUSING: 124 real learner accounts
present — looks like production`) — its own non-prod guard tripped on this session's own
accumulated test accounts (73 on `@goalwalk.example.com`, the rest on other ad-hoc domains
from earlier, unrelated sessions in this shared checkout) plus what may be the owner's own
`jayantlearning@gmail.com` row. **Deliberately did not weaken or bypass this guard** — adding
more domain exclusions to force it through is exactly the kind of "just make the check pass"
move the guard exists to prevent, and this checkout's account list was never audited enough
to call bypassing it safe. Wrote a NEW, self-contained spec instead
(`e2e/dashboard-goal-cta.spec.ts`) using fresh-registered learners (same pattern as every
other spec this week) — no seed-script dependency, so it neither needs nor risks that guard.

**6 scenarios, desktop AND mobile (12 runs), all pass**: exactly one primary CTA and it is a
legitimate outcome of the SAME contract (see finding below) · refresh keeps the same act ·
a second tab agrees with the first · Lucy never renders a second directive control in her own
host · the primary CTA is above the fold · a goal with no teachable content yet still shows
at most one primary CTA, never a stray second one.

**One real gap found and fixed** (not a redesign — one attribute): a brand-new goal's skills
all start `needs_assessment`, and `dashboard/page.tsx` already gates `MissionLine` OFF while
assessment is pending (an earlier pass's fix — never start a lesson before Praxis has
checked existing evidence). In that state `DiagnosticPanel`'s "Start" button is the ONLY
actionable control on the page, but it never carried `[data-journey-primary]` — so D4's own
MEASURABLE property ("exactly one primary CTA") read **zero**, not one, for every brand-new
goal until its first diagnostic answer. Screenshotted directly (`test-failed-1.png` from the
first failing run): Mentor Notes + the assessment-gate card + "Your Journey"/"Mock Interview"
— no marked primary anywhere. Fixed with one line in `diagnostic-panel.tsx`:
`{...mark(true)}` on the gate's "Start" button — `mark()` imported from `journey-service.ts`,
the SAME helper `dashboard/page.tsx` already uses for every other primary. Deliberately
`mark(true)` with **no act name**: "assess a skill" is not in the Authority's closed act
vocabulary (D3), and inventing one for this alone would be a bigger contract change than a
one-line marker fix warrants — flagged in the code as a real, open question, not smuggled in.

**The spec was corrected to test the RIGHT contract, not the assumption**: the first draft
asserted the Dashboard's primary act must always equal `learner_state.resume.next_action`
verbatim, which is true for an ASSESSED learner but was never true for a brand-new goal (the
gate deliberately overrides the raw Authority act, same class of override as
`_goal_next_non_lesson_act` for `needs_validation`). Rewrote the assertion to accept either
outcome as legitimate — Authority act OR the assessment gate — while still failing on a
THIRD, illegitimate outcome (a generic/unrelated CTA), and added a premise check
(`GET /diagnostic/plan`, `complete === false`) so the gate branch can't silently mask a real
bug by matching on button text alone.

**Verified**: rebuilt frontend, force-recreated, 6/6 passed on both `--project=desktop` and
`--project=mobile` (12/12 total). `dashboard-ia-runtime.spec.ts` itself remains unrun in this
environment — seed the 5 `walk-*` fixture learners in a follow-up session (or audit/relax the
guard deliberately, with the owner's sign-off, never silently) before relying on it again.

**STEP 10 is confirmed real and NOT started**: `goal_path_service.build_path()` COMPUTES a
content gap and calls `content_demand_service.record_gaps()`, which DOES persist a real
`ContentDemandEvent` row (verified by this session's own
`test_goal_full_roadmap_reconstruction.py`, Pass 7) — so the specific claim "no queue exists
at all" is not quite accurate, there IS a persisted row. What's confirmed NOT to exist yet:
an admin-facing surface that reads `ContentDemandEvent` scoped to a SPECIFIC gap raised by a
SPECIFIC learner's goal (today's `/admin/content-gaps` — Pass 3, `content_demand_service.py`
— aggregates demand across all learners/goals for the admin queue in general; whether that
existing queue already surfaces a goal-triggered gap like "Agentic AI" was NOT checked this
pass). Before writing new persistence, the next session should first confirm/deny exactly
that — read `content_demand_service.demand_queue()` and `/admin/content-gaps` against a
learner who just triggered an "Agentic AI"-shaped gap, and report which half of the owner's
"Generate → Review → Publish → Journey auto-update" chain is already wired versus missing,
before building anything new.

### Pass 10 (2026-08-28) — STEP 10: the closed loop proven end-to-end, LIVE. Zero new models,
zero new endpoints, zero new pipeline — the chain was already fully wired

**Inspected first, per the owner's explicit instruction — nothing built before tracing the
existing implementation:**

1. `goal_path_service.build_path()` calls `content_demand_service.record_gaps()` for every
   mapped-but-no-lesson skill, which persists a real `ContentDemandEvent(user_id, goal_id,
   skill_id)` row. Already proven by Pass 7's backend test; re-confirmed live this pass.
2. `GET /admin/content-gaps` → `content_demand_service.demand_queue()` reads that SAME table
   directly (`.join(ContentDemandEvent, ...)`) — one model, one queue, confirmed by reading
   the source.
3. The admin UI (`admin/content-gaps/page.tsx` + `skill-content-panel.tsx`) already calls
   `POST /admin/skills/{id}/draft-lesson`, which creates a draft via the SAME `_create_content`
   helper every hand-authored lesson uses, and tags it to the skill — reuse-first, no parallel
   model.
4. The draft's "Open" link goes to the STANDARD `/admin/content/{id}` page — the EXISTING
   Generate/Publish buttons (`LessonHeader.tsx`), the same `POST .../generate` (durable DBOS
   workflow) and `POST .../publish` every other lesson uses.
5. Publishing sets `ContentItem.status = published`; `build_path()` re-reads
   `_published_lessons_by_skill()` on every call — nothing cached, nothing keyed to a rebuild
   action, nothing that requires re-onboarding.

**Conclusion of the inspection**: the smallest missing piece was an END-TO-END TEST proving
this chain fires for real, live, not a missing model/queue/pipeline. Built nothing new;
wrote `e2e/content-gap-lifecycle.spec.ts` instead, using "Agentic AI" (a real canonical
skill in the seeded dev graph with zero lessons at the time) as the trigger skill, per the
owner's exact spec.

**10 sequential scenarios, `test.describe.serial`, all pass live against the real stack**:
0. fresh learner + a JD naming Agentic AI → `content_gap`, confirmed via the real API.
1. the SAME skill is visible in `/admin/content-gaps`, backed by a real persisted
   `ContentDemandEvent` (demand ≥ 1) — not a computed-only value.
2. admin opens the real `/admin/content-gaps` UI, sees "Agentic AI", creates a draft through
   the EXISTING technology/framework picker + `draft-lesson` action (no new UI built).
3. **BEFORE generation**: the learner still sees `content_gap` — a draft is not availability.
4. admin generates through the EXISTING `POST .../generate` (sections-only, to bound the real
   LLM cost/time of this test — same endpoint, smaller call), polling the REAL
   `generation_status` up to ~3.5 min (durable DBOS workflow, not instant).
5. **AFTER generate, BEFORE publish**: still `content_gap` — a generated-but-unpublished draft
   is *still* not availability. This is the specific invariant the owner called out as the
   most important one: **admin draft ≠ learner-visible content; only Publish is the
   availability transition.**
6. admin publishes through the EXISTING Publish button; DB row confirmed `status=published`.
7. Agentic AI disappears from `/admin/content-gaps` automatically — no manual "resolve"
   action exists or is needed.
8. the learner's `GET /goal-path/current` recomputes Agentic AI as `action=learn` with the
   real `lesson_id` attached — confirmed the learner's own identity/`onboarding_completed`
   and the goal's `goal_id` are byte-identical before and after (recomputation, never
   recreation — no re-onboarding, no new goal).
9. the learner's real `/journey` page (no admin action, no API call from the test at this
   point — just the page) shows the published lesson as a real clickable link, the old
   "Praxis is still building this — not teachable yet" copy is gone, and it survives a plain
   reload.

**A real, live side-effect, handled correctly rather than hidden**: "Agentic AI" is a
canonical, PLATFORM-WIDE skill — this test's own Publish action permanently closed that gap
in this shared dev DB, which broke 3 tests in `journey-goal-path.spec.ts` (Pass 8) and its
own `Scenario 8` fixture that had assumed "Agentic AI has zero lessons" as a fixed premise.
This is not a regression in the product — it is the DIRECT, correct proof that Pass 10's
publish action was real and persisted. Fixed by making `journey-goal-path.spec.ts`
self-sufficient: it now creates its OWN fresh, uniquely-named canonical skill
(`POST /admin/skills`) in `beforeAll` and uses that as its content-gap fixture, so it can
never again be closed by someone else's (equally legitimate) test run. Also incidentally
discovered and reused: this "canonical, shared-across-runs skill" behavior means
`content-gap-lifecycle.spec.ts` itself is **idempotent across re-runs** — a second run finds
the draft its first run created (via the panel's own `recommended_action="publish_draft"`
reuse-first path) rather than creating a duplicate, which is exactly the product behavior
the queue exists to produce, exercised by accident and left as a feature of the test, not
patched around.

**Verified**: `content-gap-lifecycle.spec.ts` 10/10 pass (`--project=desktop`, ~30s once a
draft already exists from a prior run, longer on a truly cold first run because of live
generation). `journey-goal-path.spec.ts` re-verified 7/7 after the self-sufficiency fix.
`dashboard-goal-cta.spec.ts` + `journey-editorial.spec.ts` re-run clean (14/14) as a
regression sweep. Nothing in `mission_composer.py`, `journey_scheduler.py`,
`goal_path_service.py`, `content_demand_service.py`, or any admin route was modified this
pass — nothing needed to be.

**What remains genuinely open, in the owner's own priority order**: nothing from STEP 10 —
this chain is proven closed. Still open from earlier passes: `dashboard-ia-runtime.spec.ts`
needs its 5 seeded `walk-*` learners (seed script's non-prod guard still correctly refuses on
this checkout's accumulated test accounts — deliberately not forced); the onboarding-wizard-
as-entry-point item (see below) remains unverified by design.

### Pass 11 (2026-09-02) — STEP 11: Dashboard now renders the Goal Journey Authority's own
act as a marked primary — the same fact `/journey` already showed, finally visible where the
owner's own framing says it belongs ("Journey = the whole road; Dashboard = what do I do now")

**Session restart note**: this pass opened with Docker Desktop's daemon down (environment/
machine restart between sessions — dates jumped 2026-08-28 → 2026-09-02 in the transcript).
Relaunched Docker Desktop, waited for the daemon, `docker compose up -d` — all 4 containers
came back healthy from the SAME images built at the end of Pass 10 (working-tree source
unchanged since then), confirmed via `/health` still reporting `git_commit: 9c3404e`. No
work was lost; nothing needed to be redone before continuing.

**Inspected first** (current data flow, before any implementation — see the full inventory
atop `e2e/dashboard-goal-progress.spec.ts`): `mission_composer` item 1 was ALREADY goal-aware
(the Authority's act, overridden onto the goal's own next action when off-journey) — the
CALCULATION was correct. What was missing was RENDERING: the big "Continue Learning" card is
unconditionally `null` for every `goalFirst` learner (`card = act && !goalFirst ? ... :
null`), and `MissionLine` (the only other candidate) is a quiet, UNMARKED text link to
`/journey` that never carries `[data-journey-primary]` and never links straight to a lesson.
Net effect, confirmed live before any fix: a goal-first learner PAST assessment, with a real
teachable lesson waiting, got **zero** marked primary CTA — a worse gap than the
already-fixed assessment-gate case (Pass 9). Also confirmed: `_goal_next_non_lesson_act`'s
own docstring has said "(validate / content gap)" since it was written, but only `validate`
was ever implemented — a goal whose only remaining work is a content gap produced an EMPTY
mission (silence), not the "still being built" state the owner asked for. And: the position
tile's "N/154 lessons" is platform-wide for every learner, goal or not — never "X of Y
requirements" for the active goal.

**Tests written FIRST, run RED against the unmodified Dashboard, per the owner's explicit
process** (`e2e/dashboard-goal-progress.spec.ts`), confirmed exactly the above two gaps live
before any implementation. Getting a genuinely "past assessment, still has real teachable
work" fixture took three tries, kept in the code as commentary because the next person will
hit the same wall: raw exercise attempts (2, then 4, then 8) landed INCONSISTENTLY across a
JD's multiple skills — 2 cleared only some, 8 pushed everything straight to `already_strong`
with nothing left to test against. Answering WRONG through the REAL `/diagnostic/plan` +
`/diagnostic/answer` flow (the same mechanism `DiagnosticPanel` itself drives) reliably
lands every skill at `needs_learning` — real evidence, real "learn" items, gate cleared. Not
a testing trick: a learner who genuinely doesn't know an answer yet produces exactly this
state for real.

**Backend fix** (`mission_composer._goal_next_non_lesson_act`, one function): added the
missing `content_gap` branch (checked after `validate`, matching `build_path`'s own
precedence) — `{"act": "content_gap", "lesson_id": "", "reason_code": "goal_content_gap",
"title": <skill_name>}`. Regression test:
`test_mission_surfaces_a_content_gap_when_that_is_the_only_work_left`
(`test_journey_authority_goal_first.py`) — a goal whose one required skill has zero lessons
now produces a real item 1 instead of an empty mission.

**Frontend fix** (`dashboard/page.tsx`, `diagnostic-panel.tsx` untouched this pass — Pass 9
already marked it): fetches `/mentor/mission` directly (mirrors what `MissionLine` already
fetches; kept as an independent call rather than lifting state into `MissionLine`, which has
exactly one caller and no other reason to change shape) and renders `mission.items[0]` as a
THIRD real card shape, all three marked `data-journey-primary`:
- a real lesson (`lesson_id` present) → `Link` straight to `/learn/lessons/{id}`, labelled
  "Your next step" / "Continue".
- a content gap → a plain (non-link) marked block: "Content coming soon" + the skill name +
  the same no-redo-onboarding promise `/journey`'s content-gap rows already carry (Pass 7).
- a validate act (no lesson to open) → `Link` to `/journey`, labelled "Validate your
  evidence" / "Validate" — a real, marked control, never a dead href.

Added a second, independent stat (`goalProgress`, from `lstate.journey` —
`current_journey.resolve()`'s own per-skill `done`/`total`/`completed`, the SAME field
`/journey`'s chapter already renders, not a second calculation): replaces the "Lessons
N/154" tile with "Requirements X/Y" for a goal-first learner, and silences the D9
`progressMeaning()` interpretation line for that case (it only understands the legacy
`ProgressScope` shape — feeding it a goal count would risk contradicting the tile right
above it). Mentor Notes' `facts` now prefer `goalProgress` too, for the same
no-contradiction reason.

**One real syntax bug caught by the build itself, not a review** — worth naming so a future
comment edit near a JSX attribute list doesn't reintroduce it: a `/* ... */` block comment
between two JSX props (valid JS-attribute-list syntax, no braces needed) picked up a stray
trailing `}` while being edited, silently turning `*/` into `*/}` — `next build` failed
immediately with a real parse error pointing at the exact line. Fixed, rebuilt clean.

**Verified**: `dashboard-goal-progress.spec.ts` 5/5 passed (1 skipped — the standard JD used
for the other 5 scenarios doesn't itself produce a content gap; that exact contract is
separately proven by the new backend test above). Regression sweep: 49 backend tests
(`test_journey_authority_goal_first.py` + `test_mission_composer.py` +
`test_dashboard_assessment_gate.py` + `test_diagnostic_evidence_contract.py`) and 13
frontend specs (`dashboard-goal-cta.spec.ts` 6/6, `journey-goal-path.spec.ts` 7/7) — all
clean, nothing regressed. Live screenshot: a goal-first learner past assessment shows "YOUR
NEXT STEP / Validation, Response Models & Error Handling / Continue →" and "REQUIREMENTS
0/3" — the owner's own mockup shape, not approximated.

**Explicitly NOT touched this pass, per the owner's own scope line** ("Do not modify Admin
or Journey unless a shared contract genuinely requires it"): `journey/page.tsx`,
`goal-journey-path.tsx`, and every admin route/page are untouched. The one shared contract
this pass DID touch (`_goal_next_non_lesson_act`) lives in `mission_composer.py`, which both
Dashboard and `/journey`'s `JourneyStory` "Today" line already consume — extending it
correctly serves both without either page's own code changing.

**What remains open**: the exhaustive "YOUR PREPARATION" checklist the owner's mockup
sketched (every requirement as its own row — proven/teachable/gap — directly on the
Dashboard, not just item 1) was NOT built this pass; item 1 (the single next action) is. The
full checklist would substantially duplicate `GoalJourneyPath` (Pass 7) one screen over, and
the owner's own architectural framing this pass ("Dashboard = what do I do now, Journey =
the whole road") argues AGAINST building it — flagged here rather than silently decided, in
case that reading is wrong. `dashboard-ia-runtime.spec.ts`'s seed-learner gap (Pass 9) and
the onboarding-wizard-as-entry-point item (below) remain open, unchanged.

### Pass 12 (2026-09-04) — STEP 13: Lucy/Mentor now follows the SAME active Goal Path, closing
the 6th-through-9th instances of the "empty `learning_track` ⇒ unscoped across the learner's
whole history" bug-class first found on the Dashboard (Pass 9), in `mission_composer` (Pass 6)
and in `journey_scheduler`

**Step 12 (Admin UX polish) was explicitly skipped by the owner** to go straight from Step 11
to Step 13 — noted here only so the numbering gap is not read as a missed step.

**Inspected first, per the owner's explicit "do not redesign Lucy's UI, inspect the complete
data flow first" instruction** (full inventory kept as the module docstring atop the new test
file, `test_lucy_goal_scoping.py`) — traced every place Lucy assembles learner context or a
recommendation and found FOUR real leaks, all the exact same root cause already fixed four
times elsewhere in this arc:
1. `lucy_service.resolve_current_lesson_id` — the lesson Lucy infers she is grounded in when a
   turn carries no explicit scope. Scoped via `learner_state._track_lesson_ids
   (user.learning_track)`, empty by design for every role/JD goal (Pass 1) — so it fell
   through to "most recently touched lesson across the learner's WHOLE history".
2. `lucy_service.build_mentor_observation_context` — read `MentorObservation` DIRECTLY,
   bypassing `observation_engine.recommendations()`'s own goal-scoping wrapper
   (`mission_composer._in_universe`, Pass 6) entirely. An off-goal observation ("you keep
   missing Code Review") could enter Lucy's system prompt verbatim for a goal-first learner
   whose active goal needs no such skill.
3. `lucy_tools.find_practice_exercise` (the model's own no-`lesson_id` fallback path) — picked
   the learner's single most-recently-touched `LessonProgress` row, globally, unscoped.
4. `lucy_tools.current_progress` — same unscoped "most recent lesson" fallback, PLUS a
   platform-wide `lessons_completed` count and a raw `learning_track` field (empty/misleading
   for a goal-first learner) — the exact "0/154 instead of X/Y requirements" class Pass 11
   fixed on the Dashboard, present here independently.

**Inspected and deliberately left unchanged**: `lucy_tools.search_curriculum` — an EXPLICIT
topic search ("what do you have on React?"), not a recommendation engine; goal-scoping a
direct catalogue lookup would make Lucy unable to answer a genuine question about the wider
library, which is not what any of the owner's A-F contracts ask for.

**Tests written FIRST** (`test_lucy_goal_scoping.py`, 6 tests), run RED against the unmodified
code before any fix — confirmed "6 failed" live. One self-inflicted bug found and fixed before
trusting that RED: the first two tests originally compared a UUID object against a string with
`!=`/`==`, which is vacuously true/false for any value regardless of the real bug (a UUID is
never `==` to a str) — normalised both sides to `str(...)` before trusting the result.

**Backend fixes, all reusing `current_journey.resolve()` — no new goal-path calculation
anywhere, per the owner's explicit instruction**:
- `resolve_current_lesson_id`: when `current_journey.resolve()` reports `kind == "goal"`,
  scopes the "most recently touched lesson" query to the goal's own `lesson_ids`; otherwise
  falls back to the pre-existing `_track_lesson_ids` legacy scoping unchanged.
- `build_mentor_observation_context`: for a goal-first learner, filters `MentorObservation` to
  `skill_id IN (goal's own skill_ids)` — an empty goal skill set or an unattributed
  (`skill_id IS NULL`) row is excluded outright (`sqlalchemy.false()`, not defaulted to
  allowed), mirroring `mission_composer._in_universe`'s exact rule rather than re-deriving it.
- `lucy_tools.find_practice_exercise` / `current_progress`: both now delegate their "current
  lesson" fallback to `lucy_service.resolve_current_lesson_id` (lazy-imported inside the
  closure to avoid the circular import — `lucy_service` imports `lucy_tools` at module load).
  `current_progress`'s `lessons_completed` count is now scoped to the goal's own `lesson_ids`
  for a goal-first learner (0 if the goal has none yet, never a platform-wide count), and
  `learning_track` reports the goal's own title in that case instead of the empty/legacy field.

**Verified**: `test_lucy_goal_scoping.py` 6/6 GREEN. Regression sweep: all 17 other
`test_lucy_*.py` files (162 tests) GREEN; `test_journey_authority_goal_first.py` +
`test_journey_authority.py` + `test_journey_authority_2_0_1.py` +
`test_journey_authority_2_0_2.py` + `test_mission_composer.py` + `test_observation_engine.py`
+ `test_mentor_api.py` + `test_mentor_home.py` + `test_goal_path_p0.py` (117 tests) GREEN. Full
backend suite: **1532 passed, 6 skipped, 0 failed** (fresh `test.db`) — nothing regressed.

**Scope disclosure, not silently narrowed**: these 6 tests prove the CONTRACT at the
deterministic data/function layer that feeds Lucy's system prompt and tools — the same layer
every other fix in this arc has been proven at — not Lucy's actual phrased chat reply. Proving
the literal sentence Lucy speaks would need either a mocked LLM or accepting a real provider's
non-determinism in CI; that is a different, larger piece of work than this pass's brief, and
was not attempted. What IS proven: the exact off-goal lesson, off-goal observation, and
off-goal exercise Lucy could have been handed are now structurally unavailable to her before
any LLM call happens — an off-topic answer would have to be invented from nothing, which the
existing safety/grounding design (system-prompt fencing, "don't mention context you weren't
given") already discourages independently.

**Not built, and not asked for this pass**: a dedicated "content gap" / "already proven"
phrasing check inside Lucy's prompt templates (contracts C and D in the owner's A-F list).
Both are already satisfied structurally — `build_mentor_observation_context` and the tools no
longer surface a fake or stale lesson for Lucy to reference — but no test asserts Lucy's own
words handle a content-gap or already-proven case gracefully; that would need the chat-turn
level proof disclosed above. Flagged rather than silently assumed covered.

**Explicitly NOT touched this pass, per the owner's own scope line** ("Keep Journey and Admin
untouched unless a shared backend contract genuinely needs modification"): no shared contract
needed changing — `current_journey.resolve()` and `mission_composer._in_universe`'s rule were
reused exactly as they already existed. `journey/page.tsx`, `dashboard/page.tsx`, and every
admin route are untouched.

## PARTLY CLOSED — Onboarding as the journey entry point

**Status (updated 2026-09-10): the JD/role shape is now VERIFIED IN A BROWSER, end to end.
The other three sub-items below remain open.** Do not read this section as fully green.

### The product rule this implements (keep it)

Onboarding's first answer is no longer just `profile.goal` — it decides **how Praxis sources
the learner's journey**:

```
Interview Preparation / Job Switch -> role + JD          -> required skills -> journey
Skill Enhancement                  -> technology/course  -> that technology's canonical
                                                            content graph -> journey
Certification                      -> syllabus/exam text -> required skills -> journey
```

All four end at the SAME machinery: `GoalTarget` -> Goal Path Engine -> Journey Authority ->
shared content -> learner evidence. **There is no second journey engine, and `learning_track`
must never become the authority again** (Journey Authority exists because it once was).

A technology intent must never be turned into a synthesised job description: its requirements
are the canonical skills that technology's published lessons already teach
(`_create_from_technology`, `source_text = "technology:<slug>"`).

### VERIFIED

- `POST /goal-path/intent` for all three shapes, via API on the running stack: job_switch + JD
  (2 skills / 4 actions), skill_enhancement + technology (6 skills / 7 actions, title
  "Improve Python skills"), certification + syllabus (3 skills / 5 actions). All three yield
  `current_journey.kind = goal`.
- 6 service tests (`test_onboarding_journey_intent.py`), incl. refusing missing input rather
  than inventing it, and one-active-goal after each intent.
- **In the browser:** picking an intent persists it (`goal=job_switch` reached the server), and
  **Skill Enhancement correctly does NOT show the JD step**.

### NOW VERIFIED IN A BROWSER (2026-09-10) — the main gap, closed

`frontend/e2e/onboarding-journey-entry.spec.ts`, **5 tests / 11 checkpoints, all green**, on a
fresh learner in a fresh browser context, JD shape (`job_switch`):

- **Wizard finish -> `buildJourney()` -> GoalTarget** — the exact path that "has never executed
  in a browser". It now has: fresh learner (`/goal-path/current` 404) -> Lucy's welcome beat ->
  language chooser -> Job / Tech Switch -> experience -> weekly commitment -> JD pasted into the
  real textarea -> Done -> a real, persisted `GoalTarget` whose title comes from that JD, with
  `users.me.goal = job_switch` and `onboarding_completed = true`.
- **Journey Authority resolves to that goal**: `/learner/state.current_journey.kind = "goal"`
  and `.goal_id` equals the goal the wizard just created (no second goal appeared).
- **`/journey` renders that goal's COMPLETE roadmap** from a fresh browser session: every mapped
  requirement AND every unmapped requirement from `/goal-path/current` is present in the DOM —
  expected set read from the API, never hardcoded.
- **First actionable state is the existing authority's**, not an invented one: with no evidence
  yet the ADR 0032 assessment gate correctly owns the single primary (no `data-journey-act`);
  otherwise it must equal `/mentor/mission` item[0]'s act. Both states asserted.
- **Refresh persists** the identical rendered journey and the same `goal_id` — nothing rebuilt.
- **No legacy learning-track content**: `learning_track` stays empty for a JD goal, the legacy
  "Map my road" track-roadmap affordance is absent, and the goal journey renders instead.

Step 14's Phase 1 (Pass 13) independently drives the same wizard to finish with the
`interview_prep` intent, so two of the three JD-shaped intents are now browser-proven.

### STILL OPEN (not claimed by the above)

- **Skill Enhancement, end to end in a browser** — the technology shape. API + service tests
  cover it, and the browser is verified only as far as "it correctly skips the JD step".
- **Certification, end to end in a browser** — syllabus shape, API-verified only.
- **Redo onboarding into a DIFFERENT intent**, leaving exactly one active goal — untested in a
  browser. (Archive-and-replace itself is proven at the API/Journey level by Pass 13 Phase 12.)

### Why it was unverified before (so nobody repeats the work)

Four Playwright drivers failed on this page, and none of the failures was a product defect:

1. A "click any unselected option" scan **oscillated between the four intent cards** and never
   pressed Continue.
2. The first screen for a fresh learner is **Lucy's welcome** (`Let's begin.` / `Explore
   first`), which also carries the language chooser — not a step with a Continue.
3. Drivers then stalled on **Lucy's acknowledgement screen** ("A switch takes courage…"), where
   the selectors found no enabled Continue.

Automation was stopped on budget grounds, by decision, not because the flow was proven broken.
**That judgement was correct**: when the same wizard was driven again (Pass 13, then
`onboarding-journey-entry.spec.ts`), it completed on the first attempt with no product change —
the fix was in the driver, which now handles those three screens explicitly and in order
(`Let's begin` -> language chooser -> intent -> Continue), rather than scanning for options.

**Manual smoke test for the sub-items still open** — follow what the screen actually shows, not
a fixed sequence: Profile -> Redo onboarding -> *Let's begin* -> **Skill Enhancement** -> pick a
technology -> experience -> weekly time -> Done. Confirm no JD screen appears, the journey is
that technology's own, and exactly one active goal remains. Repeat for **Certification**.

### Merge risk on this file

`frontend/src/app/onboarding/page.tsx` now carries BOTH this work's step 5 (target document)
and another session's language-selection step. Expect a conflict there; it is the one file
where this slice and another session's feature genuinely overlap.

## Defects found by browser verification (fixed, with regression tests)

1. Diagnostic panel closed after every answer (spinner remount). `load(silent)`; the
   `onClick={load}` MouseEvent trap was caught by tsc.
2. Reuse candidates matched substrings — `"rag"` inside `"sto-rag-e"` — so an admin tagged
   *SQLAlchemy Models* to RAG Evaluation, which then reached every learner needing that skill.
   Now whole-word matching.
3. "Define skill" left the requirement in "Not modelled yet" (the goal's stored snapshot still
   said unmapped). The queue now late-maps on read, as the path already did.
4. `.NET` / `C#` reported as JD requirements — `_norm()` stripped the punctuation that is those
   names' identity, so `"c#"` normalised to `"c"` and matched any prose. Shared
   `term_matching.py`; see Item 2 above.
5. Dashboard showed "Today's Mission" and the legacy "Start your track" card at once for a
   goal-first learner (`journey_authority.for_journey`'s `start_track` fallback has no concept
   of an active goal). Gated on `current_journey.kind === "goal"`; see Item 3 above.
6. `/journey`'s "The whole journey" section said a goal's skills had zero published lessons
   while the timeline above it was already showing three covered ones — the legacy exhaustive
   explorer is unconditionally emptied for goal-first learners, so `!hasRoad` was true
   regardless of real coverage. Gated the empty-state fallback on `mission.items.length` too;
   see Item 3 above.

## Migration order (apply in this sequence)

```
b2c4e6a8d1f3   (pre-existing head)
  -> c3d5f7a9b2e4  goal_targets: goal_type + status
  -> d4e6f8b1c3a7  content_demand_events
  -> e5f7a9c2b4d8  exercise_attempts.source
  -> a1b2c3d4e5f6  learner language preference   << ANOTHER SESSION'S migration
```

⚠️ `a1b2c3d4e5f6` is **not part of this work** but chains onto `e5f7a9c2b4d8`. Renumbering or
dropping the migrations above will break it. All three of ours are guarded (`create_all` also
builds these tables/columns, and CD starts the app before migrations run).

## Commit groups

**1 — goal + onboarding lifecycle**
```
backend/app/models/goal.py
backend/app/services/goal_path_service.py
backend/app/api/v1/goal_path.py
backend/app/schemas/goal_path.py
backend/app/api/v1/users.py                     (onboarding reset)
backend/app/api/v1/roadmap.py                   (read no longer generates)
backend/app/services/llm_service.py             (extract_job_requirements)
backend/app/tests/test_onboarding_journey_intent.py
frontend/src/app/onboarding/page.tsx            ⚠️ shared with another session's language step
backend/migrations/versions/c3d5f7a9b2e4_goal_target_active_contract.py
backend/app/tests/test_goal_path_p0.py
backend/app/tests/test_onboarding_reset.py
backend/app/tests/test_roadmap_no_autogenerate.py
backend/app/tests/test_learner_initialization_pipeline.py   (contract updated deliberately)
frontend/src/app/(dashboard)/goal/page.tsx
frontend/src/domains/learning/api/goal-path-service.ts
frontend/src/domains/identity/api/auth-service.ts
frontend/src/app/(dashboard)/profile/page.tsx
frontend/src/app/(dashboard)/layout.tsx          (My Goal nav)
```

**2 — journey authority**
```
backend/app/services/current_journey.py
backend/app/services/learner_state.py
backend/app/services/mission_composer.py
backend/app/services/planner_service.py
backend/app/tests/test_journey_authority_goal_first.py
backend/app/tests/test_learner_state.py          (frozen-contract pin updated deliberately)
frontend/src/app/(dashboard)/journey/page.tsx
frontend/src/app/(dashboard)/dashboard/page.tsx  (start_track suppressed for a goal journey)
frontend/src/domains/learning/api/learner-service.ts
```

**3 — content coverage + canonical skill + admin workflow**
```
backend/app/models/content_demand.py
backend/app/services/content_demand_service.py
backend/app/api/v1/admin.py                      (content-gaps, skills, tagging, draft-lesson)
backend/migrations/versions/d4e6f8b1c3a7_content_demand_events.py
backend/app/tests/test_content_coverage_demand.py
frontend/src/app/admin/content-gaps/page.tsx
frontend/src/app/admin/content-gaps/skill-content-panel.tsx
frontend/src/app/admin/layout.tsx                (nav entry)
```

**4 — diagnostic evidence**
```
backend/app/services/diagnostic_service.py
backend/app/api/v1/diagnostic.py
backend/app/api/v1/__init__.py
backend/app/models/progress.py                   (source marker)
backend/app/repositories/progress_repository.py
backend/app/main.py                              (model imports)
backend/migrations/versions/e5f7a9c2b4d8_attempt_source_marker.py
backend/app/tests/test_diagnostic_evidence_contract.py
frontend/src/domains/learning/components/diagnostic-panel.tsx
```

**5 — documentation**
```
docs/decisions/0032-diagnostic-evidence-contract.md
docs/plans/goal-to-path-engine.md
docs/plans/journey-authority-goal-first.md
docs/backlog.md
docs/plans/HANDOFF-goal-lifecycle-2026-08-21.md
CLAUDE.md                                        (stale test.db trap)
```

Also in group 1/3 from an earlier slice in the same session: the admin dashboard framing work
(`backend/app/api/v1/admin.py` dashboard summary, `backend/app/schemas/content.py`,
`backend/app/tests/test_dashboard_needs_attention.py`, `frontend/src/app/admin/dashboard/page.tsx`,
`frontend/src/app/admin/content/page.tsx`, `frontend/src/domains/curriculum/api/admin-dashboard-service.ts`,
`frontend/src/app/admin/content/[contentId]/*`).

## MUST NOT be committed with this work

Other sessions' changes, verified as carrying none of this work's markers:

```
content_pool/**                          (a verified DB->pool sync push, its own commit)
backend/.pb_review/                      (an ad-hoc review dump; not referenced anywhere, not gitignored)
backend/app/api/v1/content.py
backend/app/models/content.py, models/user.py, schemas/user.py
backend/app/services/{content_sync,lucy_service,source_registry}.py
backend/app/tests/test_source_registry.py
backend/migrations/versions/a1b2c3d4e5f6_learner_language_preference.py
frontend/src/app/(dashboard)/{learn/lessons/[lessonId],progress}/page.tsx
frontend/src/app/onboarding/page.tsx
frontend/src/app/admin/users/page.tsx
frontend/src/components/{markdown,exercise-item}.tsx
frontend/src/domains/curriculum/api/content-service.ts
frontend/src/shared/session/use-auth-store.ts
docs/project-plan.md

# Found untracked (2026-08-25 re-check before commit) — same other-session i18n/translation
# feature as the migration above, just not yet added to this list:
backend/app/scripts/export_translations.py
backend/app/scripts/preflight_translation_promotion.py
backend/app/scripts/promote_translations.py
backend/app/services/content_localization.py
backend/app/services/translation_service.py
backend/app/tests/test_learner_language.py
backend/app/tests/test_translation_workflow.py
backend/app/tests/test_publish_pool_autosync.py         (content_pool sync, not this work)
frontend/src/app/admin/content/[contentId]/_components/TranslationPanel.tsx
frontend/src/domains/identity/components/language-toggle.tsx
frontend/src/shared/lib/i18n.ts
```

## Known limitations

- Defining a canonical skill does not immediately surface it as a content gap: demand is
  recorded when a learner's path next recomputes. Honest (demand is the learner's, not the
  admin's click) but it gives admin no instant feedback.
- Diagnostic has no session object, no adaptive selection, no readiness scoring — deliberately
  (ADR 0032). Item selection is "first N untried items tagged to the skill".
- `roadmap_data` still exists and is still generated at onboarding / track switch. It no longer
  controls the journey. Retirement is backlog item 11, deliberately deferred.
- `/journey` renders the goal path through the legacy explorer's shape; it has not been
  redesigned for goal semantics (progress denominators still read as track statistics).

## Dev database state (local only)

Kept as a reusable demo: admin `uiwalk-admin@praxis924.local` / `UiWalk#924`; learner
`goalwalk-3fd7ccec@goalwalk.example.com` / `Walk#Through924` (the 4-actions -> 1 adaptation);
canonical skill `rag-evaluation` with the published lesson *RAG Evaluation basics* tagged to it
(the supply/demand loop end to end).

Removed: 54 temporary learners from this session, the empty *Service Observability* draft and
its skill, and the `postgresql` test skill. Verified untouched: 228 published lessons and all
non-test learner evidence. **`e2e-learner-*@example.com` accounts belong to another session and
were deliberately left alone.**

---

### Pass 13 (2026-09-10) — STEP 14: the FULL goal lifecycle proven end-to-end on ONE learner, in ONE continuous run — 14/14 GREEN. Two real product/data findings surfaced that no isolated slice test could have caught, one fixed, one tracked.

**The bar the owner set**: one learner, one continuous lifecycle, no redo-onboarding between
transitions, no new learner mid-flow, no manual Journey rebuild, no changing the goal merely
to make an assertion pass. `Onboarding -> Goal -> Goal Path -> Journey -> Dashboard -> Lucy ->
evidence -> recalculation -> content gap -> admin generate -> draft stays invisible -> publish
-> same learner sees it, unprompted.` File: `frontend/e2e/full-lifecycle-regression.spec.ts`
(14 tests, `test.describe.serial`, desktop project).

**FINDING A — FIXED (product): `/goal`'s all-or-nothing assessment gate hid independently
teachable lessons.** `goal/page.tsx` gated the ENTIRE "Start here" lesson list behind
`s.needs_assessment === 0`. The intent was sound (don't give a learner two competing answers to
"what should I do now?" — DiagnosticPanel is the primary action while evidence is missing), but
the abstraction was wrong: ONE unassessed requirement hid EVERY teachable lesson, including a
lesson admin had just published for a requirement of this learner's own goal. Caught only by
running the full lifecycle: `/goal-path/current` correctly reported the newly published lesson
as `action: "learn"` with a real `lesson_id` (Phase 9 asserts exactly this, and passed), while
`/goal` rendered the skill as a plain grey "we haven't assessed this" chip with no link at all —
and `/journey`, which has no such gate, showed the same lesson correctly the whole time. Worse,
combined with Finding B this was PERMANENT for this goal, not a passing state. Fix: the "Start
here" section renders whenever `learnItems.length > 0`, independent of assessment status;
DiagnosticPanel still renders first and still owns the primary suggested action. The empty-state
copy ("your evidence already covers everything") was dropped rather than shown unconditionally —
it would be an outright false claim in the "nothing mapped is teachable yet" case.

**FINDING B — TRACKED, NOT FIXED (content/data quality): several published lessons' exercises
carry no `Exercise.skill_id`, so their skills can never be diagnosed.** `diagnostic_service.select_items`
selects on `Exercise.skill_id` (an exercise-level column), not on the lesson-level
`ContentItemSkill` tag. Measured live: Error Handling (4) and HTTP API Design (30) have tagged
exercises; RAG Evaluation, Agentic AI, .NET and C# have ZERO. Those skills return
`reason="no_items"` and stay `needs_assessment` **forever** — `/diagnostic/plan` correctly
reports `complete: true` (nothing left it CAN ask) while `gaps[].status` still reads
needs_assessment for them. That is honest behaviour, not an assessment-engine bug, and this pass
deliberately did NOT paper over it (no fixture tagging, no engine inference). It is why
Phase 3b's stopping condition is `/diagnostic/plan.complete`, the SAME flag `DiagnosticPanel`'s
own `onPending` reads (`Boolean(plan?.has_goal && plan?.next_item)`) — not "zero needs_assessment".

**FINDING C — noted (pre-existing, another suite): `content-gap-lifecycle.spec.ts` is now
permanently red on its own premise.** It hardcodes "Agentic AI must start as a content gap", and
its OWN Pass 10 run published a lesson for Agentic AI. Not caused by this pass, not fixed here
(scope freeze); this file's coverage supersedes it and is race-free by construction.

**Five test-side corrections, each root-caused before any change** (the owner's rule: report the
failing transition + canonical API + actual UI/DB state + where source-of-truth diverged,
*then* fix the smallest thing; never weaken an assertion to get green):

1. *Dashboard vs the assessment gate.* Comparing `[data-journey-primary]`'s act to
   `/mentor/mission` item[0] is INVALID while 6/6 requirements are unassessed — ADR 0032's gate
   deliberately supersedes the mission, and the gate's own marked element carries no
   `data-journey-act`. Split into Phase 3a (gate legitimately owns the primary) + Phase 3b
   (after clearing assessment via the REAL `/diagnostic/plan` + `/diagnostic/answer` flow, the
   Dashboard is mission-driven and the acts must match). Phase 12 hit the same state again after
   a goal switch and now covers BOTH legitimate states rather than asserting one.
2. *`finishReading()` was stale test infra.* The lesson page's copy is "I've Finished Reading";
   the shared helper matched `/finish reading/i`, which does not match "Finished". Widened to
   `/finish(ed)? reading/i` (also un-breaks `journey-freshness.spec.ts`).
3. *RAG Evaluation cannot carry graded evidence.* It and Agentic AI were generated
   `sections_only=true` by Pass 10 and have ZERO exercises. Phase 5's evidence fixture moved to
   Error Handling (one published lesson, 10 real MCQs).
4. *One `page`, two identities.* Phase 7 called `loginAsAdmin` then `loginAsLearner` on the SAME
   Playwright page; the browser still held the admin session, so `/login` correctly redirected to
   `/admin` and the learner login had no form to fill. Split into 7a (admin) / 7b (learner) —
   each `test()` gets a fresh, unauthenticated context, the pattern every other suite here uses.
5. *A hardcoded gap skill is a race against this file's own prior runs.* "C#" was confirmed live
   as a real content gap, then this file's own Phase 7/8 published it, and the next run failed
   Phase 2's premise. Now `beforeAll` creates a throwaway `Zz Lifecycle Content Gap Skill
   <timestamp>` (same pattern as `journey-goal-path.spec.ts`) — zero published lessons by
   construction. Phase 7a also no longer branches on the panel's `recommended_action` banner:
   `tag_existing` is a real third outcome (the reuse-first candidate search matches broadly, even
   semantically unrelated lessons), and the "Create a draft" section renders unconditionally.

**Verified**: `full-lifecycle-regression.spec.ts` **14/14 GREEN in one fresh run from Phase 1**
(no mid-run continuation, no state reuse). Regression sweep after Finding A's product change:
`journey-goal-path.spec.ts` + `dashboard-goal-progress.spec.ts` + `dashboard-goal-cta.spec.ts`
= **18 passed, 1 skipped** (premise-not-met skip, pre-existing), zero failures. Backend suite
was untouched by this pass (Finding A is frontend-only). Frontend image rebuilt and the shipped
code PROVEN in the container (old removed string absent, new chunk hash present) before the run.

**What this proves, stated exactly**: this single-learner lifecycle was verified end-to-end
across the tested surfaces and transitions — real onboarding UI -> JD -> goal -> path ->
Journey -> Dashboard -> Lucy context -> real lesson completion + graded evidence -> path
recalculation -> content gap -> persisted demand -> admin queue -> draft (invisible to the
learner, on every surface, before AND after generation) -> publish -> the SAME learner's goal
path exposing the new lesson with no re-onboarding and no goal change -> Goal/Journey/Dashboard
convergence -> refresh persistence -> goal-switch isolation. It does NOT prove Praxis924 is
leak-free in general.

**Untested boundaries, disclosed**: (a) Lucy is proven STRUCTURALLY (Phase 4 + the Step 13
contract tests) — her actual phrased reply is not asserted, which would need a mocked or live
LLM call; (b) desktop project only, mobile not run for this suite; (c) "switch back to the
previous goal" was not attempted — `create_from_jd` only archives-and-replaces and the product
has no reactivate-an-archived-goal endpoint, so there was nothing to test without building one;
(d) Finding B is tracked, not fixed, so several requirements in this JD remain permanently
`needs_assessment` by design of the current content data.
