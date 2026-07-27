# React canonical-skill taxonomy — **RATIFIED (React Skill Graph V1)**

**Status: ✅ APPROVED by the owner, 2026-07-27 taxonomy review — with ONE rename**
(`controlled-input-handling` → **`form-input-handling`**; "controlled" is React-era jargon
and an evidence identity cannot be framework terminology — ADR 0022 Decade/Transfer tests).
All six rulings recorded in §7 below; the rejected-alternatives record is §8. The approved
vocabulary is now governed by ADR 0022 (slugs are permanent evidence identities;
`test_react_skill_taxonomy_contract.py` enforces).

Prepared against the shipped React P1–P3 curriculum (18 lessons live in production) and
ADR 0018 Amendment 1's rules: a canonical skill is a **transferable competency** (global,
`framework_id IS NULL`), never a framework feature or a lesson action; skill tagging is
**deterministic and hand-authored** (`seed_react_skills.py` implements exactly this
document). OQ#2 precondition: ✅ resolved (PR #29, challenge replay first-class).

## 1. Reuse audit against the existing 5 canonical skills

Existing (REST/backend): `input-modeling`, `http-api-design`, `response-modeling`,
`error-handling`, `rest-resource-design`.

**Reuse verdict: none map honestly.** The tempting one is `error-handling` for
*Loading & Error States* — rejected: the REST skill is "signal failure conditions with
correct, predictable semantics" (producer side); the React lesson teaches *consuming* async
failure into mutually-exclusive UI states (client side). Same word, different competency.
Forcing reuse would pollute both nodes' evidence. Flagged here so the rejection is a
recorded decision, not an oversight. (When Vue/Angular/React Native arrive, THEIR lessons
attach to the React-born nodes below — that is where INV-SK1 transfer pays off.)

## 2. Proposed canonical skills — 6 nodes

Deliberately coarse (owner precedent: 5/curriculum, "extremely stable"). Frontend-framework-
agnostic names — Vue/Angular/RN versions of these lessons would attach to the same nodes.

| # | slug | name | competency (one line) |
|---|---|---|---|
| 1 | `ui-composition` | UI Composition | Decompose an interface into reusable components and compose them, passing data down explicit interfaces (props). |
| 2 | `declarative-rendering` | Declarative Rendering | Render UI as a function of data: lists with stable identity, conditional and derived output — never imperative DOM steps. |
| 3 | `ui-state-management` | UI State Management | Own mutable UI state in the right place: local state, updates, lifting shared state to a single source of truth. |
| 4 | `form-input-handling` | Form Input Handling | Capture user input through form elements into state and validate/submit it predictably. *(renamed at review — applies equally to Vue/Angular/Blazor/plain HTML)* |
| 5 | `effect-synchronization` | Effect Synchronization | Synchronize a component with systems outside the render cycle: effect lifecycle, honest dependencies, cleanup. |
| 6 | `async-ui-integration` | Async UI Integration | Integrate remote/async data into UI with mutually exclusive loading/error/success states. |

**Considered and folded (owner may re-split):** separate `local-state` vs
`shared-state-architecture` nodes — folded into #3 because at Foundation tier they are one
competency arc and two nodes would fragment evidence; a future Advanced path (context,
reducers, stores) is the honest trigger to split. Separate `remote-data-fetching` vs
`async-ui-states` — folded into #6, same reasoning.

## 3. Prerequisite DAG (canonical → canonical)

```
ui-composition ──► ui-state-management ──► form-input-handling
        │                   │
        ▼                   ▼
declarative-rendering   effect-synchronization ──► async-ui-integration
```
(Edges as (skill, prerequisite) pairs: state←composition, rendering←composition,
input←state, effects←state, async←effects.) The existing REST DAG stays disjoint — no
cross-domain edges proposed in this draft.

## 4. LESSON_SKILLS — what each lesson TEACHES (`content_item_skills`)

| Path | Lesson | teaches |
|---|---|---|
| P1 | your-first-component | ui-composition |
| P1 | props | ui-composition |
| P1 | component-composition | ui-composition |
| P1 | state | ui-state-management |
| P1 | rendering-lists | declarative-rendering |
| P1 | evolving-component-tree *(capstone)* | ui-composition, declarative-rendering |
| P2 | state-that-changes | ui-state-management |
| P2 | controlled-inputs | form-input-handling |
| P2 | building-a-form | form-input-handling |
| P2 | lifting-state-up | ui-state-management |
| P2 | conditional-derived-rendering | declarative-rendering |
| P2 | the-interactive-component-tree *(capstone)* | ui-state-management, form-input-handling |
| P3 | what-effects-are-for | effect-synchronization |
| P3 | the-dependency-array | effect-synchronization |
| P3 | cleanup | effect-synchronization |
| P3 | fetching-data | async-ui-integration |
| P3 | loading-error-states | async-ui-integration |
| P3 | the-connected-component-tree *(capstone)* | effect-synchronization, async-ui-integration |

