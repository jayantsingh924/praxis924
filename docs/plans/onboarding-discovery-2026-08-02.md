# Onboarding — Phase 1 Discovery

**Status:** discovery only. **No code written, no architecture proposed.**
**Scope lock (owner, 2026-08-02):** Phase 1 = maps + root causes + rulings needed.
Phase 2 = contract. Phase 3 = implementation.
**Branch:** `feat/onboarding-audit`, cut from the frozen `feat/journey-authority`.

---

## 0. The filter applied to every finding

Owner's standing rule, applied first to each item below:

> **Is this a Journey Authority bug, or is onboarding failing to consume its contract?**

**Answer for every finding in this document: neither.** Onboarding does not consume the
Journey Authority at all — it never asks what the learner should do next, and nothing in
it derives an act. Journey Authority is not implicated anywhere here, and nothing in this
audit proposes touching it.

---

## 1. ⚠️ Correction to a claim I made in the previous audit

The journey-consistency audit (2026-08-01) recorded finding #3 as:

> *"the primary CTA and the 'skip' button call the identical handler, `setMetLucy(true)`.
> The control is labelled skip and wired as continue."*

**The wiring half is right; the label half is wrong, and the conclusion was therefore
wrong.** The label is `LUCY_WELCOME.skip` = **"Skip the intro"**, and the button skips
the intro. It does exactly what it says.

The real finding survives, but it is a different kind:

> **The owner, reading the screen as a learner, understood "Skip" as "skip onboarding".**
> The word carries that meaning by convention regardless of the noun after it, and the
> onboarding chrome is deliberately silent — *no* other exit exists — so "Skip" is the
> only thing on screen that looks like a way out.

That reframes it from a wiring defect to an **escape-hatch question**, which is a product
ruling (§4, R1) rather than a bug fix. Recorded here rather than quietly amended, per the
freeze-record rule.

---

## 2. Current journey — what the code actually does

```
register ──► push /onboarding ──► [intro] ──► Q1 goal ──► Q2 track ──► Q3 experience
                                     │                                        │
                                "Skip the intro"                              ▼
                                     └──────────────────────────► finish(): ONE PATCH
                                                                             │
                                                        ┌────────────────────┤
                                                        ▼                    ▼
                                             roadmapService.generate()   completion screen
                                                  .catch(() => {})       ──► /dashboard
login ──► if (!onboarding_completed) push /onboarding
```

Verified in source:

| Fact | Where |
|---|---|
| 3 questions: goal, track, experience | `onboarding/page.tsx` — `TOTAL_STEPS = 3` |
| Answers are held in React state only | `useState` per answer; no write until `finish()` |
| **Everything persists in ONE `updateProfile` at the end** | `finish()` |
| Roadmap generation is fire-and-forget | `roadmapService.generate().catch(() => {})` |
| `onboarding_completed` is checked at **login only** | `login/page.tsx:102` |
| Profile edits **email, full name, phone** — nothing else | `profile/page.tsx` |
| "Redo onboarding" exists on the profile | `profile/page.tsx:360` |
| Fields collected but never asked: focus areas, timeline, known tech | pre-filled, submitted unchanged |

---

## 3. Expected journey — what a learner reasonably assumes

```
register ──► onboarding ──► each answer is SAFE the moment it is given
                 │
                 ├─ "I don't want to do this now" ──► a real exit (ruling needed)
                 │
                 └─ finish ──► my answers are visible and editable later
                            └─► the thing I was promised (a tailored roadmap) exists,
                                or I am told plainly that it does not
```

The gap between the two maps is small in code and large in trust.

---

## 4. Findings, grouped by cause

### Cause A — Onboarding is a transaction, but a learner experiences it as a conversation

Nothing is written until the final button. A learner who answers goal + track and then
closes the tab has told the product two things and the product has kept **zero** of them.
On their next login they are sent back to a blank onboarding, and the app re-asks
questions they already answered.

This is one cause with three visible symptoms:

- **F1 — abandonment loses everything.** No answer survives an interrupted session.
- **F2 — the only re-entry is a full restart.** `login` sends them to step 1, not to the
  step they reached.
- **F3 — "Redo onboarding" is also all-or-nothing.** It pre-fills (good) but still
  re-submits everything at the end, and re-triggers roadmap generation.

*Note:* this is the same shape as the defect the Journey Authority arc removed — a
learner's acts not being recorded when they happen — but it is a **separate instance** in
a separate subsystem. It is not a Journey Authority bug, and it must not be fixed there.

### Cause B — The promise is made but never verified

Onboarding's stated purpose (register page: *"a quick onboarding will tailor your roadmap
to your goal, track, and timeline"*) is delivered by
`roadmapService.generate().catch(() => {})`.

- **F4 — a failed roadmap generation is silent.** The learner still gets the celebration
  screen and Lucy's *"you're all set"* beat, with nothing behind it. C8 applies here as
  much as anywhere: the product claims a capability it has not confirmed.

### Cause C — The answers are collected and then disappear

- **F5 — the profile never reads them back.** It edits email, full name and phone;
  goal, track, experience and timeline are invisible. A learner who wants to check or
  change their goal has exactly one route: redo the whole thing.
