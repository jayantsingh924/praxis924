# 0020. Lucy — the Persistent Mentor Delivery Layer (event-driven)

**Status:** PROPOSED (expanded per product-owner direction). Phase 2 deterministic engine complete, unblocking this.
**Date:** 2026-07-24
**Builds on:** [Constitution v1.0](../plans/mentor-os-discovery/01-decisions-ledger.md) (D1, D3, D4, D26, D34, D39–D44, P7, P8, north-star #1/#2),
[Spec 5 — Planner](../plans/mentor-os-specs/05-action-planner.md), [Spec 7 — Intervention/Restraint](../plans/mentor-os-specs/07-intervention-engine.md),
[Spec 9 — Lucy](../plans/mentor-os-specs/09-lucy-interface-contract.md), [ADR 0019](0019-mentor-os-learner-skill-state.md).
**Note:** this expansion **initiates Phase B** (the Observe Engine / `learner_events` log). The Constitution anticipated this — proactive turns ON in Phase B (INV-51) — and it is a conscious product-owner phase decision.

## Context

Lucy grows from a chat tool into a **persistent, platform-wide AI mentor**: present on the dashboard,
learning pages, and progress pages, and *proactively* communicating (reminders, summaries, celebrations,
revision nudges) — **without ever computing intelligence herself.**

> **Lucy is the face. Mentor OS is the brain.** Every decision comes from Mentor OS; Lucy delivers it.

## The moat clarification (product owner, 2026-07-25)

The product moat is **not** Mentor OS alone and **not** Lucy alone:

- an engine alone is **invisible** — with a basic chatbot surface the learner never perceives the
  intelligence;
- a personality alone is **copyable** — without the engine behind it, Lucy is a ChatGPT wrapper.

**The moat is the combination:**

```
Mentor OS (intelligence) + Lucy (persistent presence) = Personal AI Mentor
```

North-star framing (the documentation-level identity of the product):

> **Lucy is not a chatbot. Lucy is the visible personality of Mentor OS.**
> **Mentor OS is the invisible intelligence behind Lucy.**

The learner should continuously feel that a real mentor is accompanying their journey across the
platform. Presence must always be **useful, never distracting**; every proactive interaction is
justified by Mentor OS and obeys the Constitution's restraint principle (Article VII — enforced
below as L9).

**Tone contract — "Lucy notices me, never pesters me":**

- ❌ guilt: *"You missed yesterday."*
- ✅ value: *"I think a quick 15-minute revision will help today, because your SQLAlchemy retention
  is starting to drop."*

A message ships with an engine-derived reason (evidence → why → action) or it does not ship.

*Reconciliation with Spec 9 INV-64 / L12 (Lucy replaceable):* no conflict — replaceability is an
*engineering* invariant (swap the model/delivery layer, engine outputs unchanged), while this
clarification is a *product* statement: the presence **layer** is pillar-level and product-essential,
even though any particular implementation behind it stays swappable. Competitors can embed
ChatGPT/Gemini; an **engine-backed, always-present, restraint-driven** mentor is the hard-to-copy part.

*Roadmap candidates this framing adds* (beyond the event table below — each needs its own proposal
before build): **Interview Readiness Test · Quarterly Benchmark** (Weekly Review and Monthly
Assessment already map to `weekly_summary` / `monthly_report` / `assessment_due`).

## The reconciliation that governs everything: Presence vs Push

The Constitution's Restraint article (D39 silence-default, D43 budget, D44 compete, P7 "the highest form
of mentoring is knowing when not to intervene," P8 "attention is scarce," D3 "optimize learning, not
engagement") would forbid a naive firehose of daily/weekly/monthly/celebration messages. The resolution:

| Mode | What | Cost model |
|---|---|---|
| **Ambient presence** (pull) | Dashboard/learn/progress **cards & widgets** the learner sees when they visit; the daily plan; skill state | **Free & unlimited** — the learner came to us; no interruption |
| **Proactive push** (interrupt) | Notifications, email, push, reminders, celebrations, inactivity nudges | **Restraint-gated** — each must clear the Intervention Engine (budget, ranking, value>cost); silence is the default |

**Persistent presence is unlimited; every proactive push is earned.** This is the line that makes an
always-present mentor a mentor and not a nag.

## Three interaction modes (product owner, 2026-07-25)

**The default state of Lucy is presence, not interruption.** The learner should feel *"I am never
learning alone"* — an **emotional product goal**, not just a UI goal. Three modes, ascending restraint:

1. **Ambient Presence (default · zero interruption).** Dashboard mentor card, learning-page companion,
   progress-page insights, daily greeting, current goal, today's focus, encouragement. Always there when
   the learner looks; never pushes. Free — no gate.
