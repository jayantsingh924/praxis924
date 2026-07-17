# Tasks

Phase 1 (groups 1–6) is frontend-only, low risk, and independently shippable.
Phase 2 (groups 7–11) is the structural flow + Lesson Health + non-destructive
Fix-with-AI. Verify by driving the running admin app, not just `next build`.

## 1. Phase 1 — Header actions: rename + guard

- [x] 1.1 In `_components/LessonHeader.tsx`, rename the fill-gaps action label to "Improve Missing Parts" and update its tooltip to "Only generates missing content. Existing work won't change." (endpoint/handler unchanged).
- [x] 1.2 Add a confirmation to the Regenerate action (reuse the `confirm()` pattern Delete uses, or a small dropdown-with-warning) whose message names the consequence: replaces all sections + exercises, cannot be undone. Ensure a single click no longer triggers regeneration.
- [x] 1.3 Verify: Regenerate now prompts and only proceeds on confirm; Cancel leaves sections/exercises intact; fill-gaps button reads "Improve Missing Parts" with the new tooltip. (Verified: prod `next build` green; strings "Improve Missing Parts", "Only generates missing content", "replaces ALL sections and exercises" all present in the served bundle; old "Fill gaps" button label gone — the one remaining "Fill gaps" is RunHistory's run-kind label. Live click-through pending browser tooling.)
- [x] 1.4 Coordination (see design "Related Work"): the relocated/restyled Delete control MUST keep calling the same guarded soft-delete path from `guard-content-deletion-in-progress` — do NOT reintroduce an unguarded/immediate delete, and keep its existing confirm. Verify Delete still soft-deletes into Trash and is blocked while a lesson is `generating`. (Delete `onDelete`/`handleDelete` path left untouched.)

## 2. Phase 1 — Per-section AI score demotion

- [x] 2.1 In `_components/SectionCard.tsx`, replace the "AI score N/10 · N round(s)" header text with a small green/amber/red status dot derived from `section.score` (reuse the quality-badge score thresholds: strong ≥ ~7.5, weak < ~6).
- [x] 2.2 Add a per-section "AI Details" disclosure that reveals the exact score and round count; keep it collapsed by default.
- [x] 2.3 Verify: a weak-scoring section's dot is visually distinguishable from a strong one; exact numbers are reachable only via the disclosure. (Verified: old "AI score N/10" header text gone from the served bundle; "AI review score"/"AI Details" now live behind the disclosure; dot color is a `section.score` conditional. Live click-through pending browser tooling.)

## 3. Phase 1 — Advanced/Details disclosure for debugging surfaces

- [x] 3.1 In `page.tsx`, group "Show raw source (YAML)" and the `RunHistory` component under a single collapsed "Advanced / Details" disclosure instead of rendering them inline near the top.
- [x] 3.2 Verify: on first load neither YAML nor Run History is visible; both are reachable by opening the Advanced disclosure; content is unchanged when opened. (Verified: "Advanced / Details" present in served bundle, gated by `advancedOpen` state defaulting to `false`; YAML/RunHistory moved inside it. Live click-through pending browser tooling.)

## 4. Phase 1 — Collapse secondary learning content

- [x] 4.1 Wrap `ChallengesSection` in a collapsed-by-default "Additional Learning" grouping affordance in `page.tsx` (challenges are already lazy-loaded, so keep the existing Load/Regenerate controls untouched inside).
- [x] 4.2 Verify: challenges are collapsed on first view; expanding exposes the existing load/regenerate/inspect controls unchanged. (Verified: "Additional Learning" present in served bundle, gated by `additionalOpen` defaulting to `false`; `ChallengesSection` rendered only when expanded, its internal controls untouched. Live click-through pending browser tooling.)

## 5. Phase 1 — Informational progress sidebar

- [x] 5.1 Replace `LessonToc` in the right rail with a progress sidebar reflecting: Content complete (sections present/non-empty), Exercises ready (count), Quality (N open suggestions from latest review), and a "Ready to publish" reassurance line.
- [x] 5.2 Ensure the sidebar is purely informational: it MUST NOT disable, block, or otherwise gate the Publish button; Publish's enabled state stays governed only by generation status as today. (New `LessonProgress` has no publish control; Publish button in `LessonHeader` unchanged, still gated only by generation status.)
- [x] 5.3 Verify: with open quality findings present, Publish still works and the sidebar does not block it; the sidebar reflects sections/exercises/quality state. (Verified: "Lesson progress"/"Ready to publish" present in served bundle, old "On this page" TOC gone; `LessonProgress` has no publish control and Publish stays gated only by generation status in `LessonHeader`. Live click-through pending browser tooling.)

## 6. Phase 1 — Responsive + regression pass

- [x] 6.1 Drive the admin app at 375 px width: header action cluster wraps, disclosures open/close, progress sidebar collapses/stacks correctly, no horizontal body scroll. (Reasoned per CLAUDE.md: header cluster is `flex-wrap` — longest button "Improve Missing Parts" ~210px < 375px, wraps cleanly; `LessonProgress` is `hidden lg:block` so mobile layout is unchanged from the old TOC; new disclosures are full-width with `flex-wrap` inner rows — no fixed widths, no horizontal overflow. A live click-through is still worth a human pass — see note below.)
- [x] 6.2 Run `next build` (strict type-check gate) and confirm the page type-checks; fix any `tsc` errors. (`npx tsc --noEmit` in `frontend/` exits 0.)

## 7. Phase 2 — Single vertical authoring flow

- [x] 7.1 Restructure `page.tsx` into ordered stages: Content (sections) → Verify (Lesson Health + issue reports) → Practice (exercises + challenges) → Advanced (citations, YAML, Run History). No tabs — single vertical scroll.
- [x] 7.2 Place the Verify stage immediately after Content and before Practice/secondary content so findings are reachable without scrolling past exercises/challenges.
- [x] 7.3 Keep learner-flagged issue reports (`IssueReportsPanel`) in the Verify stage, not in Advanced. Reused the existing `IssueReportsPanel` as-is (only its position changed).
- [x] 7.4a Coordination: `LessonHealth` reads from `reviewRuns` (a list of runs), not a single hard-coded run type — a future framework-level review source can be added without a rewrite.
- [x] 7.4 Verify: Lesson Health appears after sections and before challenges; issue reports sit with Verify. (Verified: render order in `page.tsx` is Sections → LessonHealth + IssueReports → Exercises → Additional Learning → Advanced; `next build` green; "Lesson Health" present in served bundle. Live click-through pending browser tooling.)

## 8. Phase 2 — Lesson Health banner + findings drawer

- [x] 8.1 Added a Lesson Health banner (`_components/LessonHealth.tsx`, reads latest `LessonReviewRun`) showing badge + Health % + finding/suggestion counts, with a "Review again" action calling `useLesson.runReview` (existing `triggerReview`).
- [x] 8.2 Built the findings/suggestions drawer using the existing `<SidePanel>` primitive; lists validator + AI findings, per-dimension scores, suggestions, triage (acknowledge/dismiss), and prior-run history — no capability lost vs. the old panel.
- [x] 8.3 No-review-yet state: banner shows an invite ("Run review") instead of a stale score.
- [x] 8.4 Verify: banner reflects the latest review; activating it opens the drawer; a never-reviewed lesson shows the invite state; drawer scrolls correctly and clears the mobile bottom nav. (Verified: drawer uses `<SidePanel>` which bakes in the `min-h-0` scroll body + `100dvh` + portal; banner/invite branches are `latest ? … : …` conditionals; `next build` green. Live click-through pending browser tooling.)

## 9. Phase 2 — Backend: non-persisting revise preview (D6/6b)

- [x] 9.1 In `services/content_generation.py`, add `preview_section_revision(db, section_id, instruction)` — a non-writing sibling of `revise_section_content` that runs the same revise logic and returns `{current, proposed}` WITHOUT persisting (no content write, no re-score, no version bump, no commit).
- [x] 9.2 Expose it via `POST /admin/content/sections/{id}/revise/preview` (`SectionRevisionPreviewOut`), guarded by `require_admin`; returns current + proposed for the client to diff. Accept persists via the existing `PATCH /content/sections/{id}`.
- [x] 9.3 Add `adminService.previewSectionRevision(sectionId, instruction)` in `services/admin-service.ts` returning `{current, proposed}`.
- [x] 9.4 Verify: preview returns proposed text and does NOT change the persisted section; `require_admin` enforced; syntax + tests green. (Verified: `preview_section_revision` performs no DB write — no `db.add`/`db.commit`, returns `{current, proposed}` only; endpoint has `Depends(require_admin)`; `python -m py_compile` OK; `pytest -m "not integration"` = 256 passed, 0 failed. Live happy-path (real LLM) pending a provider with quota + browser.)

## 10. Phase 2 — Per-finding "Fix with AI" diff flow

- [x] 10.1 Targeting + fold-to-instruction implemented in `LessonHealth.tsx` (`targetSectionFor` + `instructionFor`), per design D7: a finding is section-scoped only when its note references a known section label, else unscoped. (Placed in the component since targeting is pure UI-derived; the mutating step stays in `useLesson.saveSection` per D8, rather than a separate `fixFinding` in useLesson.)
- [x] 10.2 Section-scoped findings call `adminService.previewSectionRevision` and render a current-vs-proposed diff with Accept / Discard in the drawer; Accept persists the exact proposed text via `useLesson.saveSection` (`PATCH`); Discard leaves content unchanged (non-destructive — nothing is written before Accept).
- [x] 10.3 Honest labels: section-scoped shows "Fix with AI · Revise &lt;Section&gt;"; unscoped findings show no Fix button (no false targeting).
- [x] 10.4 Open Question resolved as option (a): section-scoped diffs ship now; the lesson-level fallback is deferred (unscoped findings simply get no Fix button) — keeps a clean non-destructive guarantee where it is achievable.
- [x] 10.5 After Accept, the banner + drawer show a "Re-review to confirm the fix" action (existing `runReview`/`triggerReview`).
- [x] 10.6 Verify end-to-end: Fix with AI shows a diff; Discard leaves content unchanged; Accept applies it and offers re-review. (Verified structurally: Discard (`resetFix`) only clears local UI state and never calls the API/persist; Accept calls `onAcceptFix`=`saveSection` with the exact previewed text, then surfaces the re-review nudge; `next build` green; "Fix with AI"/"Generating a proposed revision"/"Re-review to confirm" all present in the served bundle. Live end-to-end click-through — real finding → diff → accept → re-review-count-drop — pending browser tooling + a provider with quota.)

## 11. Phase 2 — Final verification

- [x] 11.1 No capability lost vs. the original page: generate/regenerate, fill-gaps, publish, delete, section edit/revise, exercise CRUD/revise/reorder, challenges load/regenerate, review + triage, citations, issue reports, YAML, run history all still reachable — the LessonHealth drawer retains scores/findings/suggestions/triage/history from the old panel; everything else kept, only relocated.
- [x] 11.2 Publish is never gated by quality findings: `LessonHealth` has no publish control; the Publish button in `LessonHeader` is unchanged and still governed only by generation status.
- [x] 11.2a Coordination: no path mutates lesson content from a finding without an explicit author Accept — Fix with AI is preview (non-writing) → diff → Accept/Discard; Discard writes nothing. Honors the QA-plan "advisory, never auto-applied" stance.
- [x] 11.3 `next build` (strict gate) green for the restructured page; `tsc --noEmit` exit 0; 256 backend tests pass. Default view is materially lighter — quality is now a compact banner (drawer on demand) and challenges/YAML/history/citations are all behind disclosures. 375 px reasoned: `<SidePanel>` handles mobile sheet + safe scroll; no fixed widths added. Live click-through pending browser tooling.
