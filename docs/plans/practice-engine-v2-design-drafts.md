# Practice Engine V2 — design drafts (NOT approved, NOT scheduled)

**Status: design artifacts only, prepared 2026-07-27.** Owner's arc order: Skill Tagging
Expansion → these. Every section below builds on shipped invariants — single evidence
writer (INV-A), published+generated surfacing gate (D6), assessed-edge attribution (D2),
restraint-gated proactivity (ADR 0020) — and none proposes schema or engine changes without
its own OpenSpec change when picked up.

## 1. Topic Practice ("Routing — 20 problems")

**Thesis:** a skill-scoped practice surface — the learner picks (or Lucy recommends) a
canonical skill and gets its challenge pool, ordered by what their state needs.

- **Data: already sufficient.** `lesson_challenges.skill_id` IS the topic index; a topic
  page is `SELECT … WHERE skill_id = ? AND lesson published AND is_generated` — the exact
  query `_attach_challenges` runs today, un-limited. **No new tables.**
- **Route sketch (learner, read-only):** `GET /practice/skills` (tracked skills + state
  summary + eligible-challenge counts) and `GET /practice/skills/{skill_id}` (challenge
  list annotated with solved/attempts — reuse `stats_for_user`). Thin router → service;
  zero new writes; evidence keeps flowing through the existing grade path untouched.
- **Ordering policy (deterministic, no LLM):** unsolved-first → difficulty ascending →
  the D6 deterministic tiebreak. The learner's `StateView.rung` header ("Firm — pass a
  challenge to reach Mastery") is the motivation hook and costs one existing read.
- **Volume honesty:** today a skill has ~6 challenges (one lesson's worth), not 20. The
  pool grows with lessons or with challenge-count-per-lesson — a content decision, not
  engine work. Surface should not fake depth; show real counts.
- **Open product questions:** does Topic Practice live under `/practice` alongside the
  lesson workspace, or as a Learn-tab filter? Is an unsolved challenge on an
  *uncompleted* lesson recommendable (gating question — D6 only gates published+generated)?

## 2. Guided Practice ("Lucy: solve these 3 today")

**Thesis:** the daily plan's practice half — Mentor OS picks, Lucy voices it.

- **80% shipped already:** planner emits focus items; `_attach_challenges` puts one
  eligible challenge per weak skill on them; presence carries `challenge_id` to the UI.
  What V2 adds is (a) N-challenge sets instead of one, (b) completion feedback into the
  same-day plan ("2 of 3 done"), (c) a visible "why this" (the diagnosis reason already
  on the item — render it, don't re-derive it).
- **The loop stays deterministic:** selection = planner policy + D6 filters; Lucy phrases,
  never picks (D34/L1). No LLM in the choosing path, ever — that is the moat's audit trail
  ("readiness improved because you closed THESE gaps").
- **Same-day completion feedback** is the only piece needing thought: plan items are a
  cached daily projection; a solved-challenge tick can derive at read time from
  `challenge_attempts` (derive-don't-cache) without touching the plan row. No new state.
- **Open product question:** does completing the guided set do anything beyond state moving
  (celebration event? nothing?) — restraint says: presence yes, push no.

## 3. Interview Track (outline only — furthest out)

- **Shape:** a curated, ordered challenge sequence per role-goal ("Backend/FastAPI
  readiness") spanning skills across lessons — the first surface where practice detaches
  from the lesson tree. Likely needs a real new entity (`practice_tracks` +
  membership), so it is its own OpenSpec change with schema review; NOT buildable from
  current tables without denormalizing shortcuts we would regret.
- **Readiness % is an assertion-policy consumer:** per-skill rungs across the track's
  skill set, weighted — never an LLM vibe. `provisional` rungs render as "unconfirmed"
  (MCQ-only), which is exactly the nudge toward challenges the evidence model earns.
- **Depends on:** Topic Practice patterns, tagging coverage across ≥2 curricula, and the
  timed/no-hints mode question (Interview Mode) which stays deferred with it.

## 4. Lucy recommendation flow (the connective tissue)

```
learner_skill_state ─► diagnosis (weak/decaying) ─► planner (focus items)
        ─► _attach_lessons + _attach_challenges (D6 gates)
        ─► presence payload ─► Lucy phrases it   [pull, free]
        ─► (Phase B only) restraint-gated push   [ADR 0020, OFF today]
```
- Everything above the last line exists in production today. V2's Lucy work is
  **phrasing surface area** (challenge-aware greeting seeds, "why this" rendering, a
  `find_practice_exercise`-style tool upgrade so chat-Lucy can answer "what should I
  practice?" from the same plan — read-only, closure-bound like existing tools).
- **Rule that must survive V2:** Lucy never invents a recommendation the planner didn't
  emit. If the plan is empty, honest warming-up — no LLM filler.

## Suggested build order when the arc opens

Topic Practice read-surface (pure reads, smallest slice, proves tagging value) →
Guided Practice set-of-N + completion ticks → Lucy phrasing pass → Interview Track
(own spec, own schema conversation). Each slice = its own OpenSpec change with the
10-lens co-founder review, per house process.
