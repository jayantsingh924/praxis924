# Lucy Everywhere — Chapter 2 completion program

**Owner directive (2026-07-28): the application is not complete until Lucy is visible
across the whole learner journey; beta launches only after.** Architecture is FROZEN —
Mentor OS, Skill Graph, Evidence Pipeline, Recommendation Policy untouched. No Guided
Practice, Mock Interview, or AI Code Review. This program is a **presentation layer over
shipped intelligence**: every sprint item below maps to a primitive that already exists in
production.

**Target feeling:** today a user thinks *"main LMS use kar raha hoon"* — at launch they
must think *"Lucy meri mentor hai; main uske saath padh raha hoon."*

## Governing constraints (inherited, non-negotiable)

- **Lucy never invents** — every sentence derives from Mentor OS output or ratified policy
  copy rules (D-1/D-3 framing, R6 conservatism, "notices, never pesters").
- **Quota discipline** — Lucy's engine deliberately avoids extra LLM calls per interaction
  (the one-call rule, the no-second-safety-call rule). Presence surfaces are hot paths;
  the default voice is **deterministic seeds**, exactly as `mentor_delivery` ships today.
- **Push stays OFF** (INV-51) — everywhere means every *screen*, not notifications.
- Every sprint = its own OpenSpec change + owner review + tests + browser pass (the
  Topic Practice bar is now the floor, not the ceiling).

## Sprint map — every item → its existing primitive

