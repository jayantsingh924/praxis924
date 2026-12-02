# ADR 0029 — Dashboard IA: freeze and lessons learned

**Status:** Accepted · **Date:** 2026-08-03 · **Supersedes nothing** · **Tag:** `dashboard-ia`

Companion to [ADR 0027](0027-journey-authority-lessons-learned.md) (what next) and
[ADR 0028](0028-onboarding-freeze-lessons-learned.md) (who the learner is). This one closes
the surface that **presents** that answer for *today* — and records what went wrong when
the surface tried to become a second authority.

Contract: [`../plans/dashboard-ia-contract.md`](../plans/dashboard-ia-contract.md).
Discovery + Runtime: [`../plans/dashboard-ia-discovery-2026-08-02.md`](../plans/dashboard-ia-discovery-2026-08-02.md).
Freeze register: [`../plans/phase-freeze-register.md`](../plans/phase-freeze-register.md).

---

## 1. What the Dashboard is, in one line

> **For this learner, right now: arrange and present today's state — never decide it.**

Dashboard is **temporal** (*Abhi mujhe kya karna chahiye?*). Roadmap is **structural**
(*Main kya seekh raha hoon?*). The sorting filter that survived runtime: *Can this change
my next action today?* YES → Dashboard. NO → Roadmap.

## 2. The centre line (D7)

> **Dashboard is a Journey Authority consumer, never a competitor.**

It renders effective state. It does not derive, store, or repair journey state. Every
defect in this arc was a **consumer** or **Resume-composer** defect — `journey_authority.py`
was not reopened.

## 3. Lessons paid for in runtime

### 3.1 Fix the composer, not the consumer (OQ-1 = A)

**The bug (F4):** after quiz → review, global Resume said `all_caught_up` while the
lesson still owed practice. Scoped Authority was right; Dashboard only reads global.

**The wrong fix:** teach the Dashboard to bridge scoped vs global. That would make the
Dashboard smart — a second authority with a delay fuse.

**The right fix:** Resume's `_global_action` prefers mid-ladder debt (including the
API-only path with no `LessonTimeSpent`) over legacy-only completions. The consumer
stayed dumb. Authority got stronger.

### 3.2 Heartbeat is not ladder evidence

Walk fixtures wrote `LessonTimeSpent` and called it "opened." Ladder `READING` requires a
`LessonProgress` row (`record_open`). Heartbeat alone left Authority on `read_lesson` /
`LESSON_NOT_OPENED`. Mid-lesson acceptance must seed the **act**, not the telemetry.

The F4 regression pins the inverse class: API open → finish → wrong quiz → review, **zero
heartbeats**, global still `continue_practice`.

### 3.3 Lucy may speak; she may not choose (F1)

Destination CTAs in `LucyHost` ("Start learning {track}") competed with Authority above
the fold. Voice-only host: explain, celebrate, encourage — never invent a lesson /
roadmap / library / practice destination. Future Lucy intelligence stays safe because
the surface cannot ship a competing directive.

### 3.4 Terminal browse is structural, not library (OQ-2)

`all_caught_up` primary is one marked CTA: **"Continue your learning"** → `/roadmap`.
Not `/learn`. When Authority names `next_path` / `review_due`, those win on the continue
card; the caught-up card only fires when nothing else is due.

### 3.5 Compile-time coverage for every act

`DASHBOARD_PRIMARY: Record<JourneyAct, …>` makes a missing act a TypeScript error — the
same class of guard Journey Authority bought with a closed vocabulary. An unmarked
`all_caught_up` (F3) cannot return quietly.

## 4. Process discipline this arc reused (do not over-apply)

```
Discovery → Runtime → Contract → Implementation → Rebuild → Version gate → Acceptance → Freeze
```

Same sequence as Journey Authority and Onboarding. It is mature. **Reserve it for
architecture-level initiatives.** Visual polish, copy tweaks, and presence work do not
owe this ceremony — they owe a narrow verify and a ship.

## 5. Explicitly deferred (not reopeners)

- **R7** — post-onboarding → Roadmap first (separate slice after this freeze).
- Lucy UI / presence polish · Dashboard visual polish · Roadmap UX · Mentor conversation ·
  Progress / analytics · Notifications.

## 6. Reopen only if

A correctness or Authority-consumer regression (including F4-class: mid-ladder debt lost
on global Resume), or runtime evidence that an accepted assumption about temporal vs
structural ownership is false. Not for polish.
