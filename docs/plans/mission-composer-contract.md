# Mission Composer ("Today's Mission") — Design Contract

**Status:** APPROVED 2026-07-30 (owner review) — frozen as
[ADR 0025](../decisions/0025-mission-composer-phase-e-planner.md). D1–D9 all ✓,
**D10 (Mission Sovereignty) added by owner at sign-off**, OQ-A/B/C ruled at review
round 1, foundation chain locked in §F. Implementation may begin: Mission v1 =
Today's Mission surface backed by the deterministic Phase E planner.
**Date:** 2026-07-30
**Position in the architecture:** this is **Phase E ("the daily planner")** reserved in
[ADR 0024](../decisions/0024-observation-recommendation-engine.md) D6. Owner
broadening, accepted: Mission is the consumer of **Recommendation + Planning** — the
Recommendation Engine emits a list; Phase E must *solve constraints over it* (time
budget × weak areas × decay gaps × goal mode) and compose a bounded plan. Phase E is
a planning problem, not a list renderer. It is still not a new subsystem, and still
deterministic.
**Owner directives this implements (co-founder session, 2026-07-30):**
- *"Learn Mode aur Practice Mode do modules nahi — do entry points. Learner sirf
  learning kar raha hai."*
- *"Pehla slice Today's Mission hona chahiye — Mission is the smallest executable
  plan. Practice uska sirf ek part hai."*
- *"Onboarding predicts. Observation proves."*

---

## §P — Principles ratified this session (bind this contract and everything after it)

