## Context

Today "the learner report" is not one thing — it's three independently-wrong things that happen
to render next to each other:

1. `GET /admin/users/{id}` (profile), `GET /admin/users/{id}/progress` (completion/accuracy/
   streak/`last_active`), and `GET /admin/users/{id}/activity` (sessions/lesson-time/timeline/
   totals) are three separate backend calls, each already correct in isolation.
2. The admin dashboard (`admin/users/[userId]/page.tsx`) renders raw tiles from those three
   payloads directly — no grade, no avatar, `last_active` shown verbatim (attempts/completions
   only, login excluded).
3. The PDF (`domains/identity/lib/user-activity-report.ts`) fetches the *same* three payloads a second time and
   runs its own derivation on top: `computeRating()` blends `progress.last_active` with
   `activity.totals.last_login_at` into a single "days since activity" figure that feeds both the
   grade and the "Recent activity"/"No activity in N days" copy — a blend the dashboard's own
   `last_active` field never performs.

Nothing is technically broken (each endpoint returns what its own spec promises); the defect is
that the *aggregate meaning* of "is this learner at risk, and when were they last active" is
computed twice, differently, with no shared name for the intermediate concepts. This design adds
the missing layer: a server-side aggregation that computes it once and hands every consumer the
same, fully-labeled answer.

## Goals / Non-Goals

**Goals:**
- One backend-computed `LearnerReport` shape, one endpoint, reused by the dashboard and the PDF.
- Formalize the engagement/risk grade server-side using the existing weighting from
  `computeRating()` (completion 40% / accuracy 30% / recency 20% / streak 10%) — port the
  formula, don't redesign the scoring model in this change.
- Name four concepts that are currently blended or unlabeled, and never let one stand in for
  another: **account status**, **presence**, **engagement**, **recent activity** (itself split
  into *learning* vs *account*).
- Thread the real `avatar_url` through to both surfaces, initials as fallback only.
- Fix the specific presentation defects the confused data caused ("PENDING 100%", bare `0s`,
  merged activity line) as a consequence of consuming the new canonical shape — not as
  independent template patches.

