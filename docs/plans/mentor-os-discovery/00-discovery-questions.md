# Mentor OS — Discovery Questions

> **This is a decision document, not a research document.** Research produces information;
> Discovery produces product decisions. Every question below is phrased so a **decision** ends it,
> not a debate. Owned by Jayant; drafted 2026-07-24.
>
> **Status:** Discovery is design-work run *during* the content-architecture freeze (docs/decisions,
> not code — the one Mentor OS activity the freeze permits). It does not authorize implementation.
> When a decision changes frozen design-of-record (schema, phase order, a locked principle) it becomes
> an ADR/OpenSpec change, not a doc edit. Context: [`../learner-intelligence-mentor-engine-design.md`](../learner-intelligence-mentor-engine-design.md),
> [`../../product/mentor-engine-vision.md`](../../product/mentor-engine-vision.md).

## Discovery Rules (non-negotiable)

1. **Every Discovery session ends with at least one _committed_ decision.** Knowledge with no
   decision = failed session. Tag each decision **irreversible** (architectural, one-way) or
   **committed** (firm default, revisable with stated cause).
2. **Every decision traces to _learner outcomes_ or _engineering simplicity_.** "Industry does it
   this way" is not a justification — reject it.
3. **Mentor OS optimizes for producing better _learners_, not better _AI conversations_.** This is
   the candidate moat; every decision is checked against it.

## Timebox

5–7 focused sessions. Collecting papers/products is not the objective — a decision is.

---

## The questions (product order)

### Identity — *why do we exist?*
- **Q19.** What makes Mentor OS impossible to replace with a generic LLM chatbot? *(Answered first — it sets direction for everything below.)*

### Principles — *what are our non-negotiable rules?*
- **Q1.** Given MCQ-only, what is the *minimum evidence* before Lucy asserts a skill state (understood / weak / memorized)? ⭐ load-bearing
- **Q2.** How does Lucy show low certainty — hide the number, show a range, or say "not enough data yet"?
- **Q3.** What must Lucy **never** do, even if technically possible? (fabricate a stat, guess a %, invent a "pattern")
- **Q13.** What must **never** be automated — always human/learner-owned? (e.g. a "you're job-ready" claim)

