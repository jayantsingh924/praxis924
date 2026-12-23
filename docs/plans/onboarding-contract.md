# Onboarding — Phase 2 Contract

**Status:** proposed 2026-08-02, awaiting owner review. **No UI proposed. No code written.**
**Inputs:** [`onboarding-discovery-2026-08-02.md`](onboarding-discovery-2026-08-02.md)
(runtime-validated 3/3) + owner rulings R1–R5.
**Constraint carried from the previous arc:** any proposal requiring a Journey Authority
change must stop and justify why its public contract is insufficient. §7 is the one place
this arose, and the answer was *no change needed*.

---

## 1. Single responsibility (freeze this first)

> **Onboarding collects just enough durable learner context for Praxis to create and
> personalise the initial learning journey.**

Owner's line, adopted verbatim. One sharpening, because it decides §4:

**Onboarding does not *do* the personalising.** It collects the context and is not
finished until the journey exists — but the roadmap is built by the Roadmap Service.
Onboarding owns the **outcome**, never the **work**. That distinction is what keeps §2's
ownership clean while §5 still holds onboarding accountable for the promise it makes.

**Not onboarding's job** (owner): celebrating a roadmap · introducing Lucy · motivating ·
showing progress. Each belongs to a flow that comes after.

---

## 2. Ownership — one owner per fact

| Fact | Owner | Notes |
|---|---|---|
| Goal | **Learner Profile** | durable; editable forever (R4) |
| Track (technology) | **Learner Profile** | durable; editable forever (R4) |
| Experience level | **Learner Profile** | durable; editable forever (R4) |
| Weekly commitment | **Learner Profile** | replaces `target_timeline_weeks` (R5) |
| *How far through onboarding* | **Onboarding State** | see §3 — the only genuinely new state |
| Generated roadmap | **Roadmap Service** | onboarding never writes it |
| Estimated completion date | **Roadmap Service** (derived) | derived FROM weekly commitment; never stored as an answer |
| What the learner should do next | **Journey Authority** | onboarding neither derives nor influences it |

**No fact has two owners.** The rule that follows: onboarding **writes** profile facts and
**reads** nothing about progression.

### R5, hardened as the owner recommended

`target_timeline_weeks` is **removed from onboarding entirely** — not re-asked, not
defaulted. A learner does not estimate weeks; they know roughly how much time they have.
Onboarding collects **weekly commitment**; the Roadmap Service **derives** an estimated
completion. This deletes today's silent default-of-4 that drives a visible target date
nobody chose (F6, runtime-confirmed).

> Column-level note for Phase 3, not a design decision: the existing
> `target_timeline_weeks` column has live rows. Removing the question is not the same as
> dropping the column, and the two must not be done in one step.

---

## 3. Durable state — what "half onboarded" actually means

R1 and R2 together make a partial learner a **supported, first-class state** rather than an
error. It therefore needs a name and a shape, or every consumer will invent its own test.

**Onboarding State** is *derived from the profile facts*, not stored as a step number:

| State | Means |
|---|---|
| `not_started` | no onboarding fact recorded |
| `in_progress` | at least one fact recorded, required set incomplete |
| `context_complete` | every required fact recorded |
| `ready` | `context_complete` **and** a roadmap exists |

