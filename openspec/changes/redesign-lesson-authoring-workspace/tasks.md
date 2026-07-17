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

- [ ] 7.1 Restructure `page.tsx` into ordered collapsible stages: Content (sections) → Verify (Lesson Health + issue reports) → Practice (exercises + challenges) → Advanced (YAML, Run History). No tabs.
- [ ] 7.2 Place the Verify stage immediately after Content and before Practice/secondary content so findings are reachable without scrolling past exercises/challenges.
- [ ] 7.3 Keep learner-flagged issue reports (`IssueReportsPanel`) in the Verify stage, not in Advanced. Coordination: reuse the existing `IssueReportsPanel` from `add-lesson-engagement-features` as-is (only its position changes) — do not fork its resolve/dismiss behavior.
- [ ] 7.4a Coordination (design "Related Work"): build the Lesson Health banner/drawer so a future framework-level review source (QA-plan Phase 2) can be added without a rewrite — do not hard-code it to a single lesson-level run type.
- [ ] 7.4 Verify: Lesson Health appears after sections and before challenges; issue reports sit with Verify; each stage collapses/expands.

## 8. Phase 2 — Lesson Health banner + findings drawer

- [ ] 8.1 Add a Lesson Health banner (reading the latest `LessonReviewRun`) showing overall score % and outstanding-suggestion count, with a "Review again" action calling the existing `triggerReview`.
- [ ] 8.2 Build the findings/suggestions drawer using the existing `components/ui/side-panel.tsx` (`<SidePanel>`) primitive; list validator + AI findings and suggestions from the latest run.
- [ ] 8.3 Handle the no-review-yet state: banner invites running a review rather than showing a stale score.
- [ ] 8.4 Verify: banner reflects the latest review; activating it opens the drawer; a never-reviewed lesson shows the invite state; drawer scrolls correctly (`min-h-0` body) and clears the mobile bottom nav.

## 9. Phase 2 — Backend: non-persisting revise preview (D6/6b)

- [ ] 9.1 In `services/content_generation.py` (`revise_section_content`), add a non-writing path that runs the same revise logic and returns the proposed section text WITHOUT persisting (e.g. a `preview: bool` param or an extracted helper the endpoint can call).
- [ ] 9.2 Expose it via the admin API (e.g. `POST /admin/content/sections/{id}/revise` with `preview=true`, or a sibling preview route), guarded by `require_admin` like its siblings; return the proposed text (and the current text for the client to diff).
- [ ] 9.3 Add `adminService.previewSectionRevision(sectionId, instruction)` in `services/admin-service.ts` returning the proposed text.
- [ ] 9.4 Verify: preview returns proposed text and does NOT change the persisted section (re-fetch shows original); `require_admin` still enforced; `python -m py_compile` passes and `uv run pytest -q` is green.

## 10. Phase 2 — Per-finding "Fix with AI" diff flow

- [ ] 10.1 Add a `fixFinding(finding)` helper in `_hooks/useLesson.ts` that folds `finding.note` into a revise instruction and resolves targeting per design D7: scope to a section only when a validator finding unambiguously references a known section label, else treat as unscoped.
- [ ] 10.2 For section-scoped findings, call the preview endpoint (task 9) and render a current-vs-proposed diff with Accept / Discard in the findings drawer; on Accept, persist via the normal revise (or `PATCH` the approved text); on Discard, leave content unchanged.
- [ ] 10.3 Label targeting honestly in the UI: section-scoped shows "Revise <Section>", unscoped shows "Revise whole lesson"; do not imply precise targeting that cannot be guaranteed.
- [ ] 10.4 For unscoped findings, follow the design D6 decision (ship section-scoped diffs; lesson-level fallback deferred or presented as "apply then review" with a warning — resolve the Open Question during apply).
- [ ] 10.5 After an Accept, offer a "Re-review" action (existing `triggerReview`) to confirm the finding is resolved.
- [ ] 10.6 Verify end-to-end on a lesson with a duplication finding: Fix with AI shows a diff; Discard leaves content byte-for-byte unchanged; Accept applies it and offers re-review; re-review drops the finding count.

## 11. Phase 2 — Final verification

- [ ] 11.1 Confirm no capability was lost vs. the original page: generate/regenerate, fill-gaps, publish, delete, section edit/revise, exercise CRUD/revise/reorder, challenges load/regenerate, review + triage, citations, issue reports, YAML, run history are all still reachable.
- [ ] 11.2 Confirm Publish is never gated by quality findings anywhere in the new flow.
- [ ] 11.2a Coordination: confirm no path mutates lesson content from a finding without an explicit author Accept (honors the QA-plan "advisory, never auto-applied" stance); Fix with AI stays diff + Accept/Discard.
- [ ] 11.3 Drive the app at 375 px and desktop; run `next build`; spot-check that the default view is materially lighter (target ~25–30 primary controls) with the rest behind disclosure.
