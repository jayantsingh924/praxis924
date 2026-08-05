# Praxis Knowledge Platform — Vision

> **Status: VISION ONLY · NOT SCHEDULED · NOT APPROVED FOR ENGINEERING · NO ENGINEERING WORK.**
> Horizon: 2027–2028 (post-beta). Created 2026-08-05 per GDDD §14 Q7 (owner vote, Option B).
> This document preserves a direction; it authorizes nothing. Any piece of it that is ever
> pursued enters the normal pipeline: co-founder review (10 lenses) → OpenSpec proposal →
> scheduling. Nothing here overrides the feature freeze, the beta gates, or any frozen
> architecture/methodology document.

## The one-line definition

> **Praxis is an engineering apprenticeship platform where structured curriculum, deliberate
> practice, and an AI mentor work together to produce real-world competence — not just course
> completion.**

This line is the litmus test for everything below (and for future proposals generally): a
feature belongs on the roadmap only if it strengthens this combination. Praxis is not
Coursera, not DeepLearning.AI, not a docs site, not ChatGPT, not LangChain Academy — the moat
is the **combination**: curriculum + Lucy + practice + projects + evaluation. No single pillar
is the product.

## The problem this vision answers

Today a learner studying (say) agentic AI bounces between a course, YouTube, framework docs,
Medium posts, GitHub issues, and Reddit — a dozen surfaces, no continuity, no memory of what
they already know. The vision: for the domains Praxis teaches, the learner's *entire* journey
— theory → visuals → examples → practice → projects → production → interview readiness —
lives on one platform.

**The honest boundary (already binding via GDDD G13):** every learning objective *claimed* by
Praxis must be fully teachable within Praxis. That is the promise — not "replacing the
internet". External documentation exists for reference and latest APIs, not for learning.
And the purpose is complete teaching, never captured attention: the platform's transformation
philosophy stands — a learner who eventually needs Praxis less is a success.

## The three pillars (end-state sketch)

| Pillar | Contains | Exists today as |
|---|---|---|
| **Learning** | Courses, lessons, guided progression | ✅ The curriculum + Journey Authority (shipped) |
| **Practice** | Exercises, labs, debugging, capstones, interview prep | ✅/🟡 Exercises, challenges, mock interview (shipped); labs/debugging surfaces future |
| **Reference** | Concept encyclopedia, framework guides, cookbook, troubleshooting, version/migration notes | 🔴 Not built. Interim answer: **Lucy grounded in the curriculum** (lesson → practice → Lucy → mastery) |

The Reference pillar is the genuinely new (and expensive) part. Everything in it is a new
content type + schema + surface, which is why it is a *product* proposal, not curriculum work.

## Candidate assets of the Reference pillar (unscoped, unordered)

- **Concept Encyclopedia** — deep, canonical explanations, one per concept, linked from lessons.
- **Framework Reference** — documentation-style guides per framework Praxis teaches.
- **Cookbook** — ready-to-use, reviewed patterns and examples.
- **Troubleshooting Guide** — common errors and fixes, organized by symptom.
- **Architecture Patterns** — production designs and trade-offs.
- **Version & Migration Notes** — what changed in framework vN, how lessons map to it; lessons
  stay linked to current knowledge instead of being rewritten per release.

All of it powered by one canonical knowledge graph — which, per the standing owner ruling,
arrives as a **uniform post-beta extraction** over generated content (GDDD G12), never as a
hand-maintained parallel asset.

## Why NOT now (recorded so it isn't re-litigated)

1. **Feature freeze / beta gates** — journey-only rule; beta ships first.
2. **Capacity math** — the flagship curriculum arc was 48 lessons with ~4–5 human correctness
   patches per path; a multi-framework reference ecosystem is 10× that surface with the same
   single human reviewer.
3. **No freshness mechanism yet** — "auto-updating knowledge base" requires infrastructure
   (drift detection, versioned re-generation) that doesn't exist; today freshness is the
   release/CCSS pipeline plus validator candidates.
4. **Lucy already covers the urgent 80%** — an infinite, curriculum-grounded explainer makes
   the encyclopedia's *urgency* low even though its *value* is real.

## What would make this schedulable

Beta shipped and stable · backups + observability live (Gate 3) · the post-beta knowledge-graph
extraction done (it is the substrate for lesson↔concept linking) · evidence from learners that
Lucy + lessons leave a specific reference gap · owner opens a product window for it.

## Relationship to canonical documents

This vision **defers** to: `architecture/canonical-product-decisions.md` (IA),
`curriculum/authoring-methodology.md` (authoring standard),
`curriculum/genai-domain-design.md` (GDDD — G12/G13 boundaries), the Lucy Experience
constitution (Lucy's role), and the Mentor Engine positioning (2026-07-27). If any statement
here conflicts with a frozen document, the frozen document wins and this file gets edited.
