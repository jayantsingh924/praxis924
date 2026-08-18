## Context

A full audit (not assumption) of the learner detail page and `/admin/analytics` found most of a
"complete learner activity" ask already built from `learner-report-card-v2` and
`admin-active-learners-drilldown`: per-learner activity timeline, recent completions, exercise
attempts (`AttemptCard`), and `current_lesson`. Three gaps are real: `current_lesson` has no
domain/path name; "Completions" and "Exercise accuracy" are bare KPI numbers with no drill-down,
because no platform-wide (across all learners) individual-event list exists for either — only
per-learner lists (already built) and grouped counts (`top_lessons`, the aggregate `accuracy_pct`)
exist today.

## Goals / Non-Goals

**Goals:**
- `current_lesson` names the domain/framework ("path"), not just the technology — one additional
  SELECT on the existing query, both existing callers (list, report) benefit automatically.
- A platform-wide "recent completions" list (learner + lesson + timestamp), backing a
  "Completions" drill-down.
- A platform-wide "recent exercise attempts" list (learner + question + correctness), backing an
  "Exercise accuracy" drill-down, reusing `AttemptCard` rather than a new rendering.

**Non-Goals:**
- Rebuilding anything already built and working: the per-learner activity timeline, per-learner
  recent completions, per-learner attempts. This change adds platform-wide siblings; it does not
  touch the per-learner versions.
- "New learners" drill-down — already adequately served by the existing linked "Latest signups"
  list on `/admin/analytics`.
- At-risk/inactive cohort drill-downs — not currently exposed as metrics on the dashboard at all;
  building the metric AND the drill-down in one change would be scope creep past what was asked.
- Backing either new list off the `analytics_events` table. Per `canonical-analytics-events`'s own
  design (no historical backfill), an event-log-backed feed would start empty/incomplete for
  existing history — both new functions query `LessonProgress`/`ExerciseAttempt` directly, exactly
  like every other historically-correct list in this codebase.
- Recharts, time-range selectors, dashboard redesign — P1, separate later changes.

## Decisions

### 1. `current_lesson_for_users` gains `domain`/`framework`, same query
```python
rows = (
    db.query(ranked.c.user_id, ContentItem.id, ContentItem.title, Technology.name, Domain.name, Framework.name)
    .join(ContentItem, ContentItem.id == ranked.c.lesson_id)
    .join(Framework, ContentItem.framework_id == Framework.id)
    .join(Domain, Framework.domain_id == Domain.id)
    .join(Technology, Domain.technology_id == Technology.id)
    .filter(ranked.c.rn == 1)
    .all()
)
```
`Domain`/`Framework` were already joined (to reach `Technology`) — this only adds two columns to
an existing SELECT, no new join, no new query, no cost change. Both existing callers
(`active_learners_list`, `build_learner_report`) automatically carry the richer `CurrentLesson`
the moment the schema gains the fields — no call-site changes needed beyond rendering them.

### 2. "Recent completions" — one query, joined to `User` and `ContentItem`, capped + paginated
```python
def recent_completions(db, *, limit=30, offset=0) -> dict:
    q = (
        db.query(LessonProgress, User.full_name, User.email, ContentItem.title)
        .join(User, LessonProgress.user_id == User.id)
        .join(ContentItem, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.completed.is_(True))
    )
    total = q.count()
    rows = q.order_by(LessonProgress.completed_at.desc()).limit(limit).offset(offset).all()
    ...
```
Straightforward — no N+1, no per-row extra query. Mirrors the existing per-learner
`recent_completions` query shape (`_build_progress_data` in `admin_users.py`) minus the
`user_id` filter, plus the `User` join for name/email.

### 3. "Recent attempts" — same N+1-per-row cost as the existing per-learner endpoint, same accepted trade-off
`GET /admin/users/{id}/attempts` already costs one `resolve_attempt_content` query per attempt row
and is accepted as-is ("admin-only view with a hard limit cap"). The platform-wide version has
the identical shape (same function, same per-row cost) with the `user_id` filter removed and a
`User` join added for the learner-name slot — same cost class, same justification, not a new
trade-off introduced by this change. Default `limit` kept modest (30, vs. the per-learner
endpoint's 50) since this feed is scanning across every learner rather than one.

**Alternative considered:** batch-resolve snapshots to avoid the per-row query. **Rejected** —
`resolve_attempt_content`'s revision-resolution logic (ADR 0010's snapshot semantics) would need
duplicating in a batched form; the existing endpoint already accepted this exact cost at the same
cap, and this change should not re-litigate an already-accepted trade-off just because the caller
changed.

### 4. `AttemptCard` gains an optional learner-name slot, not a new component
```tsx
{ learnerName }: { attempt: AttemptRecord; showLesson?: boolean; learnerName?: string }
```
Rendered in the same subtitle line as `showLesson`'s lesson title, comma-separated — the existing
per-learner pages simply never pass it (no visual change there), and the new platform-wide page
passes it (no `showLesson` there instead, since the lesson title matters more than repeating the
same learner's name on every row of their own page).

## Risks / Trade-offs

- **[Risk]** The recent-attempts feed's per-row `resolve_attempt_content` cost, applied
  platform-wide instead of per-learner, could in theory scan more candidate rows before the
  `LIMIT` if a `WHERE` clause becomes more selective later (e.g. adding a technology filter). →
  **Mitigation**: not currently a concern — `ORDER BY created_at DESC LIMIT 30` short-circuits at
  the database level after finding the newest 30 regardless of table size; only relevant if a
  future filter changes the query shape, at which point re-evaluate then.
- **[Trade-off]** Two more platform-wide endpoints, doubling the "is this really necessary" test
  each future KPI drill-down should pass. Accepted — both were explicitly requested and audited
  as genuinely missing, not spec inflation.

## Migration Plan

1. Extend `current_lesson_for_users`/`CurrentLesson` with domain/framework — additive, safe alone,
   both existing callers benefit with zero code change beyond rendering the new fields.
2. Add `recent_completions` list function + schema + `GET /admin/analytics/recent-completions`.
3. Add `recent_attempts` list function + schema + `GET /admin/analytics/recent-attempts`.
4. Frontend: extend `CurrentLesson` TS type + render path on the learner detail page and the
   active-learners list; add the two new pages; extend `AttemptCard`; wire the two StatTiles.
5. No feature flag needed — every step additive; rollback is a plain revert.