- **F6 — three of the collected fields are never asked and never shown** (focus areas,
  timeline, known tech). They are submitted with whatever the profile happened to hold,
  so `target_timeline_weeks` silently defaults to **4** for every new learner — a number
  nobody chose, which then feeds the roadmap's target date.

### Cause D — The guard is at the door, not on the room

- **F7 — `onboarding_completed` is enforced only at login.** An authenticated learner who
  abandons onboarding can reach `/dashboard` directly and stay there indefinitely; the
  dashboard layout does not check. The state "account exists, onboarding half-done" is
  reachable and has no defined behaviour.

---

## 5. Rulings — ALL DECIDED (owner, 2026-08-02)

| # | Ruling | Consequence to carry into Phase 2 |
|---|---|---|
| **R1** | **Skip → Dashboard.** And the word changes: *"Skip the intro"* → **"Explore first"** / **"Go to Dashboard"**. | "Skip" implies skipping the whole onboarding by convention, so the label must stop borrowing that meaning for a smaller action. This makes F7's half-done state **supported**, not an error. |
| **R2** | **Per-step save: YES.** Onboarding is a **draft profile**, not a form. | *"If a learner selects a Goal and closes the tab, that was their decision. It should not be lost."* Half a profile becomes a real, first-class state the rest of the product must tolerate. |
| **R3** | **Never celebrate unverified work.** | Allowed: *"Setting things up…"*, *"We couldn't finish your roadmap yet."* Not allowed: *"You're all set"* when no roadmap exists. Same law as C8 and the Journey Authority's `certainty: assumed`. |
| **R4** | **Profile edits goal, track, experience, weekly commitment.** | *"These are onboarding answers, not secrets."* The learner may change them at any time; redoing onboarding stops being the only route. |
| **R5** | **Ask weekly commitment, not weeks.** e.g. 2 / 5 / 10 hrs per week — the roadmap **derives** the timeline. | *"A learner does not estimate weeks."* Removes the silent default-of-4 and replaces a number nobody chose with one they did. |

### The owner's framing, carried into Phase 2 as its premise

> **Onboarding is a conversation with state, not a wizard.**
>
> | Conversation | Transaction |
> |---|---|
> | remembers · resumes · drafts · edits | submit · done |

This is the single sentence Phase 2 has to satisfy. Cause A is not one of four findings —
it is the root, and R2 is its direct answer.

### Original wording of the open questions (before the rulings)

These are product decisions. None can be derived from the code.

**R1 — Should onboarding have a real exit, and what does it mean?**
Options: no exit (current intent — the chrome is deliberately silent); "skip for now" that
lands on the dashboard with onboarding pending; or defer-and-ask-later. This decides
whether F7's half-done state is an error state or a supported one.
*Bearing on it:* the owner's original walkthrough note asked for **Skip → Dashboard, 100%**.

**R2 — Should answers persist per step, or stay a single transaction?**
Per-step persistence fixes F1–F3 but makes "half a profile" a real state the rest of the
product must tolerate — including the Journey Authority, whose `start_track` act assumes a
track exists.

**R3 — Is a failed roadmap generation a blocking error, a visible warning, or silent?**
Today it is silent. The celebration screen currently fires regardless.

**R4 — Which onboarding answers are editable in the profile, and which are re-onboarding
only?** Goal and track shape the roadmap; changing them mid-journey has consequences that
"edit a field" does not convey.

**R5 — Should `target_timeline_weeks` be asked, or dropped?** It is never asked, always
defaults to 4, and drives a visible target date on the roadmap. Asking it re-opens the
three-question rule; dropping it removes a number the product currently displays as if
the learner chose it.

---

## 6. Runtime validation — the audit holds (2026-08-02)

Owner's rule before Phase 2: *"validate that the source audit matches runtime behaviour;
if runtime contradicts the audit, update the discovery first."* Run against build
`e811fef` — `frontend/e2e/onboarding-discovery.spec.ts`, **3/3 confirmed, no
contradictions**.

| Claim | Runtime |
|---|---|
| **F1/F2** a goal chosen before the final button does not persist | ✅ confirmed — profile still has no goal after the learner answers Q1 and leaves |
| **F7** an authenticated, half-onboarded learner sits on `/dashboard` | ✅ confirmed — nothing bounces them back; `onboarding_completed` stays false |
| **F6** `target_timeline_weeks` is submitted as **4** without being asked | ✅ confirmed |
| **F5** the profile surfaces none of goal / learning goal / weekly commitment | ✅ confirmed |

**These checks assert what the product does TODAY.** A pass means *the audit is right*,
not *the behaviour is good* — several assertions describe defects on purpose. When R1–R5
are implemented, **these tests are expected to fail, and that failure is the signal that
Phase 3 worked.** They are discovery instruments, not acceptance; do not "fix" them by
relaxing the assertion.

Discovery and runtime agree. Phase 2 may begin.

---

## 7. What this discovery did NOT do

- No code, no contract, no architecture — Phase 1 is maps and causes only.
- Did not test onboarding in a browser. Every fact above is from source; the *experience*
  of it (F1's real cost, R1's feel) needs a walkthrough, and that belongs with the rulings.
- Did not examine the register/login surfaces beyond their redirects.
- Did not touch, propose touching, or find cause to touch the Journey Authority.
