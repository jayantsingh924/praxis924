# Dogfooding backlog

**This file is the single source of truth for UX observations collected during real usage.
Chat history is not.** The conversation that produced these items is too long to be a
reliable record, and a requirement that lives only in a transcript is a requirement that
gets lost.

## The rule (owner, 2026-08-07)

> Every dogfooding observation must be added to this file. **Before starting any work, read
> this file. After completing work, mark the item Done with the commit hash.** Never rely on
> chat history as the source of truth.

## Core product principle (owner, 2026-08-07)

> **The learner should never have to tell the system what the system can already infer.**

If Mentor OS has enough evidence, it decides. This is the lens for every item below, and it
is why several of them are product decisions rather than polish:

| Instead of | Do this |
|---|---|
| "Finish Reading" button | detect lesson completion from evidence |
| learner manually confirms progress | quiz and challenge prove mastery |
| Lucy forgets where the learner came from | Lucy always preserves learning context |
| bookmarks live only inside a lesson | saved content is available globally |

The owner's framing of the underlying problem: *"The biggest issue isn't UI. It's **flow
continuity**."* Review the journey (Dashboard → Lesson → Lucy → Quiz → Challenge → Dashboard),
do not fix screens independently.

## ENGINEERING PRINCIPLE — Verify before rebuilding (owner, 2026-08-07)

> **1. Verify. 2. Scope. 3. Fix.**
> Not: *1. Assume broken. 2. Rewrite.*

Earned, not theoretical: in this workstream two features were filed as "incomplete" and both
turned out to be **fully built** — Suggest Edit needed zero work, and Discussion needed one
admin view rather than a feature. Rebuilding either would have been days spent re-creating
working code and re-introducing its bugs.

A backlog item describes a **symptom the owner experienced**, never a diagnosis. Read the code
and probe the running system before estimating anything.

## Working agreement — TWO modes, do not mix them

**Mode A — dogfooding polish** (items D1–D4). The learner experience is approved and frozen:
apply observations, do not redesign. No layout, spacing, typography, card, Lucy, colour,
navigation or animation changes beyond what the item names. Reuse existing components.

**Mode B — beta UX arc** (items D5+, opened 2026-08-07 by the owner's real-learner mobile
review). These are explicitly *"product/UX review items, not cosmetic polish"* — several
require changing flows, and some require an ADR or an owner ruling before any code. **Mode B
does not license redesign-at-will:** an item is in scope only when it is picked up by name.

Each item carries the observation (what was noticed while actually using the product), not a
solution. The solution is decided when the item is picked up.

## Status key

`[ ]` open · `[~]` in progress · `[x]` done (commit hash required) · `[-]` dropped (say why)

---

## Open

- [x] **D4 — The lesson header has awkward vertical rhythm; the top of the page feels empty.** — DONE
  **DONE** — owner ruled: attach the badges to the title block, not the toolbar. Measurement
  found the void was ABOVE the group (toolbar y=144 → title y=207, badges floating between at
  32px-above / 8px-below). Final: 16px above badges, 8px to title, chapter rail realigned to
  1px of the title. Two traps recorded in the code: a bare `-mt-3` loses to `space-y-6`'s
  specificity and changes nothing, and the rail's offset is PAIRED with the header margin.
  *Observation:* the stack before the article starts —
  `progress line → Back → toolbar → badges → TITLE` — reads as five separate bands, and the
  spacing between them is uneven. The page's top portion feels empty as a result.
  *Constraint:* this is the same dogfooding mode — spacing and rhythm only, no redesign of
  the toolbar, no removing controls, no new components. Measure before and after.
  *Explicitly NOT part of this:* the chapter rail. [[D1]] is closed.
  *Note:* the beta review below independently reported "large empty space at top" of the
  lesson page. Same observation — it stays D4, do not open a duplicate.

- [ ] **D2 — The right rail should become a learning companion rail, not just chapters.**
  *Observation (owner, 2026-08-07):* with chapters on the right, the left side of a wide
  screen now feels empty. A rail holding only a chapter list does not justify that space.
  *Direction (NOT approved for build — recorded so it is not lost):* Chapters → Lesson
  progress → Notes → Resources, stacked in the one rail.
  *Explicitly deferred by the owner:* "**Lekin abhi nahi.**" The current goal is to polish
  the existing learner page, not to grow it. Do not start this without a fresh instruction.

- [ ] **D3 — Header actions and the chapter rail compete for attention.**
  *Observation (owner, 2026-08-07):* the toolbar row (❤ · 🔖 · Lucy · Notes · Share ·
  Fullscreen) and the right rail are two separate command surfaces on the same screen.
  *Direction (NOT approved for build):* fold Lucy and the lesson actions into the right
  rail's ecosystem, so there is one companion surface instead of two.
  *Explicitly deferred by the owner:* "**Lekin abhi nahi.**" Depends on [[D2]] landing
  first — the rail has to be a companion rail before actions can live in it.

