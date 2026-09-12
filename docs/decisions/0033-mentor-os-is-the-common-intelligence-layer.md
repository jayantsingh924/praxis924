# ADR 0033 — Mentor OS is the common intelligence layer (and, later, an extractable one)

**Status:** Accepted — **direction, not a refactor mandate**
**Date:** 2026-08-24
**Owner ruling.** Recorded verbatim in intent so future sessions do not re-litigate it.
**Related:** [0018](0018-mentor-os-skill-graph-schema.md) (skill graph) ·
[0019](0019-mentor-os-learner-skill-state.md) (single writer) ·
[0020](0020-lucy-mentor-os-integration-contract.md) (Lucy = voice) ·
[0026](0026-engine-decides-evidence-proves-lucy-speaks.md) (engine decides) ·
[0032](0032-diagnostic-evidence-contract.md) (diagnostic evidence) ·
[subsystems/mentor-os.md](../architecture/subsystems/mentor-os.md)

## The problem this prevents

Every new intelligence-shaped feature is a fork in the road: it can either *make Mentor OS
more capable*, or it can quietly become **its own little decision system** with its own
private view of the learner. The second option is always locally easier and globally corrosive —
it is how a product ends up with five components that each "know" the learner and disagree.

ADR 0019's north-star ("one learner model, no parallel store") already forbids a second
*store*. This ADR extends the same discipline to *decisions*.

## Phase 1 (now) — Mentor OS is the common decision authority inside Praxis

Mentor OS should progressively become the central brain with access to the learner's relevant
context: goal, intent, skill graph, evidence, mastery, content availability, learning history,
diagnosis, progress. Major decisions are made **through** it:

```
Onboarding → Goal understanding → Skill interpretation → Content/Journey
           → Diagnostic → Mastery → Mission → Intervention
```

**This does NOT mean one giant LLM call.** Deterministic engines, policies, graphs, mastery
calculations and specialised capabilities REMAIN SEPARATE MODULES — that separation is a
feature (testable, cheap, explainable, no quota coupling). Mentor OS is the **coordinator and
decision authority** that consumes their outputs, not a monolith that absorbs their code.

### Capabilities vs. competing brains — the distinction that matters

A specialised component like **JD extraction is a capability/tool used by Mentor OS**, not a
rival intelligence system:

```
JD → specialised extraction capability → grounded/canonical interpretation
   → Mentor OS decision → Goal → Journey
```

The extractor answers *"what does this document say?"*. Mentor OS answers *"given everything
known about this learner, what should happen next?"*. Those are different questions and the
second one has exactly one owner.

## Phase 2 (LATER — explicitly NOT NOW) — extractable service

Once Mentor OS is mature inside Praxis, its stable contracts/capabilities should be
extractable into an independent reusable service/API/SDK:

```
Mentor OS → API/SDK → Praxis + other LMS / AI / learning applications
```

Another application would supply user/context/evidence and ask *"given everything known about
this learner, what should happen next?"*.

> 🚫 **Do NOT build the external service abstraction now.** We are in Phase 1. Build Mentor OS
> deeply and correctly inside Praxis first. The Phase 2 obligation is only this: **keep the
> contracts and intelligence boundaries future-safe** so extraction stays possible — do not
> pay abstraction cost today for a consumer that does not exist.

## The practical rule (apply before writing any new intelligence/decision feature)

> **"Does this make Mentor OS more intelligent/common, or am I accidentally creating another
> independent mini-brain?"**

Prefer the first. **If the second genuinely seems necessary, STOP and flag it before
implementation** — that is a decision to be made deliberately and out loud, not discovered
later in a diff.

## What this ADR does NOT authorise

- ❌ **It is not a rewrite trigger.** Goal Engine, Journey Authority, Diagnostic, Content
  Coverage and the existing Mentor OS contracts are **preserved as shipped** unless a
  *concrete, demonstrated conflict* is found. "Direction says centralise" is not a conflict.
- ❌ **It does not license moving working code into Mentor OS opportunistically.** Migration
  happens when a real decision needs shared context it cannot honestly get otherwise.
- ❌ **It does not override [subsystems/mentor-os.md](../architecture/subsystems/mentor-os.md)'s
  "v1 COMPLETE — evolution only, no architecture redesign without a demonstrated limitation."**
  This ADR sets *where evolution points*, not permission to redesign.

## Debugging corollary — root-cause before re-architecting

When a specialised capability produces a wrong result (e.g. the `.NET/C#` JD extraction
returning incorrect requirements), **find the actual source of the wrong output first**. A bad
extraction is usually a bug in the extractor, its prompt, or its grounding data — not proof
that extraction belongs inside Mentor OS. Moving a broken component under a different owner
relocates the bug and adds coupling. Root-cause first; re-home only if the root cause really
is "this decision needed context only Mentor OS has".
