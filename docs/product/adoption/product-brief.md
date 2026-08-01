# Praxis924 — Product Brief

> **Praxis924 is no longer a course platform with AI features. It is an AI Mentor Platform
> where curriculum, evidence, a governed skill graph, Mentor OS, and Lucy work together to
> understand each learner and guide deliberate practice.**

*This brief is the source of truth for every adoption asset (deck, demo, website, posts).
Every claim in it is backed by shipped, production-verified functionality — nothing here is
roadmap dressed as reality. Where a capability is planned, it is marked ⏳.*

---

## What is Praxis924?

An AI Mentor Platform for software engineers. Learners study AI-generated, human-governed
curriculum; every quiz answer and every coding-challenge submission becomes **evidence** in
a governed skill graph; an intelligence layer (Mentor OS) continuously interprets that
evidence; and **Lucy** — the learner's persistent AI mentor — turns it into honest,
personal guidance: what you know, what's fading, and exactly what to practice next.

## Who is it for?

- **Individual engineers** preparing for roles and interviews who are tired of completing
  courses without knowing what they can actually *do*.
- **Career-switchers and students** who need a mentor's judgment — not another content
  library — to sequence their effort.
- **(Later) Teams & bootcamps** that need per-learner skill truth instead of completion
  dashboards.

## The problem

Learning platforms measure the wrong thing. "Course completed" and "hours watched" say
nothing about competence — so learners grind content, still fail interviews, and never know
*why*. Challenge sites measure something real but understand nothing about the person:
thousands of problems, zero mentorship, no connection between practice and what you were
learning.

**The missing piece is not more content or more problems. It is a system that understands
the learner.**

## How Praxis924 solves it

```
 Lessons · Quizzes · Coding Challenges      ← evidence sources ("input adapters")
                 │
                 ▼
          Evidence Engine                   ← Bayesian mastery model + memory decay;
                 │                            rebuild-verified; a pass is not a guess
                 ▼
       Governed Skill Graph                 ← 11 canonical, framework-independent
                 │                            competencies under constitutional rules
                 ▼
             Mentor OS                      ← diagnosis (WHY weak), prerequisite-first
                 │                            planning, deterministic daily plans
                 ▼
               Lucy                         ← the mentor learners actually meet:
                 │                            explains, recommends, never overclaims
                 ▼
   Guidance · Topic Practice · Progress
```

Frameworks are deliberately **input adapters**: FastAPI and React already feed one shared
skill graph, so mastery of a transferable competency (e.g. *UI State Management*, *HTTP API
Design*) carries across ecosystems. Adding the next framework is a mapping exercise, not a
rebuild — that is the architecture's moat.

## Why "AI Mentor," not "AI features"?

Because the intelligence is structural, not cosmetic:

- **Evidence over completion.** Mastery is computed from graded attempts (quizzes AND
  code), with memory decay — knowledge that isn't practiced visibly fades, like reality.
- **Honesty is enforced in code, not tone.** The Assertion Policy caps every claim at what
  evidence supports: quiz-only mastery stays "provisional" until confirmed **in code**;
  below the evidence floor, Lucy says "let's find out" — the word "weak" is not allowed to
  render. Governing principle, enforced by tests: **claim strength ≤ evidence strength**.
- **Diagnosis, not labels.** Mentor OS distinguishes *never-attempted* from *decayed* from
  *looks-memorized* from *weak-prerequisite* — and prescribes accordingly,
  prerequisite-first (fix the base the symptom stands on).
- **Deterministic recommendations.** The LLM never chooses what to recommend; a ratified
  Recommendation Policy does. Every recommendation carries machine-readable reasons and
  answers **"Why am I seeing this?"** on click.
- **One learner model.** Lucy's chat, the dashboard, the daily plan, and Topic Practice all
  read the same evidence spine — there is no second, prettier truth for marketing surfaces.

## Why Lucy?

