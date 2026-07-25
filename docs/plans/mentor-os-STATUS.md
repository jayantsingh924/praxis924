# Mentor OS — STATUS

> **Single entry point for Mentor OS. Read this first. Do not reopen the design.**

## State: 🟢 PHASE A IMPLEMENTATION + PHASE B BACKBONE — R&D stream (2026-07-25)

> **Product owner authorized Phase A implementation as a parallel R&D stream with Lucy (2026-07-24).**
> The **design is still frozen** — Constitution (D1–D49) + the 9 specs are the *contract*, not open for
> re-debate. "Do not reopen the design" still holds: **implement the frozen design, don't re-litigate it.**
> Implementation proceeds via ADRs (Constitution → Spec → ADR → Code). First ADR:
> [0018 — Skill Graph Schema](../../decisions/0018-mentor-os-skill-graph-schema.md).

### (prior state, retained) 🧊 DESIGN COMPLETE — FROZEN (2026-07-24)

| | |
|---|---|
| **Discovery** | ✅ Complete (8 sessions) |
| **Constitution** | ✅ Frozen **v1.0** — 8 articles, D1–D49, P1–P9 → [`mentor-os-discovery/01-decisions-ledger.md`](mentor-os-discovery/01-decisions-ledger.md) |
| **Specification** | ✅ Frozen **v1.0** — 9 specs, INV-1–64 → [`mentor-os-specs/README.md`](mentor-os-specs/README.md) |
| **ADRs** | 🟢 In progress — [0018](../decisions/0018-mentor-os-skill-graph-schema.md) (skill graph), [0019](../decisions/0019-mentor-os-learner-skill-state.md) (learner state), [0020](../decisions/0020-lucy-mentor-os-integration-contract.md) (Lucy delivery layer + moat) |
| **Implementation** | 🟢 In progress — see the 2026-07-25 progress block below |

### Implementation progress (reconciled 2026-07-25)

Built and committed, in Constitution → Spec → ADR → code order:

- **Phase 0/1:** skill graph (ADR 0018) · `learner_skill_state` + BKT×decay mastery, single-writer
  (ADR 0019, Specs 1–2 substrate).
- **Phase 2 (deterministic engine):** Assertion Policy (Spec 3, `assertion_service`) · Diagnosis
  Engine (Spec 4, `diagnosis_service`) · Action Planner + `learner_daily_plan` (Spec 5,
  `planner_service`).
- **Phase B backbone + Lucy presence (ADR 0020):** append-only `learner_events` Observe log +
  single-writer emitter (`mentor_events`) · ambient/contextual event producers (daily plan,
  mastery milestone, lesson completed) · Lucy delivery layer (`mentor_delivery` — presence,
  continuity, single evolving `lead`) · learner-scoped **`GET /mentor/presence`** API.
- **Product framing locked:** the moat = Mentor OS (intelligence) + Lucy (persistent presence);
  three interaction modes (ambient / contextual / push); "Lucy notices, never pesters"
  (ADR 0020 + [vision north-star #3](../product/mentor-engine-vision.md)).

**Not yet built:** the Restraint gate (Spec 7 `evaluate_interventions`) — **must land before the
first `mode='push'` producer** (L9/INV-47; today no push producer exists, so nothing bypasses it) ·
Spec 6 Justification Object · Spec 8 Measurement · push channels (notification/email) · the
frontend Lucy component. Dormant in prod until content is skill-tagged (no events fire).

**Working mode:** two parallel sessions — a Builder (implementation) and an Architect/Docs owner
(ADRs, vision, drift review). Docs may momentarily trail the code; this block is reconciled by the
Architect stream.

## Current blocker

**Curriculum-generation stability + beta.** The **hierarchy-schema blocker is CLEARED (2026-07-24)** —
backend Content Hierarchy V2 is frozen (tag `v2-content-architecture`) + live in prod, and Spec 1's
`framework_id` skill scope is **VERIFIED** (`Framework` is the content-owning leaf). Mentor OS's remaining
gate is curriculum stability (Content Hierarchy V2 Phase 4 AI-gen) + beta — **not** the schema. Still
parked *by design*, but the blocker is now upstream product work, not a hierarchy migration.

## Next actions (in order, when the freeze lifts)

1. **Write ADRs A–I** — mechanical, Spec → ADR, no new discussion.
2. ~~Wait for hierarchy verification~~ ✅ **DONE 2026-07-24** — `framework_id` verified; backend V2 frozen.
3. **Phase-A Build Spec + implementation**, in fixed order: **Schema → Services → APIs → UI → Tests.**

Phase A ships the **responsive daily plan**; proactive interventions are **OFF** (INV-51). Observe log,
Goal/Reflection/Memory engines are Phase B+.

## Where things live (logical structure)

- **Constitution** (product law) → [`mentor-os-discovery/`](mentor-os-discovery/) (`01-decisions-ledger.md` + session narratives)
- **Specifications** (engineering design) → [`mentor-os-specs/`](mentor-os-specs/) (`01`–`09` + README)
- **ADRs** → to be created when the freeze lifts
- **Vision / why** → [`../product/mentor-engine-vision.md`](../product/mentor-engine-vision.md)

## 🚫 Do not reopen

Discovery and design are **officially complete.** No more philosophy sessions, no new constitutional
debates. For any new Mentor OS idea, the **only** question is:

> **"Is this an implementation detail, or a Constitution/Spec change?"**

- **Implementation detail** → straight to ADR / code. No design debate.
- **Constitution/Spec change** → requires strong evidence and a new ADR/OpenSpec; the default answer is *no*.

`Constitution → Specification → ADR → Code`. A lower layer may never contradict an upper one.
