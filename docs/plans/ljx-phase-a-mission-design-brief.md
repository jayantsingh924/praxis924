# LJX Phase A — Today's Mission: Design Brief (Step 2, 2026-08-05)

> **No code.** This is the owner-directed Step 2 deliverable, built on the Current
> State Report (`mission-current-state-report.md`) and the owner's ratified spine.
> Step 3 (owner review) gates any implementation.

## 1. The ratified architecture (owner, 2026-08-05)

```
Mentor OS
      │
      ▼
Daily Plan            (Spec 5 planner — persisted per UTC day, INV-36; INTERNAL)
      │
      ▼
Mission Composer      (GET /mentor/mission — derived on read over the plan + Authority
      │                + recommendations + review queue; NO new stored table → ADR 0025
      │                D1 holds; the only persisted "today" row remains the daily plan)
 ┌────┴────┐
 │         │
Dashboard  Learning Journey     (+ Lucy presence, mobile, notifications — all consumers)
Compact    Expanded (Mode 1, default)
```

**One authority, many consumers** (owner principle): the composer is a *presentation
layer* over the existing deterministic planner — it never replaces it, and nothing else
ever composes "today" again. Lucy's presence (`today_focus`, greeting, launcher dot)
re-points to mission items so her dot and the mission list can never disagree.

**Division of truth (unchanged):** the Journey Authority remains the sole answer to
"THE one next act" — mission item #1 *is* that act, passed through, never re-derived.
The composer's job is only the *bounded set around it*.

## 2. Composition rule (deterministic, ADR 0025 D1/D2-bound)

For `mission = f(evidence ≤ day-start cutoff, day)`:

1. **Item 1 — Continue** — the Authority's `next_action` verbatim (act, lesson,
   reason_code). Never absent while a track exists.
2. **Items 2–3 — Recommendations** — top 1–2 track-scoped engine recommendations with
   full because-chains (skip those whose skill equals item 1's target — no duplicate
   focus).
3. **Items 4+ — Reviews** — up to 3 due in-track reviews (queue order). *(D2 says
   "3–5 review MCQs"; v1 renders review-lesson entries, MCQ-level selection is a later
   refinement — flagged, not silently changed.)*
4. **Budget** — `weekly_commitment` band → daily minutes upper bound
   (2_3→20 · 4_6→30 · 7_10→45 · 10_plus→60); items past the budget are trimmed from
   the tail (reviews first, then recommendations — never item 1). Budget is a cap,
   never a prediction (D2).
5. **Day-pinning** — the composition reads the persisted daily plan's UTC day; within
   a day, same inputs ⇒ same mission (stability without a mission table). "Refresh
   Plan" is deferred to a later slice (D1 allows it; v1 ships without).

## 3. Data contract — `GET /mentor/mission`

```jsonc
{
  "policy_version": "mission-composer-v1",
  "generated_at": "...",
  "day": "2026-08-05",                  // UTC day the mission is pinned to
  "warming_up": false,                   // cold start → honest warming-up (D3)
  "headline_seed": "...",                // deterministic; voice-guide-bound (owner: "Headline")
  "reason_seed": "...",                  // why THIS mission today (owner: "Reason") —
                                         // derived from the plan's diagnosis buckets;
                                         // silence when nothing true to say (Article V)
  "budget_minutes": 30,                  // upper bound, never a prediction
  "progress": { "done": 1, "total": 4 },// derived from evidence + skip signals (owner: "Progress")
  "items": [
    {
      "id": "m-<day>-1",                // deterministic id (day + ordinal) — no storage
      "kind": "continue | recommendation | review",   // owner: Tasks · Challenge · Reviews
      "title": "...",
      "because": "...",                 // REQUIRED (D3); the Authority's reason_code
                                         // vocabulary for item 1, because-chains for recs,
                                         // "review is due" facts for reviews
      "skippable": true,                 // ALWAYS true (D3)
      "est_minutes": 8,
      "lesson_id": "...", "challenge_id": "", "skill_id": "",
      "state": "pending | done | skipped" // done = derived from evidence (attempt/act
                                          // recorded today); skipped = explicit signal
    }
  ]
}
```

- **Challenge** (owner's field list): rendered when a recommendation's action is
  `solve_challenge` — a `kind: recommendation` item carrying `challenge_id`; not a
  separate item class in v1.
- **Item state signals (D8/D9 minimal addition):** `POST /mentor/mission/items/{id}/skip`
  appends a learner event (skip = signal, never error); "done" is never posted — it
  derives from evidence, keeping *success = evidence produced, not items completed*.

## 4. Renderer specs

**Dashboard (compact).** The Journey card remains the page's one primary CTA (its
question: *what now?*). The mission appears as ONE quiet line beneath it —
`Today's Mission · 4 items · under 30 min → opens Learning Journey` — never a second
card competing with the first (no-replacement rule; One Question Rule). The card's act
and mission item 1 are the same object by construction, so they cannot disagree.

**Learning Journey (expanded, Mode 1 — the default landing).** Header: headline +
reason + budget + progress. Then the item list with activity icons (📖 continue ·
🧠 practice · ⚔ challenge · 🔁 review), each row: title · because (one quiet line) ·
est minutes · state · its one action. Below the mission: the Mode 2 journey (Phase B).

**Lucy presence.** `today_focus` derives from mission items (skill fields preserved for
existing consumers); greeting seeds reference the mission's first pending item. One
spine, so the launcher dot, the greeting, and the list agree by construction.

## 5. States (each with its truth rule)