Capstones follow INV-SK2 (capstone = evidence toward the skills it integrates).

## 5. LESSON_PRIMARY — what each lesson's exercises ASSESS (`exercises.skill_id`)

Single primary per lesson (the D2 modal-derivation input; challenges inherit this):

| Lesson | assessed | note |
|---|---|---|
| your-first-component / props / component-composition | ui-composition | |
| state | ui-state-management | |
| rendering-lists | declarative-rendering | |
| evolving-component-tree | ui-composition | capstone → dominant skill |
| state-that-changes / lifting-state-up | ui-state-management | |
| controlled-inputs / building-a-form | form-input-handling | |
| conditional-derived-rendering | declarative-rendering | |
| the-interactive-component-tree | ui-state-management | capstone → dominant skill |
| what-effects-are-for / the-dependency-array / cleanup | effect-synchronization | |
| fetching-data / loading-error-states | async-ui-integration | |
| the-connected-component-tree | async-ui-integration | capstone: the *connected* tree's assessed edge is the integration, not the effect mechanics — judgment call, flag if you disagree |

**No per-exercise keyword split proposed** (the `_split_multi_skill` pattern): unlike the
FastAPI validation/response/errors lesson, no React lesson teaches 3 distinct assessed
competencies at once. One primary per lesson keeps the seed deterministic and reviewable.
If you want capstone exercises split across their two taught skills instead, say so — it is
a seed-script detail, not a schema question.

## 6. Review questions — ANSWERED (see §7)

The four questions this section originally posed were ruled on at the 2026-07-27 review.

## 7. Ratification record — owner rulings, 2026-07-27

| # | Question | Ruling | Owner's reasoning (recorded) |
|---|---|---|---|
| 1 | Grain | **6 locked** | Goal is measuring the learner, not teaching React; 5 loses the declarative-reasoning signal, 8 fragments evidence |
| 2 | Rename | **`controlled-input-handling` → `form-input-handling`** | "Controlled" is React terminology; an evidence identity cannot be framework terminology; new name applies to Vue/Angular/React/Blazor/ASP.NET MVC/HTML alike |
| 3 | `async-ui-integration` | **Keep as-is** | `async-data-handling` sounds backend; what's measured is Loading→Success→Empty→Error→Retry — a UI-integration competency; data fetch is only the source |
| 4 | `error-handling` reuse | **Non-reuse CONFIRMED** | FastAPI error handling ≠ React error handling; merging would be the "confident-looking lie" the whole architecture avoids |
| 5 | Capstone attribution | **Confirmed** (two-skill teach-lists; assessed edge = dominant demonstrated skill) | A capstone rarely proves one competency — it integrates; multi-skill teach attribution is a strength of the graph. Principle quoted into ADR 0022: *"Assessed edge = demonstrated competency, not ingredients used."* |
| 6 | DAG | **Approved as drawn** | No unnecessary dependencies; independent branches deliberately kept — competencies need not be linear |

Additionally ratified: **ADR 0022 gains a fourth admission gate — the Teaching Test**
("can this competency be intentionally taught?") — owner's addition at review.

## 8. Rejected alternatives — record (per the review deliverable)

| Alternative | Rejected because |
|---|---|
| 5-node grain (merge `declarative-rendering` → `ui-composition`) | Loses the "structures components" vs "expresses UI as data transforms" distinction — different failure modes, different interview signals |
| 8-node grain (split #3 local/shared, split #6 fetch/states) | 6-lesson paths leave 1–2 lessons per node: thin noisy estimates; one attempt cannot distinguish the halves (Evidence-test failure). Honest split trigger = a future Advanced path |
| `controlled-input-handling` (name) | React-era jargon; fails Decade/Transfer tests |
| `user-input-handling` (name) | Over-scoped vs the actual graded evidence (implies keyboard/gesture breadth the lessons don't assess) |
| `async-data-handling` (name) | Backend-sounding; misstates the competency (UI-state exclusivity, not fetching) |
| Reusing REST `error-handling` | Producer-side HTTP semantics vs consumer-side async-UI states: distinct graded signals; merge pollutes both evidence buckets |
| `the-connected-component-tree` assessed → `effect-synchronization` | The capstone *proves* integration; effects are ingredients ("assessed edge = demonstrated competency, not ingredients used") |
| Cross-domain DAG edges (REST ↔ React) | No real curriculum joins them yet; speculative edges are exactly what ADR 0022 migrations exist to prevent |

Everything downstream (seed script, backfill, tests) implements this document —
see [`../plans/skill-tagging-expansion-engineering-plan.md`](../plans/skill-tagging-expansion-engineering-plan.md).