- [ ] **D32 — Content issue reports are invisible unless you already know which lesson to open.**
  *Found by:* admin-console review, 2026-08-08 (code-verified, not observed in use).
  *Observation:* learner-filed issue reports persist correctly and have a working admin panel,
  but the only read route is lesson-scoped — `GET /admin/content/{content_id}/issue-reports`.
  There is no global list, so a report is reachable only by navigating to the lesson that
  already has it. An admin has no way to answer "what did learners flag today?"
  *This is the same defect class as [[D20]]:* real, persisted, learner-visible data with no
  admin surface that shows it. D20 needed one view, not a feature — this is the same size.
  *Constraint:* a plain list with individual evidence — **`Issue Reports — 7 open`**. No
  aggregation, no confidence scoring, no "Content Intelligence" layer (see [[C1]]'s exclusions).
  *NOT scheduled.* Recorded only; the ruled order runs first.

- [ ] **D33 — `learner-demo.spec.ts` never reaches the lesson; it dies on the Lessons library.**
  *Found by:* the [[D22]] verification run, 2026-08-08 (by tooling, not by dogfooding).
  *Observation:* the spec times out at step 3 waiting for **Finish reading**, with the page still
  on the **Lessons library** — it never entered the lesson viewer. Reproduced identically on
  **both** `desktop` and `mobile`, ~4.2 min each. First thing to look at: step 2 closes the
  checkpoint with `getByRole("button", {name: /keep reading|back to the lesson/i}).last()`, and
  `.last()` matching a control that LEAVES the lesson would land exactly here.
  *NOT attributable to [[D22]]:* the failure precedes any D22 code path, and the D22 diff touches
  no lesson-viewer, checkpoint-overlay or focus-layer file.
  *Why it matters:* the walkthrough that documents the whole learner journey is red, and D22's
  update to its section 4b is therefore **unverified**.
  *Caveat:* the machine was memory-starved throughout (~0.3–0.9 GB available). A slow-environment
  timeout is not ruled out — re-run on a healthy machine before digging.

---

## CARRY-OVER & OWNERSHIP (owner, 2026-08-08) — read before picking up WS2

**D11 — unverified carry-over.** Implemented (`2c1e9b7`), held, never validly tested. When
port 3000 is free: run the runtime sanity check (CLAUDE.md), then the four scenarios,
**without touching the existing D11 code**. It is not known to be wrong.

**WS2 / D22 — owned by the OTHER SESSION, already built (`db744dc`).** Do NOT rebuild it.
Owner's sequence:

> D22 (already built) → **verify** → then evidence-first check D23–D25 against the existing
> architecture and contracts → implement **only genuine gaps**.

Duplicating D22 would cost merge conflicts, competing UX decisions, and two answers to one
question — the exact failure A1/A2 exist to prevent, applied to people rather than code.

**The most valuable output of 2026-08-08 was not code.** It was the rule that a runtime must
be validated before UI behaviour counts as evidence — earned by two confident root-cause
reports that both turned out to be artefacts of the test harness.

# Beta UX review — real learner testing on mobile (owner, 2026-08-07)

Collected by the owner using the app *as a learner, not as a developer*. Grouped by surface.
Numbering is permanent; items are referenced from commit messages.

**⚠️ = collides with an existing frozen decision. Needs an owner ruling BEFORE code.**
Flagging these is not a refusal — a frozen contract is changed by a new ruling, never quietly
by a UX task.

## Architecture principles — A1–A5

**Canonical home: [`architecture/architecture-principles.md`](architecture/architecture-principles.md).**
They are foundational rules, not backlog notes; this file references them and must never
become their home. In one line each:

| | |
|---|---|
| **A1** | One Authority, Many Consumers — truth is derived in one place; everything else renders |
| **A2** | One Fact, One Home — no duplicate facts on screen |
| **A3** | The canonical learner journey belongs to Journey Authority — no screen invents a step |
| **A4** | Design tokens express meaning, not appearance — `Lucy md` means a role, not 96px |
| **A5** | Content Integrity First — what a lesson says is what the learner sees; styling never drops, cuts or repeats it |

**Check A2's table before building any new feature.** Lesson-flow rules R8/R9 live in the same
document.

## 🔒 WS1 (Lesson Experience) — ACCEPTED · DEPLOYED · VERIFIED · FROZEN

**Deployed `b0cf59c`, 2026-08-08.** CI green (backend · frontend · images), Deploy success.

**Freeze rule:** further changes require a **verified bug, an accessibility issue, a
regression, or an explicit product-direction change.** No more polish loops.

### What shipped
| Item | |
|---|---|
| R8 | already implemented; presentation fixed ("I've Finished Reading" + handoff line) |
| R9 / D18 | `take_checkpoint` act; checkpoint mandatory to ATTEMPT, never to pass |
| D4 | lesson header void closed; chapter rail realigned |
| D15 | Lucy card density reduced, semantic role preserved ([[A4]]) |
| D31 | answered Quick Checks no longer repeated in Practice |
| D20 | admin discussion INBOX beside the moderation queue |
| D19 · D21 | closed by verification — already built |
| D16 | reclassified → Curriculum Generator arc |

### Production verification (2026-08-08)
✅ site 200 · robots `Allow: /` · API 200
✅ R8 handoff copy present in the served bundle
✅ D20 `/admin/discussions/recent` live and guarded (401 unauthenticated)
✅ D4 header renders as one descent (toolbar → badges → title), confirmed visually
✅ D1 rail **1px** off the title, 272px wide — identical to local
✅ no raw ```` ```visual: ```` fence leaked · 0 page errors · no mobile overflow at 390px

**Verified on LOCAL only, not production — auth-gated, and no account was created on prod:**
R9 checkpoint routing, D15 card, D31 practice filter, the dashboard pass. All were measured
against the identical build locally; the production check confirms that build is what shipped.

---

## 🔒 DASHBOARD — ACCEPTED · DEPLOYED · FROZEN (owner sign-off, 2026-08-07)

**Status: ACCEPTED · Production: DEPLOYED (`4fe41ce`) · Verification: SUFFICIENT · Freeze: APPROVED.**

**LOCKED DECISIONS — do not re-open these in discussion** unless a fundamental product
direction changes:

1. Lucy-first hierarchy
2. Compact resume card
3. Journey-facts fallback
4. No inferred encouragement
5. Greeting ≠ Mentor Notes (separate registers)
6. Single-home information architecture (A2)
7. Journey Authority owns journey state (A1)
8. Consumers never derive

**The dashboard now gets BUG FIXES ONLY.** Owner's reasoning, worth keeping because it is a
failure mode and not just a preference:

> *"Maine projects me dekha hai ki successful screens ko log unnecessary polish karte rehte
> hain."* New features or visual experiments enter the dashboard only with a clear product
> justification — not because someone had an idea while looking at it.



The Dashboard UX workstream is **CLOSED and approved for ship**. Hierarchy, resume card,
progress interpretation, journey-facts fallback, register separation, no-flattery and the
single-home IA are all done and owner-approved. *"Dashboard ab kaafi mature state me lag raha
hai, isliye usse dubara churn karne ki zarurat nahi dikhti."*

**Do not churn the dashboard again** without a fresh owner instruction. New dashboard
observations get filed here as items — they do not become work.

### Workstream priorities (owner, 2026-08-07 — final order)

**WS1 — Lesson Experience (HIGHEST)**
[[D17]] Finish Reading · evidence-based completion · [[D15]] Lucy lesson card · [[D4]] reduce
whitespace · [[D16]] Summary redesign · [[D21]] Suggest Edit · [[D20]] Discussion ·
[[D19]] lesson navigation · [[D31]] Quick Check repeated in practice *(unruled — 3 options)*

> ✅ **SETTLED by R8 (owner, 2026-08-07) — this is the canonical WS1 interpretation.**
> "Finish Reading" is **not removed**. Reading stays a learner declaration because scroll is
> not evidence of reading. What changes: that declaration no longer marks the lesson complete.
> **Lesson completion becomes evidence-based** through the flow that follows it:
> `Lesson → Finish Reading (self-declared) → Quick Check (mandatory) → Quiz → Exercise →
> Challenge (optional/path-dependent) → Lesson Completed (system-determined)`.

**WS2 — Quiz Experience**
[[D22]] one question per screen · [[D23]] learn-after-wrong-answer · [[D24]] Lucy during quiz ·
better mobile interaction · quiz-driven progression *(bounded by R2: the challenge never gates)*

**WS3 — Lucy Experience**
context preservation · [[D10]] return navigation ✅ **shipped** (`b54f8b7` + `c0c34cd`) ·
[[D13]] multimodal *(deferred to a future ADR by R3)* · conversational continuity ([[D14]])

*Note: D20/D21 moved from Sprint 4 into WS1 by this ordering. Both are already fully built —
see their evidence notes; D21 is likely zero work.*

---

## 📋 CANDIDATE WORKSTREAMS — recorded, NOT scheduled

A candidate is an idea that survived review but has **not** entered the ruled order. Recording
it here is the opposite of starting it. Nothing in this section is licensed for code.

*(Restored 2026-08-08 at the owner's instruction after an external edit removed it —
`project-plan.md` §5.16 and §6 point here, so its absence left the docs internally
inconsistent. Content is unchanged; nothing has been rescheduled.)*

> **Why this section exists (owner, 2026-08-08):** *"The fact that we now see a compelling
> Admin Mentor OS surface doesn't mean it is the next thing to build. It means we've discovered
> a good candidate for the next planning boundary."* An admin-console review proposed opening a
> fourth workstream ahead of the ruled WS2/WS3. The owner declined it as silent scope expansion
> and ruled: **record the shape, continue WS2 → WS3.**

### C1 — Mentor OS Admin Observability *(candidate · post-WS3 · needs R10 first)*

**Goal:** an auditable admin view of Mentor OS **decisions**, without exposing learner-private
conversation content.

**First surface is a decision/evidence inspector, NOT a KPI dashboard.** The shape that makes
[ADR 0026](decisions/0026-engine-decides-evidence-proves-lucy-speaks.md) visible and testable:

```
Evidence  →  Engine decision  →  Lucy output
```

not `AI → mysterious recommendation`. Concretely: the signal, the diagnosis, the evidence list
that produced it, the named engine decision, the assertion it licenses (or refuses), and what
Lucy actually said as a result.

**Explicitly EXCLUDED from the first surface** — each of these was proposed and declined:
| Excluded | Why |
|---|---|
| aggregation / "8 learners reported this" | correct at 800 learners, invented confidence at current volume |
| confidence scoring on signals | same — a badge computed from n=1 is a fabricated number |
| admin nav restructure ("Learning Operations Console") | A2 IA change; surfaces earn a nav slot, they don't get one first |
| generic KPI/overview dashboard | decoration relative to the evidence trail |
| arbitrary access to learner conversation | see R10 |

**Prerequisite: R10 must be ruled before ANY code.** Not a missing-backend blocker — a
data-governance blocker.

### R10 — PENDING OWNER RULING · what learner-derived data may Admin Mentor OS consume?

**Status: UNRULED. C1 cannot start until this is answered.** Recorded now so the question
outlives the conversation that raised it.

`recent_mistakes`, diagnoses, mastery state and learner events are **not** equivalent to public
content. The ruling must answer, explicitly:

1. Which Mentor OS data is admin-visible?
2. What stays learner-private?
3. May an admin see **raw learner text** (answers, chat, notes)?
4. May an admin see **derived signals** (mastery, diagnosis, readiness)?
5. May an admin see the **evidence** behind a decision?
6. What is retained, and for how long?
7. Does the surface respect Lucy's export/delete boundary?

**Why (7) is load-bearing:** Lucy deliberately has **no LangGraph checkpointer** so learner
conversation content cannot live outside `export_lucy_data` / `delete_lucy_data`. An admin
screen reading `recent_mistakes` becomes a **new consumer of learner data** and would re-open
exactly the GDPR hole that decision closed. See the engine tutor's `run_turn` and CLAUDE.md.

### Verified state behind C1 (2026-08-08) — do not re-derive this

The same review filed Discussions and feedback-persistence as missing. Both claims were false.
Reading the code first is what kept this from becoming a rebuild:

| Claimed missing | Actual |
|---|---|
| Discussions "UI hai, functionality nahi" | ✅ complete — `DiscussionComment` + `DiscussionReport`, learner UI, and **both** admin tabs (queue + inbox). Inbox shipped as [[D20]] in `b0cf59c`, verified on prod. **0 work.** |
| lesson feedback not persisted | ✅ persisted — `ContentIssueReport` with reason / note / section anchor / `open→resolved→dismissed`, admin endpoints + `IssueReportsPanel`. Gap is surfacing only → [[D32]] |
| Suggest Edit incomplete | ✅ complete — [[D21]], verified end-to-end |
| Mentor OS has no admin visibility | ✅ **true.** `api/v1/mentor.py` has zero admin routes; every endpoint is learner-scoped. This is the one real gap, and it is C1. |
| 👍/👎 lesson quality rating | ❌ genuinely absent. Likes/bookmarks are **saves, not quality signals.** A separate product decision — do not assume it exists, do not add it as a side effect of C1. |
| cross-channel inbox (issue reports + contributions + comments) | ❌ absent — three channels, three inboxes. Candidate only; not part of C1's first surface. |

## OWNER RULINGS — round 2 (2026-08-07, after the dashboard pass)

**R5 — Mentor Notes may speak from VERIFIED JOURNEY FACTS when skill evidence is absent.**
> Allowed: lessons completed · streak · current lesson · remaining lessons · XP · level
> Forbidden: strengths · weaknesses · mastery · patterns · confidence · skill judgments
>
> *"It must never infer skill or mastery."*

Not an ADR 0026 violation: a count the learner can verify on the same screen is an
observation, not an inference. **Shipped `6f8bb3f`** — `domains/learning/lib/journey-facts.ts`, with the
forbidden vocabulary as data + a guard the render filters through.

**R6 — Greeting and Mentor Notes are NOT merged. ADR 0026 stands.** Differentiate them
visually instead: *greeting = emotional presence · Mentor Notes = factual learning state*.
**Shipped `6f8bb3f`** — the greeting keeps Lucy's face and voice; Mentor Notes lost the face
and became a quiet mono-labelled ledger.

**R7 — "building consistency" stays out.** *"Mentor Notes should never encourage beyond what
evidence proves."* A 1-day or accidental streak would make it flattery — the Discovery-session
rule was **never overstate**.

## OWNER RULINGS (2026-08-07) — after the evidence report. All ⚠️ items are now settled.

**R1 — C5 STANDS. Reading is self-declared; understanding is evidenced.**
> "Reading itself is **self-declared**. Understanding is **evidence-based**."
> Scroll ≠ reading · Time ≠ reading · Visibility ≠ reading.
> Quiz · Exercise · Checkpoint **are** evidence of understanding.
>
> **Do NOT introduce reading telemetry or inferred reading completion.**

This resolves the apparent clash between the core principle and C5: the principle applies to
*understanding*, not to the reading act. "Finish Reading" stays a declaration; what it must not
be is the final word on whether the learner understood. The shape:
`✓ I have finished reading → OK, now let's verify understanding → Quick Check → Quiz → Exercise
→ Challenge (optional)`.

**R9 — QUICK CHECK IS MANDATORY TO ATTEMPT, NOT TO PASS (owner, 2026-08-07).**
> * Quick Check is **mandatory to attempt** before the Quiz.
> * **Passing it is NOT required.**
> * The **Quiz remains the evidence gate** for lesson completion.
>
> *"Quick Check ka objective: reflection. Not gating mastery. Mastery quiz se prove hogi."*

Must attempt · need not score. A learner who gets it wrong is never blocked — that would turn
a confidence check into an exam, which is what the Quiz is for. **This is the ONLY remaining
architectural item in WS1**; it introduces a blocking gate the state machine has no concept of,
so it needs an amendment when picked up.

**R8 — CLOSED (owner, 2026-08-07): already implemented correctly.** Verified live; nothing to
build. The residual work was presentation only, and shipped: the button now reads "I've
Finished Reading" with a handoff line naming the quiz as what completes the lesson.

**R8 — THE CANONICAL RULE (owner, 2026-08-07), resolving the "Remove Finish Reading" wording:**

> **The learner declares that they have finished reading.
> The platform determines whether the lesson has been completed.**

Two different concepts, and conflating them is what made the wording look contradictory:

| | Who decides | Why |
|---|---|---|
| **Reading completion** | the LEARNER, by declaration | scroll ≠ reading; we never pretend otherwise (R1) |
| **Lesson completion** | the PLATFORM, from evidence | Quick Check → Quiz → Exercise → Challenge (optional) |

**"Finish Reading" is NOT removed.** What changes is that the declaration no longer *marks the
lesson complete* — it hands off to the verification flow. Owner: *"The mistake meri wording me
thi jab maine 'Remove Finish Reading' likh diya tha."*

**R2 — OQ-3 UNCHANGED. The challenge stays optional and never gates.**
> `Lesson Complete → Mastered → Challenge Proven (optional)`.
> The challenge does not gate lesson completion or mastery; it continues to set the separate
> `challenge_proven` marker.

**R3 — D13 RE-SCOPED to pasted code.** The immediate requirement is excellent pasted-code
support — formatting, syntax highlighting, large code blocks. *"90% learner ye karega: Lucy, ye
code dekhna… / Exception aa rahi hai…"*. Full image/multimodal support is **deferred to a future
ADR**. This is Option D from the assessment: zero architectural cost, no failover risk.

**R4 — Do not amend any ADR unless explicitly instructed.** Evidence-first stays the philosophy.

### Ruled implementation order

| Sprint | Items | Why |
|---|---|---|
| 1 | **D10**, **D11** | make Lucy immediately feel smarter |
| 2 | **D19** | reading flow matters more than dashboard polish |
| 3 | **D9**, **D7** | dashboard polish |
| 4 | **D20** | admin-only, not learner-facing |

### Owner's D-UX numbering → backlog IDs (2026-08-07)

The owner filed a second dashboard pass using its own numbering. Same items, mapped here so
neither list drifts. **None of these are done.**

| Owner | Backlog | Status |
|---|---|---|
| D-UX-01 stale Lucy | [[D5]] | 🔴 blocked on content tagging (ruled: don't touch Lucy) |
| D-UX-02 Lucy is the hero, resume card down | [[D6]] | open |
| D-UX-03 resume card too large | [[D7]] | open · Sprint 3 |
| D-UX-04 Lucy-first hierarchy | [[D6]] | open (same item as D-UX-02) |
| D-UX-05 merge greeting + Mentor Notes | [[D8]] | open · ⚠️ ADR 0026 registers |
| D-UX-06 dashboard information flow | [[D6]] | open (same item) |
| D-UX-07 progress needs interpretation | [[D9]] | open · Sprint 3 |

Owner's intent: *"Kal Claude ke saath ek hi pass me fix karna better rahega instead of
chhote-chhote changes."* → **do D6+D7+D9 as ONE dashboard pass**, not three commits.

Owner's standing instruction: *"tum normal learner ki tarah app use karte raho"* — keep using
the app as a learner and file anything awkward, repetitive, or unnatural. Real usage beats
design review.

**D5 precondition:** *"Before implementing D5, first tag the GenAI lessons with the appropriate
skill metadata. **Do not modify Lucy to compensate for missing evidence.**"*

## 0. Found while dogfooding the fixes themselves

- [x] **D30 — Returning from Lucy sent an in-lesson Quick Check to the practice page.**
  *Observation (owner, 2026-08-07, real use):* opened Lucy from the lesson's quiz checkpoint;
  [[D10]]'s return button landed on `/practice`. Expected: back to the lesson, at the same
  popup.
  *Root cause — my bug in D10:* `ExerciseItem` renders in TWO hosts (the lesson's checkpoint
  overlay and the practice workspace) and I hard-coded `from=practice` inside the shared
  component. A shared component does not know where it is; its host does.
  *Fix:* host passes `askLucyReturn`; the checkpoint sends `&from=lesson&checkpoint=<n>`; the
  link reads **"Back to the question"** and reopens that exact overlay.
  *Commit:* `c0c34cd` — verified on the rebuilt Docker image (overlay reopens, URL cleaned,
  0 page errors).

- [ ] **D31 — The in-lesson Quick Check questions appear AGAIN in the practice workspace.**
  *Observation (owner, 2026-08-07):* *"jo quiz hum lession me kar lete hai use practice me
  dikhana hi nahi chahiye"* — a question already answered at the lesson checkpoint should not
  reappear as new work in practice.
  **EVIDENCE — this is deliberate today, not an oversight.** `lessons/[lessonId]/page.tsx:376`
  takes the first 2 MCQs as checkpoints, and its own comment states the intent:
  *"the same question later in /practice is a revisit, and attempts are attempts."*
  **Why this needs an owner decision, not a quick fix:** the quiz gate in the ratified state
  machine is *"every gradeable exercise has ≥1 attempt"* (`lesson_state_service.py:132`).
  Checkpoint answers already satisfy part of that gate. Hiding those two in practice is a
  presentation change and safe; but if the intent is "they should not count twice", that
  touches the gate itself — a contract change.
  *Options to put to the owner:* (a) hide already-answered checkpoint questions in practice;
  (b) show them, marked "already answered at the checkpoint"; (c) leave as-is (revisit is
  intentional practice).
  **Owner's recommendation (2026-08-07):** *option (a)* — **hide already-completed Quick Checks
  in Practice.** Reasoning worth keeping, because it is a purpose distinction, not a preference:
  > Quick Check asks *"did you understand before moving forward?"*
  > Practice asks *"reinforce what you know."*
  > They are not the same, so repeating the checkpoint verbatim is friction, not practice.

  ⚠️ **ONE THING TO CONFIRM BEFORE CODE — "hide" means display only, right?**
  - **Display-only** (safe, ~small): the two checkpoint questions stop appearing in the practice
    list. The quiz gate is untouched — those answers still count as attempts, exactly as today.
  - **Also stop counting** (contract change): the ratified gate is *"every gradeable exercise has
    ≥1 attempt"* (`lesson_state_service.py:132`), and checkpoint answers already satisfy part of
    it. Changing that touches the state machine and needs an ADR amendment.

  The owner's stated reasoning is about what the learner *sees*, so display-only is the reading
  I would implement — but it is one word of confirmation, and getting it wrong means either a
  silent contract change or a wasted implementation.

## 1. Dashboard

- [ ] **D5 — Lucy's state is stale; she is still showing the onboarding message.**
  *Observation:* after completing three lessons Lucy said the same thing as on day one.
  *Direction:* Lucy evolves on evidence — lessons completed, streak, current topic, "building
  consistency". *"Lucy should never feel static."*
  **EVIDENCE (2026-08-07) — this is a DATA gap, not a UI bug. BLOCKED on content tagging.**
  `mentor_delivery.py:426` returns the warming-up greeting when the skill plan is empty, and the
  skill plan is empty because the lessons carry no skill tags. Measured: **7 of 21** published
  lessons tagged; **0 of the 6 GenAI F1 lessons**. Lucy is not static — she has no evidence to
  speak from.
  **CONFIRMED with the exact string (2026-08-07):** the message the owner saw —
  *"I can already see your progress. I'll start pointing out patterns as I gather more evidence
  for each skill."* — is `MENTOR_NOTES.emptyActive` (`lucy-voice.ts:335`). That string's own
  comment already names the cause: *"Mentor Notes derives from SKILL-ATTRIBUTED evidence, and
  most curriculum exercises aren't skill-tagged yet (the Skill Tagging Expansion gap)."*
  It is also ALREADY the improved copy from an owner ruling on 2026-08-05 (it used to say "No
  evidence yet" next to visible progress). So the card is not failing to update — it is
  correctly reporting "not enough evidence for insights", and there is none to have.
  **Owner ruling:** tag the curriculum first. *"Don't touch Lucy."* Modifying Lucy to sound
  livelier without evidence is exactly what ADR 0026 (engine decides, evidence proves, Lucy
  speaks) forbids.

- [x] **D6 — Dashboard hierarchy is wrong; Lucy should be first.** — DONE `121dbad`
  *Observed order:* Where you left off → Today's Mission → Lucy → Mentor Notes → Progress →
  Recent Activity.
  *Wanted:* Lucy Hero → Today's Mission → Continue Learning → Progress → Recent Activity.
  *Shipped exactly that.* Contract-clean: ADR 0031 says the Dashboard answers "what deserves my
  attention today", Lucy gains no CTA, so Today's Journey stays the sole primary action.
  Measured: Lucy y=141, Journey y=493.
  *Consistent with* the Sprint 2 ruling "mentor above stats" — this extends it, not reverses it.

- [x] **D7 — The "Where you left off" card is too large for what it does.** — DONE `121dbad`
  *Direction:* compact resume card. It should not own that much vertical space.
  *Shipped:* breadcrumb path, where-line and because-line removed — kicker, title, button
  remain. Measured 98px (was ~140+).

- [ ] **D8 — Mentor Notes is redundant next to Lucy's greeting.**
  *Direction:* consider merging greeting + notes into one intelligent card.
  *⚠️ Check first:* ADR 0026 defines these as distinct registers. Merging them may be a
  register change, not a layout change.

- [x] **D9 — The Progress card shows numbers with no interpretation.** — DONE `121dbad`
  *Observation:* "3/9 · Level 3 · 800 XP" means nothing to a learner.
  *Wanted:* "One-third complete · 6 lessons remaining · building consistency."
  *Shipped:* `domains/learning/lib/progress-meaning.ts` → **"One-third of Python Basics complete — 6 lessons
  remaining."** Restates only what the tiles show, so it cannot contradict them. Plain
  fractions only on exact multiples; otherwise a percentage. **"building consistency" was
  deliberately NOT included** — a streak claim is encouragement, not a restatement, and on a
  1-day streak it reads as flattery. Say the word if you want it anyway.

## 2. Lucy chat

- [ ] **D10 — Lucy has no way back to where the learner came from.** ⭐ *owner: "Biggest issue."*
  *Observation:* Lucy opens from dashboard, lesson, quiz, review and mission — and once inside
  there is no return path. *Wanted:* "Return to Lesson / Quiz / Dashboard", preserving the
  originating context.
  **EVIDENCE (2026-08-07):** grep for `from=` / `returnTo=` / `return_to=` / `backTo=` across
  `frontend/src` returned **zero occurrences**. Context flowed INTO Lucy from every entry point
  (`?lesson_id=`, `&exercise_attempt_id=`) and nothing carried the learner back.
  **DONE — `b54f8b7`.** `domains/mentor/lib/lucy-return.ts` (pure resolver, closed `lesson|practice`
  vocabulary), origin captured before `router.replace` strips the query, control rendered in the
  existing grounding banner, four entry points updated.
  *Design note worth keeping:* the label is honest about its source. "Return to lesson" is only
  said when a caller told us the origin; after a refresh the session's own lesson gets "Open this
  lesson", which claims nothing about history — the same discipline as R1's ban on inferring that
  someone read a page.
  *Verified on the running app as a logged-in learner:* from=lesson → link + click lands on the
  lesson · from=practice → "Return to practice" · no origin → "Open this lesson" and ZERO false
  "Return to" links · 375px → link fully visible, no overflow · 0 page errors.

- [x] **D11 — Lucy does not continue from the lesson the learner is in.** — ✅ **DONE + VERIFIED** `2c1e9b7`
  **Implemented `2c1e9b7` · HELD, NOT SHIPPED · neither proven nor disproven (owner, 2026-08-08).**
  Three test attempts, three INVALID environments — every conclusion drawn from them was
  withdrawn:
  | # | Environment | Why the result was worthless |
  |---|---|---|
  | 1–2 | `localhost:3000` | another worktree's `next dev` owned the port; stale build |
  | 3 | `127.0.0.1:3100` (isolated container) | **CORS** — backend allows only `:3000`, so every XHR failed and the UI correctly rendered its fallback |
  Two false root causes came out of this ("wrong execution path", then "lesson-entry flow never
  creates a session"). Both were artefacts of the harness. **Do not re-open or patch D11 on the
  strength of either.**
  **VERIFIED 2026-08-08 on a validated runtime** (isolated frontend :3100 + isolated backend
  :8001 with matching CORS — built because :3000 was held by another session; sanity check
  passed on BOTH axes before testing):
  | Scenario | Result |
  |---|---|
  | From lesson A | ✅ "Explain **Path Parameters** in simple terms." |
  | Refresh | ✅ generic — never the wrong lesson |
  | Standalone `/chat` | ✅ names the RESTORED session's own lesson |
  | Lesson A → B | ✅ switches to B, never stuck on A |
  0 page errors. The implementation was correct all along; all three earlier "failures" were
  environment artefacts.
  *One deviation from the written expectation, and it is the better behaviour:* standalone
  `/chat` restores the last session, and if that session is lesson-scoped the starters name
  THAT lesson. It is grounded in it, so naming it is honest — generic there would understate
  what Lucy knows.
  *Observation:* she already knows the lesson; opening chat should continue it, not ask
  generic questions.
  **EVIDENCE (2026-08-07) — the grounding WORKS; the STARTERS are generic.**
  `lucy_service.resolve_current_lesson_id():222` infers the lesson, explicit `?lesson_id=` wins
  (`:400`), sections are folded into the system prompt, and `chat/page.tsx:558` already renders
  *"Grounded in this lesson — Lucy already knows what you're studying."* But the empty state then
  shows the fixed `LUCY_CHAT.starters` (`lucy-voice.ts:745`): "I'm stuck." / "Test me on today's
  lesson." The banner claims she knows the lesson; the buttons ask the learner to construct a
  prompt anyway. **Scope: copy + 2–3 lesson-derived starters. Not a feature.**

- [ ] **D12 — The chat input and Send button heights do not match.** (The only pure polish
  item in this batch.)

- [ ] **D13 — Lucy should become multimodal (screenshots, pasted code, images, files).**
  **RE-SCOPED by owner ruling R3 — immediate need is PASTED CODE, not images.** Syntax
  highlighting, large code blocks, proper formatting. Images deferred to a future ADR.
  **EVIDENCE:** `_chat(messages)` takes `content` as a plain `str` and the Gemini adapter
  hard-codes `types.Part.from_text(...)` (`llm_service.py:554`) — an image cannot travel through
  the signature at all. Of the production chain (Groq → NVIDIA → Gemini → HF) only Gemini's
  configured model is natively multimodal, so an image turn would either lose failover or be
  silently dropped. The re-scope costs nothing architecturally.

- [ ] **D14 — Lucy ends the conversation instead of continuing the learning.**
  *Observation:* saying "Thanks" ended it. *Wanted:* "Want one quick practice question?",
  "Ready to continue the lesson?", "Need another example?"

## 3. Lesson page

- [x] **D15 — The Lucy card on the lesson page needs to be concise.** — DONE `74b9371`
  *Observation:* floating Lucy image + too much text + oversized card.
  **FOUND on the second pass:** it is `LucyLessonIntro` (not the header entry point) — 88px
  Lucy + name + mission tag + three text lines in a gradient card.
  **Owner ruling — Option 1, text only.** Her size is a SEMANTIC ROLE ([[A4]]); shrinking her
  would let every screen invent a size and erode the Presence Constitution. Rejected: a new
  size role, and dropping an evidence register.
  *Shipped:* `size={88}` → `size="md"` (the raw value was the drift the vocabulary exists to
  prevent), tighter padding/gaps, and the literal word "Lucy" removed — her face is the
  identity, so the label restated the portrait. All three evidence registers kept.

- [-] **D16 — The Summary section reads like a second lesson.** — **MOVED OUT OF WS1**
  *Wanted:* a quick revision, not a re-teach.
  **RECLASSIFIED to the Curriculum Generator arc (owner, 2026-08-07).** Measured across every
  lesson in the database: summary averages **1219 chars** (max 2962) — the shortest of the four
  sections and still far too long to read as revision. **The renderer is not the problem**; the
  generator prompt is. Fixing it in the frontend would have produced truncation or collapse
  panels over content that is wrong at the source.
  *New generator rule (owner):* 4–6 bullets · 150–300 words max · revision-focused · no new
  teaching · no long paragraphs. Published lessons are NOT overwritten — future generations use
  the new format; migrating existing lessons is a separate decision.

- [ ] **D17 — "Finish Reading" asks the learner to confirm what the system can infer.** ⭐
  *Observation:* *"What happens if I never press it?"* / *"I can simply lie."*
  *Wanted:* completion determined from evidence — reading progress, quick check, quiz, challenge.
  **RULED (R1) — C5 STANDS. Reading stays self-declared; do NOT infer it.**
  **EVIDENCE:** `lesson_state_service.py` header: *"No reading-time or scroll telemetry, ever
  (C5)"*, and at `:113` *"PURE ACT: reading is only ever TOLD, never inferred (C5/D4)."* A prior
  inference bug already "claimed a learner finished reading a lesson they never said they read"
  (walkthrough D, 2026-07-31).
  **VERIFIED 2026-08-07 — R8 IS ALREADY THE SHIPPED ARCHITECTURE. Nothing to build here.**
  Proven on a clean lesson with 10 gradeable exercises, live stack:
  ```
  open           -> state: reading
  Finish Reading -> state: reading        <- the declaration does NOT complete the lesson
                    next_action: take_quiz
  ```
  Both halves of R8 already hold: `finishReading` writes only `reading_finished_at` (a pure
  act — the button's own copy says *"You tell me when the read-through is done — I never track
  it"*), and completion is derived: `lessonCompleted = stateAtLeast(state, "quiz_done")`, where
  `quiz_done` requires every gradeable exercise to have ≥1 attempt. The button even disappears
  once the quiz gate is earned.
  *One documented exception, deliberate:* a lesson with NO gradeable exercises completes on the
  declaration alone — there is no other evidence to have, and the alternative ("an empty quiz
  auto-completes lessons nobody read") is worse.
  **The ONLY unbuilt piece of the owner's R8 flow is the MANDATORY Quick Check — see [[D18]].**

- [x] **D18 — Quick Check is skippable, so learners skip it.** — DONE `6e4a8b5` (R9)
  *Wanted:* a mandatory checkpoint before continuing.
  **STATUS after R1:** compatible in principle — nothing in the contract says Quick Check must
  stay skippable — but "mandatory" introduces a blocking gate the state machine has no concept
  of, so it still needs an amendment when picked up. Not in the ruled sprint order yet.

- [ ] **D19 — Previous/Next lesson cards sit at the end of the lesson content.**
  *Observation:* progression is offered before anything has been proven.
  *Wanted:* progression after quiz/challenge.
  **VERIFIED ALREADY BUILT (2026-08-07) — no work needed.** The nav already sits BELOW the
  practice callout, and "Next" is primary only when Journey Authority says `next_lesson`. The
  code documents the very fix this item asked for:
  > *"It used to be 'the primary action of the whole page bottom' unconditionally, which is the
  > single line the walkthrough's biggest finding traces to: a learner who had just finished
  > reading was pulled past the quiz by the loudest thing on the page."*
  **CLOSED by owner ruling 2026-08-07.** Third feature saved from rebuilding by verify-first.

- [x] **D20 — Discussion is incomplete: posts do not reach an admin.** — DONE `5e6ea65`
  *Owner's instruction: finish it or hide it.*
  **EVIDENCE (2026-08-07) — NOT incomplete. Fully built, but admin-invisible by design.**
  Backend: `engagement.py:173` post · `:204` list · `:209` report; `admin.py:1914` reports +
  hide/unhide/delete. Admin UI: `app/admin/discussions/page.tsx` EXISTS. It is a **moderation
  queue, not an inbox** — its own header says *"reported comments"*, so an ordinary post is
  invisible until somebody reports it.
  **VERIFIED END-TO-END (2026-08-07, live stack):** posted a comment as a learner → `HTTP 200`,
  row persisted, visible to learners. Database right now: **1 comment, 0 reports.**
  `discussion_repository.list_reported_comments` does an **INNER JOIN on `discussion_reports`**,
  so with zero reports the admin queue returns **zero rows** — the learner's post is real and
  invisible at the same time. Nothing is broken; the admin surface is a moderation queue by
  design and there is no inbox.
  **RE-SCOPED by the owner (2026-08-07).** This was never "Discussion is broken". The real
  problem is one sentence: **admin moderation queue ≠ admin discussion inbox.**
  *Old scope:* finish the Discussion feature. *New scope:* **add an "All Recent Discussion"
  admin view alongside the existing moderation queue.** Small and precise; the queue stays.
  *Shipped:* `list_recent_comments` (OUTER JOIN), `GET /admin/discussions/recent`, and two
  tabs on the admin page — "All recent" leading, "Reported" keeping its narrower job.
  *Proven side by side* with 1 comment / 0 reports in the DB: queue → **0 rows**, inbox →
  **1 row**. That gap was the owner's exact experience.



## 4. Quiz

- [x] **D22 — The quiz is a long scrolling form; on mobile it is tiring.** — **DONE** · **WS2 opens here**
  (owner, 2026-08-08). Sequence ruled: **D22 → D23 → D24.** D22 first because it establishes the
  interaction surface the other two plug into; D23 is Lucy behaviour + quota, D24 builds on both.
  *Wanted:* one question per screen — `Question 1/10 → Submit → immediate feedback → Next`,
  with Previous/Next navigation.

  **VERIFIED 2026-08-08 (code read, no code written).** The symptom is real and the mechanism
  already exists — this is an *application* of a frozen pattern, not a new one.
  - **Surface:** [`app/practice/[lessonId]/page.tsx`](../frontend/src/app/practice/[lessonId]/page.tsx),
    `tab === "quiz"` → `practiceExercises.map(...)` inside `space-y-4`. Every question renders at
    once in one scroller. Confirmed.
  - **Per-question state lives in [`ExerciseItem`](../frontend/src/domains/learning/components/exercise-item.tsx)**,
    not the page: `picked` / `typed` / `revealed` / `recorded` / `shuffledOptions`. The page owns
    only the list. **There is no quiz-level cursor anywhere** — that is the one genuinely new
    piece of state D22 needs.
  - **One-question-at-a-time ALREADY EXISTS — twice**, on a shared, owner-approved, FROZEN
    primitive [`ui/focus-layer.tsx`](../frontend/src/shared/ui/focus-layer.tsx):
    [`CheckpointOverlay`](../frontend/src/domains/learning/components/checkpoint-overlay.tsx) (Quick Check, renders
    `1 of 2` + one `ExerciseItem`) and [`FinishLayer`](../frontend/src/domains/learning/components/finish-layer.tsx)
    (the review walk — `cursor`, `advance()`, `x of y`, Next/Last footer). **D22 must reuse this,
    not hand-roll a third.** CLAUDE.md: hand-rolled overlays shipped the same layout bug ~17×.
  - **Backend: ZERO change.** Attempts are per-exercise POSTs; the lesson returns all exercises in
    one payload. Nothing is paginated server-side and nothing needs to be.
  - **Scoring/progress is already server-derived** and must stay that way ([[A1]]):
    `answeredCount = lessonState.facts.gradeable_attempted`, `quizDone = stateAtLeast(…,
    "quiz_done")`. The client must not start counting locally to drive a `1/10` label — derive the
    position from the list index, the *completion* from the state machine.
  - **Immediate feedback already works** — MCQ grades on pick, typed answers on Check, and
    `AnswerFeedback` / the explanation reveal render inline. D22 does **not** need to build it.

  **MUST NOT REGRESS** (each of these is a fix that already cost a cycle):
  | | |
  |---|---|
  | `key={`${ex.id}-${priorsReady}`}` | `ExerciseItem` hydrates in `useState` initialisers, so it must remount when priors land |
  | D31 checkpoint filter | `practiceExercises` hides already-answered checkpoint questions + says why |
  | `onRecorded` vs `onAnswered` | the ladder re-derives only after the POST lands, or the finish crossing is missed |
  | `teachingSuppressed` | one moment, one teacher — the list must not teach while `FinishLayer` is walking |
  | `askLucyReturn="&from=practice"` | a shared component does not know where it is; its host tells it |
  | MCQ never gets numeric tolerance | `5` vs `5.0` was graded correct and written into learner evidence |
  | shuffle-unless-restored | restored answers keep stored option order |

  **⚠️ Open interaction question — needs a decision before build, not during:** the finish moment
  fires on the ladder crossing into `quiz_done`, i.e. the moment the LAST question is answered.
  In a scrolling list that lands behind the learner; in a one-at-a-time flow it fires **while the
  learner is still on the final question's feedback**. Options: let it open over the last card,
  hold it until the learner presses Next, or make the last Next *be* the finish. This is a flow
  decision, not an implementation detail.

  *Test coverage today:* no e2e asserts the quiz list's shape. `learner-demo.spec.ts` asserts the
  **ladder crossing** opens the finish moment — that behaviour is what a D22 change can break, and
  it is the spec to run.

  **RULED (owner, 2026-08-08) — the last Next is the finish.**
  > *"The quiz completion moment must not fire merely because the final answer was recorded. It
  > fires when the learner advances from the final question via the final Next action."*

  `Q → answer → feedback → Next → … → final question → answer → feedback → **Next** → finish`.

  **BUILT 2026-08-08 — NOT visually verified (see below). Uncommitted.**
  | File | Change |
  |---|---|
  | `app/practice/[lessonId]/page.tsx` | list → stepper: `cursor` + `goPrev`/`goNext`, an END panel at `cursor === length`, finish trigger moved off `handleRecorded` onto the final Next |
  | `domains/learning/components/exercise-item.tsx` | **additive only** — optional `stagger` prop; answer/feedback behaviour untouched |
  | `domains/mentor/lib/lucy-voice.ts` | new `QUIZ_NAV` register (position / prev / next / last / end-panel copy) |
  | backend | **none** |

  Ruling implemented as a **latch, not a re-check**: `crossedRef` records the ladder crossing at
  record time and acts on nothing; the final Next opens the moment. Keying on the *crossing*
  (never on `quizDone`) preserves the original contract that the finish cannot fire on a revisit.
  The reverse race is covered too — if the learner reaches the end panel before the refetch lands,
  the crossing opens it there instead; `finishSeenRef` guarantees exactly one path wins.

  **Two hazards found and closed during the build** (neither was in the verification report):
  - *The question list could shrink under the cursor.* `practiceExercises` filtered on **live**
    priors, so answering a not-yet-answered checkpoint question dropped it mid-quiz and slid the
    next question in under the feedback being read. The filter now reads a **frozen
    `initialPriors`** snapshot — same reasoning that already makes `priors` a load-time fetch.
  - *`ExerciseItem`'s rise animation is staggered by index* — fine for a list, but in a stepper
    question 8 would wait 420ms to appear. Hence the `stagger` prop.

  **One documented deviation from the build boundaries:** the stepper is **inline, not wrapped in
  `FocusLayer`**. FocusLayer dims and blurs *a page you stepped out of*; the practice workspace IS
  the page (its own `h-screen` shell, header and tabs), so there is nothing behind it to preserve
  and portalling would hide the workspace's own chrome. What is reused is `FinishLayer`'s
  cursor/advance shape, and `FocusLayer` still owns the finish moment itself, untouched.

  **✅ VERIFIED IN A REAL BROWSER 2026-08-08 — desktop + 375px (iPhone SE), 4/4 green.**
  New spec [`e2e/quiz-stepper.spec.ts`](../frontend/e2e/quiz-stepper.spec.ts) — written because the
  verification pass found **no spec asserted the quiz surface at all**, so it could have reverted to
  a scrolling list with every test still passing. Proven, on the rebuilt image:
  one card on screen (`toHaveCount(1)`) · `Question 1 of 10` · answer → immediate feedback → Next ·
  Previous/Next · cursor stable across back-and-forward · Previous disabled on Q1 ·
  **final answer → finish layer ABSENT (asserted, and re-asserted after a 2.5s wait so the
  ladder's refetch cannot sneak it open)** · **final Finish → the moment opens** · `Ask Lucy about
  this` intact on a wrong answer · zero uncaught page errors.

  **One REAL defect found by the browser pass — and only by it:** the `Previous` control hides its
  label below `sm`, which left an **icon-only button with no accessible name at exactly the width
  this item exists for**. `tsc`, ESLint and `next build` were all green on it. Fixed with
  `aria-label` (the Challenge toolbar's Submit already had the same treatment). *This is the case
  for driving a browser: the build type-checks, it does not render.*

  **Deferred, NOT verified — [[D33]]:** `learner-demo.spec.ts` encodes the OLD contract (answer →
  moment) and assumes every question is on one page, so it was updated for the ruling. That update
  is **unrun**: the spec fails upstream at step 3 on the lesson viewer, before reaching any D22 code
  path. Not attributable here — the diff touches no lesson-viewer, checkpoint or focus-layer file.

  ⚙️ **Operational trap hit during verification — worth more than the fix.** `localhost:3000`
  served **stale code** while the rebuilt container served the new code, and the first browser run
  "proved" D22 had not shipped. Cause: a leftover **native `node` listening on `::` (IPv6) :3000**,
  with Docker's forwarder on `127.0.0.1:3000`. Windows resolves `localhost` → `::1` first, so the
  browser reached the native server and the container was shadowed. **Verify on
  `http://127.0.0.1:3000`, or stop the native process** — a healthy container plus a passing bundle
  grep still is not proof of what a browser is talking to. (CLAUDE.md's native-vs-Docker warning,
  met in the wild.)

- [ ] **D23 — A wrong answer is only marked wrong; the quiz does not teach.**
  *Wanted:* incorrect → explain why → Lucy teaches → retry → correct.

- [ ] **D24 — Lucy disappears during the quiz.**
  *Wanted:* she stays reachable — "Hint", "Explain", "I'm stuck".

- [ ] **D25 — The quiz should control progression.**
  *Owner's proposed flow:* Lesson → Quick Check → Quiz Pass → Challenge Unlock → Challenge
  Pass → Lesson Complete → Next Lesson.
  **RULED (R2) — REJECTED. OQ-3 stands: the challenge stays optional and never gates.**
  Owner: *"Challenge gate nahi banega."* The ladder remains
  `Lesson Complete → Mastered → Challenge Proven (optional)`.
  **EVIDENCE that made this the right call:** `challenge_proven` is consumed by `mentor.py`,
  `progress.py`, `practice_service.py` and `schemas/progress.py` — turning a marker into a gate
  would have moved a load-bearing concept, not changed a screen.
  *The rest of the item's flow (Lesson → Quick Check → Quiz) is untouched by this rejection.*

## 5. Terms tab

- [ ] **D26 — The Terms tab is not worth its place; many lessons have no glossary.**
  *Candidates to replace it:* Revision · Cheat Sheet · Common Mistakes · Memory Aids · Key
  Concepts — *"something learners will actually revisit."*

## 6. Saved content

- [ ] **D27 — Likes, bookmarks and notes go in and are never findable again.**
  *Wanted:* a global **My Library** — Saved Lessons · Notes · Bookmarks · Liked Content —
  reachable from Dashboard/Profile. Direct application of the core principle: saved content is
  global, not lesson-local.

## 7. Author profile

- [ ] **D28 — Clicking an author opens a near-empty profile.**
  *Wanted:* other lessons, bio, experience, courses, contributions — *"otherwise remove the
  click action."* Removing the click is an acceptable resolution.

## 8. The meta item

- [ ] **D29 — Flow continuity: every screen feels disconnected.** ⭐ *owner: "The biggest issue
  isn't UI."*
  *Observation:* Dashboard → Lesson → Lucy → Lesson → Quiz → Dashboard reads as six unrelated
  screens rather than one journey.
  *This is the epic that D5–D28 are symptoms of.* Do not treat it as a ticket; treat it as the
  acceptance test for the others.
  **EVIDENCE (2026-08-07):** the journey is already half-built — every Lucy entry point passes
  real context in. The missing half is precisely the return path, i.e. [[D10]]. After R1/R2,
  D29's acceptance test is **D10 + D11 + D19**, not D17/D25.

---

---

## ✅ CLOSED — VERIFIED. Do not re-open without a regression.

Kept here rather than deleted **on purpose**: the owner asked to remove D21 from the backlog,
and deleting it would delete the evidence that stops someone rebuilding it in six months. The
intent — *"dobara discuss mat karna jab tak koi regression na aaye"* — is served by moving it
out of the working list, not by erasing what was proven.

- [x] **D21 — Suggest Edit has a popup but no completed backend flow.**
  *Owner's instruction: finish it or hide it.*
  **VERIFIED END-TO-END (2026-08-07, live stack) — ZERO WORK NEEDED.** Submitted a real
  contribution as a learner: `POST /contributions` → **HTTP 201**, row created with
  `status: "pending"`; `GET /contributions/my` returns it; `GET /contributions/admin` is
  present and correctly guarded (**401** unauthenticated). Backend + admin UI both complete.
  **Do not rebuild this.** If a gap ever appears it is in the admin UI, not the flow.
---

## In progress

_(none)_

## Done

- [x] **D1 — Chapter rail sits on the left; it should be on the right.**
  *Observation:* while reading, the chapter list on the left pulls the eye away from the
  start of each line. On the right it stays available without competing with the text.
  *Constraint given:* reuse the existing component, position change only, page otherwise
  pixel-identical.
  *Resolution:* flex `order` on the two existing children of the lesson layout — no
  component, styling, or DOM-order change. Kept DOM order nav-then-content so keyboard and
  screen-reader behaviour is unchanged.
  *Commits:* `32bd9ea` (move), `974aca2` (spacing), `28800f0` (visual polish)
  *Follow-up observation (same session):* the move alone was not production quality — the
  page split into two unrelated areas. Pre-existing cause, newly visible: the reading column
  grows (`lg:flex-1`) while its text is capped at the measure, so surplus width became dead
  space *between* the columns (40px gap at 1440 but 400px at 1920). Fixed by capping the
  column at the same `max-w-4xl` token its measure already uses and centring the pair with
  `lg:justify-center`. Gap is now a constant 40px at every width; reading width unchanged.
  *Third pass (visual polish, owner observations):* rail aligned to the lesson title
  (`lg:mt-32`, measured 208 vs 207); subtle bordered container using the page's own panel
  tokens; 15rem → 17rem so chapter titles stop truncating; `.reading-scroll` makes the
  reading column's scrollbar dimmer so it no longer reads as the rail's.
  *Deliberately NOT changed (flagged for the owner):* the mobile chapter drawer still slides
  in from the left, and the toggle still uses the `PanelLeft*` icons. Both are visible
  changes beyond "sidebar relocation" and were excluded by the frozen-page rule. Say the
  word and either is a one-line change.
  *Trade-off — RULED, closed:* at 1280/1440 the wider rail took 32px from the reading column
  (760 → 728). Owner ruled 2026-08-07: **272px is locked.** "Readability practically affect
  nahi ho raha hai, lekin chapter names bahut better dikh rahe hain." Do not re-open this
  with a `2xl:` breakpoint.
  *Rail height — RULED:* the panel looks tall and empty at the bottom. **Leave it.** That
  space is deliberate: it is where [[D2]]'s companion rail (progress, notes, resources,
  lesson files, related lessons) will live. Filling or shrinking it now would have to be
  undone.
  **Status: APPROVED by the owner 2026-08-07 — the chapter rail is COMPLETE. No further
  polish.** Any new rail work needs a new item, not another pass on D1.

---

## How to add an item

```markdown
- [ ] **D<n> — <one-line observation, in the words it was noticed in>**
  *Observation:* what happened during real usage, and why it mattered.
  *Constraint:* anything the owner froze or required.
```

Number items `D1`, `D2`, … and never renumber — items are referenced from commit messages.
