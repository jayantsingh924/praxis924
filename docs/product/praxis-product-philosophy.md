# Praxis Product Philosophy

**Status:** Owner-directed restructure applied 2026-07-30 (values rewritten as
enforceable laws, owner's structure) — awaiting the owner's final read.
**Non-normative.** This is not an ADR and not a contract; it is the shared set of
values behind the ADRs. If this document and an ADR ever disagree, the ADR wins —
and the disagreement is a signal to fix one of them.

**Who this is for:** future product designers and PMs, before developers. If you are
about to propose a feature — especially one that every other platform has — read
this first.

---

## Why Praxis Exists

A learner does not come here to consume content. They come to become capable — to
reach the point where they can walk into an interview, a codebase, or a production
incident and hold their own. Praxis exists to cause that transformation, and to be
honest about whether it is happening.

That goal inverts the industry's default. Most learning products are engagement
products: their mechanics are designed to bring the learner back. Praxis measures
its success the opposite way — a learner who needs Praxis less every month is our
success case, not our churn risk. So every mechanic here must serve transformation,
and none may serve retention for its own sake.

The method is mentorship grounded in evidence: observe what the learner actually
does, say only what that evidence supports, recommend the next step with the reason
attached, and leave the choice with the learner.

---

## The Laws

Every sentence below is enforceable. If a proposed feature violates one, the feature
changes shape — or does not ship.

1. **Praxis never presents a claim stronger than the evidence supporting it.**
2. **Praxis always offers a reasoned next step, and never removes learner agency.**
3. **Onboarding may influence the first plan. Observation replaces onboarding
   thereafter.**
4. **Every decision is made by a deterministic engine before Lucy speaks. Lucy
   communicates decisions; she never makes them.**
5. **Missions are composed to produce evidence. No mechanic exists to produce
   return visits.**
6. **Success is never measured by completion. Success is measured by improved next
   attempts.**
7. **Every recommendation is declinable, every stored belief about the learner is
   inspectable and correctable, and planning authority shifts to the learner as
   proficiency grows.**
8. **Praxis never displays a number, label, or promise it cannot compute from
   evidence.**

---

## Things We Intentionally Do Not Do

Each of these is impressive in a demo and corrosive to trust over years. They were
each rejected deliberately, on the record — do not re-propose them without first
defeating the laws above in writing.

| Rejected | Why |
|---|---|
| Streaks / XP psychology | Engagement mechanics invert our success metric (the learner should need us *less*). |
| Readiness percentages | A number we cannot compute honestly yet is a manufactured certainty. |
| Confidence labels without evidence | "You are Intermediate" is a label, not an observation. |
| Learning-styles quizzes | The science doesn't support them; asking implies a promise we can't keep. |
| Fake time estimates | A duration we never measured is a small lie told daily. |
| Autoplay planning | Deciding *for* the learner is the engagement industry's pattern, not mentorship. |
| AI confidence theatre | Sounding sure is cheap. Showing evidence is the product. |

---

## The One Question

> ## **Can we honestly justify this?**
>
> Not "can AI do this?"

Every design review starts here. If the justification requires a claim we can't
evidence, the answer is already known.

In practice, the one question unfolds into four checks every feature must pass:

1. **Evidence** — is every learner-facing claim in this feature supported by
   evidence?
2. **Agency** — is the learner receiving a recommendation, or losing a decision?
3. **Determinism** — is the deterministic engine making the final decision, or is
   Lucy silently becoming policy?
4. **Transformation** — does this make the learner gradually more independent, or
   more dependent on the system?

---

---

## What Praxis is, in one sentence

> **Praxis is an evidence-driven learning operating system where deterministic
> engines make decisions, Lucy makes them understandable, and the learner always
> retains agency.**

**Praxis is not trying to appear intelligent. Praxis is trying to remain
trustworthy.**
