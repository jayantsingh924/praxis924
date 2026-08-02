# Journey Consistency Audit — 2026-08-01

**Source:** the owner's Product Freeze walkthrough of the Learning Journey Foundation, run
against production after PR #41 shipped.
**Status:** audit only. **No code was changed.** Fix order proposed at the end, awaiting a
ruling.
**Method:** every reported symptom was traced to the line that produces it. Where a cause
could not be confirmed from source alone, it is marked ⚠️ *unverified* rather than guessed.

---

## 0. The one-sentence finding

The owner's read — *"the engine assumes a coherent journey, the UI does not enforce it"* —
is confirmed, and the mechanism is sharper than that:

> **There are two models of "where the learner is", at two different granularities, and
> nothing composes them.**
>
> - `learner_state.resume` (ADR 0021) answers **which lesson** — its whole decision is
>   `lesson.id not in completed`, one bit per lesson.
> - `lesson_state_service.derive()` (Completion State Machine, 2026-07-31) answers **which
>   rung inside a lesson** — `unread → reading → quiz_done → reviewed → practiced → mastered`.
>
> The ladder was added second. **Nothing taught Resume it exists.** So no component in the
> product can answer the only question a guided journey has to answer: *what do I do now?*
> Every screen invents its own answer, and they disagree.

Six of the eight findings are downstream of that. Two are not, and are cheaper.

---

## 1. Findings by journey stage, with the line that causes each

| # | Stage | Symptom (owner) | Mechanism (verified) | Class |
|---|---|---|---|---|
| 1 | Lesson → Next | Finish Reading leads to Next Lesson; quiz skippable | `learn/lessons/[lessonId]/page.tsx` renders Prev/Next as *"the primary action of the whole page bottom — a real CTA card"* **unconditionally**. `lessonState` is used to hide the finish-reading button, never to rank what comes next | **Architecture** (no next-step authority) |
| 5 | Lesson → Practice | Practice reads as a side feature | Same page, same cause: `PracticeCallout` is one block among several, sitting *above* the visually primary Next Lesson card | **Architecture** — same defect as #1 |
| 4 | Checkpoint → Review | Quiz footer offers "Back to Lesson / Next Lesson"; Practice missing | `practice/[lessonId]/page.tsx:1059-1064` — a local ternary: challenge → next lesson → back to lesson. It has no branch for review or practice, and never consults the ladder | **Architecture** — same defect as #1 |
| 2a | Dashboard | Says "Continue Reading" after the lesson was read | `learner_state.py:129-131` — `if last.id not in completed → "continue_lesson"`. Reading-finished does **not** set `completed` on a lesson that has a quiz, so Resume is *correct that the lesson is unfinished* but has no vocabulary for *"the quiz is what's pending"*. **This would still be wrong with a perfectly fresh fetch** | **Architecture** (vocabulary) |
| 2b | Dashboard | Mentor Notes stale | `dashboard/page.tsx:157` declares `coreReload`, `:190` depends on it — **`setCoreReload` is never called anywhere in the codebase.** The dashboard has a refresh mechanism that nothing triggers; data is fetched once per mount and never invalidated by an act elsewhere | **Architecture** (dead invalidation hook) |
| 3 | Onboarding | "Skip" advances to the next onboarding screen | ⚠️ **CORRECTED 2026-08-02** — the wiring half was right, the conclusion was wrong. Both buttons do call `setMetLucy(true)`, but the label is `LUCY_WELCOME.skip` = **"Skip the intro"**, and it skips the intro. It does what it says. The real finding is that *"Skip"* reads as *"skip onboarding"* by convention, and it is the only exit-shaped thing on a deliberately silent screen — an **escape-hatch ruling**, not a wiring defect. See [`onboarding-discovery-2026-08-02.md`](onboarding-discovery-2026-08-02.md) §1 | **Product ruling**, not a bug |
| 6 | Roadmap | Learner can jump to lesson 7, 9, 14 | `roadmap/page.tsx:143` — `router.push('/learn/lessons/{id}')` with no gate. Nothing is broken; nothing was ever built to gate it | **Product decision needed**, not a bug |
| 7 | Profile | Onboarding answers not shown anywhere | The answers are collected and stored; no surface reads them back | **UX/IA gap** (missing surface) |
| 8 | Dashboard | 5–6 competing voices, no "what first?" | Already tracked as the Dashboard IA phase; this walkthrough is corroborating evidence, not a new finding | **UX/IA**, already scheduled |