| State | When | Renders |
|---|---|---|
| Loading | fetch in flight | skeleton; never placeholder copy |
| Warming up / Empty | no track, or zero plannable inputs (D3 cold start) | honest copy ("I'm still learning how you learn…"); never an invented task |
| Active | ≥1 pending item | full list; item 1 visually primary |
| Partially complete | some done/skipped | progress advances; done items stay visible (evidence, not deleted) |
| **Mission complete** | all items done/skipped | deterministic reflection (D8) under **promise-safety**: closure text derives from a preview of tomorrow's composition — Lucy may only announce what the composer is bound to do |
| Error | fetch failed | silent-absent on dashboard line; Learning Journey shows retry (its question needs an answer) |

## 6. Mission Philosophy (the UX constitution — owner's lists, adopted verbatim)

**Mission should never…** overwhelm the learner · show the entire roadmap · invent
work · duplicate the dashboard · contradict the planner.

**Mission should always…** explain today's priority · be completable · be resumable ·
derive from the planner · earn trust.

Grounded additions (from standing law): every claim evidence-backed (claim rule §5);
absence is silence, not filler (Article V); skip is a signal, never a guilt moment
(P1); completion rate is never a KPI (D9).

## 7. Acceptance criteria (owner-defined, both required)

1. **5-second confidence test** (production, owner-run): looking at Learning Journey,
   the learner can say *"Main yahan hoon, mujhe aaj ye karna hai, aur ye mujhe us goal
   tak le jayega."*
2. **30-second execution test**: open → read mission → start work → first task's
   surface reached, inside 30 seconds, without wandering the roadmap. Scripted as an
   e2e (`open /roadmap → click item 1 → assert lesson/practice surface`) AND owner-run
   manually. If the learner reads the mission and still wanders, the design failed.

## 8. Implementation slices (Step 4, after owner review)

- **A1 — Composer + endpoint** (backend): pure composition function + `GET
  /mentor/mission` + skip signal endpoint; pinned tests (composition determinism,
  budget trim order, duplicate-focus rule, cold start, day pinning, track scoping).
- **A2 — Learning Journey Today** (frontend): Mode 1 expanded renderer, all six
  states; 375px + desktop verification.
- **A3 — Dashboard line** (frontend): the one quiet line under the Journey card.
- **A4 — Presence re-point**: `today_focus` derives from mission items; Lucy copy
  seeds updated (voice-guide-bound; owner reviews wording).
- **A5 — Reflection (mission complete)**: D8 promise-safe closure.

Each slice: L0 typecheck + targeted tests; one browser pass per renderer slice; prod
verification at the end of A3 and A5; per-slice commits — the Sprint 2 rhythm.

## Step 3 — OWNER REVIEW COMPLETE (2026-08-05): rulings + amendments

- **Q1 ✅** One quiet mission line under the Journey card. Dashboard order stays:
  Journey card → mission line → Lucy → Mentor Notes → Stats → Recently. Expansion
  lives only in Learning Journey.
- **Q2 ✅** Review entries only. **Mission says WHAT; the execution engine says HOW** —
  the planner never reaches into MCQ selection.
- **Q3 🔄 AMENDED:** user-facing budget labels are **Light / Normal / Focused / Deep**
  (people can't estimate minutes); internal mapping 20/30/45/60 stands. The API returns
  both `budget_minutes` (internal cap) and `budget_label`.
- **Q4 ✅** Refresh deferred to v2. Mission changes ONLY via: new evidence · lesson
  complete · review complete · next day. Determinism is trust.

**Owner additions (contract amendments):**

1. **`unlocks` field per item** — "Because" explains today; "Unlocks" motivates forward
   ("Read Python Variables · Because functions depend on variables · Unlocks
   Functions"). Contract carries the field now; it renders ONLY when the curriculum
   metadata commissioned under LJX-R4 exists — empty until then, never fabricated
   (Article V).
2. **Progress is evidence-framed, never a checkbox count** — "2 of 4 evidence goals
   completed" / an evidence bar. Payload key renamed:
   `progress → evidence_goals {done, total}`. Aligns with D9 (success = evidence
   produced).
3. **Golden rule — Mission never exposes implementation.** Wrong: "3 MCQs · 1
   Challenge". Right: "Practice Python Basics". The learner sees OUTCOMES; the engine
   owns mechanics. Item titles/kinds are outcome-language; counts of internal exercise
   types never appear. (Added to the Mission Philosophy as should-never #6.)

**Owner positioning:** the Mission System is Praxis924's **third moat** — Mentor OS
(deterministic intelligence) · Journey Authority (truth & consistency) · Mission System
(the daily learning operating system): one planner, one truth, every surface.

**Step 4 is authorized** — slices A1–A5 as specified, Sprint 2 rhythm.

## Phase A — CLOSED & FROZEN (owner acceptance, 2026-08-06)

Shipped to production (`69b0dbe` + hierarchy polish `fef0560`, both CI-green +
deployed + bundle-verified). Owner ratings at close: **Dashboard 9.5 · Mission 9.2 ·
Roadmap list 9.1** (was 7.8 before the polish pass). Owner ruling: *"Freeze this
pass and move to Phase B. Har aur tweak ka return ab kaafi kam hoga."*

**Deferred micro-polish (recorded, NOT scheduled — reopen only inside a future
owner-approved polish pass):**
1. Week-card ↔ lesson-list breathing space (slightly tighter than ideal).
2. Current row's CTA sits far right of its title — could feel more connected to
   the card content.
3. Future rows' "Study" text may be a notch too faint — icon or ghost button as
   alternatives.

Change rule from here: Phase A surfaces (composer, mission renderers, dashboard
line, presence re-point, reflection) follow the standing frozen-area discipline —
production contradiction, security, data migration, or intentional owner-approved
redesign; nothing else.
