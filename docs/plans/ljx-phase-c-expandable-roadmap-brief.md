# LJX Phase C — Expandable Roadmap: Design Brief (2026-08-06)

> **No code before owner review** — Phase A/B rhythm. Input = the charter's Phase C
> scope (progressive disclosure · activity icons) + the three design goals the owner
> transferred out of Phase B ("do not patch these now — treat them as Phase C design
> goals"). Owner framing: *"Yahin se product 'good' se 'premium learning experience'
> banega."*

## The three design goals (owner, verbatim intent)

- **G1 — Orientation, not information.** The Journey card answers "theek hai… lekin
  mujhe kya karna hai?" with facts only. It must orient — place the learner on a
  journey that is *going somewhere*.
- **G2 — Action above context.** Journey card (context) and Week card (action)
  currently share visual weight. Action must be the page's primary focus below the
  mission; context gets quieter.
- **G3 — The future must feel like anticipation, not absence.** Locked weeks read
  as "Week N 🔒". They should read as *coming attractions*.

## Design (every element from recorded facts — Article V holds)

### C-1. Hierarchy inversion (G2)
The position card compresses into a **quiet context strip** (one line + thin bar):
`Python ▸ Fundamentals ▸ Python Basics · Path 1 of 7 · Lesson 2 of 9 ▓▓░░` with the
quiet %/target line folded in. The **active week card becomes the section's visual
primary** — it inherits the emphasis the position card gives up (the same inversion
Sprint 2 ran on the dashboard: the actionable element is the loud one).

### C-2. Orientation line (G1)
One sentence above the strip, built ONLY from recorded facts:
`Interview Prep tak ka rasta — 6 paths after this one.` — i.e. `user.goal` (a fact
the learner chose) + remaining-path count (unlocks order). No invented outcomes: the
"You'll be able to build REST APIs" class of copy is **Phase E** (LJX-R4 — the
generator owns Outcome metadata; we do not fake it early, LJX-R2).

### C-3. Anticipation for locked weeks (G3)
Locked weeks already carry real `title`/`subtitle` — the deadness is tone, not data:
- Replace the lock-first framing with **"Unlocks after Week N"** (order fact) as a
  small line; keep title/subtitle readable (drop the grayscale-50 deadening, keep
  them visually secondary).
- The NEXT locked week (the one after the active) gets a slightly warmer treatment
  ("Up next after this week") — anticipation has a front row.

### C-4. Activity icons (charter)
Task rows show what KIND of work each is without opening anything:
📖 lesson · ⚔ checkpoint · 🎤 interview — from `task.type`/`action` (facts already
on the row). Per-lesson ladder-state icons (🧠 practice due, 🔁 review) need
per-lesson state reads — deferred to the phase that batches them (D/calendar), not
faked from task.type.

### C-5. Progressive disclosure (charter)
Stays as-is structurally (active+completed open, locked closed) — C-1/C-3 change
*emphasis*, not structure. Nothing new renders inside locked weeks (no lesson lists
— anticipation, not preview).

## What Phase C does NOT do
No new data derivation (D7) · no Outcome/Unlocks copy (Phase E) · no dependency
visuals (Phase F) · no mission/dashboard changes (Phase A frozen) · no calendar
(Phase D).

## Open questions for owner review

- **Q1:** Position card → one-line context strip (C-1) — confirm the compression?
  (The 5-second test's "main yahan hoon" clause must still pass from the strip.)
- **Q2:** Orientation line shape (C-2): `"<goal> tak ka rasta — N paths after this
  one"` — approve this fact-only formula, or propose wording?
- **Q3:** Locked-week treatment (C-3): readable title/subtitle + "Unlocks after
  Week N" + warmer next-week — enough anticipation for v1, or do you want more
  (within recorded facts)?
- **Q4:** Icons (C-4): task-type icons v1, ladder-state icons deferred — confirm?

## Slices (after review)

- **C1** — Hierarchy inversion: context strip + active-week emphasis (+ orientation
  line if Q2 approved).
- **C2** — Locked-week anticipation treatment.
- **C3** — Task-type icons + production-build browser pass (375px + desktop) + e2e
  + prod verify.

Acceptance: owner's 5-second confidence test on production, with the added check
from G1 — the page should make the learner *want* Week 2.

## Owner review — ALL APPROVED (2026-08-06)

- **Q1 ✅** Strip compression. Page priority: Mission → Current Week (ACTION) →
  Journey strip (CONTEXT). "Context ko hero mat banao."
- **Q2 ✅** Formula approved, wording humanized: `You're in <path>` +
  `N learning paths remain before <goal>.` Progress + destination in two lines.
- **Q3 ✅** Warm next week + "Unlocks after Week N". "Outcome invent mat karna —
  jo metadata available hai wahi dikhana."
- **Q4 ✅** Task-type icons only (📖 lesson · ⚔ checkpoint · 🎤 interview); ladder
  icons arrive with real metadata later. "Fake icon kabhi mat banana."

**New GOLDEN RULE (owner):** *"Every screen should answer one question, and every
screen should highlight ONE next action."* However long the page, exactly one element
should make the learner think "haan, mujhe yehi karna hai" — everything else recedes.
(On this page mission item 1 and the current-lesson row intentionally carry the SAME
act — one action, two entry points, zero contradiction.)

**Implementation authorized** — slices C1 (inversion + orientation), C2
(anticipation), C3 (icons + verify + ship).

## Phase C — ACCEPTED & FROZEN (owner verdict, 2026-08-06)

Ratings: Phase A 9.5 · Phase B 9.3 · **Phase C 9.6**. 5-second test PASS; G1 ("do I
want to continue?") PASS — "Up next after this week" called out as the best
improvement ("future ko locked nahi, coming soon feel karwati hai"). Owner: "roadmap
ab functional se product-quality zone me aa gaya hai." **Frozen — do not reopen for
micro-polish.**

**Three future observations (recorded only, none block Phase D):**
1. "Unlocks after Week X" repeats mechanically down a long roadmap — replace with
   metadata-driven unlock descriptions ("You'll start APIs") WHEN curriculum
   metadata exists (Phase E territory; no fake content meanwhile).
2. Current lesson could be slightly more dominant than the active week card — a
   future visual polish pass.
3. Long roadmaps need higher-level separators (Foundation / Intermediate /
   Professional) — WHEN curriculum band metadata exists (LJX-R2 holds: no interim
   band derivation).
