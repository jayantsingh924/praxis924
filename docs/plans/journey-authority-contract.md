# Journey Authority — contract

**Status:** proposed 2026-08-02, awaiting owner review. **No code written.**
**Origin:** [`journey-consistency-audit-2026-08-01.md`](journey-consistency-audit-2026-08-01.md)
— *"every screen is inventing its own answer."*
**Owner ruling already applied:** the journey is **guided by default, with an escape** —
the next act is primary everywhere, everything else is demoted but reachable, nothing is
hard-locked.

---

## 0. The one job

> **For this learner, right now: what is the ONE thing to do next, and where?**

Nothing else. It does not plan a day, rank a backlog, or teach. If a future need does not
fit that sentence, it is not this component.

---

## D1 — It composes; it never becomes a third model

Two derivations already answer half the question each:

| Source | Question it answers | Granularity |
|---|---|---|
| `learner_state.resume` (ADR 0021) | which lesson | between lessons |
| `lesson_state_service.derive()` (state machine, D2) | which rung | inside a lesson |

The Authority is a **pure function over those two**. It stores nothing, caches nothing, and
holds no fact of its own. The moment it needs a fact neither source has, that fact belongs in
one of them — not here. **A third store of "where the learner is" is the bug this exists to
kill.**

## D2 — Server-side, one implementation

Both inputs are server-derived. A client-side composer would be a third model wearing a
different hat, and would drift the day one screen forgets to call it.

**One function.** It is exposed through **two call shapes**, not two implementations:

- **Global** — "what next, anywhere?" → for the dashboard, `/learn`, the roadmap.
- **Scoped to a lesson** — "what next, from where I am standing?" → for the lesson viewer
  and the practice workspace.

These are two *questions*, not two answers to one question, and they may legitimately differ
(standing on lesson 9 while the journey's next act is lesson 5's quiz). The pinnable
invariant is narrower and exact:

> **When the scope IS the learner's current lesson, global and scoped MUST return the same
> act.** A test pins this. If it ever fails, two composers have grown back.

## D3 — The act vocabulary is closed, and derived from the ladder

Every act is either **"earn the next rung of this lesson"** or **"move to another lesson"**.
Nothing else may be added without amending this contract — an open vocabulary is how the
third model gets in.

| Act | Fires when | Ladder rung it earns |
|---|---|---|
| `read_lesson` | `unread` | → reading |
| `finish_reading` | `reading`, reading act not taken | → (gate input) |
| `take_quiz` | reading finished, gradeable exercises unattempted | → quiz_done |
| `review_answers` | `quiz_done`, wrong > 0, review act not taken | → reviewed |
| `practise` | `reviewed`, not yet `practiced` | → practiced |
| `next_lesson` | this lesson has nothing left to earn | (moves on) |
| `next_path` · `review_due` · `start_track` · `all_caught_up` | today's `resume_reason` values, unchanged | (moves on) |
| `empty_journey` | ready learner whose goal path has no lesson action (`NO_LESSONS_FOR_GOAL`) | → `/goal` |

> **Amended 2026-12-23 (fix-first-learner-onboarding, D3–D5).** `start_track` is emitted
> only while onboarding is not `ready`, and it is the only act that routes to `/onboarding`.
> A ready learner with no lesson to start gets `empty_journey`: the goal page lists what is
> "not on Praxis yet" and offers at least one working next step, never "all caught up".
> With `JOURNEY_GOAL_AUTHORITY` on, the next act comes from the first pending action of the
> active goal's path, and the legacy roadmap is a projection of that path.

**Not acts:** anything to do with mastery (`mastered` is earned from skill evidence, not from
a thing a learner can be told to do — C8), and the coding challenge (see OQ-1).

This table **is** the fix for the dashboard saying *"Continue Reading"* after reading is
done: Resume is not wrong today, it is **mute** — `continue_lesson` is its finest word. The
act tells the surface what is actually pending.

## D4 — "Demoted but reachable" is one rule, not a per-screen judgement

