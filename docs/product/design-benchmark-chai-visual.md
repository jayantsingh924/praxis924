# Design Benchmark — Chai Visual (ChaiCode) vs Praxis924

> # 🟡 STATUS — PROPOSAL, AWAITING OWNER REVIEW
>
> **This is a design-direction benchmark + sliced build proposal, NOT a build ticket.**
> Per the co-founder review process, no slice below starts until the owner reviews and
> sequences it. Note the owner has already sequenced the GenAI curriculum arc *after*
> Skill Tagging + prod backup (2026-08-05) — this track needs its own explicit slot and
> must not jump that queue by default.
>
> | | |
> |---|---|
> | Author | Claude (from owner's analysis, 2026-08-05) |
> | Branch | `docs/design-benchmark-chai` |
> | Decision needed | Approve/reject slices §4; sequence approved slices |

## 1. Framing — good news, not bad news

Hitesh Choudhary (ChaiCode) building **Chai Visual** in an adjacent direction *validates the
category*: there is demand for structured, practice-first, visually-guided learning. But it is
not the same product. Chai Visual is, structurally, an educational website:

```
Video → Practice → Roadmap
```

Praxis is building a mentor system:

```
Learner → Skill Graph → Mastery Engine → Diagnosis Engine → Planner
        → Lucy Mentor → Adaptive Curriculum → Career Readiness
```

The one-line difference: Chai says *"Here is today's lesson."* Praxis says *"I know WHY you're
weak at async programming."* That is a much harder problem and a different category —
**GitHub Copilot + Duolingo + personal mentor**, not another course platform. Positioning rule:
if Praxis *looks* like a course platform, it gets compared to Udemy / Coursera / Frontend
Masters / ChaiCode and loses its category. (Consistent with the locked Mentor Engine
positioning, `docs/product/mentor-engine-vision.md` and the 2026-07-27 positioning memory.)

**So: treat Chai Visual as a benchmark for design quality and UX polish, never as a product
spec to copy wholesale.**

## 2. What Chai Visual does well (steal the *quality*, not the product)

| # | Observation | Why it works | Praxis takeaway |
|---|---|---|---|
| 1 | Extremely clean landing UI — dark theme, large typography, near-zero clutter | Feels premium and intentional | Raise landing polish bar (Slice 1) |
| 2 | Visual thinking — algorithms explained as visual cards ("see it happen" vs "read chapter") | Reduces fear | Future content capability — parked (§5) |
| 3 | Daily planner — "This is your morning" with today's tasks, not "Continue course" | Creates habit | **Already ours**: this is Mission Composer / Today's Mission (ADR 0025 Phase E). Chai validates it; build nothing new (§4, Slice 2 note) |
| 4 | Roadmap Builder as the *pitch* — sells a personalized plan, not videos | Psychologically powerful marketing | Praxis already derives a roadmap at onboarding — the gap is *marketing framing*, not engineering (Slice 1 copy) |
| 5 | Live activity counters ("10 problems solved · 41 learners joined") | Platform feels alive | Only with **real** data (§3) |
| 6 | Homepage explains ONE thing ("Data. Systems. Algorithms."), not 500 features | Memorable | Praxis homepage currently over-explains — simplify (Slice 1) |

## 3. Hard constraints (self-tagged against our own laws)

- **No fabricated social proof.** Activity counters ship only when backed by real queries.
  A faked "41 learners joined" violates the product-philosophy closing law — *appear
  intelligent vs remain trustworthy* — and T5 (truth over warmth).
- **Habit mechanics must serve transformation, not attachment.** The daily-planner pattern is
  adopted as "here is the shortest path to being ready", never as streak-anxiety engagement
  optimization. Success is still the learner needing Lucy *less* over time.
- **Don't dress Praxis as a course platform.** Any visual borrowing that makes the landing
  read as "course catalog" is a regression even if prettier.
- **Landing page engineering constraints stand** (CLAUDE.md): `app/page.tsx` stays a server
  component (metadata + JSON-LD in initial HTML), FAQ copy stays in `landing-faqs.ts` so the
  accordion and `FAQPage` JSON-LD can't drift, and `NEXT_PUBLIC_SITE_URL` build-arg rules apply.

## 4. Proposed slices (deletion-first, smallest real slice each)

**Slice 1 — Homepage simplification (frontend-only, small).**
Replace the feature-dump hero with ONE message. Candidate headlines for owner pick:
- "Learn. Practice. Prove."
- "Learn with an AI mentor that actually knows what you know."

Deletion-first: this slice mostly *removes* copy. Less text, larger type, more space, one CTA.
Keep SEO/JSON-LD surfaces intact. No backend work. This is the only slice cheap enough to ride
an ordinary edit-loop window if the owner green-lights it.

**Slice 2 — Daily dashboard ("This is your morning").**
**Not a new initiative.** This is Today's Mission / Mission Composer (ADR 0025, Phase E
planner), already in the roadmap and partially mid-flight. The benchmark only raises its
priority signal. Action: none here — avoid duplicating; the existing arc owns it.

**Slice 3 — Two modes: Learning Mode (simple) vs Mentor Mode (detailed).**
Learner's daily surface shows only: today's tasks, continue, Lucy's advice, progress. The
deep surfaces (skill graph, weak prerequisites, mastery %, diagnosis, planner reasoning,
confidence trends) move behind an explicit "Mentor Mode" view. Beginners aren't overwhelmed;
advanced users keep the insight that makes Praxis unique. **Needs an owner ruling** — it
touches the frozen dashboard IA and the Observation Engine consumption map, so it must go
through its own proposal (likely an ADR) before any code.

**Slice 4 — Real activity counters (small, backend query + landing widget).**
Real aggregates only (lessons completed, exercises attempted, learners active this week),
cached, with an honest floor: if the numbers are embarrassingly small pre-beta, we don't ship
the widget yet. Sequenced after Slice 1.

## 5. Explicitly parked

- **Visual explanations engine** (algorithm-animation cards) — a content-generation
  capability, not a design tweak. Big; belongs to a future curriculum/engine arc.
- **Onboarding polish** — Onboarding v1 is frozen (2026-08-02); reopening it requires its own
  proposal against the freeze conditions.

## 6. What stays uniquely Praxis (do not dilute)

Mentor OS · Lucy · Skill Graph · Mastery Engine · Diagnosis Engine · adaptive curriculum ·
evidence-based progress · weakness-driven daily planning. The benchmark changes how Praxis
*looks and greets*, never what it *is*.
