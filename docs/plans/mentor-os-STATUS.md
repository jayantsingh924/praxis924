# Mentor OS — STATUS

> **Single entry point for Mentor OS. Read this first. Do not reopen the design.**
> For *progress* questions (what's implemented / prod-ready / dormant / blocked), the
> **📊 Readiness Dashboard below is the single source of truth.**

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

## 📊 Mentor OS Readiness Dashboard

> **The living, single source of truth for Mentor OS progress** (product-owner mandate,
> 2026-07-25). Maintained by the **Architecture & Documentation stream**; reconciled after every
> Builder milestone. **Last reconciled: 2026-07-25** (through `fd83913`, Restraint Gate).

### At a glance

| Question | Answer |
|---|---|
| Engine (truth → diagnosis → plan) | ✅ **Implemented** (Specs 1–5, deterministic, tested) |
| Delivery (Lucy presence) | ✅ Backend implemented · 🟡 **frontend in progress** (Builder) |
| Proactive (push) | 🟡 Restraint Gate built, **flag OFF** — producers/channels pending |
| Production state | **Deploys dormant** — code ships safely; nothing fires for untagged content |
| The single activation switch | **Content skill-tagging** (`exercises.skill_id` exists, content not yet tagged) |

### Component matrix — what is implemented?

| Component | Contract | Code | Status | Prod state | Activates when |
|---|---|---|---|---|---|
| Skill graph (`skill_nodes/edges`, content tagging) | Spec 1 · ADR 0018 | `models/skill.py` | ✅ | dormant | content is skill-tagged |
| Learner state + mastery (BKT×decay, single-writer) | Specs 1–2 · ADR 0019 | `mastery_service` / `mastery_repository` | ✅ | dormant | tagged attempts start flowing |
| Assertion Policy (state + rung gating) | Spec 3 | `assertion_service` | ✅ (pure) | dormant | consumers receive real state |
| Diagnosis Engine (prerequisite-first) | Spec 4 | `diagnosis_service` | ✅ | dormant | same |
| Action Planner + `learner_daily_plan` | Spec 5 | `planner_service` | ✅ | dormant (plans empty) | same |
| Observe log + single-writer emitter | ADR 0020 | `learner_event` / `mentor_events` | ✅ | **live** (`lesson_completed` fires already — no tagging needed) | now / tagging for the rest |
| Contextual producers | ADR 0020 | daily plan ✅ · mastery milestone ✅ · lesson completed ✅ · `assessment_failed`, `returned_after_gap` ⬜ | 🟡 | partial | remaining producers |
| Lucy delivery layer (presence, continuity, `lead`) | ADR 0020 | `mentor_delivery` | ✅ | live, answers `warming_up` | non-empty plans |
| `GET /mentor/presence` (learner-scoped, read-only) | ADR 0020 | `api/v1/mentor.py` | ✅ | **live** | — |
| Restraint Gate (silence-default, budget, safety bypass) | Spec 7 · ADR 0020 | `restraint_gate` | ✅ core, **`PROACTIVE_ENABLED=False`** | flag OFF | flag-ON checklist below |
| Frontend Lucy component (one evolving identity) | ADR 0020 | `mentor-service.ts` (in flight) | 🟡 **Builder active** | — | lands with Builder milestone |
| Justification Object | Spec 6 | — | ⬜ | — | next engine slice |
| Measurement Engine (did it work?) | Spec 8 | — | ⬜ | — | Phase B |
| Lucy chat tools (`todays_plan()`, `skill_state()`) | Spec 9 · ADR-I | — (not in `lucy_tools`) | ⬜ | — | after presence UI |
| Push producers + channels (notif/email) | ADR 0020 | — | ⬜ | — | Phase B, gate ON |

### Flag-ON checklist — before `PROACTIVE_ENABLED=True` (all required)

1. ≥1 push producer built **and validated** (revision-due is the natural first).
2. **Justification wiring (INV-48):** every sanctioned push carries a JustificationObject +
   `recommendation_id` → **Spec 6 is a hard prerequisite of flag-ON**, not just a nicety.
3. **Outcome recording (INV-49):** accepted / dismissed / ignored persisted, Unknown-preserved.
4. Per-day sent-count persistence (the budget needs real state, not a caller-supplied int).
5. Channel delivery reuses the existing notification/email services (L8 — Lucy picks the channel).

### What still blocks the complete Mentor experience? (ordered)

1. **Content skill-tagging** — the single activation switch for the entire engine chain.
2. **Frontend Lucy component** — Builder in progress; presence becomes visible here.
3. **Spec 6 Justification Object** — learner-facing "why" + flag-ON prerequisite.
4. **Push producers + flag-ON checklist** → first earned proactive push.
5. **Spec 8 Measurement** — closes the loop (north-star metric: next-attempt-improved).
6. **Spec 9 Lucy chat tools** — chat joins the same spine (`todays_plan()`, `skill_state()`).

**Working mode (permanent, owner-mandated 2026-07-25):** two parallel sessions — **Builder**
(implementation: backend, frontend, APIs, tests, migrations) and **Architecture & Documentation**
(ADRs, vision, Constitution consistency, design reviews, this dashboard, drift detection). Docs may
momentarily trail the code; this dashboard is the reconciliation point.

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