> **Progress:** Sprint 0 ✅ (ADR 0023 ACCEPTED) · **Sprint 1 ✅ SHIPPED 2026-07-28**
> (PR #32, archived `2026-07-28-add-lucy-presence-s1`; browser-verified both viewports;
> PATCH contract frozen by test) · **Sprint 2 ✅ SHIPPED 2026-07-28** (PR #33, archived
> `2026-07-28-add-lucy-presence-s2`; lesson intro past→current→next arc, outro with up to
> three explained choices, verdict What→Why→Next over the untouched judge card;
> `GET /mentor/lesson-context` read-only; e2e 2/2 both viewports with the grade route
> mocked + SWs blocked — judge provably never called; drive-by fix: workspace hydration
> mismatch) · **Sprint 3 ✅ SHIPPED 2026-07-28** (PR #34, archived
> `2026-07-28-add-lucy-presence-s3`; the Mentor Dashboard — daily-plan hero with
> time-aware greeting + kind-routed action links, weekly narrative (facts, never deltas),
> ratified-D-4 technology readiness with rung-fingerprint stability + 3-skill honesty
> floor, deterministic weekly digest; `GET /mentor/home`; e2e 4/4 both viewports with the
> owner's Dashboard Test as the spec's shape) · **Sprint 4 ✅ SHIPPED 2026-07-28**
> (PR #35, archived `2026-07-28-add-lucy-presence-s4`; continuous presence — mentor
> timeline over recorded facts only (`GET /mentor/timeline`), persistent compact mentor
> card on learn/practice/progress with additive `progressed`, surface-shaped presence
> seeds + `practice` surface, Lucy-first nav anchor with live badge; e2e 4/4 both
> viewports, nothing fabricated for fresh learners) · **Sprint 5 ✅ SHIPPED 2026-07-28** (PR #36, archived `2026-07-28-add-launch-readiness-s5`; launch-readiness sweep green — empty-state honesty, 320px floor, keyboard journey; 0 critical findings; ACCEPTED for closed beta; one owner-gated gate open: production backup scheduling). **PROGRAM COMPLETE.**

### Sprint 1 — Complete Lucy Presence
| Item | Composes from | New? |
|---|---|---|
| Lucy Welcome screen | warming-up state + `greeting_seed` (ships) | screen only |
| Onboarding conversation | existing onboarding fields (`goal`, `learning_track`, `focus_areas`) | Lucy-voiced flow over same fields — **fork F2** |
| Goal selection | same fields + track model (ADR 0021) | presentation |
| Personalized learning plan | `get_or_build_plan` + presence payload (ships) | first-plan reveal moment |

### Sprint 2 — Learning Experience
| Item | Composes from | New? |
|---|---|---|
| Lesson intro by Lucy | lesson metadata + learner's skill state on this lesson's skills (`get_state_views`) | copy surface — voice per **F1** |
| Lesson outro by Lucy | completion state + "what moved" (state before/after is derivable) + next item | copy surface |
| Challenge feedback by Lucy | the grader's existing verdict + feedback text | **reframe, not re-generate — fork F4** |
| Next recommendation | plan items + Topic Practice links (ships) | placement |

### Sprint 3 — Mentor Experience
| Item | Composes from | New? |
|---|---|---|
| Daily Plan page | planner output + D-5-style action links (NB: full action mapping is Guided-Practice scope — this page presents plan items with their existing lesson/challenge attachments, no new selection logic) | page |
| Progress narrative | StateViews + continuity notes + events (ships) | narrative composition — **F1** |
| Weekly summary | aggregation over attempts/state deltas for the week | **fork F5** |
| Interview readiness card | **ratified D-4 formula** (weighted rungs × retrievability, provisional-capped, rung-transition updates) | first D-4 implementation — **fork F3** (readiness over WHICH skill set) |

### Sprint 4 — Application Polish
Lucy-first navigation · dashboard redesign around the mentor card · mentor timeline (the
`learner_events` log, rendered — it already stores milestones/plan events) · consistent
presence on every screen. Pure frontend composition; the timeline reads an existing table.

### Sprint 5 — Launch Readiness
End-to-end walkthrough spec (extends the e2e suite) · UX/mobile polish per CLAUDE.md
conventions · empty states (every one Lucy-voiced and honest) · loading states ·
production verification · launch checklist (includes the **pre-beta backups gate** from
project-plan §4 — unchanged, still owner-gated ops).

## Design forks — owner rulings needed BEFORE Sprint 1 code

| # | Fork | Options | Recommendation |
|---|---|---|---|
| **F1** | **Lucy's voice at scale** — deterministic seed copy (shipped pattern: instant, free, testable) vs LLM prose layer (known open item; per-page-load quota cost on hot paths) | (a) deterministic everywhere · (b) LLM everywhere · (c) hybrid: deterministic on hot paths, LLM only for **cached one-time** artifacts (weekly summary, lesson outro) | **(c) hybrid** — but Sprint 1–2 ship deterministic-only; LLM prose enters at Sprint 3 for cached artifacts, behind the existing failover/cache stack |
| **F2** | **Onboarding conversation shape** — scripted Lucy-voiced steps writing existing fields vs real LLM chat onboarding | scripted = deterministic, fast, zero quota, same data; chat = slower, riskier first impression | **Scripted Lucy-voiced flow** (feels conversational, is deterministic); real chat stays available via Lucy anytime |
| **F3** | **Readiness card scope** — D-4 needs a skill SET; Interview Track (which would define sets) is deferred | (a) per-technology readiness (learner's track technology's canonical skills — computable today) · (b) invent track definitions now (scope creep) | **(a) per-technology** — "FastAPI readiness 62%" from the 5 REST skills; honest label "based on N skills you've touched" |
| **F4** | **Challenge feedback by Lucy** — the verdict already contains AI feedback | (a) present existing verdict in Lucy's frame (zero extra calls) · (b) second LLM pass to "Lucify" (violates the one-call cost discipline) | **(a)** — framing, not regeneration |
| **F5** | **Weekly summary form** — deterministic digest vs LLM narrative; where | in-app page/card only (push OFF); generated once per week and **cached** if LLM | deterministic digest in Sprint 3; LLM narrative as the F1(c) pilot — cached, once weekly, failover-safe |

## Sequencing & delivery

One sprint = one OpenSpec change = one PR = one browser pass. Sprint order as the owner
listed. Sprint 3's readiness card is the only item touching a ratified-but-unbuilt policy
(D-4); it gets extra test weight. Sprint 5 ends with the launch checklist — which hands
back to the adoption assets (already on `docs/adoption-launch`) and the beta kit.

**Definition of done for the program (owner's words):** a learner's journey — first visit
→ onboarding → lesson → challenge → practice → progress — never shows a screen where the
mentor is absent, silent-without-reason, or generic.
