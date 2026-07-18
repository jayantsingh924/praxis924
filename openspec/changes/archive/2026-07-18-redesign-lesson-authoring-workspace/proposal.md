## Why

The admin lesson-detail page (`/admin/content/[contentId]`) exposes authoring, AI
generation, quality review, publishing, and debugging on a single screen (~80
visible controls). This serves developers well but overwhelms the primary user —
a content author — who arrives to make one lesson good, not to operate an AI
pipeline. The problem is information architecture, not missing functionality: the
right features exist but are flat, undifferentiated, and defaulted to their most
technical presentation. This change reshapes the page into an AI-first authoring
workspace (Notion / Cursor / Grammarly feel) without removing any capability.

## What Changes

Delivered in two phases so the low-risk copy/layout wins ship independently of the
larger structural work.

**Phase 1 — progressive disclosure, no structural refactor:**
- Rename the "Fill gaps" action to **"Improve Missing Parts"** with a tooltip:
  "Only generates missing content. Existing work won't change." (Same endpoint.)
- **BREAKING (UX safety):** Regenerate becomes a guarded destructive action. It
  currently has NO confirmation yet silently deletes all sections + exercises and
  bumps the version; Delete already confirms. Regenerate SHALL require an explicit
  confirmation that warns it replaces all content.
- Demote the per-section AI score: replace the "AI score 8/10 · 3 rounds" text
  with a subtle colored status dot (green/amber/red) as a triage cue; the exact
  number and rounds move into an "AI Details" disclosure. The signal stays; the
  clutter goes.
- Move "Show raw source (YAML)" and generation Run History into an Advanced /
  Details disclosure (they are debugging surfaces, not authoring surfaces).
- Collapse Coding Challenges by default under an "Additional Learning" group
  (already lazy-loaded, so no extra cost).
- Replace the plain table-of-contents right rail with an informational **progress
  sidebar** (Main Explanation / Example / Summary / Exercises / Quality).
  Constraint: it is purely informational and MUST NOT gate Publish — quality
  review is deliberately advisory-only in this codebase.

**Phase 2 — structural authoring flow:**
- Restructure the page into a single vertical **Create → Improve → Verify →
  Publish** flow with collapsible stages (Notion/Docs-style scroll, NOT tabs —
  tabs break the linear journey). Advanced/debugging lives in its own disclosure.
- **Move verification up.** Surface Lesson Health high in the flow (right after the
  lesson content, before secondary content), not buried at the page bottom — so an
  author fixes an issue in-context (e.g. "Summary duplicates Key Points" while the
  Summary is still on screen) instead of context-switching to the bottom.
- Replace the inline Lesson Quality panel with a **Lesson Health** banner (score %
  + N suggestions + Review Again) that opens a side drawer of findings/suggestions.
- Add per-finding **"Fix with AI"** as a **non-destructive diff preview**, not an
  overwrite: the finding is folded into a revise instruction, the AI produces a
  proposed revision, and the author sees **current vs. proposed** and chooses
  Accept or Discard (GitHub-PR feel). It routes to the EXISTING revise
  behavior — `POST /content/sections/{id}/revise` when the finding maps to a
  section, `POST /content/{id}/revise` (lesson-level) as the fallback — and offers
  Re-review after Accept to confirm the finding is resolved.

Keep learner-flagged issue reports with Review (actionable author work), NOT in
Advanced. Phase 1 is frontend-only. Phase 2's diff preview needs one small,
contained backend addition — a non-persisting "preview" mode of the revise flow so
the proposed text can be shown before it is committed — evaluated in design.md
against the alternative of reusing the existing persist-then-revert-on-discard path.

**Phase 3 — north star (out of scope here, informs Phase 2's shape):**
The intent is for the AI to shift from *critic* to *editor*: today it reports
"Summary duplicates Key Points"; the endpoint of this direction is "I found
duplication — here is a rewritten Summary that removes it; review the diff." The
per-finding diff-preview built in Phase 2 is deliberately the first step of that
generalization, so Phase 2's UI and (optional) preview endpoint are shaped to grow
into it rather than be replaced.

## Capabilities

### New Capabilities
- `lesson-authoring-workspace`: The admin lesson-detail UI's information
  architecture and progressive-disclosure behavior — the authoring flow, which
  controls are primary vs. disclosed, the guarded Regenerate action, the
  informational progress sidebar, the Lesson Health banner + findings drawer, and
  the per-finding "Fix with AI" wiring over existing revise endpoints.

### Modified Capabilities
- `lesson-quality-review`: only its **admin presentation** requirement changes. The
  existing "Admin Lesson Quality panel" requirement (an inline panel) is narrowed to
  a form-agnostic *data contract* (which review data the admin surface must convey +
  badge derivation + low-confidence de-emphasis + prior-runs access), and the actual
  UI *form and placement* (Lesson Health banner + on-demand findings drawer,
  positioned high in the flow) is delegated to `lesson-authoring-workspace`. This
  avoids two specs describing the same admin surface and prevents the old
  panel-shaped requirement from going stale. The review computation, `LessonReviewRun`
  persistence, triage, and API requirements are unchanged.

<!-- admin-content (CRUD/lifecycle/revise endpoints) and challenges are only reused,
     not modified: their requirements keep their current wording. content-trash and
     content-issue-reports (from other in-flight changes) are likewise only reused —
     the redesign relocates their surfaces but does not redefine their behavior. -->

## Impact

- **Phase 1: frontend only.** No backend endpoint, schema, or AI-pipeline changes.
- **Phase 2:** frontend restructure plus (pending the design.md decision) one small,
  contained backend addition — a non-persisting "preview" mode of the revise flow —
  so a proposed revision can be shown as a diff before it is committed. No new AI
  pipeline, no schema change.
- Primary files:
  - `frontend/src/app/admin/content/[contentId]/page.tsx` (layout / flow)
  - `frontend/src/app/admin/content/[contentId]/_hooks/useLesson.ts` (may gain a
    thin `fixFinding` helper composing existing revise calls)
  - `_components/LessonHeader.tsx` (rename, guarded Regenerate)
  - `_components/SectionCard.tsx` (AI-score dot + AI Details disclosure)
  - `_components/ExercisesSection.tsx`, `ChallengesSection.tsx` (collapse defaults)
  - `_components/LessonQualityPanel.tsx` → Lesson Health banner + drawer
  - `_components/RunHistory.tsx`, `LessonToc.tsx` (relocate into Advanced; TOC →
    progress sidebar)
- Reuses `components/ui/side-panel.tsx` (`<SidePanel>`) for the findings drawer per
  the repo's overlay-primitive convention.
- No new dependencies. No API-client changes required for Phase 1; Phase 2 reuses
  `adminService.reviseSection` / `adminService.reviseLesson` / `triggerReview`.
- Risk is contained to admin UI; learner-facing surfaces are untouched.
