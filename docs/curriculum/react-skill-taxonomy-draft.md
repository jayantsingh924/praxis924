# React canonical-skill taxonomy — DRAFT for owner review

**Status: DRAFT — nothing here is seeded until the owner approves.** Prepared 2026-07-27
against the shipped React P1–P3 curriculum (18 lessons live in production) and ADR 0018
Amendment 1's rules: a canonical skill is a **transferable competency** (global,
`framework_id IS NULL`), never a framework feature or a lesson action; skill tagging is
**deterministic and hand-authored** (`seed_rest_api_skills.py` is the house pattern — this
draft is its input, not its replacement).

**Hard precondition before the post-approval backfill:** OQ#2 must be resolved
([`../plans/oq2-mixed-evidence-rebuild-decision.md`](../plans/oq2-mixed-evidence-rebuild-decision.md)).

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
| 4 | `controlled-input-handling` | Controlled Input Handling | Capture user input through controlled form elements and validate/submit it predictably. |
| 5 | `effect-synchronization` | Effect Synchronization | Synchronize a component with systems outside the render cycle: effect lifecycle, honest dependencies, cleanup. |
| 6 | `async-ui-integration` | Async UI Integration | Integrate remote/async data into UI with mutually exclusive loading/error/success states. |

**Considered and folded (owner may re-split):** separate `local-state` vs
`shared-state-architecture` nodes — folded into #3 because at Foundation tier they are one
competency arc and two nodes would fragment evidence; a future Advanced path (context,
reducers, stores) is the honest trigger to split. Separate `remote-data-fetching` vs
`async-ui-states` — folded into #6, same reasoning.

## 3. Prerequisite DAG (canonical → canonical)

```
ui-composition ──► ui-state-management ──► controlled-input-handling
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
| P2 | controlled-inputs | controlled-input-handling |
| P2 | building-a-form | controlled-input-handling |
| P2 | lifting-state-up | ui-state-management |
| P2 | conditional-derived-rendering | declarative-rendering |
| P2 | the-interactive-component-tree *(capstone)* | ui-state-management, controlled-input-handling |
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
| controlled-inputs / building-a-form | controlled-input-handling | |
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

## 6. What the owner needs to decide (the actual review)

1. **Node count/grain**: 6 as proposed, or re-split #3/#6 (→8), or force 5 (merge #2 into #1)?
2. **Names/slugs**: are these the words you want burned into a controlled vocabulary?
3. **The flagged judgment calls**: error-handling non-reuse (§1); connected-tree assessed
   edge (§5); capstone teach-lists (§4).
4. **DAG edges** (§3).

Everything downstream (seed script, backfill, tests) is mechanical once these four answers
exist — see [`../plans/skill-tagging-expansion-engineering-plan.md`](../plans/skill-tagging-expansion-engineering-plan.md).