2. **Contextual Guidance (action-triggered · in-context).** Appears only when the learner *does* something —
   finishes a lesson, fails an assessment, completes a milestone, returns after a gap. Mentor OS supplies
   the reasoning (evidence→why→action); Lucy presents it naturally, *in the flow the learner is already in*.
   Not a push — no notification.
3. **Proactive Intervention (highest restraint).** The only mode that *interrupts*. Passes the Intervention
   Engine (Spec 7); fires only when the expected learning benefit justifies the interruption. Channels:
   email, push, future mobile.

Machinery mapping: **Ambient + Contextual are `mode ∈ {ambient, contextual}`** (rendered as presence /
in-context cards, **no gate**); **Proactive is `mode='push'`** (through the Restraint gate). Contextual events
(`lesson_completed`, `assessment_failed`, `returned_after_gap`, `milestone_reached`) carry the Mentor OS
reasoning and surface in-context — never as a notification.

## Continuity — longitudinal, not session-based (product owner, 2026-07-25)

Lucy should feel **alive**, not like a notification feed — the learner is *continuing a relationship*,
not starting a new chat each day. Every presence card carries **continuity**: yesterday's plan, last
week's struggle, past achievements (*"Yesterday we planned Dependency Injection — you're halfway";*
*"Last week SQLAlchemy was hard; ready to retry";* *"You reached your first mastery milestone."*).

**Crucially, Lucy stores no memory of its own.** Continuity is *derived* from Mentor OS's longitudinal
record — the append-only `learner_events` log, the daily-plan history, and the mastery state/trend —
read at presence time. This upholds north-star #1 (**one learner model, no parallel store**): "Lucy
remembers" means "Lucy reads the spine and narrates the evolving story." Mentor OS is the source of
truth; Lucy only communicates it. (This is the Phase-C **Mentor Memory** capability; its *foundation* —
reading the longitudinal record — is buildable now.)

## One Lucy — a single evolving identity, not many widgets (product owner, 2026-07-25)

The mentor card is **not a widget** — it is **Lucy's home inside the app.** Across every surface
(dashboard, learn, progress, assessment) the learner meets the **same Lucy**, whose content evolves with
Mentor OS state: greeting → today's focus → current mission → progress → encouragement → warnings →
celebrations → weekly recap → monthly growth → interview readiness → revision reminders. **One component,
continuously changing** — not a proliferation of separate UI pieces. The learner never thinks "a dashboard
widget"; they think **"this is Lucy."**

Backend expression: the presence contract carries a single **`lead`** — the facet Lucy surfaces now
(`warming_up` / `celebration` / `focus` / `warning` / `recap`) — chosen deterministically from Mentor OS
state + events. The frontend renders **one** Lucy component driven by `lead` + content.

**Roadmap (noted, NOT yet built): a permanent floating Lucy avatar** on every page (companion-character
style) — never intrusive, always present; click → chat, current mission, today's plan, last conversation,
progress, quick help. A candidate signature UI for Praxis924; needs its own proposal before build.

## Governing rules (locked)