---

## 2. Root-cause grouping — solve causes, not screens

### Cause A — **No next-step authority** (findings 1, 4, 5, and 2a)

Today there are **six independent deciders** of "what next", and they split into two camps:

*Camp 1 — reads the server Resume:* dashboard, `/learn`, roadmap.
*Camp 2 — invents its own:* the lesson viewer (static Prev/Next card), the practice
workspace (local ternary), `LucyLessonOutro` (its own logic).

Neither camp can express the ladder. Resume's six reasons are `track_start`,
`continue_lesson`, `next_in_path`, `next_path`, `review_due`, `all_caught_up` — **not one of
them is quiz, review, or practice.** The ladder exists only inside a lesson and only as a
*description*.

**This is one fix, not four.** A single authority — server-side, derived, with a vocabulary
that spans both granularities — replaces the ternaries and the static card. Patch the four
screens separately and they will drift apart again by the next feature.

*Naming the trap:* the state machine was specified as "derived, never stored" and the
surfaces were told to *render* `state`. That contract was fully honoured — every surface
does read it. It was never asked to *rank actions*, so nobody built that, and the gap was
invisible until a human walked the journey end to end. The Foundation is not failing here;
its scope stopped one step short of the journey.

### Cause B — **No invalidation after an act** (finding 2b)

An act on one surface (finish reading, answer, review) changes facts every other surface
displays, and nothing tells them. `coreReload` is the vestige of an intent that was never
wired. Independent of Cause A: even a perfect next-step authority would be read once and
then go stale.

⚠️ *Unverified:* how much of the observed staleness is this versus Next's client Router
Cache serving a cached payload on back-navigation. Both are plausible and the fixes differ.
**Reproduce in a browser before choosing a fix** — this codebase has a standing rule that
browser-behaviour bugs are probed, not reasoned about.

### Cause C — **Standalone, cheap, unrelated to A and B** (findings 3, 7)

- Onboarding skip: two buttons, one handler. A wiring bug with a one-line fix.
- Profile summary: a surface that was never built.

Neither is a symptom of anything else. They should not wait for the architectural work.

### Cause D — **RULED 2026-08-01** (findings 6, 8)

**Owner ruling: GUIDED DEFAULT + ESCAPE.** The journey *reads* as guided — the next act is
the primary affordance on every surface and everything else is demoted — but **nothing is
hard-locked**. A learner who wants to move on can, through an explicit choice.

What that decides, and what it costs:

- ✅ **No lock/unlock rules per surface, and no stuck learners.** The two failure modes of a
  fully guided journey are both avoided, and no surface needs an unlock state machine.
- ✅ **Finding 6 stops being a fix.** The roadmap keeps navigating anywhere; it gains a
  *derived* "you're ahead of your path" hint. Nothing is gated, so nothing is built to gate.
- ⚠️ **Two rules to hold at once.** Every surface must demote-but-keep-reachable, which is a
  visual-hierarchy rule, not a logic rule — easy to break silently in a future feature. It
  belongs in the authority's contract, not in each screen's judgement.
