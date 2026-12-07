## Context

The research-augmented-generation backend is complete through Phase 2. What already exists, and
must not be rebuilt:

| Surface | State |
|---|---|
| `POST /admin/frameworks/{fw_id}/research` (build) | exists |
| `GET /admin/frameworks/{fw_id}/research` → `FrameworkResearchOut` | exists — one round-trip: `research_enabled`, `active_pack_id`, `packs[]`, `latest_run` |
| `GET /admin/frameworks/{fw_id}/research/runs`, `GET /admin/research/runs/{id}` | exists |
| `POST /admin/research/packs/{id}/{enable,disable}` | exists |
| `GET /admin/content/{id}/provenance` → `LessonProvenanceOut` | exists |
| Lesson-detail grounding badge + `GroundingPanel.tsx` | **already built** — verify, don't rebuild |
| `PATCH /admin/frameworks/{fw_id}/content/reorder` | exists — sets `order_index` by list position |
| `POST /admin/frameworks/{fw_id}/content` | exists — already accepts `order_index` |

The gaps are: (1) `domains/curriculum/api/admin-service.ts` has **zero** research client functions, so nothing
above is reachable from the UI; (2) `SetupPanel.tsx` renders only `SyllabusGenerator`,
`DataSourcesPanel`, `LessonIngestForm` — no research section; (3) the lesson outline has no Add
Lesson affordance and no insert-between; (4) the workflow auto-picks a pack with no opt-out.

Constraint from the brief: `research_workflow.py`, `research_service.py`, `research_providers.py`,
`source_registry.py` are **not touched**. The only backend change is a guard on the pack-selection
call site plus the column that persists it.

## Goals / Non-Goals

**Goals:**
- Make every already-built research capability reachable and legible from the admin console.
- Add Lesson with insert-between positioning in the lesson outline.
- A grounding choice at creation whose "research unavailable" states explain themselves and never
  block the workflow.
- Preserve research provenance across Generate / Regenerate / Improve Missing Parts / Revise.
- Prove the whole chain in the running app, not only in unit tests.

**Non-Goals:**
- Any change to research discovery, licence policy, ranking, normalisation, or retrieval.
- Any change to `MAX_SOURCE_CHARS`, per-consumer retrieval, or the evidence-block contract.
- Learner-facing research surfaces. Admin-only.
- Editing pack contents, per-source curation, or a source-approval queue.
- Changing draft-first/publish behaviour.
- Rebuilding the lesson-detail grounding panel.

## Decisions

### D1: The path-level toggle IS pack enable/disable — no new setting

A new `Framework.research_enabled` column would create two switches over one behaviour that
inevitably disagree about which one generation reads. `_usable_research_pack()` already filters on
`is_disabled`, so the existing kill switch is *exactly* the semantics the toggle needs, and it
preserves chunks so re-enabling costs nothing.

*Alternative rejected:* a per-framework flag — more state, no new capability, and a second source of
truth for "is this path grounded".

*Consequence:* with no pack, there is nothing to toggle. The control renders as unavailable with the
build action offered instead — which is the honest state, not a disabled checkbox implying a setting.

### D2: `use_research` is a query param, not a request body

`generate_content` already takes `sections_only: bool = False` as a query param and has no body;
`fill_gaps` has neither. Adding `use_research: bool | None = None` matches the existing signature
style and needs no new Pydantic schema.

**`None` is load-bearing and must not collapse to `False`.** Three states:

| Value | Meaning |
|---|---|
| `None` (absent) | fall back to the lesson's stored choice; if that is also null, today's behaviour |
| `True` | use research; persist the choice |
| `False` | skip pack resolution; persist the choice |

A `bool = False` default would flip **every** unflagged generation on the platform to no-research —
including the 24 of 25 paths with no pack, where it is invisible, and the one where it is a silent
regression.

### D3: The opt-out is persisted on `ContentItem`, and the guard sits at one call site

`ContentItem.use_research` — `Boolean, nullable=True`. Null means "never specified" and is
deliberately distinct from `False` ("admin chose standard").

The guard goes in `generation_workflow._prepare_step`, wrapping the existing
`_usable_research_pack()` call — the single place a pack is resolved. Nothing downstream changes:
if `pack is None` the workflow already takes the dataset-or-`raw_content` path, and
`_evidence_block` / `_version_block` already render `""` when evidence is absent. So the opt-out
reuses the fail-open path that is already tested in both directions rather than adding a second
ungrounded code path.

*Alternative rejected:* filtering evidence later, per consumer — same outcome, four call sites,
and it would burn retrieval work only to discard it.

### D4: Insert-between = create with `order_index`, then reorder the full list

`POST .../content` accepts `order_index`; `PATCH .../content/reorder` sets `order_index` by list
position. So insertion is: create → build the desired id order client-side → one reorder call.

This keeps ordering owned entirely by `content_repository.reorder_content`, which drag-and-drop and
AI-arrange already use. Computing shifted indexes on the client, or adding an `insert_after` param
to create, would put ordering logic in a second place and let the two drift.

