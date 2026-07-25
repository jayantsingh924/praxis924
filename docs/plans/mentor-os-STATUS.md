# Mentor OS — STATUS

> **Single entry point for Mentor OS. Read this first.**
> For *progress* questions (what's implemented / prod-ready / dormant / blocked), the
> **📊 Readiness Dashboard below is the single source of truth.**

## State: 🟢 v1 COMPLETE & CLOSED (product-owner-declared, 2026-07-25)

> **Mentor OS v1 — the ENGINE + reference implementation — is officially complete and closed**,
> after a dedicated final audit (dead code, security, performance, rollback, documentation).
> **Further work is evolution only — no architecture redesign without a demonstrated limitation.**
> This does **not** mean the Praxis924 AI Mentor *experience* is done — Journey View, weekly/
> monthly reviews, interview readiness, push/email, richer Lucy phrasing, and multi-curriculum
> onboarding are the next chapter, built *on top of* this closed engine (see "What's next" below).

### Design lineage (unchanged, still frozen)

| | |
|---|---|
| **Discovery** | ✅ Complete (8 sessions) |
| **Constitution** | ✅ Frozen **v1.0** — 8 articles, D1–D49, P1–P9 → [`mentor-os-discovery/01-decisions-ledger.md`](mentor-os-discovery/01-decisions-ledger.md) |
| **Specification** | ✅ Frozen **v1.0** — 9 specs, INV-1–64 → [`mentor-os-specs/README.md`](mentor-os-specs/README.md) |
| **ADRs** | ✅ [0018](../decisions/0018-mentor-os-skill-graph-schema.md) (skill graph — **+ Amendment 1**: two-level canonical/framework skill model, supersedes the original framework-scoped design), [0019](../decisions/0019-mentor-os-learner-skill-state.md) (learner state), [0020](../decisions/0020-lucy-mentor-os-integration-contract.md) (Lucy delivery layer + moat) |
| **Implementation** | ✅ Complete — see the dashboard below |

## 📊 Mentor OS Readiness Dashboard

> **The living, single source of truth for Mentor OS progress. Last reconciled: 2026-07-25**
> (through the official v1 closure + final audit — commits `46abeed`..`26dc740` on
> `docs/knowledge-system`). Current canonical orientation doc:
> [`architecture/subsystems/mentor-os.md`](../architecture/subsystems/mentor-os.md).

### At a glance

| Question | Answer |
|---|---|
| Engine (mastery → diagnosis → plan) | ✅ **Complete** (Specs 1–5, deterministic, tested, live-verified) |
| Skill model | ✅ **Two-level canonical/framework** (ADR 0018 Amendment 1) — supersedes the original framework-scoped design |
| Delivery (Lucy presence) | ✅ **Complete** — backend + frontend both live, browser-verified |
| Reference implementation | ✅ **Activated**: `Building REST APIs with FastAPI`, 5 canonical skills, 60 exercises tagged |
| Mastery backfill (rollout tool) | ✅ **Built** — idempotent, replay-only (`backfill_mastery_state.py`) |
| Proactive (push) | 🟡 Restraint Gate built + tested, **flag OFF** — producers/channels are Phase B, not started |
| Production state | **Deploys dormant** — nothing fires until a curriculum is deliberately skill-tagged |
| Curriculum onboarding | ✅ **Documented as a template task**, not an architecture task → [onboarding runbook](../ops/mentor-os-curriculum-onboarding.md) |

### Component matrix — what is implemented?

| Component | Contract | Code | Status | Prod state |
|---|---|---|---|---|
| Skill graph — two-level canonical/framework | Spec 1 · ADR 0018 (+Amendment 1) | `models/skill.py`, `skill_repository` | ✅ | dormant until tagged; **live for FastAPI** |
| Learner state + mastery (BKT×decay, single-writer) | Specs 1–2 · ADR 0019 | `mastery_service` / `mastery_repository` | ✅ | **live** (FastAPI path) |
| Mastery backfill (replay pre-tagging attempts) | ADR 0019 (rollout) | `mastery_repository.rebuild_and_persist`, `backfill_mastery_state.py` | ✅ | ready; run per curriculum activation |
| Assertion Policy (state + rung gating) | Spec 3 | `assertion_service` | ✅ (pure) | **live** |
| Diagnosis Engine (prerequisite-first, redirects to the real root) | Spec 4 | `diagnosis_service` | ✅ | **live**, verified |
| Action Planner + `learner_daily_plan` (named, actionable, deduped items) | Spec 5 | `planner_service` | ✅ | **live** |
| Observe log + single-writer emitter | ADR 0020 | `learner_event` / `mentor_events` | ✅ | **live** |
| Contextual producers | ADR 0020 | daily plan ✅ · mastery milestone ✅ · lesson completed ✅ | ✅ | live. `assessment_failed`/`returned_after_gap` — ⬜ not started (Phase B) |
| Lucy delivery layer (presence, continuity, actionable lesson links) | ADR 0020 | `mentor_delivery` | ✅ | **live** |
| `GET /mentor/presence` (learner-scoped, read-only, auth-tested) | ADR 0020 | `api/v1/mentor.py` | ✅ | **live** |
| Restraint Gate (silence-default, budget, safety bypass) | Spec 7 · ADR 0020 | `restraint_gate` | ✅ core, tested, **`PROACTIVE_ENABLED=False`** | flag OFF (correct — zero producers exist) |
| Frontend Lucy component (dashboard card + floating indicator) | ADR 0020 | `lucy-presence.tsx`, `lucy-launcher.tsx` | ✅ **live, browser-verified** | — |
| Justification Object | Spec 6 | — | ⬜ | Phase B — needed before flag-ON |
| Measurement Engine (did it work?) | Spec 8 | — | ⬜ | Phase B |
| Lucy chat tools (`todays_plan()`, `skill_state()`) | Spec 9 · ADR-I | — (not in `lucy_tools`) | ⬜ | future (chat joining the same spine) |
| Push producers + channels (notif/email) | ADR 0020 | — | ⬜ | Phase B, gate stays OFF until built + validated |

### Flag-ON checklist — before `PROACTIVE_ENABLED=True` (all required, none started)

1. ≥1 push producer built **and validated** (revision-due is the natural first).
2. **Justification wiring (INV-48):** every sanctioned push carries a JustificationObject +
   `recommendation_id` → **Spec 6 is a hard prerequisite of flag-ON**, not just a nicety.
3. **Outcome recording (INV-49):** accepted / dismissed / ignored persisted, Unknown-preserved.
4. Per-day sent-count persistence (the budget needs real state, not a caller-supplied int).
5. Channel delivery reuses the existing notification/email services (L8 — Lucy picks the channel).

### What's next (product/UX evolution, not architecture)

The engine is closed; these build **on top of it**, per the onboarding runbook / subsystem doc:

1. **Beta stabilization + Learner Experience** — current focus, a separate, active workstream.
2. **Second curriculum onboarding** — evidence-mapping onto the existing canonical skills; a
   template task now (see the onboarding runbook), not a design task.
3. **Journey View** — Lucy's longitudinal "here's where you stand" view (needs a second live
   path to render true, non-trivial numbers).
