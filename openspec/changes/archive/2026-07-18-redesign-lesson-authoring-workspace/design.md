## Context

The admin lesson-detail page (`/admin/content/[contentId]`) is a single Next.js
client page whose state is centralized in one hook, `useLesson`, and rendered
through a flat stack of components: `LessonHeader`, `SectionCard` (×4),
`ExercisesSection`, `ChallengesSection`, `LessonQualityPanel`, `CitationsPanel`,
`IssueReportsPanel`, `RunHistory`, and a `LessonToc` right rail. Everything renders
at once (~80 visible controls). Every button already maps to a stable backend
endpoint (generate, fill-gaps, publish, delete, section/exercise CRUD + revise,
challenges, review-runs + triage). The backend is not the problem; the page's
information architecture is.

The product intent (settled with the requester) is **Option B — AI writing
workspace**, not an AI control panel: optimize the default for a non-technical
author (SMEs, teachers, content writers who will author here as the platform
scales), keep every power-user/debugging control reachable behind disclosure. The
authoring mental model is linear — **Create → Improve → Verify → Publish** — and
verification (quality findings) must sit *near* the content so fixes happen
in-context.

Constraints from the codebase (CLAUDE.md and the read of the current page):
- Quality review is **advisory-only and MUST NOT gate publish**.
- Overlays must reuse `components/ui/side-panel.tsx` (`<SidePanel>`) and
  `components/ui/modal.tsx` (`<Modal>`) — hand-rolled `fixed inset-0` overlays have
  regressed layout ~17 times; the primitives bake in the portal + scroll-lock.
- `flex-col` scroll containers need `min-h-0` on the scrolling child; centered
  modals need `max-h-[90vh]` + internal scroll; floating elements must clear the
  mobile bottom nav.
- The existing revise endpoints **apply and persist** the revision and return the
  updated row — there is no "propose without persisting" path today.
- No git-in-dev; ship via the GitHub repo. `next build` type-checks (the strict
  gate is ON), but it does not verify layout — responsiveness must be reasoned/driven.

## Goals / Non-Goals

**Goals:**
- Reduce the default-view control count from ~80 to ~25–30 via progressive
  disclosure, with zero capability loss.
- Reframe the page as a linear authoring flow with verification surfaced high.
- Make the two genuine footguns safe: unconfirmed Regenerate, and any AI overwrite
  of author content.
- Land the low-risk cleanup (Phase 1) independently of the structural work
  (Phase 2), so value ships early and rollback is trivial.
- Shape Phase 2's per-finding fix as the first concrete step of the Phase 3
  "AI editor, not AI critic" north star.

**Non-Goals:**
- No change to backend generation, review, RAG, or DBOS pipelines.
- No change to the learner-facing surfaces.
- Not building the full Phase 3 proactive AI editor (every finding auto-drafted);
  only the on-demand per-finding diff that generalizes into it.
- No tabbed layout — explicitly rejected (see Decisions).

## Decisions

### D1: Single vertical flow, not tabs

Rendered as one Notion/Docs-style scroll with collapsible stages
(Content → Verify → Practice → Advanced), not a tab bar. Tabs give random access
and break the linear Create → Improve → Verify → Publish journey the author
actually follows; they also hide "is this lesson done?" behind navigation. A single
scroll keeps the whole lesson glanceable and preserves the reward of scrolling to a
"ready to publish" end state.
*Alternative considered:* 4 tabs (Content/Practice/Review/Advanced). Rejected — it
fragments a linear task and contradicts the progress-sidebar reward model.

### D2: Verification placed high — order becomes Content → Lesson Health → Practice → Advanced

The current order buries Quality below exercises and challenges, so authors reach
it only after everything else. Moving Lesson Health to immediately after the
sections means a finding like "Summary duplicates Key Points" is visible while the
Summary is still on screen, so the fix is in-context (no scroll-to-bottom
context switch). Coding challenges and other secondary content move below it,
collapsed.
*Alternative considered:* leave Quality at the bottom as a "final gate". Rejected —
review is advisory, not a gate, and late placement forces context switching.

### D3: Progress sidebar is informational only — never gates publish

The right rail changes from a plain TOC to a progress checklist (Content complete /
Exercises ready / N suggestions / Ready to publish). It reflects state and never
disables or blocks Publish, honoring the advisory-only review contract. "Ready to
publish" is a reassurance, not a precondition; the Publish button's enabled state
stays governed only by generation status (as today), never by findings.
*Alternative considered:* soft-gate publish on zero open findings. Rejected —
violates the explicit "never gates publish" design rule.

### D4: AI score → colored dot + "AI Details" disclosure (demote, don't delete)

Per-section, replace the `AI score 8/10 · 3 rounds` text with a small
green/amber/red dot derived from the score (thresholds mirror the existing quality
badge tiers), and move the exact number + round count into a per-section "AI
Details" disclosure. The dot preserves the useful "this section is weak, look here"
triage signal while removing numeric clutter that means nothing to a non-technical
author.
*Alternative considered:* hide the score entirely. Rejected — loses a genuine
attention cue.

