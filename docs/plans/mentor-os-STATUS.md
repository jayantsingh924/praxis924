# Mentor OS — STATUS

> **Single entry point for Mentor OS. Read this first. Do not reopen the design.**

## State: 🟢 PHASE A IMPLEMENTATION — R&D stream (2026-07-24)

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
| **ADRs** | ⬜ Not started (A–I, mechanical — scoped in each spec) |
| **Implementation** | ⬜ Not started (0%, intentional) |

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
