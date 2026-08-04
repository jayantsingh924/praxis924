# Learner State Consumer Audit — track-switch consistency (2026-08-04)

**Why this exists.** Journey Authority 2.0.2 scoped *Resume's* inputs to the active track, and
production immediately showed the next layer of the same defect class: Profile = .NET,
Roadmap = .NET, Continue card = .NET — while "Your week, as I measured it", the Mentor Notes
"Practice it now" CTA, and the Recently feed still spoke JavaScript. Those widgets never read
Resume; they have their own data paths. This audit walks **every** learner-facing surface and
answers, per the owner's brief: (1) what does it read, (2) should it scope to the active
track, (3) is cross-track data intentional, (4) does anything need invalidation on switch.

**Acceptance criterion (owner, 2026-08-04):** after changing the active track, every
learner-facing surface must either **reflect the active track** or **explicitly indicate that
it is historical information**. The UI never silently mixes tracks.

**One structural fact drives every Mentor OS row below:** skills are deliberately
**two-level** (ADR 0018 Amendment 1). A *canonical* skill (`framework_id IS NULL`) is a
transferable competency that accumulates evidence across every framework — cross-track by
construction, and that is frozen design, not a bug. A *framework-specific* skill belongs to
one framework → domain → technology. So "scope Mentor OS to the track" cannot mean "only
skills whose evidence came from this track" (that would break mastery transfer); it means
**"only skills RELEVANT to this track"** — skills taught by at least one lesson in the active
technology. The mechanism already exists: `mentor_home._technology_skill_ids()` computes
exactly this set, and readiness already uses it. The proposal below extends that same filter,
not a new invention.

---

## 1. Already correct after 2.0.2 (verified in prod 2026-08-04)

| Surface | Reads | Status |
|---|---|---|
| Continue / Today's Journey card | `/learner/state` → resume (track-scoped activity) | ✅ |
| Today's Progress tiles (path %, completion) | `progress_scopes` on the in-track anchor | ✅ transitively fixed |
| Path unlocks | same anchor | ✅ |
| Journey act's review input | in-track `ReviewSchedule` only | ✅ |
| Lucy chat grounding (no explicit scope) | `resolve_current_lesson_id`, track-filtered | ✅ |
| Roadmap | `roadmap_data` envelope validated by `_track_slug`; cleared on switch | ✅ |
| Profile | `users` facts | ✅ |

## 2. Stale consumers found (the owner's screenshots, root-caused)

| # | Surface | Reads (verified in code) | Why it leaks | Proposed treatment |
|---|---|---|---|---|
| S1 | **Mentor Notes** card + **"Practice it now"** CTA | `GET /mentor/observations` + `/mentor/recommendations` → `observation_engine` → mastery StateViews over **all** skills with evidence, any track | Engine has zero track awareness (verified: no track/technology reference in the file) | Filter observations & recommendations at **read** to track-relevant skills (`_technology_skill_ids`). Persisted `MentorObservation` rows are untouched — they're evidence and resurface on switch-back. Canonical skills taught in both tracks legitimately stay. |
| S2 | **"Your week, as I measured it"** narrative | `GET /mentor/home` → `_narrative`: last-7-days attempts grouped by skill, global | Same — pure attempt window, no track filter | Same track-relevant skill filter on the narrative's advanced/needs lists. |
| S3 | **Lucy presence** (dashboard greeting, `today_focus`, launcher dot) | `mentor_delivery.presence` — skill states unscoped; `_attach_lessons` picks **any** published lesson teaching the skill (alphabetical) | Can hand a .NET learner a JS focus item with a JS lesson link | Track-relevant skill filter on focus items; `_attach_lessons` prefers an in-track lesson when one exists. |
| S4 | **Practice hub** `/practice` + `/practice/topics/{skillId}` | `practice_service.skills_index` — every canonical skill with an eligible challenge, platform-wide | Unscoped topic list | Filter index to track-relevant skills; the skill page itself stays reachable by URL (deep links from history remain honest). |
| S5 | **Recently / LucyTimeline** ("Solved Hello JSX") | `GET /mentor/timeline` → `mentor_events` — the recorded past | **Not stale — it is true history.** The defect is *unlabeled* history: a JSX entry with no track context on a .NET dashboard reads as current | **Label, don't filter** (per the acceptance criterion's second arm): each entry carries its technology name when it differs from the active track. Lucy's memory stays complete — Article V forbids fabricating a past, and deleting one is the same sin. |
| S6 | Weekly **digest** counts (attempts/correct/active days) | `/mentor/home` `_digest`, global week | Names **no artifacts** — pure effort counts. "Your week" measuring all effort is arguably honest | Owner call: leave as-is (effort is effort) or apply the same skill filter. Recommend **leave**; nothing on it can read as the wrong track. |