4. **Spec 6 Justification Object** → **Spec 8 Measurement** → **push producers + flag-ON** —
   Phase B, in that dependency order, not started.
5. **Spec 9 Lucy chat tools** — chat joins the presence spine.

**Working mode note (historical):** the "Builder / Architecture & Documentation" parallel-session
split that authored this dashboard is superseded by whatever working mode the product owner is
running today (e.g. an LX-focused stream is active as of this reconciliation) — this file stays
the reconciliation point for Mentor OS specifically regardless of who's running which stream.

## Where things live (logical structure)

- **Constitution** (product law) → [`mentor-os-discovery/`](mentor-os-discovery/) (`01-decisions-ledger.md` + session narratives)
- **Specifications** (engineering design) → [`mentor-os-specs/`](mentor-os-specs/) (`01`–`09` + README)
- **ADRs** → [0018](../decisions/0018-mentor-os-skill-graph-schema.md) (+ Amendment 1),
  [0019](../decisions/0019-mentor-os-learner-skill-state.md), [0020](../decisions/0020-lucy-mentor-os-integration-contract.md)
- **Vision / why** → [`../product/mentor-engine-vision.md`](../product/mentor-engine-vision.md) (historical — see its own superseded banner)
- **Current orientation (code + ownership)** → [`../architecture/subsystems/mentor-os.md`](../architecture/subsystems/mentor-os.md)

## 🚫 Do not reopen

Discovery and design are **officially complete.** No more philosophy sessions, no new constitutional
debates. For any new Mentor OS idea, the **only** question is:

> **"Is this an implementation detail, or a Constitution/Spec change?"**

- **Implementation detail** → straight to ADR / code. No design debate.
- **Constitution/Spec change** → requires strong evidence and a new ADR/OpenSpec; the default answer is *no*.

`Constitution → Specification → ADR → Code`. A lower layer may never contradict an upper one.
