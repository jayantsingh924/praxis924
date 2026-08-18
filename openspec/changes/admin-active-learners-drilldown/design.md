## Context

`canonical-analytics-events` (P0 tier 1, shipped) built the canonical "who is active" definition
and a metrics service, but every number on `/admin/analytics` is still a dead end — no way to see
the learners behind "Active learners: 4". This change builds the first full drill-down: click the
KPI → see the list → click a learner → see their existing, comprehensive detail page
(`learner-report-card-v2` already built profile/photo, engagement, progress, sessions, recent
activity split by type there — nothing new needed on that end except one addition, below).

The one genuinely new problem: showing what each learner in the list is **currently working on**
(technology + lesson) without an N+1 query per row. `learner_state.py`'s `resume()` already
computes this per-learner (`_latest_activity_lesson`, comparing `LessonTimeSpent.last_heartbeat_at`
against un/completed `LessonProgress` timestamps) but is written single-user-at-a-time — calling
it in a loop over N active learners is the exact N+1 this design avoids.

## Goals / Non-Goals

**Goals:**
- One batched query (fixed count regardless of learner count, mirroring
  `progress_repository.leaderboard_summaries`'s proven shape) computing, for a set of learner ids:
  completion %, accuracy %, last learning activity, and current lesson (technology + title).
- Reuse tier 1's `active_learner_ids` for "who counts" — never re-derive that definition.
- One shared "current lesson" helper, used by BOTH the new list endpoint and an extension to the
  existing `LearnerReport` (so the learner detail page gains the same "Currently Learning"
  information the list showed, from the same query, not a third reimplementation).
- Ship exactly the workflow the product review asked for first: `Active Learners KPI → list →
  learner detail`. Prove it end-to-end before generalizing to other metrics.

**Non-Goals:**
- Drill-down on any OTHER metric (completions, accuracy, signups) — separate, later changes.
- The "at risk"/"inactive"/"new" cohort filters from the broader product review — this change is
  Active Learners only.
- Real charting (Recharts), time-range selectors, or any dashboard-wide restructure — P1/P2 per
  the agreed staging.
- A fully general "current lesson" resume experience (e.g. matching `learner_state.py`'s exact
  learner-facing resume semantics for a "continue learning" button) — this is an ADMIN-facing
  summary signal only ("what are they probably doing"), not a learner-facing contract. Simpler
  and looser than `resume()` on purpose: a single signal (most recent `LessonTimeSpent` on an
  uncompleted lesson) rather than `resume()`'s full multi-signal comparison.

## Decisions

### 1. `active_learners_list` batches exactly like `leaderboard_summaries`
One query per SIGNAL, `.filter(user_id.in_(ids))`, assembled into per-user dicts in Python — no
query inside a per-learner loop. Signals needed: user identity (1 query), completed-lesson counts
(1), exercise attempt/correct counts (2), last-completion/last-attempt/last-challenge-submission
timestamps (3, then max()'d together in Python — same "assemble in Python from pre-built dicts"
style `leaderboard_summaries` already uses), and current lesson (1 windowed query, decision 2
below). Eight queries total, however many learners are active — not eight-times-N.

**Alternative considered:** call `learner_state.resume()` per learner in the list. **Rejected** —
that is the literal N+1 this design exists to avoid, and `resume()`'s contract is learner-facing
(comparing several signals for a "continue where you left off" experience) — heavier than an admin
summary list needs.

### 2. "Current lesson" — one windowed query, not `resume()`'s full logic
```python
def _current_lesson_for_users(db, user_ids) -> dict[UUID, dict]:
    """Best-effort 'what are they probably working on' — the single most
    recently-touched (LessonTimeSpent.last_heartbeat_at) lesson that ISN'T YET
    completed, per user. Looser than learner_state.resume() on purpose (see
    design.md Non-Goals) — an admin summary signal, not a learner-facing
    contract. None if the user has no in-progress lesson with recorded time."""
    ranked = (
        db.query(
            LessonTimeSpent.user_id, LessonTimeSpent.lesson_id,
            func.row_number().over(
                partition_by=LessonTimeSpent.user_id,
                order_by=LessonTimeSpent.last_heartbeat_at.desc(),
            ).label("rn"),
        )
        .join(LessonProgress, (LessonProgress.user_id == LessonTimeSpent.user_id)
              & (LessonProgress.lesson_id == LessonTimeSpent.lesson_id))
        .filter(LessonTimeSpent.user_id.in_(user_ids), LessonProgress.completed.is_(False))
        .subquery()
    )
    rows = (
        db.query(ranked.c.user_id, ContentItem.id, ContentItem.title, Technology.name)
        .join(ContentItem, ContentItem.id == ranked.c.lesson_id)
        .join(Framework, ContentItem.framework_id == Framework.id)
        .join(Domain, Framework.domain_id == Domain.id)
        .join(Technology, Domain.technology_id == Technology.id)
        .filter(ranked.c.rn == 1)
        .all()
    )
    return {uid: {"lesson_id": str(lid), "title": t, "technology": tech} for uid, lid, t, tech in rows}
```
One query (a window-function subquery + one join), fixed cost regardless of learner count. Used
by BOTH `active_learners_list` (many users) and `build_learner_report` (one user) — same function,
different `user_ids` argument, never a third reimplementation of "what are they working on."

**Alternative considered:** denormalize a `current_lesson_id` column onto `User` or `LearnerState`,
updated on every heartbeat. **Rejected** — adds a write-path to the hottest endpoint in the app
(heartbeat) for a read-path that's only needed by two admin-facing surfaces; the query above is
cheap enough (indexed on `user_id`, capped by learner count) not to need caching yet.

### 3. `LearnerReport.current_lesson` is nullable, and reuses the shared helper
`learner_report_service.build_learner_report` calls `_current_lesson_for_users(db, [user.id])`
and takes the single entry (or `None`). This is the ONLY change to `learner-report-card-v2`'s
territory — everything else on that page (engagement, progress, sessions, recent activity) is
untouched.

### 4. Total Users — link only, zero backend work
`/admin/users` already supports role/active/online filtering and is fully featured. The "Total
users" StatTile becomes a plain `<Link href="/admin/users">` wrapper — no new endpoint, no new
page, proving that not every drill-down needs new backend work when a suitable destination
already exists.

### 5. Pagination happens in Python, not SQL
The active-learner set for a single admin-console dashboard is expected to be small (tens to low
hundreds, not millions) — sorting the fully-assembled list by `last_learning_activity` and
slicing `[offset:offset+limit]` in Python is simpler than a dynamic-sort SQL pagination query, and
avoids a second round of N queries to re-sort in the database. Revisit only if the active-learner
count grows large enough for this to matter (not expected pre-beta).

## Risks / Trade-offs

- **[Risk]** A learner with no `LessonTimeSpent` row (e.g. completed a lesson via an old path with
  no heartbeats recorded) shows no "current lesson" even if genuinely active. → **Mitigation**:
  this is an accepted, documented degradation (Non-Goal: not `resume()`'s full logic) — the list
  still shows their completion/accuracy/last-activity correctly; only the "currently learning"
  cell is blank, rendered as an explicit "—" rather than a misleading guess.
- **[Trade-off]** Python-side sort+paginate means the full active-learner set is always assembled
  even for a small page size. Accepted per Decision 5 — expected active-learner counts don't
  justify the complexity of SQL-side dynamic sorting yet.
- **[Risk]** Extending `LearnerReport` (an in-flight, unarchived sibling change's DTO) risks a merge
  conflict if `learner-report-card-v2` is touched again first. → **Mitigation**: the new field is
  purely additive (`current_lesson: Optional[...] = None`), at the end of the model, minimizing
  diff overlap; both changes' tasks.md cross-reference each other.

## Migration Plan

1. Add `_current_lesson_for_users` to `analytics_metrics_service.py` — safe standalone addition,
   independently testable.
2. Add `active_learners_list` (uses step 1 + tier 1's `active_learner_ids`) + its schema + the new
   `GET /admin/analytics/active-learners` route — additive, no existing endpoint touched.
3. Extend `LearnerReport`/`build_learner_report` with `current_lesson` (uses step 1) — additive
   field, existing consumers (dashboard, PDF) ignore it until step 5 renders it.
4. Frontend: new list page + service call; link the two StatTiles.
5. Frontend: render `current_lesson` as a new "Currently Learning" section on the learner detail
   page.
6. No feature flag needed — every step is additive; rollback is a plain revert.