Lucy is the platform's face and its contract with the learner: a mentor who **notices,
never pesters**. She greets with today's plan, celebrates real milestones, explains every
recommendation from evidence, grounds her chat in the lesson you're reading, and stays
honestly silent ("still learning how you learn") when the data isn't there. The engine
behind her is replaceable; the relationship — one mentor, one longitudinal memory of your
learning — is the product.

## What's live in production today (all verified)

| Capability | Proof point |
|---|---|
| AI-generated, human-governed curriculum | 146 published lessons · 1,433 exercises · 0 outstanding audit issues across 24 learning paths |
| Two ecosystems, one skill graph | FastAPI (8 paths) + React (3 paths) feeding 11 canonical skills under ADR-governed vocabulary |
| Coding challenges with AI grading | Persisted per-lesson challenge sets, Run/Submit split, structured verdict + sub-scores |
| Evidence pipeline | Every passing Submit and every quiz answer updates mastery through one audited writer; incremental state provably equals full replay |
| Mentor OS | Per-skill diagnosis, prerequisite-first daily plans (25-minute "smallest effective" budget), momentum-preserving ordering |
| Lucy | Lesson-grounded AI chat with safety controls + ambient presence (greeting, plan, continuity) + GDPR-grade export/delete of her data |
| Topic Practice | Skill-first practice discovery with evidence-honest framing, self-explaining recommendations, and reproducible response snapshots |
| Engineering discipline | Spec-driven changes, CI content-quality gates, browser-tested surfaces (desktop + 375px), invariance-proofed production migrations |

## The founder's story — ⟨OWNER'S VOICE — placeholder, not final copy⟩

> **Storytelling rule (owner-set): sell the transformation, not the technology.** Not
> "humne Skill Graph banaya" — but "learners ko aur content nahi chahiye tha; unhe koi
> chahiye tha jo unhe samjhe." The architecture is the story's *proof*, never its subject.

**Opening line (owner-written, LOCKED — the section builds from here):**

> *"Praxis wasn't born because we wanted to build another learning platform. It was born
> when we realised that learners don't fail because they lack content — they fail because
> no system truly understands what they know."*

*Owner's skeleton (to be rewritten in first person, with real incidents):*

> "Maine pehle socha tha ki hume ek aur coding practice platform banana hai. Lekin product
> build karte waqt ek baat baar-baar saamne aayi — problem content ki nahi thi, problem
> understanding ki thi. Learners courses complete kar rahe the, lekin system unhe samajh
> nahi raha tha. Wahi point tha jahan Praxis ka vision badal gaya. Humne decide kiya ki
> hum ek aur LMS nahi banayenge. Hum ek AI Mentor banayenge."

*Slots to fill with actual moments (2–3 of these, briefly):* the day the challenge module
question flipped into the evidence question · why "claim strength ≤ evidence strength"
became a hard rule · the first time Lucy said "I'm still learning how you learn" and it
felt right, not empty.

⟨THIS SECTION SHIPS ONLY AFTER THE OWNER WRITES IT — remove these markers then. It also
feeds deck slide 24 and LinkedIn post 1.⟩

## Competitive positioning

| | Course platforms | Challenge sites | **Praxis924** |
|---|---|---|---|
| Measures | completion, hours | problems solved | **evidence-backed competency** |
| Understands the learner | ❌ | ❌ | ✅ one governed learner model |
| Practice is | absent/quizzes | the whole product | **one evidence source among several** |
| Guidance | generic paths | none | **personal, explained, deterministic** |
| Honesty | "you finished!" | streak pressure | **provisional until proven in code** |

The differentiator no one else ships: *"Today, solve these 3 challenges — because your
evidence shows exactly these gaps."* Personal, explained, and auditable end to end.

## What's next (⏳ roadmap, in order)

Guided Practice (Lucy's daily practice set) → Interview Readiness (evidence-computed, per
track) → AI Code Review (beyond pass/fail) → Interview Track → role-based tracks →
retention layer. All composition on the shipped foundation — no re-architecture required.

---

*Praxis924 · proprietary · © 2026 Jayant Singh — praxis924.com*
