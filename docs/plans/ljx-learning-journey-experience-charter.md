# LJX — Learning Journey Experience (Sprint 3 charter, 2026-08-05)

> **Renamed from "Roadmap UX" by owner directive:** the scope is not a prettier roadmap.
> The dashboard answers *"what should I do now?"*; LJX answers *"where am I going, why am
> I going there, and what comes next?"* — and it is positioned as Praxis924's **second
> moat**: the difference between a roadmap that says *"do these tasks"* and one that says
> *"you're here · this is why · this is next · this is what it unlocks · this is what
> Lucy is watching."*
>
> This document is the discovery deliverable — vision, architecture mapping,
> feasibility per phase, and the open rulings. **No code before the owner's review**
> (co-founder process; the same sequence that carried Sprint 2's first pass).

## The owner's design principles (source of truth for every phase)

1. **Hierarchy that never loses the learner** — extend today's `Path → Lesson` to the
   full canonical spine: `Domain → Framework → Path → Lesson → Activity`.
2. **Progressive disclosure** — closed by default ("Sprint 1 · 17 tasks"), expand on
   intent. The roadmap never shows 300 things at once.
3. **Today is primary** — opening the roadmap lands on *Today's Work*; the full journey
   sits beneath it.
4. **Four layers**: Today (Read/Practice/Challenge/Review) → Current Path (X/Y, current
   lesson) → Journey bands (Foundation ▸ Intermediate ▸ Professional with fill bars) →
   the entire expandable roadmap.
5. **Activity types are visible without opening anything** — 📖 Learn · 🧠 Practice ·
   ⚔ Challenge · 🔁 Review · 🏁 Assessment, not an undifferentiated "problem" list.
6. **Mentor explanation** — under each sprint/segment, Lucy says *why this order*
   ("Hashing before Sliding Window because…"). The differentiator no non-mentor product
   can copy.
7. **Purpose everywhere** — each Path shows its *Outcome* ("You'll be able to build REST
   APIs"); each Lesson shows what it *Unlocks*.
8. **Sidebar = learner facts, not marketing** — Today's Progress · Streak · Next Review
   · Current Skill · Weekly Goal, plus "Upcoming: Tomorrow — 2 reviews".
9. **Learning calendar**, not a generic one — ● lesson completed · ▲ review due ·
   ★ milestone.
10. **Two modes** — Learner Mode (Today + Current Path, simple) and Explorer Mode
    (entire curriculum, bands, dependencies).
11. **Roadmap ≠ task manager** — "add my own task" belongs to the Planner surface, not
    here.

## Architecture mapping — what exists, what's missing, what's frozen

The non-negotiable frame: **LJX is a CONSUMER.** The Journey Authority remains the sole
authority on "what next" (frozen, four-condition rule); the roadmap never derives an act
(Dashboard IA D7 applies here identically). Everything below maps each phase to its data
source under that constraint.

| Phase | Owner scope | What already exists | Gap / gate |
|---|---|---|---|
| **A — Today View** | Layer 1: today's Read/Practice/Challenge/Review | `learner_daily_plan` (planner_service, per-UTC-day, INV-36) + `next_action` from Resume + presence's `today_focus`. **⚠ Coordination point:** ADR 0025 already designates the *Mission Composer* as the planner of "Today's Mission" — LJX's Today View must consume that same spine, not build a rival planner. One planner, two renderers (dashboard card = one act; LJX Today = the day's set). | Design only — no new derivation. Needs a ruling on Mission-arc coordination (the parked `/mentor/mission` work). |
| **B — Expandable Roadmap** | Layers 2–4, progressive disclosure, full spine | `roadmap_data` weeks (track-validated envelope); learner-projection endpoints already walk Domain→Framework→Path→Lesson canonically; ladder states per lesson exist. | Mostly frontend. "Journey bands" (Foundation/Intermediate/Professional) have **no data model** — bands must come from curriculum metadata, not be invented client-side (honesty rule). Smallest honest v1: derive bands from path `level`/order until real metadata exists. |
| **C — Learning Calendar** | ● completed · ▲ review due · ★ milestone | All three facts exist and are **fresh from this week's work**: `LessonProgress.completed_at`, `ReviewSchedule.next_review_date`, `mentor_events` MASTERY_MILESTONE — the completion-side-effects fix + backfill made these trustworthy platform-wide. | One small read endpoint (month window, three marker types). Low risk. |
| **D — Mentor Explanation** ("Why this sprint?") | Lucy explains ordering | Lucy's voice layer is deterministic (ADR 0023) and must never invent. Ordering *rationale* data — why path B follows path A — **does not exist as metadata**. Skill-edge-based explanations (`SkillEdge` prerequisite DAG) exist but only cover tagged content. | **Gated**: needs either curriculum ordering-rationale metadata (authoring/GDDD territory — coordinate with the parallel curriculum arc) or skill-edge derivation (gated on Skill Tagging Expansion, ~16% coverage today). Honest v1: explain only where an edge or metadata genuinely exists; silence elsewhere (Article V). |
| **E — Skill Dependency Visualization** | The dependency graph, visible | `SkillEdge` canonical prerequisite DAG exists and is queryable. | **Gated on Skill Tagging Expansion** — a dependency map over 16%-tagged content would render mostly-empty and read as broken. Recommend: sequence AFTER the tagging backlog item, or scope v1 to the React path (the one fully-tagged island). |
| **F — Explorer Mode** | Entire curriculum, bands, dependencies | The `/learn` library already walks the full canonical curriculum; Explorer Mode is a reframing of that projection inside LJX with band grouping. | Depends on B's band answer; dependencies overlay depends on E. Feasible as structure-only first. |
| **Sidebar facts** | Progress/streak/next review/current skill/weekly goal | All served today: `learner/state` (progress, streak), review-queue (next review), presence/today_focus (current skill), `weekly_commitment` (goal frame). | Pure composition. "Weekly Goal" rendering needs a ruling: commitment band → sessions-this-week comparison must not become a guilt meter (Lucy laws). |
| **Outcome / Unlocks copy** | Per-path outcome, per-lesson unlocks | Lesson `topic` powers "What you'll learn"; **no Outcome/Unlocks fields exist** on Path or Lesson. | Content metadata + authoring/generation work — belongs with the curriculum arc (GDDD), not LJX's frontend. Flag for cross-arc coordination; LJX renders it when it exists, never fabricates it. |

## Standing rules inherited into LJX

- **Consumer, never authority** (D7 everywhere): no LJX surface derives an act, a band,
  or a dependency the engine didn't state.
- **Honesty over completeness**: a marker/explanation/dependency renders only where real
  data exists; absence is silence, not filler (Article V — the same rule that shaped the
  timeline).
- **Three-questions rule, LJX edition**: every element answers *where am I going / why /
  what's next* — or it doesn't belong.
- **No replacement syndrome**: six phases is a ceiling, not a quota.
- **Frozen areas untouched**: Journey Authority, Learner State, Track Scope, Onboarding.
  LJX reads; it never writes journey state.

## Proposed build order (owner's phase order, annotated)

- **Phase A (Today View)** — first, after the Mission-arc coordination ruling. Highest
  value, all data exists.
- **Phase B (Expandable Roadmap)** — second; ships with the interim band derivation +
  activity-type icons (ladder states already distinguish read/quiz/review/practice).
- **Phase C (Learning Calendar)** — third; small, self-contained, data fresh.
- **Phase D (Mentor Explanation)** — after the metadata ruling; honest-subset v1.
- **Phase E (Dependency Viz)** — sequenced behind Skill Tagging Expansion (or scoped to
  the tagged island as a pilot).
- **Phase F (Explorer Mode)** — last; structure-only first, dependencies overlay when E
  lands.

## Owner rulings (2026-08-05 — ALL FIVE RULED; this section is now the contract)

1. **LJX-R1 — ONE planner, TWO renderers.** Mission and Today View are the same concept:

   ```
   Mentor OS Planner
           │
           ▼
   Today's Mission (data)
           │
    ┌──────┴──────┐
    │             │
   Dashboard     Roadmap
   (Journey)     (Today)
   ```

   Dashboard shows "Today's Mission" (compact); the roadmap shows the same mission
   expanded. Future consumers (mobile, notifications, widgets) read the same planner.
   The parked Mission Composer arc (ADR 0025) merges into LJX Phase A — coordinate with
   the Builder session's mid-edit file before touching `/mentor/mission`.

2. **LJX-R2 — NO interim band derivation.** "Truth over pretty": fake metadata is never
   introduced. Paths render as plain paths until real curriculum band metadata exists
   (GDDD side); when it lands, Foundation/Intermediate/Professional appear on their own.

3. **LJX-R3 — Dependency graph WAITS.** A 16%-tagged graph gives a wrong impression.
   Production shows only content relationships ("Unlocks: Authentication · Caching ·
   Database") once that metadata exists; the skill graph comes later. A React-island
   pilot may be built INTERNALLY only — never production.

4. **LJX-R4 — Outcome/Unlocks: YES, as curriculum metadata.** Per-Path "You'll build…",
   per-Lesson "Unlocks…". May be AI-generated — but the CONTENT GENERATOR owns it; LJX
   only consumes. Commissioned to the curriculum arc.

5. **LJX-R5 — Naming.** External/user-facing: **"Learning Journey"**. Internal: **LJX**
   — the Mentor OS / Lucy split applied again (internal system name, external human
   name).

## Three modes (owner addition, 2026-08-05)

- **Mode 1 — Today (default):** Today's Mission — Read · Practice · Review · Challenge.
- **Mode 2 — Journey:** the learner's normal roadmap — current path, progress, upcoming.
- **Mode 3 — Explorer:** entire curriculum, dependencies, skills — power users.

Beginners land in Today and are never overwhelmed; Explorer is opt-in depth.

## The One Question Rule (owner golden rule — platform-wide)

Every screen answers exactly ONE question:

| Screen | Its one question |
|---|---|
| Dashboard | What should I do now? |
| Learning Journey (roadmap) | Where am I going? |
| Lesson | What am I learning? |
| Practice | Can I prove it? |
| Review | What am I forgetting? |
| Progress | How am I improving? |

An element that answers a different screen's question belongs on that screen.

## Revised phase order (owner, supersedes the earlier A–F)

```
Phase A  Today's Mission        (one planner, two renderers — merges ADR 0025 arc)
Phase B  Journey View           (Mode 2: current path, progress, upcoming)
Phase C  Expandable Roadmap     (progressive disclosure, full spine, activity icons)
Phase D  Calendar               (● completed · ▲ review due · ★ milestone)
Phase E  Outcome + Unlocks      (renders the curriculum metadata once the generator owns it)
Phase F  Explorer + Dependency  (Mode 3; graph only when tagging coverage is real)
```

Rationale: a calendar is useful once a roadmap exists; a dependency graph is useful once
metadata is complete.

## Acceptance criterion (owner — the sprint's definition of success)

Dashboard sprint's goal was **clarity**. Learning Journey's goal is **confidence**.

> **The 5-second confidence test:** a learner looking at the Learning Journey can say,
> within five seconds — *"Main yahan hoon, mujhe aaj ye karna hai, aur ye mujhe us goal
> tak le jayega."* ("I am here, this is what I do today, and it takes me to that goal.")

That test, on production, is Phase-gate acceptance — same role the 3-second test played
for Sprint 2.
