# Learning Visual System (LVS) — Proposal

> **Status: PROPOSAL — awaiting co-founder review (10 lenses) and scheduling. Level 1 is
> active now (content conventions, zero code). Levels 2–3 are FEATURE work: they enter only
> through the co-founder review + the feature-freeze/beta gates, per GDDD G15's boundary
> ("the invariant never authorizes frontend work").** Created 2026-08-05 from the owner's
> L2 visual review (content 9.8 / flow 9.5 / **visual quality 6.5**).

## The problem

Lesson visuals today are ASCII inside code fences. They beat prose (G15), but: everything
renders in the same green monospace ("I am reading documentation"), diagrams don't create a
*picture* in the learner's mind, and hand-drawn ASCII across 300+ lessons will be
inconsistent and unmaintainable. The fix is a **design system for teaching** — like Material
UI, but for explanations: lessons emit *semantic* visuals; the renderer makes them beautiful
and consistent.

## Level 1 — markdown-native conventions (ACTIVE NOW, zero code)

The current renderer already gives real, non-monospace UI that we were under-using:

| Owner's component | Today's primitive (already renders as real UI) |
|---|---|
| Comparison Table / Before-vs-After | **GFM table** — styled HTML table, horizontally scrollable |
| Info Card / Tip / Warning | **Callout blockquote** — `> **Tip:** …` renders as a colored icon card (note/warning/tip/tldr) |
| Flow Diagram / Architecture Card | **mermaid** (SVG) for structure; fenced box-art ONLY for hero diagrams |
| Token Chips | table cells with inline code chips: `[Chat]` `[G]` `[PT]` |
| Memory Bar / Progress | fenced text-art (monospace alignment is the point) |
| Chat Bubble | blockquote pairs / table with 🙂 ⚙️ columns (approximation) |

**Level-1 rule (now in the generation contract):** tables for comparisons, callout cards for
asides, mermaid for structure; a code fence is reserved for code and for the few diagrams
where monospace alignment IS the message (hero visual, bars). This alone removes most of the
"documentation feel".

## Level 2 — curriculum visual component library (FEATURE — needs a window)

A small set of custom lesson components, authored semantically in markdown (directive syntax,
e.g. `:::system-user-cards` or fenced `visual:` blocks) and rendered by React components in
`markdown.tsx`:

`SystemUserCards` · `BeforeAfter` · `FlowCards` · `TokenChips` · `MemoryBar` · `ChatBubbles`
· `DecisionTree` · `Timeline` · `HeroFrame` (the lesson's one identity visual, styled
distinctly)

Design goals: responsive, theme-consistent, and **content stays portable** — the markdown
remains meaningful even if a renderer doesn't know the component (graceful fallback to the
Level-1 primitive). Migration is cheap because Level-1 content is already *semantically*
shaped (tables/boxes → components map 1:1).

Cost estimate: one focused frontend slice (components + directive parsing + fallbacks +
mobile QA per the UI conventions in CLAUDE.md). Prerequisites: co-founder review, a deliberate
feature window (post the current journey-only freeze), and the L1/L2 lessons as the test
content.

## Level 3 — interactive widgets (FUTURE, already parked)

Temperature slider, token animation, context-window animation, prompt playground. Already
parked by G15/G13 pattern: post-beta product proposal, separate review. Not re-argued here.

## Sequencing recommendation

1. **Now:** Level 1 conventions in the F1 seed contract + retrofit L1/L2 (done alongside this
   proposal).
2. **After F1 ships + retrospective:** decide Level 2 with evidence (which visuals learners
   actually needed) — the retrospective's Hero-Visual/visual-language candidates and this
   proposal merge into one feature review.
3. **Post-beta:** Level 3 alongside the knowledge-platform vision review.
