# Learner State Inventory — every current source, classified

**Purpose:** ADR 0018's required final design artifact. Implementation of the Learning State Model does
not begin until **every** row here has an owner and a migration destination — so no parallel state
system survives the migration. Classifications: **CANONICAL** (a stored source of truth — stays),
**DERIVED** (recomputable — after migration computed ONLY by the LSM service), **REMOVE** (deleted in
the same PR that flips its surface).

## A. Stored state (database)

| # | Source | Where | Classification | Owner after migration | Destination |
|---|--------|-------|----------------|----------------------|-------------|
| A1 | `LessonProgress` (completed, completed_at, challenge_passed) | `models/progress.py` | **CANONICAL** | LSM (sole reader for state) | unchanged — feeds Position/Progress/Resume |
| A2 | `ExerciseAttempt` | `models/progress.py` | **CANONICAL** | LSM | unchanged — feeds accuracy/XP |
| A3 | `ReviewSchedule` (+ `SPACED_INTERVALS`) | `models/progress.py` | **CANONICAL** | LSM (review-queue component) | unchanged; surfaced with ancestry |
| A4 | `UserAchievement` (string keys) | `models/achievement.py` | **CANONICAL** | achievement service, consuming LSM aggregates | unchanged (per-track achievements = later, from rollups) |
| A5 | `UserSession` (login, last_seen, active_seconds) | `models/activity.py` | **CANONICAL** | LSM (streak/daily-goal inputs) | unchanged |
| A6 | `LessonTimeSpent` (per-lesson seconds) | `models/activity.py` | **CANONICAL** | LSM | unchanged — feeds `last_activity`/Resume |
| A7 | `User.learning_track` (technology slug only) | `models/user.py` | **CANONICAL, shape upgrade** | LSM Track | structured `{technology, domain_path, framework}` (small migration; legacy value readable) |
| A8 | `User.roadmap_data` (whole roadmap as a JSON blob, incl. task done-flags + week status) | roadmap API | **DERIVED-cached** | Roadmap projection over LSM | rebuilt path-aligned; done-flags stop being a second completion store — task state synced FROM `LessonProgress` only (already partly true via `_sync_lesson_progress`); blob retained as cache in v1, derivation candidate for v2 |
| A9 | `Notification` rows / `PushSubscription` | `models/notification.py` | **CANONICAL** | notification service | unchanged; future learning notifications carry ancestry payloads |
| A10 | Mentor OS tables (`LearnerEvent`, `LearnerSkillState`, `LearnerDailyPlan`) | `models/learner_*` | **CANONICAL (separate subsystem)** | Mentor OS | unchanged; feeds LSM's Recommendation slot later, never bypasses it |

## B. Client-side state & calculations

| # | Source | Where | Classification | Destination |
|---|--------|-------|----------------|-------------|
| B1 | `localStorage["learn.lastLesson"]` ("continue where you left off") | `content-service.ts:20`, written `lessons/[lessonId]/page.tsx:214`, read `learn/page.tsx:33` | **REMOVE** (demote to offline hint at most) | Resume API (canonical Resume object) |
| B2 | Client XP formula `lessons*100 + correct*25` + `XP_PER_LEVEL`/`LEVEL_TITLES` | `progress/page.tsx:18-26,89` | **REMOVE** | server XP in LSM state (versioned constants in `learner_state.py`) |
| B3 | Next/Prev lesson sibling computation (framework-scoped, duplicated) | `lessons/[lessonId]/page.tsx:269-272` AND `practice/[lessonId]/page.tsx:118-126` | **REMOVE** (both copies) | Position/next from LSM (crosses path boundary per unlock rule) |
| B4 | Level-bucket grouping vocabularies hardcoded in UI (Foundation/… and basic/…) | `learn/technologies/[techSlug]/page.tsx:31`, `frameworks/[fwId]/page.tsx:21` | **REMOVE** (grouping is server's job) | Projection API ordering/grouping |
| B5 | `GOAL_CONFIG` layout presets | `dashboard/page.tsx:60-66` | keep (UI copy, not state) | n/a |

## C. API responses & server logic

| # | Source | Where | Classification | Destination |
|---|--------|-------|----------------|-------------|
| C1 | `ProgressSummary.lessons_total` = **GLOBAL** count → global completion % | `progress_repository.py:158-162,198` | **REMOVE as primary** | LSM scoped Progress (track primary; platform = one more scope) |
| C2 | `framework_progress` (full-hierarchy join, email-only consumer) | `progress_repository.py:263-296` | **DERIVED — promote** | becomes the per-path/per-framework rollup inside LSM |
| C3 | Leaderboard summaries on the global total | `progress_repository.py:206-261` | **DERIVED — decide scope** | flag: leaderboard scope (platform vs track) is an open product call for the freeze review |
| C4 | Streak/active-days computation | `progress_repository.py:354-370` | **DERIVED** (already server) | moves behind/into LSM unchanged |
| C5 | Achievement thresholds off global summary | `achievement_service.py`, `achievement_catalog.py` | **DERIVED** | consumes LSM aggregates (same thresholds v1) |
| C6 | Roadmap build: technology-flatten + count-chunk weeks + week-ordinal unlock | `api/v1/roadmap.py:152-295` | **REMOVE (logic)** | path-aligned roadmap projection over LSM (weeks = path boundaries; unlock = LSM Unlocks) |
| C7 | Review-queue endpoint | `api/v1/progress.py:115-148` | **DERIVED** | served through LSM with ancestry |
| C8 | Heartbeat/session endpoints | `api/v1/activity.py` | **CANONICAL writers** | unchanged (they write A5/A6) |
| C9 | Search results (flat lessons, no ancestry) | `content.py /search` | **DERIVED** | enriched with ancestry breadcrumbs (Projection) |
| C10 | Flat `technologies/{slug}/frameworks` learner endpoint | `content.py:60` | transitional | superseded by Projection APIs; kept as transitional read, then retired |

## D. The three competing "continue" mechanisms (special case)

| Mechanism | Classification | Destination |
|---|---|---|
| localStorage last-lesson (B1) | REMOVE | Resume API |
| Roadmap first-incomplete-task (`roadmap/page.tsx:153`) | REMOVE (as an independent source) | renders LSM Resume |
| Progress page "Keep learning" → `/roadmap` | REMOVE (as an independent source) | renders LSM Resume |

## Sign-off gate

Every row above has a classification and destination. **Open product calls surfaced for the freeze
review:** (1) leaderboard scope (C3); (2) roadmap blob as cache vs fully derived (A8 — v1 keeps cache).
On owner sign-off of this inventory + ADR 0018, implementation begins at step 2 of the ADR's order
(Learner State Service).
