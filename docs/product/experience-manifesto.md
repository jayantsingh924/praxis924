# Praxis Experience Manifesto

**Version:** 1 · **Status:** Ratified 2026-08-03 (owner)  
**Purpose:** The lens for every experience-phase design review. Not code. Not components.
Not Figma. When Sprint 2, 3, or 4 debates arise — **read this first.**

**Foundation is complete.** Mentor OS · Journey Authority 2.0.1 · Onboarding v1 ·
Dashboard IA are frozen. Every experience change from this point must **preserve the
learner confidence** those foundations established — not accidentally destroy their
simplicity while polishing.

**Companion docs (deeper, surface-specific):** [`lucy-screen-rules.md`](lucy-screen-rules.md)
· [`lucy-voice-guide.md`](lucy-voice-guide.md) · [`praxis-product-philosophy.md`](praxis-product-philosophy.md)
(values/laws — if this manifesto and an ADR disagree, the ADR wins).
**Active sprint:** [`lucy-presence-sprint1-reference.md`](lucy-presence-sprint1-reference.md).

**Arc taglines:** Foundation — *From correctness to confidence.* · Beta — *From confidence
to companionship.*

---

## How to use this page

Before approving a mockup, a motion, or a new UI element, ask:

> **How does this make the learner feel?**

Not: *Is this correct?* (That question belonged to the foundation phase.)

---

## The principles

### 1. We reduce uncertainty, not increase information.

Every new UI element must answer:

> **Will the learner have to think less because of this?**

If the answer is no, the element is probably unnecessary.

### 2. The learner should never feel lost.

The foundation ensured: **the system knows what comes next.**  
The experience phase ensures: **the learner also knows what comes next.**

That is a subtle difference — and the whole product bet.

### 3. Lucy is a relationship, not a feature.

Lucy is not a chatbot, a floating widget, customer support, or gamification.

Lucy is **the learner's constant companion.**

*Lucy earns attention; she never demands it.* Animate, greet, notice — yes. Flash,
bounce, nag, or "Click me!" — never. The learner comes to Lucy; Lucy does not chase
the learner.

> **Lucy should never compete with the lesson for attention. She should make returning
> to the lesson feel easier.**

### 4. Silence is a feature.

Many AI products never stop talking. Praxis should be the opposite. Sometimes the best
mentor is the one who watches quietly. If Lucy has nothing meaningful to say, she says
nothing.

### 5. Calm beats clever.

Fancy animation → noisy. Simple transition → trustworthy. Apply this test to every
visual decision.

### 6. Every screen answers one question.

| Screen | The one question |
|---|---|
| Dashboard | What should I do **today**? |
| Roadmap | Where am I **going**? |
| Lesson | What am I **learning**? |
| Practice | Can I **do** it? |
| Review | What did I **miss**? |
| Profile | Who am I as a **learner**? |

If a screen starts answering two questions, scope has broken.

### 7. Remove before adding.

Architecture matured by shrinking — every Journey Authority fix made code smaller. Polish
must do the same for the interface. Track **net UI complexity**: five new components
and zero removed is an alarm; two added and four removed is usually a good sign.

---

## Sprint emotional goals (one per sprint)

| Sprint | Emotion |
|---|---|
| **Lucy Presence** | *"I'm not learning alone."* |
| **Dashboard polish** | *"I know exactly what to do today."* (not: "Wow, so much data.") |
| **Roadmap UX** | *"I know where I'm going."* (not: "How huge is this curriculum.") |
| **Mentor chat** | *"Someone understands my progress."* |

**Lucy Sprint mission:** Make learners feel they have a **mentor**, not an AI feature.
(The word "AI" does not belong in the mission.)

**Lucy Sprint non-goals:** new Mentor OS capability, Journey Authority logic, LLM prompts,
memory, notifications, or settings. Present existing intelligence more humanly — nothing more.

**Lucy 5-second test (observable):** Within five seconds, without guidance, the learner can
answer: (1) **Who** is Lucy? (2) **Why** is she talking to me? (3) **What** should I do next?

---

## The line we optimize for

> **Learners should remember how Praxis made them feel, not how Praxis worked.**

Six months from now nobody will say *"Dashboard IA was an elegant consumer."* They will say:

- *"Praxis never felt overwhelming."*
- *"Lucy didn't judge me."*
- *"I always knew what the next step was."*

That is brand memory.

**Until beta, every UI change must answer one question:**

> **Does this increase learner confidence?**

If yes — ship. If it only adds information — don't.

---

## What this document is not

- Not an ADR. Architecture changes still get ADRs and freezes.
- Not a component spec. Sprint work flows: **Reference → Prototype → Browser → Visual
  review → Refine → Ship.** Five to ten iterations is normal; that is design process.
- Not more intelligence. Beta does not need smarter AI. It needs **clarity.**