The Authority returns **one primary act**. It does **not** enumerate what else is available —
that would make it a menu generator, and menus are what the screens already have.

> **Each surface compares its own controls to the primary act. The control that matches
> renders primary. Every other control renders quiet — and stays clickable.**

One rule, mechanical, testable by eye. It is what makes the owner's ruling survive the next
feature: a new button either matches the primary act or it is quiet, and nobody has to
remember a hierarchy.

*Concretely:* the lesson page's Next-Lesson card stops being "the primary action of the whole
page bottom" **unconditionally** and becomes primary only when the primary act is
`next_lesson`.

## D5 — One vocabulary, in the voice module

Each act has exactly one canonical label and one register, in `domains/mentor/lib/lucy-voice.ts`. Screens
render `JOURNEY_ACTS[act]` — **no screen writes its own CTA copy.** This is the same rule the
Step-1 walkthrough already forced after finding five vocabularies for one state (W2); the CTA
is where it would grow back.

The *why* is **not** generated here. The Continue card already has a backed `because` from the
Observation Engine (Slice 3A, ADR 0024 D8). The Authority says **what**; the engine says
**why**. Two why-generators would contradict each other, which is this audit in miniature.

## D6 — Every act endpoint returns the new next action

The act endpoints (`open`, `finish-reading`, `quiz-review-complete`, attempt recording)
already return the fresh `LessonState`. Carrying the next act on that payload means **the
surface that performed the act gets its new primary act back in the same response** — no
second round trip, no stale beat between "I did it" and "here's what's next".

This removes most of the audit's Cause B by construction. What remains is *other* surfaces
being stale, which is a separate, smaller fix.

## D7 — Carried on the two existing payloads. No new endpoint.

`LessonState` (scoped) and `Resume` (global) both gain `next_action`. Every consuming surface
already fetches one of them, so this adds **zero** new round trips and no new client service.

The risk this invites — two carriers drifting — is answered by D2's single implementation plus
the agreement test. **Two carriers are safe; two implementations are not.**

## D8 — What it must never do

- Never store a fact. Not the act, not a "skip", not a timestamp. (The 2C ruling stands:
  skipping is a non-event; "unanswered" is already derivable.)
- Never lock anything. Guided is a *hierarchy*, not a gate.
- Never name an act the ladder cannot justify. No evidence ⇒ fall through to the next
  honest act, never invent one (C8).
- Never be consumed to *decide* whether something is reachable — only how loudly it is
  offered.

---

---

# Amendment 1 — owner review, 2026-08-02 (scored 8.5–9/10)

Three additions and one new ruling. All accepted; two carry a consequence the owner should
see before build, flagged here rather than discovered later.

## A1 — The act carries a `reason_code`. Codes, never sentences.

D5 said the Authority does not generate the *why*. That was **under-specified and partly
wrong**: it conflated why-*text* with why-*code*. An act with no reason is undebuggable — six
months from now "why did it say practise?" has no answer.

- **Authority returns:** `reason_code: PRACTICE_NOT_MASTERED` — a closed enum, like the act
  set (D3).
- **Observation Engine renders:** *"HTTP API Design hasn't settled yet."*

The Authority never emits a sentence; the engine never invents an act. Neither can drift into
the other's job.

> ⚠️ **Naming collision to resolve at build time.** `Resume` already exposes `resume_reason`
> (`continue_lesson`, `next_in_path`, …). Shipping `reason_code` beside it creates two reason
> vocabularies on one payload — the exact defect the Step-1 walkthrough found for state names
> (W2, five words for one thing). **Ruling proposed:** `reason_code` becomes the single reason
> vocabulary; `resume_reason` stays for contract compatibility (the payload is frozen
> additive-only) but is **demoted to legacy — no new surface reads it**, and it is deleted in
> the window after slice 2, per Amendment 2's "delete legacy, never fallback" discipline.

## A2 — The act carries a certainty, and it is *rule* certainty

Not model confidence. Values:

