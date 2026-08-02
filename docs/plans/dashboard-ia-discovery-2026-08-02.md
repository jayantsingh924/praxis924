# Dashboard IA — Phase 1: Discovery (2026-08-02)

**Status:** discovery only — no code, no contract yet. Every claim below is grounded in
source or in a runtime probe against the running stack, never in a reading of the audit.

Run as a **new initiative** per the owner's process:
`Discovery → Runtime → Contract → Implementation → Acceptance → Freeze`.

The prior audits called this *"5–6 competing voices, no what-first"* and filed it as **UX/IA**.
That classification is wrong, and the correction is the point of this document.

---

## 1. What the dashboard actually renders, in order

From `app/(dashboard)/dashboard/page.tsx` (694 lines):

| # | Surface | Speaks about "what next"? | Consults the Journey Authority? |
|---|---|---|---|
| 1 | `<LucyHost />` | **Yes — renders its own CTA button** | ❌ no |
| 2 | `<LucyMentorHome />` | Yes — week narrative, readiness, digest | ❌ no |
| 3 | `<LucyLearningMap />` | Implicitly — per-skill model | ❌ no |
| 4 | `<LucyTimeline recent={3} />` | Implicitly — recent activity | ❌ no |
| 5 | **Continue-your-track card** | **Yes — the canonical act** | ✅ **yes, the only one** |
| 6 | Library / Records / Social | Browsing surfaces | n/a |

Verified by search: `next_action`, `journeyService`, `isPrimary` and `data-journey-*` appear
in **none** of surfaces 1–4. The one authoritative answer renders **fifth on the page**,
below four surfaces that each imply an answer of their own.

## 2. The mechanism, precisely

`lucy-host.tsx` branches on `useMentorPresence("dashboard")` → `GET /mentor/presence`:

- `presence.warming_up === true` → renders `LUCY_HOST.warmingLine` (*"Let's gather some
  evidence."*) **plus a CTA button** that navigates to `/learn/{track}`.
- otherwise, if `presence.today_focus` is non-empty → renders a plan list, each item a button
  navigating via `primaryPath(it)`.

Either branch produces a **navigational primary action derived from presence and skills** —
not from the Authority.

## 3. Runtime evidence

Probed against the running stack, three seeded learners:

| Learner | Journey Authority act | `warming_up` | `today_focus` |
|---|---|---|---|
| `walk-new` | `read_lesson` | **true** | 0 |
| `walk-python` | `read_lesson` | **true** | 0 |
| `walk-fastapi` | **`finish_reading`** | **true** | 0 |

Read the last row carefully. `walk-fastapi` is **part-way through a lesson** — the Authority
names the exact rung — while the top of their dashboard says *"Let's gather some evidence"*
and offers to send them to the library.

The page's first voice contradicts its authoritative one, for every learner tested, in the
most common state.

## 4. The correct classification: this is an ARCHITECTURE finding

The frozen Journey Authority contract carries two owner rulings:

> *"Every surface may decide how to render the act, but no surface may decide the act."*
>
> *"Every valid Journey Authority act must have exactly one primary rendering."*

`LucyHost`'s CTA **decides an act** (go to the library / go to this skill) without consulting
the Authority, and it renders **above** the Authority's own primary. So on every dashboard
load there are **two primary actions**, and they disagree.

That is a contract violation, not a decluttering job. Filing it as UX/IA is what let it sit
through the whole Foundation arc: a "too many cards" complaint reads as taste, and taste can
always wait. **"Two surfaces decide the next act" is exactly the defect the Journey Authority
was built to eliminate** — the dashboard is simply where it survived.

Consequence for the phase: Dashboard IA is not primarily a layout exercise. Its first job is
to make the dashboard obey the invariant the project already froze.

## 5. Open questions for the contract step

Recorded, not answered — these are product decisions, and answering them by implementation is
how a contract gets written by accident.

1. **Does `LucyHost` keep a CTA at all?** The honest options are: (a) it greets and says
   nothing actionable; (b) it renders the Authority's act, making it the single primary and
   deleting the Continue card's duplicate; (c) it keeps a CTA but a demonstrably quiet one
   under the D4 rule. These are not equivalent — (b) changes what the page's centre of gravity
   is.
2. **What is `warming_up` FOR, now?** It reports the mentor's *evidence* confidence. The
   Authority reports *journey* certainty. Both are legitimate and they are different
   questions — but only one may drive a button.
3. **`today_focus` vs the act.** When focus items exist, are they alternatives (quiet, per D4)
   or a different category of thing entirely (practice suggestions, not journey position)?
4. **Ordering.** If the Authority's act is the page's answer to *"what do I do today"*, it
   cannot render fifth. What moves — the card up, or the narrative surfaces down?

## 6. What is explicitly NOT in scope

- Lucy's visual/presence work — that is Phase B and has its own branch.
- Rewriting `LucyMentorHome` / `LucyLearningMap` / `LucyTimeline` content. They narrate
  evidence, which is a different job from naming the next act; they are only implicated here
  by **position**, not by content.
- Any change to `journey_authority.py`. The Authority is frozen and correct. Every finding
  here is a **consumer** defect, and per ADR 0027 a consumer bug is fixed in the consumer.

## 7. Next step

**Runtime step (Phase 2):** drive the real dashboard in a browser at 375px and desktop for
each seeded learner, and capture what a learner actually sees above the fold — because the
count of competing voices matters far less than *which one they meet first*.