*Trade-off:* two round-trips, and the window between them can leave a lesson appended rather than
inserted. The spec requires surfacing that failure instead of rendering an order the server does not
hold — a visible "created but not repositioned" beats a silently wrong outline.

### D5: Build polling reuses the lesson-generation polling shape

A pack build is network-bound and long. `useResearch` polls `GET /admin/frameworks/{fw_id}/research`
(one round-trip, already returns `latest_run`) while `latest_run.status` is non-terminal, and stops
on terminal status — the same pattern `useLesson` uses for generation. No new transport: this is
periodic state, not a stream, and adding SSE/WS here would be a fourth real-time transport for
something a poll answers.

**Never treat non-`ready` as usable.** The workflow writes chunks incrementally and flips to `ready`
last, so a pack shown as usable mid-build would advertise a partial corpus.

### D6: Grounding-unavailable states are enumerated, not collapsed

`FrameworkResearchOut` + `latest_run` are enough to distinguish, in priority order:

1. `research_enabled == false` → disabled platform-wide; no build offered.
2. no packs → none built; offer build.
3. `latest_run.status == failed` → show error + `pre_gate_rejected` / `fetch_failed` /
   `license_rejected`.
4. run in progress / pack not `ready` → building; poll.
5. pack ready but `is_disabled` → turned off for this path; offer enable.
6. `active_pack_id` set → usable (flag `is_stale` if stale, still usable).

Collapsing these into "no research" is the exact ambiguity the run counters exist to resolve: an
over-filtering licence rule and a genuinely thin corpus look identical from outside, and the feature
gets written off as "research doesn't help" when one rejection rule is at fault.

### D7: UI is built on the existing overlay primitives

The create-lesson dialog uses `shared/ui/modal.tsx`; any drawer uses
`shared/ui/side-panel.tsx`. Both bake in the `createPortal` to `document.body` that a
hand-rolled `fixed inset-0` lacks — and the Add Lesson trigger sits inside a sticky
`backdrop-blur` toolbar, which establishes a containing block for fixed descendants and is precisely
what makes a hand-rolled overlay peek from a corner.

Note `SetupPanel.tsx` is itself a **hand-rolled drawer predating the primitives**. This change adds
a section *inside* it and does not refactor it — that is separate work, and mixing it in would put an
overlay refactor in the middle of a feature change.

The new research section must follow the flex-scroll rule: header `shrink-0`, body
`flex-1 min-h-0 overflow-y-auto`, footer `shrink-0`. Counter rows need `flex-wrap`, and long labels
hide under `sm`.

## Risks / Trade-offs

- **`create_all` vs Alembic race on the new column** → `ContentItem.use_research` must declare
  `server_default` **on the model**, not only in the migration. `create_all` runs before migrations
  in CD, so a model without it builds a defaultless column while the migration builds one with a
  default — two different schemas from one model, which only a prod-vs-migrated table diff catches.
  The migration must also be an `ALTER` guarded against the column already existing.

- **`use_research=False` default flipping platform-wide generation** → the param is
  `bool | None = None`; a test asserts an unflagged generation on a packed path still resolves a
  pack. This is the highest-blast-radius mistake available in this change.

- **Two-step insert leaves a lesson mis-positioned** → surface the reorder failure (D4); do not
  render an optimistic order the server rejected.

- **Polling a long build in a mounted drawer leaks intervals** → clear on unmount and on terminal
  status; do not poll when `research_enabled` is false.

- **Provenance regression looks like a UI bug** → provenance is derived from stored citation rows,
  so any "badge disappeared after Regenerate" is a *generation* result, not a rendering one. The
  acceptance run must re-check provenance after regeneration rather than trusting the first render.

- **Verifying the wrong process** → per CLAUDE.md's runtime sanity check, confirm which server owns
  port 3000 and that the API is reachable from that origin before treating any UI behaviour as
  evidence. Several worktrees run `next dev` on this machine.

## Migration Plan

1. Add `ContentItem.use_research` (nullable Boolean, `server_default` declared) → autogenerate an
   Alembic revision → verify it emits `ALTER TABLE ... ADD COLUMN`, not `create_table`.
2. Thread the param through the two endpoints and the `_prepare_step` guard. Backward compatible:
   absent ⇒ unchanged behaviour, so backend can ship before any frontend work.
3. Add the research client functions, then the UI sections.
4. Rollback: the column is additive and nullable; reverting the endpoints leaves it unread and
   harmless. No data migration either way.

## Open Questions

- Should the pinned-version input on build be free text or seeded from the framework's existing
  packs? Starting with free text (matching `ResearchTriggerRequest.pinned_version`); a picker is a
  later refinement.
- Should "Improve Missing Parts" expose the grounding choice, or always inherit the stored one?
  Current design: inherit silently, since fill-gaps is defined as topping up an existing lesson
  rather than re-deciding how it was grounded.