### D5: Regenerate becomes a confirmed destructive action

Regenerate currently has **no** confirmation yet deletes all sections + exercises
and bumps the version, while Delete (less destructive to content) *does* confirm.
Add a confirm step that names the consequence ("Replaces all sections and
exercises. This cannot be undone."). Implementation can reuse the same
`confirm()`-style guard Delete uses, or a small dropdown-with-warning; either
satisfies the spec. Keep the button visually secondary to non-destructive actions.
*Alternative considered:* leave as-is. Rejected — it is the exact footgun that
produced the "my exercises disappeared" surprise.

### D6: "Fix with AI" is a non-destructive diff — and the preview mechanism

The requirement is: activating Fix-with-AI on a finding produces an AI-proposed
revision, shown as **current vs. proposed** with Accept / Discard, and the content
is unchanged until Accept. The finding is folded into a revise instruction
(`"<finding.note>" + short directive`); section-scoped findings route to
`POST /content/sections/{id}/revise`, unscoped ones to `POST /content/{id}/revise`.

Two ways to make it non-destructive-until-accept:

- **Option 6a — reuse existing endpoints (persist-then-revert).** Call the existing
  revise (which persists), show before→after, and on Discard revert by re-saving
  the prior content via `PATCH /content/sections/{id}`. *No backend change.*
  Downsides: it *does* overwrite (a failed revert or a lost session leaves the
  lesson changed), adds version/audit noise, and is philosophically the exact
  "overwrite and hope" pattern this feature exists to avoid. For the lesson-level
  fallback (which runs as a durable DBOS workflow across all sections) a clean
  revert is not even well-defined.
- **Option 6b — add a non-persisting preview mode to revise (chosen for Phase 2).**
  Add a `preview: bool` (or a sibling `/revise/preview`) that runs the same
  `revise_section_content` logic but returns the proposed text **without
  committing**. The client shows the diff; Accept then calls the normal persisting
  revise (or a plain `PATCH` with the approved text). This is a small, contained
  addition — same service function, new non-writing return path — and it is the
  only option that makes approval genuinely non-destructive, which is the whole
  point. It also becomes the seam Phase 3 (proactive AI editor) builds on.

**Decision:** Phase 2 ships **6b** for section-scoped fixes (the common, cleanly
targetable case — e.g. duplication). The lesson-level fallback, if offered in this
change, presents the proposal as "apply then review" with an explicit warning
rather than a true diff, because a multi-section durable revise cannot be previewed
atomically; alternatively the fallback is deferred. This keeps the honest
non-destructive guarantee where it is achievable and avoids faking it where it is
not.
*Note:* this narrows the proposal's original "frontend only" claim for Phase 2 to
"frontend + one small non-writing return path on the revise service." Phase 1
remains strictly frontend.

### D7: Finding → section targeting is best-effort and explicit about it

Findings do not carry a section id. AI findings have an `area`
(accuracy/pedagogy/…); validator findings name the section only in prose. Targeting
maps a finding to a section by (a) validator findings that reference a known section
label in their `note`, else (b) leaving it unscoped → lesson-level fallback. The UI
must not imply precise targeting it cannot guarantee: a section-scoped fix says
"Revise <Section>"; an unscoped one says "Revise whole lesson". No silent
mis-targeting.

### D8: Reuse `<SidePanel>` for the findings drawer; keep `useLesson` as the state seam

The Lesson Health drawer uses the existing `<SidePanel>` primitive (portal +
scroll-lock + Escape baked in). The per-finding fix flow adds a thin
`useLesson.fixFinding(finding)` helper that composes the existing
`reviseSection`/`reviseLesson` calls plus (6b) a preview call — keeping all
lesson mutation in the one hook that already owns it, so components stay
presentational and optimistic-update logic isn't duplicated.

## Risks / Trade-offs

- **[Phase 2 restructure regresses responsive layout]** → Reuse the overlay
  primitives (no hand-rolled `fixed`), apply the `min-h-0` / `max-h-[90vh]` /
  bottom-nav-clearance rules, and drive the running app at 375 px before shipping
  (build passing ≠ layout verified).
- **[6b touches the backend after the proposal said "frontend only"]** → Scope is
  one non-writing return path on an existing service function; no schema, no new
  pipeline, guarded by `require_admin` like its siblings. Documented here and in the
  proposal Impact so the drift is intentional, not silent.
- **[Fix-with-AI mis-targets a finding to the wrong section]** → D7: only scope when
  a section label is unambiguously referenced; otherwise fall back to lesson-level
  and label it as such. Diff + Accept/Discard means a bad proposal is discarded, not
  shipped.
- **[Author confusion during the two-phase rollout]** (Phase 1 changes labels/layout
  before the Phase 2 flow lands) → Phase 1 changes are self-consistent on their own
  (rename, confirm, dot, disclosures, sidebar) and don't depend on Phase 2; each
  phase is shippable and independently reviewable.
- **[Demoting Run History/YAML hides them from a developer mid-incident]** → They
  move one disclosure away, not out; the Advanced section is clearly labeled.
- **[Scope creep toward the Phase 3 proactive editor]** → Explicit Non-Goal; Phase 2
  builds only the on-demand per-finding diff and the preview seam, nothing proactive.

## Related Work / Coordination

This page is already governed by shipped work and forward plans. This redesign
relocates and re-presents those surfaces; it must not silently break them, and its
direction must reconcile with the plans below. Read these before `apply`.

### Existing OpenSpec changes that own surfaces on this page (do not regress)

- **`guard-content-deletion-in-progress`** (done; modifies `admin-content`). The
  Delete action on this page is no longer a hard delete — it is a soft-delete into a
  Trash with an in-progress guard (blocks deletion while a lesson is `generating`).
  When Phase 1/2 relocates or restyles the Delete control, it MUST keep calling the
  same guarded soft-delete path and MUST NOT reintroduce an unguarded/immediate
  delete. The new "guarded Regenerate confirm" (D5) is a *sibling* to this, not a
  replacement — Regenerate is separately destructive (wipes sections/exercises) and
  needs its own confirm; Delete already has its guard.
- **`add-lesson-engagement-features`** (done; owns the `content-issue-reports`
  capability = this page's `IssueReportsPanel`). The Verify-stage placement in this
  change (spec: "issue reports stay with review, not debugging") is the intended home
  for that surface. Reuse `IssueReportsPanel` as-is; do not fork or move its
  resolve/dismiss behavior — only its position in the flow changes.

### Forward plans this redesign must reconcile with

- **`docs/plans/ai-content-qa-and-taxonomy-check.md`** — the design doc behind the
  Lesson Quality panel this change reshapes into the Lesson Health banner/drawer. Two
  points of contact:
  1. Its **Phase 2 (deferred)** — curriculum-alignment / difficulty-progression /
     learning-outcome-coverage review — is *framework-level* (a lesson sequence, not
     one lesson). When built, it will surface on this same Lesson Health area. Build
     the banner/drawer so a second (framework-level) review source can be added
     without a rewrite; do not hard-code it to a single lesson-level run type.
  2. That plan is emphatic that findings are **"advisory, never auto-applied"**
     (Round 3: "no auto-applying findings"). This change's **Fix with AI** is the
     evolution of that stance, not a violation of it: it is human-in-the-loop
     (diff + Accept/Discard, never a silent auto-apply), and Publish stays ungated.
     The apply work must preserve exactly that — no path that mutates lesson content
     from a finding without an explicit author Accept.
- **`docs/product/roadmap-and-sprints.md` → "Sprint A — Authoring polish"** — reads
  *"Expose review scores + per-section regenerate; improve generation-run
  visibility."* That line predates the Option-B (author-first) decision and points
  the opposite way (expose more). This redesign supersedes its *presentation*
  intent: scores are demoted to a dot + disclosure and Run History moves to Advanced.
  Nothing is removed (per-section regenerate/revise and run visibility all remain
  reachable), so the roadmap's capability intent is met while its "make it more
  prominent" framing is deliberately reversed. Flag this reconciliation when the
  roadmap is next updated so the two docs don't read as contradictory.

## Migration Plan

- **Phase 1** (frontend-only, low risk): rename fill-gaps, confirm Regenerate,
  score→dot + AI Details, move YAML/RunHistory into Advanced, collapse Challenges,
  swap TOC for the informational progress sidebar. No backend, no data migration.
  Rollback = revert the frontend commit; behavior returns to today's page.
- **Phase 2** (frontend restructure + 6b preview return path): land the single-flow
  layout, Lesson Health banner + `<SidePanel>` drawer, and section-scoped
  Fix-with-AI diff. Backend change is additive (new non-writing branch/endpoint);
  old endpoints untouched, so a frontend-only rollback still works and leaves the
  backend addition dormant.
- Verify each phase by driving the running admin app (not just `next build`):
  Regenerate confirm, fill-gaps label, a section fix diff Accept and Discard, and
  that Publish is never blocked by open findings.

## Open Questions

- **Lesson-level Fix-with-AI fallback in Phase 2, or defer?** A true diff for the
  multi-section durable revise isn't atomically previewable (D6). Options: (a) ship
  only section-scoped diffs now and defer the lesson-level fix; (b) offer the
  lesson-level fix as an "apply then review" with a warning. Leaning (a) for a clean
  non-destructive guarantee; confirm during apply.
- **Confirm affordance for Regenerate: `confirm()` vs. dropdown-with-warning?** Spec
  is satisfied by either; pick during implementation for consistency with the rest
  of the admin UI (Delete currently uses `confirm()`).
- **Developer-mode toggle** (persisted preference to expand all Advanced sections by
  default for power users) — nice-to-have, not required by the spec; defer unless
  the requester wants it in Phase 2.