| Value | Means |
|---|---|
| `certain` | exactly one act was eligible |
| `competing` | more than one was eligible; precedence chose (e.g. review due *and* a lesson in progress) |
| `assumed` | the act is right but the evidence to confirm it **cannot be obtained** — see A3 |

> ⚠️ **Second naming collision, and a worse one.** `LessonState` already carries
> `confidence` (`provisional` | `high`), which means *mastery evidence strength* — a
> completely different thing. Two fields named `confidence` on payloads consumed by the same
> screen is how this project got five words for one state. **The act's field is named
> `certainty`, and `confidence` keeps its existing meaning.** No exceptions.

A third value beyond these three needs an amendment, for the same reason the act set is
closed.

## A3 — OQ-3 becomes **"evidence decides"** — with the trap it walks into

**Owner ruling accepted, overriding the earlier recommendation.** Forcing a learner who has
already produced sufficient evidence to keep practising is friction, and guided learning is
not repetition.

**But the owner's rule as written cannot be implemented safely:**

```
IF mastery threshold reached → next_lesson
ELSE                        → continue_practice
```

`mastered` is earned from **skill evidence**, and `lesson_state_service` deliberately **caps
untagged lessons at `practiced`** — *"no evidence → no mastery claim (C8); the cap itself
surfaces the tagging gap."* Skill tagging is incomplete across the curriculum today.

> **So on an untagged lesson, evidence can never say "enough" — and the rule loops the learner
> on `continue_practice` forever.** That is the exact friction the ruling exists to prevent,
> inverted.

**The rule needs a third branch, and A2 is what makes it honest:**

```
IF   mastery evidence obtainable AND threshold reached → next_lesson   (certainty: certain)
ELIF mastery evidence NOT obtainable AND practiced     → next_lesson   (certainty: assumed)
ELSE                                                   → continue_practice
```

The middle branch says: *we are moving you on because we cannot measure, not because we
measured.* Without `certainty` that would be a silent lie dressed as a decision — **the
owner's second addition is what makes the third one safe.** It also makes the tagging gap
visible in data instead of hidden in a loop.

## A4 — NEW RULING: the Authority recommends; it never polices navigation

A learner who jumps to another lesson is **not** pulled back. The scoped call answers about
the lesson they are standing in; the global call still names the journey's next act. Nothing
forces, nothing blocks — the divergence is surfaced only as the derived *"you're ahead of your
path"* hint.

This extends D8: D8 said the Authority must never be consulted about *reachability*. A4 adds
that a learner acting against the recommendation is a **normal state, not an error state** —
there is no "off track" flag, no correction prompt, and nothing is recorded about it.

---

## Open questions — owner rulings needed before build

**All four are now RULED (2026-08-02).** Kept here with their reasoning, since the reasoning
is what a future reader needs.

**OQ-1 — Can the coding challenge ever be the primary act?** ✅ **RULED: no.**
Owner: *"Challenge mastery prove karta hai. Mastery earn nahi karata."* — the challenge is
evidence, never a rung. Making optional work primary teaches that rungs are negotiable.

**OQ-2 — In-progress lesson vs a review falling due.** ✅ **RULED: the current lesson wins.**
Owner: interrupted learning destroys retention; the review stays queued.

**OQ-3 — Practise after a perfect quiz.** ✅ **RULED: evidence decides, not "practise always"**
— see Amendment A3 for the third branch this requires.

**OQ-4 — Manual navigation elsewhere.** ✅ **RULED: recommend, never force** — see A4.

<details>
<summary>Original wording of OQ-1 to OQ-3, before the rulings</summary>

**OQ-1 — Can the coding challenge ever be the primary act?**
`challenge_proven` is deliberately a separate marker that never gates mastery (OQ-3, Step 1).
So the challenge is never *required*. Options: (a) never primary, always an offer;
(b) primary once `practised`, as the last beat of a lesson. **Recommendation: (a).** Making
optional work primary teaches learners that the ladder's rungs are negotiable.