1. **Lucy never computes intelligence.** She reads Mentor OS events + outputs and delivers them (D34).
2. **Mentor OS is UI-agnostic** — it emits **events**, never renders, never picks a channel, never imports a channel/UI module.
3. **Lucy owns delivery** — channel selection, timing, framing, motivation, conversation.
4. **Every proactive push passes the Restraint gate** (Spec 7 / D39–D44). Ambient presence does not (nothing to gate — no interruption).
5. **Everything is an event** (north-star #2): Mentor OS appends to the append-only `learner_events` log.
6. **One learner model** (north-star #1): events key off `user_id` (+ optional `skill_id`/`lesson_id`), never a parallel store.
7. **Lucy is replaceable** — swap the delivery layer (or Lucy's model) and no engine behaviour changes.

## Architecture — three layers, one-way flow

```
┌ Mentor OS engine (UI-agnostic) ┐   emits    ┌ Restraint gate ┐  sanctioned  ┌ Lucy delivery layer ┐   renders   ┌ Channels ┐
│ mastery · diagnosis · planner  │──events──►│ (Spec 7: budget,│────────────►│ channel select +    │───────────►│ cards·widgets·chat│
│ (+ Phase-B signal generators)  │  append   │  rank, silence) │   pushes     │ framing (phrases,   │            │ ·notif·email·push │
└────────────────────────────────┘           └────────────────┘   only       │ never invents D34)  │            └──────────────────┘
             │ append-only learner_events (Observe log, §9.2) ─ the single source of events
```

- **Ambient** events (daily_plan_generated, mastery state) bypass the gate → rendered as **presence** (cards/widgets) the learner pulls.
- **Push** events (revision_due, inactivity, celebration, summaries) go **through** the gate → only survivors become notifications/email/push.

## Event model — `learner_events` (append-only, the Observe log)

```
learner_events   (implemented — models/learner_event.py, 2026-07-25)
  id, user_id (FK CASCADE), skill_id?, lesson_id? (plain UUIDs, NO FK — an event is a
  historical record and must outlive the content it references),
  event_type (String), mode ('ambient' | 'contextual' | 'push'; default 'push' = fail-closed,
  an unlabelled event lands on the gated side), payload (JSONB), engine_version, occurred_at (tz)
  -- append-only (immutable); single writer = mentor_events.emit (AST-guarded, like p_known)
  -- `consumed_at` from the original sketch is DEFERRED to push delivery (Phase B): presence is
  --  pull-based, so there is nothing to mark consumed yet
```

| event_type | Producer | Mode | Phase |
|---|---|---|---|
| `daily_plan_generated` | Planner (Spec 5, **done**) | ambient | ✅ **implemented** |
| `mastery_milestone` | Mastery single-writer, on first `p_known` threshold crossing (**done**) | contextual | ✅ **implemented** |
| `lesson_completed` | progress repo, on completion (**done**; best-effort, never breaks the write) | contextual | ✅ **implemented** |
| `assessment_failed` / `returned_after_gap` / `milestone_reached` | registered contextual types | contextual | producers pending |
| `revision_due` | forgetting-curve detector (retrievability < τ) | push | Phase B |
| `assessment_due` | adaptive-assessment selector | push | Phase B/C |
| `goal_achieved` / goal progress | Goal Engine | push | Phase B |
| `inactivity_detected` | activity signal (Observe) | push | Phase B |
| `weekly_summary` / `monthly_report` | scheduled aggregator (DBOS @scheduled) | push | Phase B |
| `risk_detected` | multi-signal (burnout/consistency) | push | Phase C |

## Delivery mechanism

- **`learner_events` is the single source of truth** for events (append-only). The Lucy delivery layer is a
  **consumer** of it. This aligns with Constitution §9.2 and reuses proven infra:
- **Real-time fan-out** reuses the existing **Redis pub/sub backplane** (the messaging pattern) so a card
  appears live; **scheduled** events (weekly/monthly, revision sweeps) use a **DBOS `@scheduled` job** (the
  streak-reminder pattern). **Channels reuse** the existing notification service, email service, and PWA push.
- Mentor OS **only appends events**; it never calls a channel. The delivery layer maps event → channel(s).

## Channel selection (Lucy's job, deterministic rules)

`daily_plan_generated → dashboard card` · `mastery_milestone → in-app celebration card (+ optional notif)` ·
`revision_due → notification` · `weekly_summary → email` · `inactivity_detected → gentle notification` — all
push rows first cleared by the Restraint gate. Framing (tone, encouragement) is Lucy's; **facts come from the
event payload / Mentor OS outputs, never invented** (D34).

## Invariants (extend L1–L6)

| # | Invariant | From |
|---|---|---|
| L7 | **Mentor OS emits events but imports no channel/UI module** (build test: engine packages never import notification/email/push/frontend). | D26, "no UI coupling" |
| L8 | **Lucy owns channel selection**; Mentor OS never names a channel. | separation |
| L9 | **Every proactive push passes the Restraint gate**; ambient presence needs no gate. | D39–D44, P7, P8, D3 |
| L10 | **`learner_events` is append-only / immutable.** | north-star #2 |
| L11 | **One learner model** — events key off `user_id`(+skill/lesson); no parallel store. | north-star #1 |
| L12 | **Lucy replaceable** — swapping the delivery layer/model changes no engine output. | D1 |

## Phasing (honest — what's buildable when)

- **Now (finishes Phase 2 surface + starts Phase B backbone):** `learner_events` log; emit `daily_plan_generated`
  (+ a small `mastery_milestone` detector); the delivery layer + Restraint gate; the **ambient in-app card /
  dashboard widget** channel; persistent Lucy presence on dashboard/learn/progress (frontend reads a
  mentor-cards API). All Restraint-gated for push, free for presence. **Still dormant in prod until content is
  skill-tagged** — no events fire for untagged content.
- **Phase B:** the signal *producers* — inactivity (Observe/activity), revision-due (forgetting detector),
  goal tracking (Goal Engine), weekly/monthly scheduled aggregators — and the notification/email/push channels
  for them.
- **Phase C:** risk/burnout detection, monthly reports, adaptive-assessment invitations.

## Consequences

- Proactive turns **ON** (INV-51 flag flips) but **every push is Restraint-gated** — persistent presence, not spam.
- Touches live surfaces (dashboard, notifications, email, push) via **existing** services; Mentor OS stays fully
  decoupled (L7). Lucy becomes a platform-wide layer and **remains replaceable** (L12).
- The engine (mastery/diagnosis/planner) stays **deterministic**; only Lucy's prose is LLM.

## Out of scope

- Specific frontend widget visual design (Lucy/frontend layer). · Career engine, interview sim (Phase D).
