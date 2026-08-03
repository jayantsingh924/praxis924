# Lucy Presence — Sprint 1 Reference

**Status:** Active · **Date:** 2026-08-03  
**Mode:** Product Designer + UX Engineer — not an ADR. Fast browser loops.  
**Lens:** [`experience-manifesto.md`](experience-manifesto.md) · Screen roles:
[`lucy-screen-rules.md`](lucy-screen-rules.md) (frozen — this sprint presents, does not amend).

**One line for the phase:** Foundation is the operating system. Experience is the product.

---

## Mission

> **Make learners feel they have a mentor, not an AI feature.**

Emotional goal (one per sprint):

> **"I'm not learning alone."**

The word "AI" does not belong in the mission.

---

## Non-goals

Do **not** build in this sprint:

- New Mentor OS capability
- New Journey Authority logic
- New LLM prompts
- New memory features
- New notifications
- New settings

Work is only: **present existing intelligence in a human, trustworthy way.**

---

## 5-second test (observable)

Within five seconds of opening the app, without guidance, the learner can answer:

1. **Who** is Lucy?
2. **Why** is she talking to me?
3. **What** should I do next?

All three → pass. Any miss → iterate.

---

## Design-review checklist (every review)

Ask only these. All four must be **yes** or the design iterates:

1. Does Lucy feel like a **mentor** in 5 seconds?
2. Is she **not** competing with the lesson / Today's Journey?
3. Is she **earning** attention — never demanding it?
4. Does this **increase learner confidence**?

---

## Attention principle

> **Lucy earns attention; she never demands it.**

Allowed: animate, greet, notice.  
Forbidden: flash, bounce, nag, "Click me!".

Brand line:

> **Lucy should never compete with the lesson for attention. She should make returning to the lesson feel easier.**

---

## Shepherd traits (visual identity)

Direction: German Shepherd energy — mentor, not mascot.

| Keep | Avoid |
|---|---|
| Calm | Excited |
| Observant | Funny / gaggy |
| Loyal | Hyper |
| Protective | Cartoonish |
| Patient | Assistant-widget energy |

---

## Process (this sprint only) — LOCKED 2026-08-03

```
Reference ✅

↓

Pass 1 — Static Guardian
    ↓
5-second review
    ↓
Keep / Reject

↓

Pass 2 — Presence
    ↓
Browser
    ↓
Keep / Reject

↓

Pass 3 — Expressions
    ↓
Browser
    ↓
Keep / Reject

↓

Pass 4 — Final polish
    ↓
Ship
```

No ADR. No long discovery. **No more design docs — docs close, browser open.**

**No committee design.** At most **4 mockups per iteration — never 20.** Each iteration answers
**exactly one** question; trying to answer five at once makes the feedback noisy.

**One question per iteration:**

| Iteration | The only question |
|---|---|
| 1 | Does this look like a **mentor**? |
| 2 | Does she feel **calm**? |
| 3 | Does she **compete** with the lesson? |
| 4 | Would I **trust** her? |

**Sprint 1 stop rule.** If the Guardian direction passes the 5-second test in the browser, **ship
it — do not chase 30 more variations.**

> 90% solution ko 95% banane ke chakkar me kabhi ship hi nahi karte.

**Sprint 1 goal is NOT "perfect Lucy".** It is:

> **A learner immediately understands that Lucy is their mentor.**

Achieve that and the sprint is done; improvement comes naturally in Sprints 2–4.

**Cap:** never more than four visual directions — decision fatigue kills the sprint.

---

## Visual exploration (NEXT) — four directions only

| # | Direction | Feel | Notes |
|---|---|---|---|
| **1** | **Guardian** *(first choice)* | Calm Shepherd · quiet presence · warm eyes · minimal motion | Loyalty, patience, confidence — mentor energy |
| **2** | **Study Companion** | Softer · friendly · slight head tilt · encouraging | Warmer; watch that it doesn't tip into mascot |
| **3** | **Professional Mentor** | Most minimal · little expression · premium / enterprise | Restraint; risk of feeling cold / widget-like |
| **4** | **Hybrid** | Guardian base + Companion expressions + Professional restraint | Likely ship candidate if Guardian alone is too stern |

### Evaluation rule (not optional)

When reviewing prototypes, **do not** ask:

> "Which is cutest?"

Ask only:

> **"In 5 seconds, which one feels like a mentor?"**

Cute ≠ trustworthy. The Shepherd direction is strong because it communicates loyalty, patience, and confidence — not charm.

### Sprint success (emotional)

Sprint 1 succeeds when a new user opens the product and, without explanation, says:

> **"Achha… ye meri mentor hai."**

Not chatbot. Not assistant. Not mascot. Mentor.

### Shepherd ≠ dog mascot

German Shepherd is **inspiration**, not a cartoon pet:

Calm vigilance · Quiet confidence · Loyalty · Intelligence · Protective posture · Patient eyes.

Target feel: **"Lucy meri taraf hai."**  
Fail feel: **"Cute dog."**

That subtle gap is the hardest design challenge in this sprint.

---

## Visual exploration passes (execute in order)

Planning stops here. Value is in the browser. Each pass is a **Keep / Reject gate**.

### Pass 1 — Static Guardian ✅ LOCKED

**Question:** *"Does this look like a mentor?"* — face and silhouette only, no motion.

### Pass 2 — Presence ✅ LOCKED

**Question:** *"Does she feel calm?"* — subtle motion only (blink · breathe · ear · micro-tilt).
Forbidden: waving · bouncing · jumping.

### Pass 3 — Mentor stances ✅ LOCKED 2026-08-03

**Question:** *"Does she compete with the lesson?"*

Guardian direction · right-rail anchor · mentor-presence vocabulary (not emotion labels):

| Stance | Feel |
|---|---|
| **Present** | Quiet companion while reading |
| **Observing** | Deep technical watch |
| **Guiding** | *Quietly available while you learn* — not instructing |
| **Reflecting** | Imperceptible — eyes slightly left, tiny tilt; no chin-hold cartoon |
| **Encouraging** | Gentle reassurance |
| **Celebrating** | Calm pride · Shepherd dignity — no party |

No new stances. No new expressions after this lock.

### Pass 4 — Polish + Integration ← CURRENT

**Do not add features or expressions.** Focus exclusively on:

1. **Smooth stance transitions** — 0.3–0.5s crossfade; never abrupt cuts. Head relaxes, eyes shift. Humans don't snap between states.
2. **Real product surfaces** — Dashboard · Lesson · Practice · Chat. Leave Studio; experiment is done; integration is the work.
3. **One continuous presence** — same visual identity + right-rail anchor on every surface. Remove any remaining "demo" feel.
4. **Ship gate:** Lucy feels like **one presence**, not six separate states.

**Question:** *"Would I trust her?"* / *"Does she feel continuous?"*

If polish fails → fix timing/layout in Pass 4 only. **Do not reopen Passes 1–3.**

---

## Guardrail — one emotional goal per screen

Experience-phase rule (companion to foundation's "one source of truth"):

| Screen | One emotion |
|---|---|
| Dashboard | *"I know what to do today."* |
| Roadmap | *"I know where I'm going."* |
| Lucy (presence) | *"I'm not learning alone."* |
| Practice | *"I'm making progress."* |

If two emotions compete on one screen → simplify.

---

## Preserve foundation confidence

Every change must leave Journey Authority, Onboarding, and Dashboard IA correctness intact.
Polish that breaks "what next" fails, even if it looks prettier.
