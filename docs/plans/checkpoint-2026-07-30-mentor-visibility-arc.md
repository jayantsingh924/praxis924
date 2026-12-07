# Checkpoint — Mentor OS Visibility Arc (2026-07-30)

**Purpose:** the canonical restart point for this arc. If days pass before the next
session, read this file first — it says where we stopped, what is frozen, what is
approved, what must never be revisited, and what tomorrow's first task is.
State lives in [`../project-plan.md`](../project-plan.md) §6.3; this file is the
narrative snapshot of one day's arc (2026-07-30) and does not get updated — a later
checkpoint supersedes it.

---

## Where we stopped

The Observation + Recommendation Engine (ADR 0024) went from "accepted design" to
**live and speaking** in one day:

1. **Slice 1 — the engine** (`472a68c`, before this session): `mentor_observations`,
   deterministic rules, `/mentor/observations` + dismiss + `/mentor/recommendations`,
   D8 enforced at write.
2. **Voice Guide §7 Amendment 1** — five owner-ratified stance laws (watched-perspective,
   situated, joint next step, noticing-not-composing, licensed positive framing).
3. **Slice 2 — Mentor Notes speak** — deterministic narrator in `domains/mentor/lib/lucy-voice.ts`,
   card in `lucy-mentor-home.tsx`, client in `mentor-service.ts`.
4. **Synthesis pass** (owner review): one narrative → one insight → one action;
   evidence behind a single "based on what?"; per-skill observation merging.
5. **Engine bug found by owner review, fixed at source**: `QUIZ_STRONG_CODE_MISSING`
   fired on weak provisional skills → same-card contradiction. **Rules v2** (firm/mastery
   rung + non-weak state), regression tests, v1 rows self-heal on refresh.
6. **Narrator refinement pass** (final review, 9.3/10): no raw counts in speech, no
   unbacked numbers (`est_minutes` removed from Lucy's voice), softened closers.
7. **D6 role separation started**: weekly-narrative card suppresses the skill the notes
   already speak about.
8. **Dashboard motion experiment** (separate ruling): state-change-only motion,
   per-user last-seen snapshots — built, **paused pending owner evaluation**.

**Everything verified in Docker at localhost:3000; backend tests green (18, incl. 2 new
regressions).**

## Where the work lives

Branch **`feat/observation-engine-slice2`** — module-wise commits, **local, unpushed**
(pushing is the owner's call; a feature-branch push does not trigger CD, but nothing
ships until merged to `main`):

| Commit | What |
|---|---|
| `2e6c303` | fix: observation rules v2 + regression tests |
| `2bf8e37` | docs: Voice Guide §7 Amendment 1 |
| `5c1c477` | feat: dashboard motion experiment |
| `62f20ae` | feat: Slice 2 — Mentor Notes narrate the engine |
| `bde5f63` | docs: project-plan §6.3 tracker |
| `d0af45b` | refactor: narrator refinement (lived evidence, no unbacked claims) |
| *(+ this checkpoint's docs commits)* | ADR 0026, cross-refs, checkpoint |

Working tree also holds the **parallel session's** in-flight files (`code_runner.py`,
ADR 0025 mission-composer docs, product-philosophy doc) — not this arc's, not staged.

## What is FROZEN (do not reopen without a new owner ruling)

- **[ADR 0026](../decisions/0026-engine-decides-evidence-proves-lucy-speaks.md)** — the
  arc's constitution: *Engine decides, evidence proves, Lucy speaks, the LLM never
  guesses.* No LLM in Mentor OS decision-making; evidence hidden by default; one
  narrative → one insight → one action; analytics never Lucy's default voice; no
  unbacked claims; positive framing with the honesty guard; deterministic today,
  orchestration later (only for multi-system synthesis; a layer above, never a
  replacement).
- **Voice Guide** (FROZEN + §7 Amendment 1 + refinements) — all engine-voiced copy is
  authored against it.
- **ADR 0024 contract** (D1–D8, OQs resolved) — rules v2 noted in post-acceptance notes.

## What is APPROVED and CLOSED (never revisit)

- **The Mentor Notes card.** Owner: 9.3/10, "I don't want to spend more time polishing
  this card." Copy, structure, disclosure, CTA — done. Further changes to it are scope
  creep unless the owner reopens it.

## What is PAUSED (waiting on the owner, blocks nothing)

- **Motion experiment** — owner evaluates on the dashboard whenever; spread or delete
  by their verdict. Never blocks engine work.
- **Push/merge of the branch** — owner's call (billing-reset deploy situation:
  see the pending-deploy memory/plan notes).

## Tomorrow's first task — Slice 3 (NEXT ACTIVE)

New feature branch off this one (or off `main` after merge — owner's call), then the
remaining D6 consumers, module-wise commits:

1. **Continue card `because`** — the engine's reason in the resume register.
2. **Learning-Map row next-actions** — per-row, from the row's own recommendation.
3. **Chat opener** — today's top observation folded into Lucy's grounding
   ("chat knows me" closes in the owner's loop diagram).
4. **Finish D6 role separation** — planner/Continue/notes: same engine, one character,
   distinct registers, no repeated sentences.

Each surface must pass the ADR 0026 checklist before review. After Slice 3, the owner's
sequence is: engine visible everywhere → UI freeze → Mentor OS intelligence (Phase E /
Mission Composer, ADR 0025 — approved by the parallel session, builds after/alongside
per owner sequencing).
