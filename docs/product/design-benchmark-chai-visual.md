# Design Benchmark — Chai Visual (ChaiCode) vs Praxis924

> # ✅ STATUS — APPROVED BY OWNER (2026-08-05), priority order fixed
>
> Owner review complete. Rulings:
>
> | Slice | Ruling | Notes |
> |---|---|---|
> | 1. Homepage simplification | ✅ **BUILT + VERIFIED 2026-08-05** | On `feat/landing-simplification`: one-idea hero, "For developers" eyebrow (added after the owner's four-question first-screen check), single dominant CTA, ticker/stats-bar/engineering-grid/"Just Shipped" deleted. Verified: latest `main` merged in, production `next build`, Playwright at 375px/1280px. **Merge to `main` parked (owner-endorsed)** until the Builder session's `main` worktree is idle. |
> | 2. Daily dashboard / Today's Mission | ✅ Already on roadmap | Not a new initiative — Chai is *validation* of the existing ADR 0025 direction, nothing to copy. |
> | 3. Learning Mode vs Mentor Mode | ⚠️ **Approved as ADR proposal only** | Right long-term UX (Simple Mode = first-time learner; Mentor Mode = power-user analytics), but touches dashboard IA / navigation / UX philosophy → own ADR **after current roadmap items complete**. No implementation now. |
> | 4. Real activity counters | ✅ Approved with one strict rule | **Never fake numbers.** And prefer **product-outcome metrics over vanity counts** (see §9) — "skills diagnosed", not "learners joined". Ship once meaningful data exists. |
> | 5. UI Polish initiative (§6) | ⏳ Queued | After the functional roadmap stabilizes. |
> | 6. Product Narrative Audit (§10) | ⏳ Queued | After the landing page ships **and settles**. |
>
> **Queue RE-SEQUENCED (owner, 2026-08-05 third review) — simplify first, then redesign:**
>
> 1. **Merge Slice 1**
> 2. **Observe real usage for a while** — live with the simplified homepage before deciding anything new
> 3. **Product Narrative Audit** (§10)
> 4. **Learning Mode vs Mentor Mode ADR** (§4 Slice 3)
> 5. **Outcome-metric counters** (§9)
> 6. **UI Polish** (§6)
>
> Rationale: the audit removes UX clutter *before* new interfaces get designed on top of it —
> it is easier to simplify first and redesign second. **No new design discussions open until
> Slice 1 is merged and the owner has used it for a few days**; living with a design surfaces
> refinements that are invisible immediately after implementation.
>
> ## 🔑 OFFICIAL PRODUCT PRINCIPLE (owner, 2026-08-05)
>
> > **Every UI element in Praxis should either help the learner make their next decision or
> > build trust in the mentor. If it does neither, it should be questioned.**
>
> Note what this is *not*: it is not "delete everything." It is a consistent **filter** for
> design decisions — questioned, then justified or removed. It is the general form of the §6
> visual-hierarchy law and the operating question of the §10 audit.
>
> **Owner's standing reminder:** *Praxis should never compete by having more features than
> course platforms. It should compete by making learners feel guided.* The UI must reinforce
> the intelligent-mentor difference, not imitate course websites.
>
> | | |
> |---|---|
> | Author | Claude (from owner's analysis, 2026-08-05) |
> | Owner review | 2026-08-05 — approved, priority: 1 → 2 → 3 (ADR) → 4 → 5 |
> | Branch | `docs/design-benchmark-chai`; Slice 1 build on `feat/landing-simplification` |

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

## 6. Owner additions to the quality bar (2026-08-05 review)

Not about copying Chai — about matching its quality bar.

- **Visual hierarchy law:** every screen must answer *"what is the ONE thing the learner
  should do next?"* — the primary action dominates visually. Today Praxis sometimes surfaces
  many equally-weighted elements. This law applies to Slice 1 immediately and to every future
  surface.
- **Motion & delight → dedicated "UI Polish" initiative (queued):** smooth transitions, hover
  states, subtle animation, generous spacing, consistent typography. Functionality-neutral but
  drives perceived quality. Scheduled after the functional roadmap stabilizes; not to be
  smuggled piecemeal into unrelated slices.

## 7. What stays uniquely Praxis (do not dilute)

Mentor OS · Lucy · Skill Graph · Mastery Engine · Diagnosis Engine · adaptive curriculum ·
evidence-based progress · weakness-driven daily planning. The benchmark changes how Praxis
*looks and greets*, never what it *is*.

## 8. INTEGRATION HANDOFF — merge checklist (owner-authored, 2026-08-05)

> **Status: integration pending, TWO branches.** One holds the implementation, the other holds
> the governance that explains why the implementation exists. The initiative is complete only
> when both are integrated.

**Do this when — and only when — the Builder session's `main` worktree is idle.**

1. **Merge `docs/design-benchmark-chai` FIRST.** Brings the benchmark doc, the official UI
   principle, the queue ordering, the Product Narrative Audit, and the `docs/project-plan.md`
   updates. It goes first because `project-plan.md` is the contested file — the longer it
   waits, the more conflicts it accumulates.
2. **Merge `feat/landing-simplification`.** Brings the homepage simplification: hero copy, CTA
   cleanup, progressive-disclosure changes. Touches one file no other stream is in.
3. **Docker rebuild.**
4. **Manual verification on `localhost:3000`** — desktop *and* mobile, logged out *and* logged
   in; check navigation, hero, pricing, FAQ, footer.
5. **Use the new homepage for several days before opening another design initiative.** The next
   meaningful input comes from using the simplified product, not from another round of theory.

### Operational safeguards (not product decisions — damage prevention)

- **Never merge while the Builder session owns `main`.** Moving `main` under an active session
  destroys work; see the one-worktree rule in [`CLAUDE.md`](../../CLAUDE.md).
- **`docs/project-plan.md` is the highest-risk merge file** — multiple streams update it.
- **Never `rm -rf` the `praxis924-design-benchmark` worktree** while its `node_modules`
  junction exists: `rm -rf` follows the junction and deletes the real directory in the primary
  checkout. Remove the junction with `rmdir` first, or leave the worktree intact.

Verified 2026-08-05: both branches merge into `main` with **zero conflicts** and touch disjoint
files, so order is a risk-management choice, not a technical constraint.

## 9. Slice 4 metric vocabulary (owner ruling, 2026-08-05 follow-up review)

When Slice 4 ships, its counters must reflect **what the platform does**, not how many people
happened to visit. Preferred vocabulary (all backed by real queries, per the never-fake-numbers
rule):

- Skills diagnosed
- Weak prerequisites detected
- Personalized study plans generated
- Targeted practice sessions completed
- Knowledge gaps closed
- Mentor recommendations delivered

"41 learners joined"-style visitor counts are the *fallback*, not the goal. Example of the
target register: *"Yesterday Praxis identified 143 prerequisite gaps and generated 89
personalized study plans."* These require Mentor OS usage data, so this slice stays sequenced
behind real adoption.

## 10. Product Narrative Audit (queued initiative, owner-added 2026-08-05)

**Runs 3rd in the re-sequenced queue — before the Modes ADR, not after.** Simplify the
existing surfaces first; design new ones on the cleaned-up base.

Once the simplified landing page ships and settles, run a dedicated audit across the whole
application. One question per screen:

> **Is this interface explaining the product, or helping the learner?**

- Explaining the product → candidate for simplification.
- Helping the learner make their next decision → doing its job.

This is a *narrative/UX* pass — it must not change Mentor OS architecture, the Journey
Authority contract, or any frozen subsystem. It generalizes the mindset that produced Slice 1
(the four-question first-screen test) from the landing page to every surface. Composes with
the §6 visual-hierarchy law and with initiative 5 (UI Polish), but is its own pass: narrative
first, polish second.