**Non-Goals:**
- Redesigning the risk-scoring formula/weights/thresholds (a separate, reviewable decision if
  wanted later — flag it in Open Questions, don't smuggle it into this change).
- Changing who/when triggers the re-engagement email or rewriting its copy — only exposing the
  canonical engagement data to it.
- Touching the unrelated PWA streak-lapse "at risk" push-reminder feature
  (`list_users_with_streak_at_risk`) — different feature, different thresholds, stays as-is.
- A persisted `LearnerReport` table/history — this is a live, computed-on-request view, same
  posture as today's `/progress` and `/activity` endpoints.
- PDF library/rendering-engine changes — still jsPDF, still client-side rendering; only the data
  it renders changes.

## Decisions

### 1. One new endpoint, additive — `GET /api/v1/admin/users/{user_id}/report`
Rather than modifying `/progress` or `/activity` in place (which existing consumers, e.g. the
dashboard's raw tiles and `test_admin_users_presence.py`-style tests, already depend on), add a
new route in `api/v1/admin_users.py` that composes the report by calling the *existing*
`progress_repository.summary()` and the *existing* session/lesson-time aggregation used by
`/activity` — no query duplication, no schema migration. `/progress` and `/activity` keep their
current contracts unchanged (per the `activity-tracking` delta spec, `/activity` itself is
untouched; only the *derived report* built on top of it is new).

**Alternative considered:** extend `/progress` or `/activity` response bodies in place with grade/
avatar fields. Rejected — those endpoints have documented, narrower contracts (progress-only,
activity-only) and conflating "raw activity totals" with "derived engagement grade" in one
response is the same category of mixing-concepts mistake this change exists to undo.

### 2. `LearnerReport` schema — one Pydantic model, explicit nested sections
```
LearnerReport
├── learner            { id, full_name, email, avatar_url, joined_at }
├── account            { status: "active" | "deactivated" }        # is_active flag only
├── presence           { is_online: bool }                          # today's online_now signal
├── engagement         { grade: "S"|"A"|"B"|"C"|"D"|"NEW", score: int|None, headline, verdict }
├── learning_progress  { lessons_completed, lessons_total, completion_pct }
├── practice           { exercises_attempted, exercises_correct, accuracy_pct }
├── consistency        { streak_days, active_days }
├── sessions           { login_count, total_time_seconds: int|None, avg_session_seconds: int|None }
├── recent_activity    { learning: [...] | none, account: [...] | none }   # explicitly separate
└── recommendation     { action: "re_engage" | "none", reason: str|None }
```
`sessions.total_time_seconds`/`avg_session_seconds` are `None` (not `0`) when `login_count == 0`
— the schema itself encodes "not tracked" vs. "a real zero" so the frontend never has to guess
from a bare `0s`. Same treatment for `engagement.score`, which is `None` for grade `"NEW"`
(learner has no activity yet at all to score) rather than a misleading `0`.

**Alternative considered:** a flat DTO (all fields at the top level, like today's ad hoc PDF
data). Rejected — flat shapes are exactly how "active" (account) and "Active" (engagement) ended
up colliding in the current UI; nesting under named sections makes the distinct concept each
field belongs to part of the type itself, not just a naming convention someone can forget.

### 3. Engagement grade stays a formula, moves to `services/learner_report_service.py`
Port `computeRating()` verbatim (weights, thresholds, grade letters) into a new backend service
function `compute_engagement(progress_summary, activity_totals, joined_at) -> EngagementResult`.
The frontend's `computeRating()` is then deleted, not kept as a second implementation — the PDF
and dashboard both read `LearnerReport.engagement` from the API. Recency bucketing needs
`last_learning_activity` (from `progress_summary`) and `last_account_activity` (from
`activity.totals.last_login_at`) as two named inputs, matching the "never silently merge" rule —
the function takes both explicitly rather than a single pre-merged timestamp, so the merge logic
lives in one visible place instead of being implicit in whichever caller got there first.

**Alternative considered:** keep grading client-side but export it as a shared TS util imported
by both the dashboard and the PDF builder. Rejected — this was already possible today and wasn't
done, which is exactly why the dashboard has never shown a grade; keeping it client-side also
means a future consumer (email personalization, analytics) would need a third reimplementation
in Python anyway. Server-side, computed once, is the only version every future consumer can share.

### 4. `recent_activity` is two arrays, not one, and each is explicitly empty vs. absent
`recent_activity.learning` — lesson completions + exercise attempts, newest first (small capped
list, e.g. 5). `recent_activity.account` — logins (from `UserSession`), same cap. An empty list
renders as "No learning activity recorded." / "No account activity recorded." — never inferred by
the frontend from `null` vs `[]`; the backend always returns `[]` when there's nothing, so the
frontend has exactly one branch to render ("length 0" → the "None recorded" copy), not two.

### 5. Avatar: reuse the existing field end-to-end, no new upload path
`avatar_url` already exists on `User`/`UserOut`/`AdminUserOut` (the learner's own profile page
already serves it via `/uploads/avatars/...`). This change only threads it through: add
`avatar_url` to the frontend `ManagedUser` type (currently missing it entirely — the exploration
found this is why it never reaches the admin page), render it in the dashboard header `<img>`
with the existing `UserIcon`/`ShieldCheck` glyph kept as the *no-avatar* fallback (not initials,
matching the dashboard's existing non-initials convention), and in the PDF draw the fetched image
into the jsPDF circle when present, falling back to the current initials-circle only when
`avatar_url` is null. No new backend work — the field is already exposed by `AdminUserOut`.

### 6. Curriculum/session copy fixes are a consequence of the schema, not separate template work
"PENDING 100%" and bare "0s" exist because the PDF derives its own presentation strings from raw
numbers with no semantic hint about zero-vs-untracked. Once `learning_progress.completion_pct`
is presented as "X / Y lessons · Z% completed · N remaining" (computed once, shared string
builder) and `sessions.total_time_seconds` is `None`-vs-`int` (not always `int`), the ambiguous
copy has nowhere to reappear — both the dashboard and PDF format from the same typed fields.

## Risks / Trade-offs

- **[Risk]** Porting `computeRating()`'s formula server-side while also fixing the
  `last_active` merge could look like a scoring change, and this is meant to be a data-plumbing
  fix, not a re-tuning. → Mitigation: keep every weight/threshold numerically identical to today's
  `computeRating()`; the only behavior change should be in the two-recency-input plumbing (using
  `last_learning_activity`/`last_account_activity` explicitly instead of one pre-blended value),
  which can change individual learners' *recency bucket* input but not the scoring formula itself.
  Call this out explicitly in the PR/tasks so a reviewer isn't surprised by a learner's grade
  shifting slightly.
- **[Risk]** A learner report page now issues one more query pattern (or the same two, composed
  server-side) per admin view. → Mitigation: this endpoint is admin-only, on-demand, per-learner
  (not a bulk list), same request pattern/cost class as today's `/progress` + `/activity` calls
  combined — no new indexes or caching needed at this scale.
- **[Risk]** Deleting the frontend `computeRating()` is a breaking change for anything else that
  might import it. → Mitigation: grep confirmed (exploration phase) it is only referenced from
  `admin/users/[userId]/page.tsx`'s PDF-download call site; safe to remove once that call site is
  repointed at the new endpoint.
- **[Trade-off]** `LearnerReport` is computed fresh on every request rather than cached/persisted.
  Accepted — matches the existing `/progress`/`/activity` posture, and a per-learner admin detail
  view does not need caching at current scale; revisit only if admin usage patterns change.

## Migration Plan

1. Add `LearnerReport` schema + `compute_engagement()` service function + the new
   `GET /admin/users/{user_id}/report` route (additive, no changes to existing endpoints) —
   safe to ship and verify against real data before touching any frontend code.
2. Add `avatar_url` to the frontend `ManagedUser` type and render it in the dashboard header,
   independently verifiable (no dependency on the new endpoint).
3. Repoint the admin learner-detail dashboard to also fetch `/report` and render the on-screen
   engagement/risk section from it.
4. Rewrite `domains/identity/lib/user-activity-report.ts` to consume the fetched `LearnerReport` instead of
   calling `computeRating()` on raw `progress`/`activity` payloads; delete `computeRating()`.
5. No feature flag needed — this is an admin-only, low-traffic surface with no external/learner-
   facing contract change; rollback is a plain revert of the four steps above (steps 1–2 are
   independently safe to leave in place even if 3–4 are reverted).

## Open Questions

- Should the engagement grade/score also appear on the admin **users list** page (alongside the
  new `online_now` stat tile), or stay scoped to the per-learner detail page for this change?
  Leaning toward detail-page-only for v2 to keep the list page's existing scope untouched; a bulk
  "at-risk learners" view is a reasonable v3 follow-up, not required here.
- Should `recommendation.action` eventually gate/pre-fill the re-engagement email button (e.g.
  disable it or change its label when `account: "deactivated"`)? Out of scope for this change per
  the proposal's non-goals, but worth flagging for whoever picks up email personalization next.

## Amendment (round 2) — adaptive layout, `learning_progress.status`, and never showing a
computed grade where a factual state is available

A second review round of the shipped v1 PDF (real screenshot, a genuinely brand-new/inactive
learner) found the DATA was now correct but the PRESENTATION still had architecture problems, not
CSS problems:

1. **A learner who never started could still read as "At Risk".** The engagement formula's
   neutral-accuracy default (70, "don't punish no attempts yet") plus zero completion can produce
   a score under 50 purely from a brand-new learner having logged in once and done nothing else —
   grade "D" then implies they were engaging and dropped off, which is false; they simply never
   started. **Fix:** a new, purely factual `learning_progress.status: "not_started" | "in_progress"`
   (`lessons_completed == 0 AND exercises_attempted == 0` → `"not_started"`, computed in
   `learner_report_service._learning_status`, never a computed_field on `LearningProgress` alone
   since it needs a sibling section's data). `_recommendation()` checks this FIRST, before the
   engagement grade — a `"not_started"` learner always gets `action: "encourage_start"` with
   factual copy, never `"re_engage"`, regardless of what the score formula would have said.
2. **A whole section reserved space for literally nothing.** "Top Lessons by Time" rendered its
   header plus an empty-state row even with zero lesson-time records — dead weight, not a
   meaningful empty state (unlike the learning/account activity feeds, whose absence IS worth
   stating explicitly). **Fix:** the PDF renders that section only when `top_lessons.length > 0`;
   it disappears entirely otherwise, reclaiming the vertical space that used to sit above a large,
   unexplained blank area.
3. **`0s` looked like broken telemetry, not absence of data.** Distinguishing `null` (never logged
   in) from a real `0` (logged in, negligible measured time) was already correct at the schema
   level, but a genuinely-measured `0` still rendered as a bare "0s". **Fix:** the renderer treats
   BOTH `null` and a real `0` as "not enough activity to report" — a human reads a login with no
   measurable time the same way as no login at all; the schema's null-vs-zero distinction remains
   for anyone who needs the raw value, but no UI surface displays a bare `0s`/`0` for time again.
4. **The report still read as dashboard cards stacked in a PDF**, not something with its own
   information hierarchy: curriculum was a single all-caps line no more prominent than a caption,
   and the grade/verdict card was the ONLY thing that adapted to the learner's actual state.
   **Fix:** curriculum leads with the large "`X / Y lessons`" figure (percent-complete and
   remaining-count demoted to a secondary line); the top status card itself is now the adaptive
   element — `learning_progress.status === "not_started"` swaps the "ENGAGEMENT" grade card for a
   "LEARNING STATUS — Not Started" card with no score at all, and "Recommended [action|next step]"
   is its own section (title and color keyed off `recommendation.action`) rather than embedded
   inside the status card only for grade D.
5. **The renderer must still never invent an interpretation itself** — every adaptive branch above
   branches on a field the BACKEND computed (`learning_progress.status`, `recommendation.action`),
   never on a client-side heuristic re-derived from raw counts. This is the same rule the original
   design enforced for the engagement grade; `learning_progress.status` is simply a second fact
   that needed the same treatment once round 2 found a case where the existing single fact
   (engagement grade) wasn't sufficient to describe a genuinely different learner state.

**Deliberately NOT done in this round** (noted so a future pass doesn't assume it already
happened): per-audience layout tiers beyond `not_started` vs. everything else (a "struggling
learner — show weak areas" or "highly engaged — show milestones/achievements" tier would need
data — mastery/skill breakdown, achievements — that isn't in `LearnerReport` yet); a "Learning
Snapshot" tile row that shrinks/hides for a `not_started` learner (kept at fixed size for
simplicity — the accuracy tile's "—" fix covers the most misleading case); making the PDF page
itself shorter for sparse reports (an A4 canvas has a fixed height in jsPDF; a compact report
simply ends higher up the page with a plain margin below the footer, which is the accepted
trade-off, not a further "fill the page" attempt).