**OQ-2 — Mid-lesson learner, a spaced review falls due elsewhere. Which is globally primary?**
Today `review_due` sits *below* `continue_lesson` in Resume's order, so an unfinished lesson
wins. **Recommendation: keep that** — interrupting an in-progress lesson to service a review
queue is the engagement-product reflex, and it fragments the loop the walkthrough just asked
us to make coherent.

**OQ-3 — Perfect quiz, nothing wrong. Is `practise` still primary, or `next_lesson`?**
`reviewed` auto-satisfies when `wrong == 0`, so the learner lands on `reviewed` instantly.
**Recommendation: `practise` stays primary** — the ladder says `practiced` is a real rung and
a clean quiz is not evidence of applied skill. But this is the one place where guided-default
will feel most like friction to a strong learner, so it is a genuine call.

*(Overridden by the owner — see A3. The flagged friction was the right instinct; the fix was
to let evidence decide rather than to pick a fixed answer.)*

</details>

---

## Implementation order — the learning flow

**Ordered so nothing is half-migrated.** The audit's whole finding is that surfaces disagree;
migrating three of six would make the product *more* inconsistent, not less. So the
consumption step is one slice, not five.

| # | Slice | Contents | Why here |
|---|---|---|---|
| **1** | **Authority + vocabulary** (backend only, no UI change) | The single derivation; the closed act table; the closed `reason_code` enum (A1) and `certainty` (A2); `next_action` on `LessonState` and `Resume`; tests pinning rung↔act, the global/scoped agreement invariant, and **A3's untagged-lesson branch — that an untagged lesson terminates at `practiced` with `certainty: assumed` instead of looping forever** | Nothing can consume what does not exist. Shippable and provable on its own, with zero learner-visible risk |
| **2** | **Consumption — ALL six deciders, one slice** | Lesson viewer (delete the unconditional Next card ranking), practice workspace (delete the ternary), `LucyLessonOutro`, dashboard + Continue card, `/learn`, roadmap (demoted + the derived "you're ahead of your path" hint) | A partly-migrated journey is worse than today's. One slice, one demo, one freeze |
| **3** | **Invalidation sweep** (audit Cause B) | The dead `coreReload` hook; refresh-on-return for surfaces that did not perform the act. **Browser-probe first** — the router-cache contribution is unverified | Only meaningful once there is a correct answer to refresh into |
| **4** | **Dashboard IA** (already-planned Step 5) | The "what first?" question becomes answerable rather than a layout exercise | Needs 1–3 to be real first |

**Then, and only then:** onboarding (skip behaviour, profile summary, editing answers) — per
the owner's 2026-08-02 ruling that these are polish, not core-loop repair.

**Verification, per slice:** the learner demo (`frontend/e2e/learner-demo.spec.ts`) records
every run and has already caught three real races in this arc. Slice 2 extends it to assert
the thing this contract exists for: **at every step of one full loop, exactly one control is
primary, and it is the act the Authority named.**

### Version gate before acceptance (owner, 2026-08-02)

Acceptance is an **experiment-validity** problem, not a Docker convenience:

```text
Source code → Docker image → Running container → Acceptance test
```

If step 2 or 3 is stale, the result is not a test of this commit — it is a test of the wrong
artifact. `localhost:8000` returning 200 is a **port-check**; it proves *a* service is up, not
that the *correct build* is up.

**Permanent guard:** `GET /health` exposes `{ version, git_commit }` (commit baked into the
image at build). `frontend/e2e/journey-authority.spec.ts` runs `assertRunningBuild()` in
`beforeAll` and refuses to start if `EXPECTED_GIT_COMMIT` ≠ running `git_commit` (or if the
running commit is `unknown`). Slice 2 is not frozen — and walkthrough results are not
trusted — until that gate passes on a rebuilt stack.

---

## What this contract does not do

- It does not design the copy. That is D5's job at build time, against the frozen Voice Guide.
- It does not touch onboarding, mock interview, or anything outside the loop.
- It does not add a feature. The Foundation's "features BANNED" rule still holds — every act
  in D3 already exists in the product; the Authority only decides which one is loud.
