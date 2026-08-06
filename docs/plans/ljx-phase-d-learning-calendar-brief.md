# LJX Phase D — Learning Calendar: Design Brief (2026-08-06)

> **No code before owner review** — the A/B/C rhythm. Charter scope: a LEARNING
> calendar, not a generic one — ● lesson completed · ▲ review due · ★ milestone.
> Charter feasibility note: all three facts exist and are fresh from the
> completion-side-effects work — `LessonProgress.completed_at`,
> `ReviewSchedule.next_review_date`, `mentor_events` MASTERY_MILESTONE.

## The one question (section-level, per the owner's principle)

**"Mera rhythm kya hai?"** — what happened, when, and what falls due. The calendar
narrates the journey through TIME the way the week list narrates it through
CONTENT. It answers neither "what now" (mission) nor "where am I" (strip) — no act,
no CTA, no guilt meter.

## Data (all recorded facts — nothing derived, D7)

One new read endpoint: `GET /progress/calendar?month=YYYY-MM` →

```jsonc
{
  "month": "2026-08",
  "days": [
    { "date": "2026-08-05", "completed": 2, "milestones": 1 },   // ● count + ★
    { "date": "2026-08-09", "reviews_due": 3 }                    // ▲ (future days)
  ]
}
```

- ● `completed` — count of `LessonProgress.completed_at` on that UTC day.
- ▲ `reviews_due` — `ReviewSchedule.next_review_date` falling on that day
  (in-track per JA 2.0.2's lesson set; the cross-track queue stays on /progress).
- ★ `milestones` — MASTERY_MILESTONE events (`occurred_at`) that day.
- Empty days are simply absent — absence is silence.

## Renderer

A compact month grid: day cells carry up to the three markers (dot / triangle /
star), today outlined. A one-line legend. **No streak-pressure copy** — the Lucy
laws forbid a guilt meter; the calendar states facts, it never scolds a gap.
Tapping a day with facts shows a small popover naming them (lesson titles /
"3 reviews due") — recorded facts only, no navigation obligations.

## Open questions for owner review

- **Q1 — Placement.** My recommendation: the Learning Journey page, BELOW the week
  list, as a compact collapsed-by-default section ("Your rhythm") — the journey
  through time under the journey through content. Alternative: /progress (its
  question is "how am I improving?"). Where should it live?
- **Q2 — Markers v1.** Exactly the charter's three (● ▲ ★), nothing else — confirm?
  (XP/streak decorations stay out; they live elsewhere.)
- **Q3 — Navigation.** v1 = current month with ‹ › month navigation, or current
  month only?
- **Q4 — Mobile.** Full 7×5 grid scaled down (markers stay legible at 375px), or a
  compact "this week" strip on phones with the grid behind a tap?

## Slices (after review)

- **D1** — Backend: calendar read endpoint + pinned tests (day bucketing, tz
  correctness — the aware/naive class, in-track review scoping, empty-day absence).
- **D2** — Frontend: month grid component + placement per Q1; six states discipline
  (loading skeleton / empty month honest / populated / error quiet).
- **D3** — Production-build browser pass (375px + desktop) + prod verify.

Acceptance: the calendar passes the "one question" check (rhythm only — a learner
can say "is hafte main 3 din aaya, Sunday ko 2 reviews due hain" in 5 seconds), and
adds ZERO pressure copy.

## Owner review — ALL APPROVED (2026-08-06)

- **Q1 ✅** Learning Journey page, below the roadmap, collapsed **"Your Rhythm"**.
- **Q2 ✅** Three canonical markers ONLY (● ▲ ★) — no XP/streaks/badges/decorations.
- **Q3 ✅** ‹ › month navigation from v1; current month default.
- **Q4 ✅** Same month-grid on mobile (compact responsive grid), no "this week" strip.

**New rule (owner): the calendar is an EVIDENCE VIEWER, not an action surface.**
Selecting a day may show a small fact popover, but it must never duplicate the
actions Today's Mission owns. No links out of day facts in v1.

**Implementation authorized** — D1 (endpoint + tests) → D2 (grid + placement) → D3
(verify + ship).

## Phase D — IMPLEMENTATION FROZEN, PLACEMENT REOPENED (owner verdict, 2026-08-06)

"Functionality is good, but the placement is weak. The calendar sits at the very
bottom of the roadmap, after 30+ weeks — most learners will never naturally reach it.
**Do not redesign the calendar itself.** The issue is placement, not component design.
Freeze the implementation, but reopen only the page hierarchy in a future UX pass."

**FROZEN:** the component, its endpoint, its markers, its evidence-viewer behaviour —
untouched except under the standing four-condition rule.

**OPEN (future UX pass only — not now):** where the section lives. Two candidates the
owner named:

- **Option 1 (owner's preferred):** reorder the Learning Journey page →
  `Today's Mission · Your Journey · Your Rhythm (collapsed) · Expandable Roadmap`.
  Cheap (a one-line move of the mount point). Cost to weigh in the pass: it inserts a
  section between the position strip and the ACTIVE WEEK — and the active week is this
  page's one next action (golden rule). Collapsed it is ~60px, so the cost is small but
  real, and it should be re-verified against the 5-second test rather than assumed.
- **Option 2 (owner: "possibly even better long-term"):** move it to the future
  Progress page alongside mastery, analytics and learning history. **This is the more
  principled option under the One Question Rule** — rhythm/history answers *"how am I
  improving?"* (Progress), not *"where am I going?"* (Journey). It is gated on that
  Progress page existing in its richer form.

Decision deferred to the UX pass by owner ruling; nothing is patched in the meantime.