## 3. Global by design (no change; listed so absence ≠ omission)

- **XP / Level / Streak** — versioned platform formula (ADR 0021); gamification is
  deliberately cross-track.
- **Leaderboard, achievements, followers** — social/platform surfaces.
- **`/progress` accuracy, streak, active-days summary** — practice facts about the learner,
  not a position claim; its scoped rollups already come from the fixed anchor.
- **Library `/learn`** — the full catalogue; browsing is exploration by definition.
- **Readiness** — already track-scoped (the one Mentor OS read that was).
- **Search, messaging, notifications, mock interview, discussions** — no position semantics.
- **Lesson-scoped surfaces** (lesson context, evidence strip, practice workspace for a
  lesson) — explicitly scoped by the lesson in the URL; correct by construction.

## 4. Invalidation answer (owner question 4)

**Nothing needs invalidating on track switch, by design.** Every stale surface above is a
*read-time* defect over evidence tables (`ExerciseAttempt`, `LearnerSkillState`,
`MentorObservation`, `mentor_events`) that must survive switches — they re-activate on
switch-back, same principle 2.0.2 proved for resume. The only persisted per-track projection
is `roadmap_data`, already invalidated + validated. `LearnerReadiness` is keyed by
technology, already correct. Fixing reads, not adding invalidation, is what keeps a
round-trip switch lossless.

## 5. Gap discovered by this audit (needs an owner decision)

**G1 — Cross-track due reviews are now unreachable.** The 2.0.2 ruling said "the full
cross-track review queue stays visible on /progress" — but `/progress` **does not render a
review queue** (verified: no review reads in the page). Old-track `ReviewSchedule` rows now
surface *nowhere* until the learner switches back. Options:
  a. Accept dormancy (reviews re-emerge on switch-back) — zero work, slight honesty gap.
  b. Sprint 2 adds a small "Reviews due elsewhere: N (JavaScript)" line on /progress —
     labeled historical/cross-track info, satisfying the criterion's second arm. **Recommended.**

## 6. Verification plan (after treatments land)

One browser pass, fresh account: activity in track A (lesson + quiz attempts so skill
evidence, observations, timeline entries, and a review all exist) → switch to track B →
walk **every** widget on dashboard/practice/progress/chat and assert: no unlabeled track-A
artifact anywhere; timeline entries labeled; switch back → all track-A surfaces return
intact. Add the same walk as an e2e spec so the next new widget can't silently regress this
(`e2e/track-consistency.spec.ts`).

**Status (2026-08-04, end of day):** all treatments IMPLEMENTED per the owner's rulings
(S1–S4 filter, S5 label, S6 leave-global, G1 labeled line on /progress).

- Mechanism: `app/services/track_scope.py` — the one definition of "track-relevant",
  threaded to every read site. Same unresolvable-track fallback as JA 2.0.2 (unscoped,
  never scope-to-empty). Nothing is invalidated on switch; every filter is read-time.
- The daily plan (`learner_daily_plan`, INV-36) stays untouched — presence filters at the
  DELIVERY layer, whose stated role is deciding what to present; `est_minutes` is
  recomputed from the presented items.
- Pins: `backend/app/tests/test_track_scope_consumers.py` (10 tests, incl. the
  evidence-survives + payload-scoped split for observations).
- **Verification pass finding (fixed same-day):** the browser walk confirmed 6/7 surfaces
  and caught that `mastery_milestone` / `readiness_updated` timeline entries carried no
  technology, making them unlabelable — exactly the criterion's failure mode. Fixed via
  `_technologies_of_skills` (a skill taught in multiple technologies deliberately stays
  unlabeled: a shared skill is not "another track's history"); pinned by
  `test_mastery_milestone_entries_are_labelable_too`.
- **Data-coverage caveat surfaced by verification, pre-existing:** only ~16% of exercises
  carry `skill_id` (233/1433) and only 6 challenges are skill-tagged, so most curriculum
  paths generate no skill evidence for these surfaces to scope. That is the already-known
  Skill Tagging Expansion gap (backlog), not part of this audit's defect class — noted so
  a QA pass on an untagged lesson isn't misread as "Mentor Notes broken".
- **Secondary observation (not a criterion failure, parked):** Lucy's presence greeting
  has a higher evidence floor than Mentor Notes — the two can disagree about whether
  evidence exists on the same screen. Candidate Sprint 4 (Mentor Experience) item.