- 🚩 **"Skip-ahead is logged" is REJECTED — it contradicts a frozen ruling.** The phrasing
  appeared in the option text this ruling was chosen from, so it is called out rather than
  quietly implemented. Checkpoint Overlay (2C, frozen 2026-07-31) ruled that *skipping is a
  non-event that needs no stored fact, because "unanswered" is already derivable (D2)*. The
  same holds here: a learner who moved on without earning a rung is visible in the ladder
  already. Logging a skip would add a stored fact the contract does not need, and would make
  moving on feel recorded — the opposite of an escape hatch. **Skip-ahead stays underived and
  unlogged.**

- **Dashboard IA** is already the next planned phase; the walkthrough corroborates it.

---

## 3. Proposed fix order

Ordered so that each step makes the next one smaller, and so nothing is patched twice.

| # | Work | Why here | Class |
|---|---|---|---|
| ~~**0**~~ | ~~Owner ruling: guided or advisory?~~ **✅ RULED 2026-08-01: guided default + escape** | Decided before step 2 so the authority is built once | Decision — **done** |
| **1** | **Cause C — the two standalone fixes** (onboarding skip → dashboard; profile summary) | Independent of everything, small, and they remove real trust damage now. Doing them first also keeps the walkthrough's momentum honest: not every finding needs an architecture | Small |
| **2** | **Cause A — one next-step authority** | The big one. Extend the derivation so a single call answers *"what is this learner's next act, and where"* across both granularities, then have all six deciders consume it. Delete the ternaries and the static Next card | Architecture |
| **3** | **Cause B — invalidation after an act** | Only meaningful once step 2 exists (otherwise there is nothing correct to refresh into). Reproduce in a browser first | Architecture |
| **4** | **Dashboard IA** (already-planned phase) | With one authority and fresh data, the "what first?" question becomes answerable rather than a layout exercise | UX/IA |
| **5** | **Roadmap behaviour**, per the step-0 ruling | Last, because it is the surface most likely to change shape once the authority exists | UX/IA |

**Not in this list, deliberately:** no new features. The Foundation rules still stand —
this is journey work only.

### What the step-0 ruling fixes about step 2's shape

The authority must return, for a given learner:

1. **One primary act** — the thing the journey wants next, with where it happens
   (`take_quiz` in this lesson · `review_wrong_answers` · `practise` · `next_lesson` · …).
   This is the vocabulary Resume is missing today.
2. **The demoted-but-reachable set** — everything else the learner may still do. Guided
   *default*, escape *available*: the difference between the two lives here, not in per-screen
   `if` statements.

It replaces, in one place: the lesson page's unconditional Next-Lesson card, the practice
footer ternary, `LucyLessonOutro`'s own logic, and it extends `resume_reason` so the
dashboard can say what is actually pending. Nothing gets locked, so no surface gains an
unlock rule.

**Still open before step 2 is designed** (not blocking steps 1 or 3):

- **Where does it live — server or client?** Resume is server-derived (ADR 0021) and the
  ladder is server-derived (D2); a client-side composer would be a third model of the same
  truth, which is the mistake this audit is about. Server is the strong default; the cost is
  that every surface needs the call, and `/mentor/*` already has that shape.
- **One call or an extension of two existing ones?** Adding the primary act to *both* Resume
  and `LessonState` risks them disagreeing — the exact failure being fixed.

---

## 4. What this audit does not claim

- It does not claim the Foundation failed. Every surface consumes `/lessons/{id}/state` as
  specified; the state machine derives correctly; the acts persist. The gap is that
  **"what state am I in" was built and "what do I do next" was not** — and only a human
  walking the whole journey could surface that.
- It does not verify the dashboard staleness mechanism (see Cause B ⚠️).
- It does not propose a design for the next-step authority. That is the next document, and
  it should not be written before the step-0 ruling.

---

*Related: [`completion-state-machine-contract.md`](completion-state-machine-contract.md),
[`learner-journey-audit-2026-07-31.md`](learner-journey-audit-2026-07-31.md),
[`emotional-journey-audit-2026-07-31.md`](emotional-journey-audit-2026-07-31.md), ADR 0021
(Resume), ADR 0024 (Observation Engine).*