### Measurement — *how do we know the truth, and that it works?*
- **Q4.** What signals do we have *today* vs. what needs new instrumentation?
- **Q5.** What is "mastery" operationally — the number, its decay, and when it is trustworthy?
- **Q6.** How do we detect memorized-vs-understood *without* hint/time data in Phase A?
- **Q11.** How do we *prove* Mentor OS works? (locked north-star: *did the learner do better on the next relevant attempt after Lucy's intervention?* — the open part is baseline + delta computation)
- **Q12.** What is the smallest Phase-A slice that moves Q11's metric?

### Intelligence — *how does the engine decide and improve?*
- **Q15.** Given a learner's weakness, what is the best next action? (practice / read / video / example / challenge / review / ask Lucy) ⭐ the core engine decision
- **Q16.** What parts of the mentor *adapt* to the learner, and what parts must *never* change? (adapt: difficulty, pace, practice — never: principles, trust, honesty)
- **Q17.** How does Mentor OS justify every recommendation? (evidence + reason + confidence + expected outcome behind each)
- **Q18.** How does Mentor OS get smarter over time (new metrics, better interventions, better memory) *without* breaking core principles or architecture?

### Experience — *what does the learner actually feel?*
- **Q7.** When should Lucy interrupt — and, harder, when should she stay silent? (the Clippy lesson)
- **Q8.** Where is the line between a *learning* nudge and an *engagement* nudge? (resolves "optimize learning, not engagement")
- **Q9.** What is Lucy on Day 1 with zero data? (decided: honest warming-up — but what does she *do*, not just say?)
- **Q10.** What concrete trigger flips warming-up → personalized? (N attempts across M skills, or a certainty threshold)
- **Q14.** How does Lucy behave when the *engine is wrong* — corrupt tagging, sparse data, a learner gaming attempts?

---

## Workstreams → which questions each answers

| Workstream | Answers |
|---|---|
| W1 Competitive Intelligence | Q19, Q7, Q8, Q2 |
| W2 Learning Science | Q4, Q5, Q6, Q7, Q15 |
| W3 Mentor Principles | Q1, Q2, Q3, Q13, Q16 |
| W4 Learner Intelligence | Q5, Q6, Q10, Q11, Q12, Q15, Q17, Q18 |
| W5 Lucy | Q9, Q10, Q14, Q7 |
| W6 Product Spec | assembles all decisions |

### W1 output format (per product observed)

| Observation | Why it Works | Limitation | Praxis924 Decision |
|---|---|---|---|

We do not copy — we understand the **why**, then decide. The decision is the output.

---

## Session log

Each session appends: **Findings · Decisions (tagged irreversible/committed) · Risks · What NOT to build · Open Questions.**

### Session 1 — Q19 (Identity) — RATIFIED 2026-07-24

**Finding:** The moat is everything that is NOT the LLM — the measured skill graph, durable attempt
history, mastery model, deterministic engine, and closed effectiveness loop. A frontier model that
ships tomorrow improves Lucy's *voice* and changes the moat by zero. Defensibility is inversely
proportional to how much we depend on the LLM being special. This is the same conclusion as the
locked architecture principle "Lucy is voice, engine is intelligence" — reached from the business side.

**Decisions:**
- **D1 — irreversible.** Mentor OS competes on **learner intelligence, not language intelligence.**
  Language intelligence = the (swappable) LLM; learner intelligence = Praxis924. No capability may
  depend on a specific model's intelligence; all survive the provider failover + a model swap.
- **D2 — committed.** **Feature Defensibility Test** (added to the architecture-review checklist):
  *"If GPT-8 were free tomorrow, does this feature still matter?"* No → reject/redesign.
- **D3 — committed.** We do **not** compete on conversation quality. **Conversation is a delivery
  mechanism, not the product;** the product is the learning outcome.
- **D4 — irreversible.** The **learner model is the source of truth.** The LLM does no learner
  reasoning; the engine reasons; Lucy presents. *(Precision — see D9.)*
- **D5 — committed.** Every interaction is an **opportunity** to enrich the learner model (new
  evidence / confidence / misconception / goal / motivation / reflection). The system captures signal
  when present but never manufactures it or interrogates to hit a quota.
- **D9 — irreversible (resolves the D4↔D5 tension).** LLM/conversation-inferred signals enter the
  model as **low-certainty, flagged-as-inferred evidence** — they may trigger a probe or lower
  certainty, but **never alone raise a claim to firm.** Only deterministic attempt data settles a
  skill claim.
- **P1 — principle.** The learner model is **the simplest model capable of making the next better
  decision** — not the most accurate or complex. Design test: does this field change the next
  decision? No → don't add it.

**Reframe (ratified):** Mentor OS *is* a **Learner Intelligence Platform**; Lucy is its interface.
The real product question is not "how do we build an AI mentor?" but **"how do we continuously
improve the learner model?"** — Planner, Reflection, Memory, Intervention are all answers to it.

**Risks:** (1) The moat is *conditional on measurement validity* — a wrong skill graph is worse than
none (→ Q1). (2) The moat compounds with data, so it is weakest on Day 1 (cold-start is a moat
weakness, not just UX). (3) The data asset is also the privacy liability.

**What NOT to build:** features pitched as "our AI is smarter"; ungrounded general Q&A (a chatbot
with our logo).

**Open → forward:** Q11/Q12 (effectiveness metric proves the moat) → W4. Q9 (moat-aware cold-start).

### Session 2 — Q1 (minimum evidence to assert) — RATIFIED 2026-07-24

**Finding:** The evidence bar must scale with the **strength of the claim**, not be one global
threshold. A single high threshold fails the "be useful" side; a low one fails the "never lie" side.
The **Assertion Policy** (renamed from "evidence ladder") resolves it: claim strength ≤ evidence
strength. Framing: *Mentor OS **graduates** claims, it does not make them* —
`No Evidence → Hypothesis → Observation → Evidence → Confidence → Mastery`. Cold-start (Q9) is the
same mechanism at the zero-evidence level — not a separate design.

**Assertion rungs:** Silent/internal (any evidence, no learner claim) → Soft/exploratory (few
attempts, framed as exploration) → Firm ("weak"/"strong", gated) → Mastery/high-stakes (sustained +
spaced; career claims never auto-asserted, Q13).

**Evidence Vector** (per-skill, from the attempt stream): Volume · Diversity · Certainty ·
Consistency (first-try-rate) · Recency (retrievability) · **Independence** (3 attempts in one sitting,
or one exercise repeated, or solved-after-hint ≠ 3 independent evidence). Independence is *partial* in
Phase A (same-session clustering from `created_at`) and sharpens with Phase-3 hint instrumentation.

**Decisions:**
- **D6 — irreversible (structure) / committed (numbers). Assertion Policy: claim strength ≤ evidence
  strength.** Four rungs, each with a gate. **No single global confidence threshold.**
- **D7 — committed (tunable defaults).** Gates: *any claim* ≥ 3 attempts across ≥ 2 distinct items;
  *firm* certainty ≥ ~0.6 + non-stale (R ≥ ~0.5) + ≥ 2 distinct items ("strong" also first-try ≥ 0.6);
  *mastery* = firm sustained across ≥ 2 spaced sessions. Numbers are config; the structure is the
  decision; the north-star metric tunes them.
- **D8 — irreversible.** **"Not enough data yet" is a first-class, valid output** — saying it is a
  success, not a gap. (Also Q2's answer.)
- **D10 — irreversible.** **Every learner assertion is reproducible** — a pure, replayable function of
  the stored attempt stream + engine version; nothing ephemeral may enter it. "Reproduce" = replay +
  show the contributing attempts, mastery delta, evidence, confidence, reason. *(Implement as a
  constraint, not an audit service — P1.)*
- **D11 — irreversible.** **Every assertion is versioned** (`engine_version`, `rule_version`,
  `evidence_version`) — a version stamp, not a versioning engine. **Cheap now, impossible to backfill:
  must land in the Phase 0/1 schema.** Enables "is V2 recommending better than V1?" experimentation.
- **P2 — principle. Unknown > Wrong.** Prefer uncertainty over false certainty, always.

**Refined moat (from Session 1):** Moat = **Trusted** Learner Model. *Incomplete* model = still useful;
*wrong* model = game over.

**Risks:** (1) Thresholds are guesses until real data → config + effectiveness metric closes the loop.
(2) The useful-vs-honest tension is *managed, not solved* — pressure to lower the firm gate "so Lucy
says more" = the moat eroding; reject it. (3) Sparse skills may stay "warming up" forever (honest, not
a bug). (4) *Deferred to Phase B:* **context-aware assertions** — a practice-mode attempt is expected to
fail; calling it "weak" is unfair. Naturally an event/context flag on the attempt; ignore in Phase A.

**What NOT to build:** a single global confidence knob; any UI showing a hard mastery % before the
Firm gate is met.

**Open → forward:** exact thresholds → tune in the Phase-A slice (Q12); "distinct items" × `slot_key`
identity → define in W4.

### Session 3 — Q15 (given a weakness, what is the best next action) — RATIFIED 2026-07-24

**Finding:** The action is chosen by **diagnosis of _why_ a skill is weak**, not by the label "weak."
"Weak" is a symptom; each diagnosis has a different correct action, all readable from the Phase-A
model. Terminology: internally a weak skill is a **"Learning Opportunity"**, not "weak"; Lucy never says
"you're weak" → "let's strengthen this area."

**Phase-A diagnosis seed set (extensible — see P3):**
| Diagnosis | Action | Surface |
|---|---|---|
| Never attempted (unknown) | teach first | lesson |
| Low mastery, low volume | more practice | exercises |
| **Weak prerequisite** | **fix the prerequisite first** (traverse `skill_edges` down) | ⭐ chatbot-proof moat action |
| High mastery, decaying | short spaced review | revision item |
| Looks memorized (low first-try) | varied/transfer practice | different exercises |
| Repeated same mistake | name misconception + worked example, re-practice | Lucy + example |

**Decisions:**
- **D12 — irreversible.** Q15 is a **deterministic diagnosis→action function in the engine**, not an
  LLM choice. Engine picks the action; Lucy voices the *why*.
- **D13 — committed.** Action selected by **diagnosis, not the "weak" label.** The table is the Phase-A
  seed (minimal set, P1), not a closed list.
- **D14 — irreversible.** **"Best action" = most likely to improve the learner's next relevant
  attempt** (Session 2's north-star). Ship principled defaults, version them (D11), let the metric +
  Phase C optimize. **The planner's objective function = `maximize(expected next-attempt improvement)`
  — NOT completed-lessons or time-spent.**
- **D15 — committed.** The engine always chooses the **smallest effective intervention** ("review this
  one concept + two exercises," not "complete the Python path"). Reduces cognitive load; aligns P1.
- **D16 — committed.** The planner optimizes **learning momentum** — 3 questions that restore
  confidence and let the learner continue beat 50 that are "complete." Momentum > perfection,
  especially for beginners. *(Seed of the Progress-vs-Precision principle → Q16.)*
- **D17 — irreversible.** **Every action carries an expected learning outcome (a falsifiable
  prediction), and the prediction is STORED** next to the recommendation (cheap-now / backfill-
  impossible, like D11 → Phase-0/1 schema). Seed of the Phase-C Measure engine. **Predictions are
  internal-first; only voiced to the learner when they clear the Firm rung (obeys D6/D8).**
- **P3 — principle.** The **diagnosis taxonomy is extensible.** Motivation, burnout, attention,
  confidence, goal-mismatch, … are added over time; the six above are the Phase-A seed.

**Reframe (ratified):** Mentor OS is not a planner — it is a **closed-loop learning control system**
(Observe → Measure → Diagnose → Act → Measure again → Improve) — the vision doc's five-engine loop
re-derived from control theory. Working name gaining favor: **Learning Operating System**; Lucy is its UI.

**Risks:** (1) Diagnosis is only as good as the trusted model (S2) — right sequence. (2) Defaults are
intuition until measured — acceptable *only because* D11 + the metric can correct them. (3)
"Looks-memorized → varied practice" is capped by MCQ-only (can vary *which* exercise, not *item type*)
until non-MCQ lands. (4) **Progress vs Precision (registered → Q16):** an over-aggressive planner can
oscillate on "prerequisite weak" and stall real progress — the control-system over-correction failure.
Phase-A guard seed: interleave ≥1 "forward/win" item during remediation; cap consecutive down-the-graph
sessions. *"Learning isn't just optimal decisions — it's sustainable decisions."*

**What NOT to build:** an LLM that "decides what to do"; a large hand-authored decision tree; per-learner
ML action-selection in Phase A (Phase C, after outcome data).

**Open → forward:** action→content mapping needs Phase-0 skill tags; default action per diagnosis →
tune against the next-attempt metric (Q12).

### Session 4 — Q11/Q12 (the effectiveness metric) — RATIFIED 2026-07-24

**Finding:** The north-star ("did the learner do better on the next relevant attempt after
intervention?") is computable on the attempt stream — but in Phase A it proves **correlation, not that
Mentor OS works.** Unit = `(recommendation → learner acts → next relevant attempt)` keyed by `skill_id`,
not "any Lucy message." "Better" = within-learner pre/post delta, with a within-learner quasi-control
(intervened skills vs the learner's other weak skills). **Selection bias** (motivated learners improve
anyway) means causal proof needs a randomized holdout — Phase C, enabled by D11.

**Metric hierarchy (not a single metric):** L1 Engine (recommendation→next-attempt delta; Phase A) ·
L2 Learner (mastery growth, review debt, coverage; Phase A partial) · L3 Product (acceptance, return,
satisfaction; Phase B) · L4 Outcome (assessment/interview/job readiness; Phase D). North-star stays L1.

**Decisions:**
- **D18 — committed.** Success metric = aggregated within-learner pre/post mastery delta on next
  relevant attempts after an *acted-on* recommendation — **as a hierarchy (L1–L4), not one number.**
  Never DAU/streaks/lessons/time.
- **D19 — irreversible.** Phase-A metric is a **leading indicator, not causal proof**; causal = holdout,
  Phase C. → elevated to **P4** (never claim more than evidence supports — learner *and* product).
- **D20 — committed.** Smallest slice = one full loop, **technically AND educationally complete**
  (Observe→Measure→Diagnose→Recommend→Act→Measure again→Improve). Validate the loop before scaling
  the diagnosis set. Start with weak-prerequisite.
- **D21 — committed.** Every recommendation is an experiment. *Phase A = observation with a stored
  prediction; randomized experiment = Phase C (obeys D19).*
- **D22 — irreversible.** Unknown outcomes are preserved — ignored recommendation / no next attempt /
  overlapping interventions → store `Outcome = Unknown`, never inferred. (Unknown > Wrong, outcome side.)
- **D23 — committed.** Every metric must drive an engine decision or inform a human decision — no vanity.
- **D14 amended (additive, not a reversal):** objective is **constrained** —
  `maximize(next-attempt improvement) subject to {coverage, prerequisite completion, long-term
  retention}` — must hold before any Phase-C optimizer ships (Goodhart guard).

**Reframe (ratified):** the loop is an **OODA loop** (Observe–Orient–Decide–Act–Feedback); "Orient" =
the trusted learner model, which re-confirms Session 1 (the model is the moat, not the voice).

**Risks:** selection bias (→ holdout, Phase C); sparse data yields no delta; overlapping interventions
blur attribution (measure only clean single interventions, else `Unknown`); **Goodhart's Law** on the
optimized metric (→ D14 constraints).

**What NOT to build:** vanity success metrics; any causal claim from Phase-A correlation.

**Open → forward:** intervention funnel (recommended→accepted→consumed→attempted→measured) — Phase-B
instrumentation refines D18's unit; window tuning; holdout design (Phase C).

### Session 5 — Q16 (personalize vs universal) + Progress vs Precision — RATIFIED 2026-07-24

**Finding:** Three personalization layers with a clean line — **truth is universal, path is personalized
by evidence, voice is empathetic.** Layer 1 (Universal) = principles **plus the measurement standards
themselves** (the evidence/mastery bar is identical for every learner — a "lower bar for the struggling
learner" is D19/P4 failure in human form). Layer 2 (Engine) = plan/schedule/difficulty/order/timing.
Layer 3 (Expression/Lucy) = tone/analogy/framing. Enforced as **separation of powers** (see ledger
keystone): each layer decorates, never rewrites, the one above.

**The resolved hard question (should motivation influence educational decisions?):** the dichotomy is
false. A theoretically-optimal path the learner *abandons* has zero learning value, so **sustainability
is part of correctness, not a compromise of it.** Motivation influences the *path*, never the
*destination/standards/truth*; it may *delay or cushion* a hard requirement, never *delete* it.

**Decisions:** D24 (remediation must preserve *real* momentum), D25 (optimize globally not locally),
D26 (three-layer separation of powers, enforced), D27 (motivation shapes path never truth), D28
(personalization reversible / derived-on-read), D29 (personalization earned, graduates like an
assertion), D30 (empathy never reduces transparency). **P5** — *Reality is universal · Decisions adapt
to evidence · Communication adapts to humans.* *(Full text in the ledger.)*

**Risks:** no real motivation signal in Phase A (needs the Observe/event log, Phase B — the momentum
guard runs on attempt-stream fail-streaks only); the "cushion vs avoid" line must be a coded rule
(delay/interleave, never skip), backstopped by D14's coverage/prerequisite constraints;
over-personalization → coddling, guarded by Layer-1 universal standards.

**What NOT to build:** motivation as a competing objective that overrides goal requirements (engagement
trap, D3/P4); a lower bar for struggling learners; Lucy making any decision; a full motivation engine in
Phase A.

**Open → forward:** the motivation signal itself (Phase B); remediation:forward ratio tuning; **Goal
Engine is upstream — the goal selects the destination** (Phase B).

### Session 6 — Q17 (explainability) — RATIFIED 2026-07-24

**Finding:** Explainability is not a UI layer — it's a **forcing constraint on the engine**: *a decision
does not exist until it can be justified* (D31). Reason is engine-derived; Lucy phrases it, never
invents it (D34 — generalizes the backend-derived-citations rule). One **justification object**
(`evidence · diagnosis · action · expected outcome · certainty · alternatives considered`) is rendered
for learner / developer / analytics and can never disagree (D33). Rendering is **progressive** (D32)
and **matches the learner's question, not the system's knowledge** (P6). This turned Mentor OS from
*trustworthy* to *auditable*.

**Realization — two evidence-gated policies, one root (P4):** the **Assertion Policy** (may we *claim*?)
and the **Justification Policy** (may we *recommend*?) are parallel; both are children of "no output
exceeds its evidence," alongside D37 (prediction ≠ fact) and D38 (silence > fabrication).

**Decisions:** D31 (justify-or-no-decision), D32 (progressive), D33 (one object, many renderings), D34
(engine-derived reason), D35 (stable recommendation identity — the effectiveness-loop join key), D36
(causal order evidence→diagnosis→action), D37 (predictions separated from facts), D38 (silence >
fabricated certainty). **P6.** *(Full text in the ledger, Article VI.)*

**Risks:** explainability is a **multiplier, not a safety net** — it amplifies correct *and* incorrect
decisions, raising the stakes on S2/S3 quality; the one-line reason must be templated/bounded, not
free-LLM (rehallucination risk); the "why?" drill-down is a real frontend surface.

**What NOT to build:** an LLM-generated reason field; a precise % when certainty is low; an
always-expanded evidence panel.

**Open → forward:** justification-object schema (ADR); the "why?" UI; Lucy phrasing within the
no-fabrication bound (W5).

### Session 7 — Q7/Q8 (restraint: intervene vs stay silent) — RATIFIED 2026-07-24

**Finding:** Our failure mode is over-communication (recommend/interrupt/celebrate/explain too much).
**Silence is the default output; every proactive intervention is earned** (P8 — attention is scarce;
an interruption is an output obeying P4). Two modes: responsive (invited, low bar) vs proactive
(unsolicited, high bar — value > cost; reserved for derailment / prerequisite-gate / decay-loss / rare
milestone; celebration counts). **Restraint is a planner discipline, not a Lucy behavior** (D41). The
architectural jump: **communication itself became a decision.**

**The measurement problem (resolved):** the S4 loop measures interventions by next-attempt delta, so
silence produces no signal. Resolution: Phase A measures the **cost of over-intervention** via
proactive-intervention **acceptance rate** (D42, using D22's preserved outcomes); the counterfactual
*value of silence* needs a holdout (Phase C) — parallel to D19.

**Decisions:** D39 (silence default), D40 (responsive vs proactive bars; `Respond()`/`Intervene()`),
D41 (planner owns restraint), D42 (acceptance metric), D43 (per-session intervention budget; critical
bypasses), D44 (interventions compete/rank). **P7** (knowing when not to intervene), **P8** (attention
is scarce). *(Full text in the ledger, Article VII.)*

**Risks:** under-intervention is also failure — the bar is value-based, not rate-minimization (a floor
*and* a ceiling); "worth interrupting" thresholds are guesses until acceptance data; richest triggers
(inactivity/burnout) need the Phase-B Observe log.

**What NOT to build:** Clippy-style low-confidence unsolicited interruptions; streak/nudge/celebration
spam (D3); any Lucy-initiated message the engine didn't sanction (D41).

### Session 8 — Q14 (behavior under error/uncertainty/disagreement) — RATIFIED 2026-07-24

**Finding:** "Wrong" has two forms — the *system* detects it might be wrong (sparse data, bug, corrupt
tagging, falsified prediction, provider failure) **and** the *learner* asserts it's wrong. Both resolve
to one instinct: **fail toward humility, never toward confidence.** A detected problem *lowers*
certainty, never hides it (D45). A learner's challenge triggers a **re-test, not a rewrite** — neither
the model nor the learner's opinion is truth, the attempt stream arbitrates (D46, D9 applied to the
learner). Falsified predictions are acknowledged (D47); provider failure degrades to honesty, never a
fabricated fallback (D48). And the "boring" pillars pay off: because assertions are versioned (D11) and
reproducible (D10), a corruption can be traced, quarantined, and rebuilt from the attempt stream (D49).

**Decisions:** D45 (fail toward humility), D46 (learner challenge → re-test), D47 (acknowledge
falsified predictions), D48 (fail to honesty, never fabrication), D49 (errors traceable/quarantinable).
**P9** (behavior when wrong matters as much as when right). *(Full text in the ledger, Article VIII.)*

**Risks:** self-detection misses subtle corruption (D46 + D42 are the external detectors); the re-test
can be gamed (Independence dimension + rate limits); "acknowledge falsified predictions" must stay
brief, not self-flagellating (P6/P8).

---

## 🧊 DISCOVERY COMPLETE — Constitution v1.0 frozen (2026-07-24)

Eight articles ratified (S1–S8): Identity · Truth · Action · Evidence · Humanity · Explainability ·
Restraint · Error. **49 decisions, 9 principles.** No further constitutional discovery. Next phase:
Specifications → ADR → Phase-A Build Spec → code — see [`../mentor-os-specs/`](../mentor-os-specs/README.md).
