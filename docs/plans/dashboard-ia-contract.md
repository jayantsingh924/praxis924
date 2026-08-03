# Dashboard IA — Contract (FROZEN 2026-08-03)

**Status:** 🧊 **FROZEN** 2026-08-03 · **Tag:** `dashboard-ia` · **ADR:**
[0029](../decisions/0029-dashboard-ia-freeze-lessons-learned.md).
Accepted 2026-08-03; L2 matrix desktop+mobile 20/20 including F4 no-heartbeat. Reopen
only for correctness / Authority-consumer regression — not polish
(see `phase-freeze-register.md`).
**Inputs:** [`dashboard-ia-discovery-2026-08-02.md`](dashboard-ia-discovery-2026-08-02.md)
(Discovery R1–R7 + Runtime §8 findings F1–F5) + owner priority + OQ rulings 2026-08-03.
**Constraint:** does **not** reopen `journey_authority.py`. Every defect is a **consumer**
or **Resume-composer** defect.

---

## Centre of the contract

> **Dashboard is a Journey Authority consumer, never a competitor.**

It renders the effective journey state. It does not decide, repair, or invent it.

---

## 0. The one job

> **For this learner, right now: arrange and present today's state — never decide it.**

Dashboard is temporal. Roadmap is structural.

| Page | Question | Owns |
|---|---|---|
| **Dashboard** | *Abhi mujhe kya karna chahiye?* | Today's Journey, Lucy (voice), streak, today's progress, mentor observations, recent activity |
| **Roadmap** | *Main kya seekh raha hoon?* | Curriculum explorer — weeks, paths, lessons, locks, timeline, filters |

**Sorting filter (audit Q6):** *Can this information change my next action today?*
YES → Dashboard. NO (curriculum context) → Roadmap.

---

## 1. Success criteria (acceptance invariants)

1. **Dashboard has exactly one primary CTA.**
2. **That CTA originates from the Journey Authority consumer.**
3. **Every other dashboard section is contextual, not directive.**
4. **Lucy never invents a destination.**

---

## D1 — Effective journey state (closes F4 — P0) · OQ-1 = A

> **Dashboard consumes the *effective journey state* — the Journey Authority's act for
> today.**

**OQ-1 ruling (owner):** fix the **Resume composer** so global agrees with scoped for the
current lesson. **No Dashboard bridge.** Consumer stays dumb:

```
Render what the effective journey state says.
```

Never:

```
If scoped… Else global… Else…
```

| Concern | Owner |
|---|---|
| What the act *is* | **Journey Authority** (`for_journey`) — frozen |
| Assembling inputs Resume feeds the Authority | **Resume composer** (`learner_state._global_action`) |
| Painting the primary | **Dashboard** — renders only |

**Test pin:** after quiz-review-complete with practice owed, `/learner/resume.next_action.act`
AND Dashboard `data-journey-act` are both `continue_practice`.

---

## D2 — Lucy's authority boundary (closes F1 — P0)

**Lucy may:** explain · encourage · celebrate · narrate position.

**Lucy may NEVER:** choose lesson / roadmap / library / practice · emit any navigational
primary CTA. **No exceptions.**

> **Lucy never owns a JourneyAct rendering.**

`warming_up` is presentation only. "Ask Lucy" → `/chat` is quiet conversation, not a journey
destination.

---

## D3 — Exactly one primary CTA

Exactly one component may emit a primary CTA: the Journey Authority consumer.

`document.querySelectorAll('[data-journey-primary]')` === 1 whenever an act is named, and
`data-journey-act` equals the effective act.

---

## D4 — Every JourneyAct → one canonical Dashboard primary (closes F3 — P2)

> **Every JourneyAct has exactly one canonical Dashboard rendering.**

**Compile-time guard (required):**

```ts
Record<JourneyAct, DashboardPrimary>
```

A new `JourneyAct` without a Dashboard primary rendering must fail the typecheck.

| Act class | Canonical primary |
|---|---|
| In-lesson ladder + `next_*` / `review_due` | Continue card — `mark(true, act)` |
| `start_track` | Start-track card — one marked primary |
| `all_caught_up` | Caught-up card — **exactly one** marked primary |

**OQ-2 ruling:** one primary only. Canonical copy:

```
🎉 You're all caught up.
Primary CTA: Continue your learning → /roadmap
```

Destination is **deterministic**: `/roadmap` (structural home), never `/learn` library
browse. When a future path or review is due, Authority names `next_path` / `review_due`
instead — those render on the continue card, not the caught-up card. Lucy celebrates;
Journey Authority owns the CTA.

---

## D5 — Primary above the fold (closes F2 — P1)

> **The primary journey action must be visible without scrolling on supported viewport
> sizes (desktop + 375px).**

Today's Journey is hierarchy slot #1. Lucy is voice beside/near it — never a competing CTA
and never a reason to push the primary below the fold.

---

## D6 — Hierarchy and exclusions (closes F5 — P1)

```
1. Today's Journey     (JA consumer — sole primary)
2. Lucy                (voice only)
3. Today's Progress
4. Mentor Observations
5. Recent Activity
```

**Removed (R5 — implementation debt, not a new decision):** Learning Map · week cards ·
curriculum hierarchy · path explorer · roadmap preview.

> Every Dashboard section must answer something about *today*. Curriculum context → Roadmap.

---

## D7 — Dashboard is stateless w.r.t. journey (owner add, 2026-08-03)

```
Dashboard never derives,
stores,
or repairs
journey state.

It renders the effective journey state only.
```

If a CTA is missing, Dashboard does **not** invent a fallback. Silence or a quiet error
surface beats a guessed act.

---

## D8 — What Dashboard must never do

- Never decide, derive, store, or repair the act (D7).
- Never let Lucy (or any non-Authority surface) emit a primary CTA.
- Never render a second primary while one exists.
- Never omit a primary for an act the Authority named (`all_caught_up` included).
- Never host structural curriculum explorers (R5).
- Never change `journey_authority.py` to paper over a consumer/composer bug.
- Never add a scoped-vs-global bridge on the Dashboard (OQ-1).

---

## Deferred — R7 post-onboarding → Roadmap first · OQ-3

**OQ-3 ruling:** **separate slice after Dashboard IA freezes.**

```
Dashboard IA → Freeze → R7 transition polish
```

R7 is an onboarding-exit flow. Mixing it into this arc splits initiatives. Named here so the
freeze register stays honest; **not in this Implementation.**

---

## Priority → Implementation order

| Pri | Finding | Clause |
|---|---|---|
| **P0** | F4 global drops mid-ladder | D1 — Resume composer |
| **P0** | F1 Lucy invents destination | D2 |
| **P1** | F2 primary below fold | D5 |
| **P1** | F5 Learning Map on Dashboard | D6 |
| **P2** | F3 `all_caught_up` unmarked | D4 + `Record<JourneyAct, DashboardPrimary>` |

---

## Out of scope (this arc)

- Lucy visual / presence Phase B.
- Mentor narration copy rewrites.
- Roadmap IDE upgrades.
- Journey Authority pure function / act vocabulary.
- R7 onboarding exit (deferred).
- Practice / Challenge experience arcs.

---

## Acceptance

Harden `frontend/e2e/dashboard-ia-runtime.spec.ts` into an L2 acceptance suite at freeze:
invert defect pins; D1/D2/D4/D5 pins; `EXPECTED_GIT_COMMIT` version gate.

Backend: regression that API open → finish-reading → wrong quiz → review-complete yields
global `continue_practice` **without** requiring `LessonTimeSpent` (the Runtime fixture path).
