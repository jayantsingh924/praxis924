# Praxis924 — Homepage Copy (AI Mentor Platform repositioning)

*Section-by-section, verbatim-usable. Derived from `product-brief.md`; every claim is
production-backed. Implementation notes for the landing-page rework in [brackets] — the
current landing architecture (server-component page, JSON-LD, FAQ single-source) stays.*

---

## HERO

**H1:** Your AI mentor for becoming a better engineer.

**Sub:** Praxis924 doesn't count the courses you finish. It builds evidence of what you
actually know — from every quiz and every line of code you submit — and turns it into
honest, personal guidance: what's solid, what's fading, and exactly what to practice next.

**Primary CTA:** Join the closed beta
**Secondary CTA:** Watch the 3-minute demo

[Hero visual: Lucy's real presence card — greeting + today's plan with visible reasons.]

---

## PROBLEM

**H2:** "Course completed" was never the point.

You've finished the courses. Watched the videos. Earned the streaks. And walking into the
interview, the same question follows you: *what do I actually know?*

Completion measures attendance, not ability. Problem-grinding sites measure something real
— but they know nothing about *you*: no connection to what you learned, no mentor, no
answer to "what should I practice next?"

**The missing piece isn't more content. It's a system that understands the learner.**

---

## HOW IT WORKS

**H2:** Evidence in. Understanding out.

1. **Learn** — structured paths with AI-generated, human-governed lessons and quizzes.
2. **Prove it in code** — every lesson carries real coding challenges with AI grading.
3. **Evidence accrues** — each graded attempt updates a Bayesian model of your mastery,
   complete with memory decay. Knowledge you don't practice visibly fades — like reality.
4. **Your mentor responds** — Lucy diagnoses *why* something is weak (never attempted?
   decayed? memorized-not-understood? a shaky prerequisite?) and builds your day around
   fixing the right thing first.

[Visual: the 5-layer pipeline diagram — sources → evidence → skill graph → Mentor OS → Lucy.]

---

## FEATURES

**H2:** What's inside — live today, not "coming soon."

- **A governed skill graph.** Eleven canonical, framework-independent competencies —
  FastAPI and React already feed the same graph, so mastery transfers across ecosystems.
- **Real coding practice.** Per-lesson challenges, a real editor, Run vs Submit, and
  structured AI verdicts. A passing submission is the strongest evidence you can generate.
- **A deterministic daily plan.** Twenty-five minutes, review-first, one forward "win"
  always included — built by policy, stable all day.
- **Topic Practice.** Pick the competency, not the course. Challenges arrive ordered by
  what your evidence says you need — and every card answers *"Why am I seeing this?"*
- **146 lessons, 1,433 exercises, zero outstanding quality-audit issues** — every lesson
  passes deterministic content gates before a learner ever sees it.

---

## LUCY

**H2:** Meet Lucy. She notices — she never pesters.

Lucy is the mentor you actually interact with: she greets you with today's plan, explains
every recommendation from your own data, grounds her chat in the lesson you're reading,
celebrates real milestones — and when she doesn't have enough evidence yet, she says so:
*"I'm still learning how you learn."*

No guilt. No nagging. No pretending. One mentor, one longitudinal memory of your learning.

[Visual: Lucy chat grounded in a lesson + the presence card, side by side.]

---

## WHY DIFFERENT

**H2:** The honesty is enforced in code.

> **claim strength ≤ evidence strength**

Every claim Praxis makes about you is capped by the evidence behind it. Quiz-only mastery
stays **provisional** until you confirm it in code. Below the evidence threshold, the word
"weak" is not allowed to render — you'll see *"let's find out"* instead. Recommendations
are chosen by a ratified, deterministic policy — never by an AI's mood — and every one is
versioned, timestamped, and explainable.

Other platforms tell you what keeps you engaged. **Praxis tells you what's true.**

---

## CTA

**H2:** The mentor is ready. Bring the evidence.

Join the closed beta — free during beta, honest forever.

**[ Join the closed beta ]**   **[ Watch the demo ]**

*Praxis924 — It doesn't just teach engineers. It understands them.*