> **Amended 2026-12-23 (fix-first-learner-onboarding, D5, D9).** With
> `JOURNEY_GOAL_AUTHORITY` on, `ready` means *the facts are complete and an active goal
> exists*, because the goal's path is the journey. The path may be empty; that learner
> gets the honest empty journey, not onboarding again. A saved roadmap still counts only
> for a learner who never had a goal (accounts from before goals). Onboarding never
> builds that roadmap: a track picked during onboarding does not make anyone `ready`.
> The derived name of `context_complete` is `awaiting_roadmap`. Screens already passed
> (Lucy's welcome, the language choice) and the pasted JD/syllabus draft are kept in
> `users.onboarding_progress`, so a returning learner lands on the first unfinished step.

**Derived, never stored** — the same rule the Completion State Machine settled on, and for
the same reason: a stored step number drifts from the facts the moment a learner edits a
field from the profile (R4). Nothing about "which screen were they on" is durable; the
answers are.

**Required set** (proposed, needs the ruling in §8/Q1): goal · track · experience.
Weekly commitment is proposed as **optional** — it changes an estimate, not the journey.

---

## 4. Transaction boundaries

```
answer given ──► persisted immediately ──► next question
```

Never the current shape: *N questions → submit → persist everything*. Runtime confirmed
that a learner who answers the goal question and leaves has told the product something and
the product kept nothing (F1).

Three rules that follow, each preventing a specific failure:

1. **One answer is one write.** Not a batched autosave, not a debounce — the write is the
   act, and it happens when the learner decides.
2. **A failed write must be visible on the question that failed**, not swallowed and
   discovered at the end. Today's single terminal PATCH has exactly one error surface;
   per-answer writes have N, and silence on any of them recreates F1 with extra steps.
3. **Order is not enforced by persistence.** The learner may answer, go back, change an
   answer. Each write is idempotent on that fact. Nothing "locks" once written.

---

## 5. Completion criteria

Owner's rule: **never celebrate unverified work.**

```
context_complete  =  required facts persisted
ready             =  context_complete  AND  roadmap generated
```

- **"You're all set" may only be said at `ready`.**
- At `context_complete` without a roadmap, the honest states are *"Setting things up…"*
  (in flight) and *"We couldn't finish your roadmap yet."* (failed) — with a retry that is
  the learner's, not a silent background one.
- Roadmap generation **stops being fire-and-forget** (F4). Its outcome is observed, and
  onboarding's own state depends on it.

This is the same law as C8 and the Journey Authority's `certainty: assumed`: the product
may not claim a capability it has not confirmed. Where the Authority says *"we are moving
you on because we cannot measure"*, onboarding says *"your profile is saved; your roadmap
is not ready yet."*

---

## 6. UX responsibilities — four questions, four owners

| Surface | The ONLY question it answers |
|---|---|
| **Onboarding** | *Who are you as a learner?* |
| **Journey Authority** | *What should you do next?* |
| **Dashboard** | *What matters today?* |
| **Lucy** | *How can I help?* |

Owner's rule: **never mix these.** The practical test for any future onboarding proposal —
if it answers one of the other three questions, it does not belong in onboarding.

Two consequences worth stating now, because both are tempting:

- Onboarding must not show a "next lesson", a progress bar, or a plan preview. Those
  answer *what next* and *what matters today*.
- Onboarding must not become Lucy's introduction. She is present in it today as a voice;
  that is a rendering choice, not a responsibility.

---

## 7. The one place this touches Journey Authority — and why it needs no change

R1 + R2 create a learner who can reach the dashboard with **no track**. Applying the
standing filter:

> *Is this a Journey Authority bug, or is the consumer failing to consume the contract?*

**The Authority is correct.** For a learner with no activity it returns
`act: start_track` — which is the truth, and exactly the vocabulary for this case.

**The consumer is incomplete.** The dashboard renders
`all_caught_up ? … : current_lesson ? … : null` — and a `start_track` learner has no
`current_lesson`, so they get **`null`**: nothing at all where the primary action belongs.
(Verified in source at `dashboard/page.tsx:306–363`.)

**Resolution: the dashboard gains a rendering for `start_track`. The Authority is not
touched.** No new act, no new reason code, no amendment. This is precisely the discipline
the epic closed on — a consumer gap is fixed in the consumer.

> Phase 3 note: this is *arguably* Dashboard IA work rather than onboarding work. It is
> raised here because R1 is what makes the state reachable, and shipping R1 without it
> would put learners on a blank dashboard.

---

## 8. Open questions for the owner

**Q1 — Is weekly commitment required or optional?** Proposed optional: it changes an
estimate, not the journey. If required, `context_complete` needs four facts and the
three-question rule from the 2026-07-30 architecture pass is broken.

**Q2 — What does "Explore first" (R1) actually do to onboarding state?** Proposed: nothing
— it is navigation, not a decision, and it records no fact. The alternative (a "declined"
marker) makes refusal durable, which conflicts with the standing rule that a non-event is
never recorded.

**Q3 — Does the app ever re-ask?** Today `onboarding_completed` is checked at login only
(F7). With R1 making the half state supported, "never re-ask" and "prompt on next login"
are both defensible, and this decides whether the dashboard's `start_track` rendering is a
gentle invitation or a real interruption.

**Q4 — Does changing goal or track from the profile (R4) regenerate the roadmap?** These
shape the plan. Silent regeneration surprises; no regeneration leaves a plan that
contradicts the stated goal.

---

## 9. What this contract does not do

- No screens, no copy, no component structure. Phase 3.
- Does not specify the migration for `target_timeline_weeks` — only that removing the
  question and dropping the column are separate steps.
- Does not touch, or propose touching, the Journey Authority (§7).
