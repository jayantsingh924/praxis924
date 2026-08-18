# Learning Visual System (LVS) — a Teaching Language for the Praxis Curriculum

> **Status update (2026-08-17):** Level 2's renderer has since shipped (7 kinds in
> `lesson-visuals.tsx`, 6 already used in real hand-authored GenAI content) — read
> [`plans/lvs-learning-visual-system-charter.md`](../plans/lvs-learning-visual-system-charter.md)
> for that ruling. This doc's **EXECUTION FREEZE below still governs generator-side wiring**
> specifically: investigated read-only 2026-08-17 (found the generator has zero `visual:`
> awareness), and deliberately left as an unresolved decision rather than implemented — see
> [`backlog.md` item 8](../backlog.md). The F1 retrospective this freeze is conditioned on had
> not happened as of that investigation (`project-plan.md` §7 still lists it "not scheduled").
>
> **Original status: PROPOSAL — awaiting co-founder review (10 lenses) and scheduling. Level 1 is
> active now (content conventions, zero code). Levels 2–3 are FEATURE work: they enter only
> through the co-founder review + the feature-freeze/beta gates, per GDDD G15's boundary
> ("the invariant never authorizes frontend work").** Created 2026-08-05 from the owner's
> L2 visual review (content 9.8 / flow 9.5 / **visual quality 6.5**).

**Owner reframing (2026-08-05, binding for this proposal):**
1. **This is not a component library; it is a teaching language.** A library is
   implementation; a teaching language is pedagogy — the components are merely its renderer.
2. **Scope is the WHOLE curriculum, permanently** — FastAPI, ASP.NET Core, JavaScript, React,
   GenAI and every future domain use the same language. It is a curriculum asset at the same
   altitude as the methodology, not a GenAI feature.
3. **Evidence-gated evolution:** no further visual ideas are added by intuition. L1/L2 go in
   front of 10–20 real beginners first — where their eyes stop, where they scroll past, what
   they ask Lucy — and the LVS evolves from that evidence (the platform's evidence-first
   rule applied to itself).

## Patterns before components (owner ruling)

The language is defined as **teaching patterns**; components only render them. First
vocabulary of patterns:

| Pattern | Teaches | Example |
|---|---|---|
| **Mystery** | question → wrong intuition → correct intuition | L1's "where does the answer come from?" |
| **Comparison** | wrong vs correct, before vs after | L2's one-string vs two-boxes |
| **Flow** | input → process → output | the prediction loop |
| **Decision** | if → then branches | sampling temperature choices |
| **Memory** | a bounded bar that fills and trims | the context window |
| **Timeline** | past → present → future | conversation replay |

A lesson author (human or generator) thinks in patterns; the renderer decides how a pattern
looks at Level 1 (tables/callouts/text-art) vs Level 2 (components). This keeps 300+ lessons
consistent even if the rendering tier changes underneath.

## Visual vocabulary (one meaning, one look — forever)

Across every lesson of every domain: SYSTEM always the same color; USER always the same
color; the LLM always the same icon; TOKEN always the same chip; MEMORY always the same bar;
ERROR always the red card; SUCCESS always the green card. After enough lessons the learner
reads the *notation* before the words — the Apple-HIG effect for teaching. (This merges the
F1-retrospective "Praxis visual language" candidate into the LVS review.)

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

## Owner inputs for the post-F1 review (recorded 2026-08-05 — NOT implemented; the freeze
below governs)

- **Lesson-level teaching patterns are the real reusable asset.** L1's pattern
  (Mystery → Misconception → Mental Model → Visual → Technical Name → Code) and L2's
  (Mystery → Wrong Attempt → Failure → Question → Mental Model → Solution → Rule) are not
  GenAI patterns — they apply to SQL injection, auth, RAG, Docker, anywhere. The
  retrospective should catalogue them as **Teaching Pattern #1, #2, …** rather than only
  "the L1 benchmark".
- **Future generator flow:** *choose the best teaching pattern, then generate the lesson* —
  the pattern becomes a generation input, which is how pedagogy (the true bottleneck)
  scales past the hand-polish layer.
- **Hero visuals derive from the pattern**, not from per-lesson invention: comparison
  lesson → Before/After; failure lesson → Wrong→Correct; architecture → Flow; decision →
  Decision Tree.
- **Four systems are emerging and should stay distinct:** Curriculum (what to teach) ·
  Teaching System (how to teach) · Generation System (how lessons are produced) · Review
  System (how quality is maintained).

- **Mental movies, not decorated text (owner, L3 review — a corrected reading of G15, not a
  new rule):** a "picture" is a SCENE the learner watches (one prompt at temperature 0.0 vs
  1.0 → two different stories; top_p as a jar of allowed words), never an information
  graphic decorating prose. Concept structure: hero illustration → one sentence → short
  explanation → real example → practice. Candidate per-lesson completeness bar (evidence-
  gated): 1 hero illustration · 2 mental models · 1 flow · 1 before/after · 1 memory hook.
- **The owner's own caveat, recorded:** "ye AI se automatically nahi aayega" — the teaching
  language must be *designed* first; the generator follows it. Today the movie layer is the
  human hand-polish pass; the LVS review decides how it scales.

**EXECUTION FREEZE (owner, 2026-08-05 — binding until the F1 retrospective):** no more
architecture, no more pedagogy changes, no more visual ideas. Only: L2 finish → L3–L6
finish → F1 complete → 10–20 real beginners (record: where they stop, which visual they
remember, what they ask Lucy, which MCQs they fail) → retrospective. Every idea above waits
for that evidence.

## Sequencing recommendation

1. **Now:** Level 1 conventions in the F1 seed contract + retrofit L1/L2 (done alongside this
   proposal).
2. **After F1 ships + retrospective:** decide Level 2 with evidence (which visuals learners
   actually needed) — the retrospective's Hero-Visual/visual-language candidates and this
   proposal merge into one feature review.
3. **Post-beta:** Level 3 alongside the knowledge-platform vision review.