### P1 — Never stranded, never steered.
Every surface exits into a recommended next step whose **reason is always visible**
and which is **always declinable**. The system never leaves the learner empty-handed;
the system never decides *for* the learner. **Graduation clause:** as evidence of
proficiency accumulates, mission *planning* shifts toward the learner — first Lucy
plans, later the learner plans and Lucy reviews.
**Evidence:** frozen stance law "joint next step" (Voice Guide §7 Amendment 1);
transformation-not-attachment (success = learner needs Lucy LESS — the "learner never
decides" wording was rejected as the autoplay/engagement pattern); the owner's own
Explore tab (user-driven browsing must stay first-class).

### P2 — Onboarding personalizes the first mission. Observation personalizes every mission after that.
Onboarding is an **initial hypothesis**, never a truth source. Evidence always has
the last word. The system never labels the learner from onboarding ("You are
Intermediate" is banned copy — the honest form is "we'll use this for your initial
plan and update it as we observe your work").
**Evidence:** ADR 0024 prime directive (Lucy never invents the learner); C8
(confidence must be real); cold-start = honest warming-up (Discovery north-star).

### §F — The foundation chain (owner-locked, 2026-07-30)
1. **Onboarding creates the initial hypothesis.**
2. **Observation replaces hypotheses with evidence.**
3. **Planner composes a bounded mission.**
4. **Lucy explains the plan and the reasoning.**
5. **Learner always retains agency.**
6. **Mission execution generates new evidence, not just completion.**

No engagement mechanic, no manufactured certainty; every decision in this contract
must trace to one of these six lines.

---

## §0 — What this is, in one loop

```
Onboarding (slice 2)          Observation Engine (shipped, ADR 0024)
   │ initial prior                │ observations + recommendations, with because-chains
   └──────────┬───────────────────┘
              ▼
      MISSION COMPOSER            deterministic, no LLM, derived on read
              │ ordered mission: continue → practice → review, each {reason, declinable}
              ▼
      Dashboard "Today's Mission" card → Workspace surfaces (existing)
              │
      learner acts → new evidence → tomorrow's mission differs   (loop)
```

---

## §1 — Decisions proposed (each needs a ✓/✗)

### D1 — The composer is a deterministic function, derived on read, **day-pinned**. No LLM. No stored mission table. *(OQ-A ruled: day-pinned)*
`GET /mentor/mission` computes from (recommendations × skill states × progress ×
learner constraints) — with the **evidence cutoff pinned at day start**:
`mission = f(evidence ≤ cutoff, day)`. Same day + same cutoff → same mission; items
complete underneath it, the plan itself stays calm. Still stateless — pinning is a
cutoff rule, not a stored table. Same-day evidence is consumed by *tomorrow's*
mission (and by D8's closure).
**Exceptions (owner-ruled, exhaustive):** learner-initiated "Refresh Plan" (moves
the cutoff to now — an explicit act of agency, P1); and catastrophic invalidation
(target lesson deleted/unpublished — derivation naturally drops missing targets).
Item completion state derives from existing `lesson_progress` / attempt data — no
new completion tracking.
**Evidence:** ADR 0024 D1 (deterministic v1) + D4 (derive, never store); owner
ruling: "mission planner ko calm hona chahiye — plan mid-day badle to trust tootta
hai"; §F-3 (bounded mission).

### D2 — Mission v1 contents: exactly three block types, all from existing engine output.
1. **Continue Lesson** — from `lesson_progress` (exists today on the dashboard).
2. **1–2 practice recommendations** — the Recommendation Engine's output, verbatim,
   with its D8 because-chain.
3. **3–5 review MCQs** — deterministically selected from recent mistakes /
   recently-completed lessons' exercises.
Every item = `{action, target, because, skippable}`. **Explicitly cut from v1:**
interview-readiness % (premature precision — needs a mature learner model with
confidence labels, T5), and precise time estimates (no duration metadata exists; at
most a clearly-rough band, or nothing).
**Mission budget (OQ-B ruled):** the time constraint acts as a **budget = upper
bound, never a prediction**. "15 min available" caps composition size (via rough
per-item-type bands); the mission never claims "this takes 15 minutes". Budget bands
live in the experiment-config layer with `policy_version` stamping (OQ-1 precedent).
**Evidence:** owner's "Mission is the smallest executable plan" + "Budget ≠
prediction"; ADR 0024 D8 traceability (every suggestion explainable down to attempt
ids); T5 truth-vs-warmth.

### D3 — P1 is enforced in the payload shape, not in copy.
`because` is required on every item (D8 chain); `skippable` is always true; a skip is
recorded as a **signal, not an error**, and a skipped item does not reappear in the
same mission. Cold start (no evidence yet) degrades honestly: mission = Continue
Lesson only, with warming-up copy — never a fabricated recommendation.
**Evidence:** P1; ADR 0024 D5 (refusable is a data right, not a UI nicety);
cold-start = honest warming-up.

### D4 — Onboarding data enters the composer as THREE classes with different update rules. *(principle now; implementation is slice 2)*
| Class | Examples | Update rule |
|---|---|---|
| **Constraints / preferences** | weekly time, schedule (weekends-only), language, goal | Shape the mission *envelope* (size, cadence, mode). **Never overridden by evidence** — evidence cannot prove you have free Mondays. Learner-editable anytime. |
| **Self-assessment** | elicited skill history (see OQ-C: star-ratings **rejected**; conversation instead) | **Low-confidence prior, replaced — not averaged — by observation.** Expires per skill once ≥N real evidence points exist (N from the OQ-1 config layer). Verified *inside normal missions*, never via an upfront placement exam. |
| **Goal / motivation** | interview / build / revise | Selects the mission *mode* (which block types dominate). Not a belief; nothing to override. |
**Mission v1 ships WITHOUT new onboarding** — it uses only today's `experience_level`
/ `learning_track`. The onboarding revamp that collects the rest is **slice 2**, and
it must land as the already-planned **onboarding-as-conversation** LX item, bound by
this table.
**Evidence:** P2; owner's three-category split; deletion-first (one slice); LX
sequence doc (onboarding-as-conversation is queued after surface wiring).

### D5 — The "learning style" question is cut.
Learning-styles (VAK-type) instruction matching is scientifically unsupported; asking
it creates an expectation the product should not pretend to honor. If format
preference ever matters (text-heavy vs practice-heavy), it is a *constraint* named
honestly — not a "style" diagnosis.
**Evidence:** C8 (no manufactured certainty); evidence-first philosophy applied to
ourselves, not just the learner.

### D6 — Rest days respect P1.
A weekends-only learner who opens Praxis on a Monday is never told "no mission" and
left stranded: the card offers a small declinable option ("aaj tumhara rest day hai —
par 5-minute review chahiye to ye raha"). Showing up off-schedule is a signal the
composer may read; it is never punished and never streak-ified.
**Evidence:** P1; C9 (no engagement optimization — no streaks, no guilt copy).

### D7 — Lucy voices the mission under the frozen stance laws.
Onboarding is referenced as a **situated fact the learner stated**, never as a label:
"Onboarding me tumne bataya tha FastAPI naya hai — ab tak ke attempts usi direction
me hain, isliye aaj validation practice" (correct) vs "tum beginner ho" (banned).
When evidence contradicts the prior, Lucy says so plainly and the plan accelerates —
evidence gets the last word, out loud.
**Evidence:** Voice Guide §7 Amendment 1 (situated, watched-perspective, joint next
step, licensed positive framing); P2.

### D8 — Mission Closure. *(owner addition, review round 1)*
A mission's end is a **reflection, not a "Completed" badge**. At close (last item
resolved, or day rollover), the learner sees a deterministic closure note: what was
done, what was skipped, and what tomorrow will therefore prioritize — phrased as
observation, never praise ("Aaj Validation improve hui, review skip hua. Kal review
ko priority banaungi.").
Two hard rules:
- **Promise-safety:** Lucy's closure line may only announce what tomorrow's composer
  is *deterministically bound to do*. The closure note is derived from a preview of
  the next composition — a stated priority the composer then ignores would be a
  broken promise, worse than silence. If the composer can't guarantee it, Lucy
  doesn't say it.
- **Signal-inventory addition (explicit ruling, per ADR 0024 D2/C5):** explicit
  per-item skip/complete on a mission is a **new persisted signal** — minimal, learner-
  initiated, visible to the learner. Nothing beyond it (no timing, no telemetry).
**Evidence:** owner's mission lifecycle (Compose → Execute → Observe → **Reflect** →
Next); §F-6; stance laws (noticing-not-composing — closure is observation, not
cheerleading); ADR 0024 C5 (new signals need explicit rulings — this is one).

### D9 — Mission success = evidence produced, not items completed. *(owner addition)*
A mission succeeded if it **reduced uncertainty in the learner model**: pass confirms,
fail confirms the hypothesis too, an explicit skip is itself a signal. Completion
rate is therefore **not a KPI**, never appears in learner-facing copy as a target,
and is never fed into any engagement mechanic.
**Honesty guard:** v1 has no quantified uncertainty to literally measure, so the v1
operational proxy is: *did the mission produce new evidence or explicit signals that
changed at least one observation/prior?* The real success metric stays the locked
north star — **next-attempt-improved-after-intervention** — measured over missions.
We do not claim "uncertainty reduction" as a number until the learner model can
actually compute one (same discipline as the readiness-% cut in D2).
**Evidence:** owner's Result A/B/C analysis ("still fail bhi useful — hypothesis
confirm hui"); §F-6; C8 (no manufactured certainty — including in our own metrics);
Discovery north-star.

### D10 — Mission Sovereignty. *(owner addition, at sign-off)*
> *A composed mission is a stable learner contract. Observations may evolve during
> the day, but the mission changes only through explicit learner action ("Refresh
> Plan") or the next composition cycle.*

Mission is a **snapshot/contract**; observation is **continuously-evolving reality**
— intentionally separate concepts. A learner who races past the mission (8 extra
challenges in the afternoon) sees the same mission all day; at closure Lucy
acknowledges it without apology or re-planning: "Aaj tum mission se bahut aage nikal
gaye — kal ka mission is naye evidence par compose hoga." Lucy never says "sorry,
maine plan change kar diya."
**One reconciliation with D1 (recorded so the two never conflict):** D1's
*catastrophic invalidation* (mission target deleted/unpublished) remains the sole
non-learner exception — a contract item that no longer exists cannot be held open;
the composer drops that item and only that item, and the closure note says why.
**Evidence:** D1 (day-pinning is D10's mechanism); §F-5 (learner agency — the
learner may outrun the plan, and that is celebrated as autonomy, never corrected);
owner: "Mission ek contract hai. Observation reality hai."

## §2 — Open questions — RESOLVED (owner review round 1, 2026-07-30)

- **OQ-A → day-pinned.** Folded into D1: evidence cutoff at day start; exceptions =
  learner "Refresh Plan" + catastrophic invalidation only. Owner reason: a plan that
  reshuffles mid-day breaks trust; the planner must be calm.
- **OQ-B → constraint-aware budget.** Folded into D2: available time is an upper
  bound on composition, never a duration claim. Bands in experiment config.
- **OQ-C → two phases.** **Phase 1 (ships first): simple form** — goal, experience,
  available time, schedule (constraints + mode; the high-confidence classes).
  **Phase 2: conversation** — Lucy elicits actual skill history ("kaunsi backend
  technologies actually use ki hain? kab? production ya personal?") mapped onto the
  **canonical skill graph** — star self-ratings are **rejected** as weak evidence.
  Elicitation may be conversational, but what gets *recorded* as a prior must be
  shown back to the learner, inspectable and correctable ("maine note kiya: FastAPI
  — production, recent") per C4. Phase 2 sequencing depends on canonical skill
  coverage (OQ#2, skill tagging — still the critical path).

## §3 — Non-goals of v1

No interview-mode packaging (mock interview stays as-is until the practice engine
exists). No Technology Explorer / concept browse (blocked on skill tagging, OQ#2).
No readiness or knowledge/application scores. No streaks, no gamification, no new
telemetry capture beyond D8's explicit skip/complete signal. No dissolving the Learn
library — browse remains first-class (P1's "never steered" side). No LLM anywhere in
composition or closure.

## §4 — Parked for later (owner future thoughts, recorded so they aren't relitigated)

- **Three-horizon dashboard (Today / This Week / Long-term Goal).** Direction agreed;
  parked until the mission loop has real usage. One standing caution when it lands:
  horizons must show the **plan**, never predicted outcomes — "Target: October" as a
  displayed promise is exactly the expected-outcome copy ADR 0024 OQ-2 ruled out
  (C8). "This week: finish Path 2" (plan) is fine; "you'll be interview-ready by
  October" (prediction) is not.
- **Graduation mechanics (P1 clause):** at what evidence threshold does mission
  planning shift toward the learner. Needs the learner model to mature first.
- **Evidence-lint for Lucy copy (owner-flagged, far future).** A deterministic check
  over learner-facing copy: claims about the learner must cite evidence ("your last
  five authentication challenges passed, so…" ✅; "you're interview ready" ❌).
  Same governance as LLM reviewers: flags, never mutates; could join content-review
  automation someday. Not scheduled.
- **"Mission Memory" (future ADR, owner-flagged).** One-day-lookback continuity:
  today's composition and Lucy's opening/closing lines may reference *yesterday's
  mission and reflection* ("kal tumne review intentionally skip kiya tha, isliye aaj
  sirf 3 MCQs"). Not long-term memory, not personality — evidence continuity across
  exactly one cycle. Most of the raw material already exists (D8 skip signals + D1
  next-day composition); the ADR is about what Lucy may *say* across the day
  boundary. Parked until the mission loop has real usage.

## §5 — The claim rule (owner, at sign-off — product culture)

> **If we cannot honestly support a claim with evidence, we don't make the claim.**

This is the single principle behind every cut in this contract (readiness %,
unevidenced confidence labels, learning styles, streaks, autoplay decisions, fake
time estimates, "You are Intermediate"). Many AI products optimize for looking
smart; Praxis optimizes for being truthful. New proposals should expect to be tested
against this line first.
