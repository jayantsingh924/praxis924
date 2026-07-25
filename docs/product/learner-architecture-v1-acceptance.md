# Learner Architecture V1 — Acceptance Report

**Date:** 2026-07-25
**Milestone:** Gate LX (Learner Experience) — the canonical hierarchy reaches the learner.
**Mode:** executed under the owner's Execution Mode Directive (autonomous completion, legacy removed
in the same change, issue-hunt beyond scope, one final report — no per-surface sign-off).
**Design basis (frozen 2026-07-25):** [ADR 0021 — Learning State Model](../decisions/0021-learning-state-model.md),
[Learner Projection](../architecture/learner-projection.md), [Learner State Inventory](../architecture/learner-state-inventory.md).

## 1. Migrated surfaces

| # | Surface | Consumes | Legacy removed | Report |
|---|---------|----------|----------------|--------|
| 1 | **Dashboard** | `GET /learner/state` | `progressService.summary()` as primary; global-completion ring | [dashboard](dashboard-migration-verification.md) |
| 2 | **Continue Learning** | `GET /learner/resume` | 3 competing "continue" mechanisms (localStorage last-lesson, roadmap first-incomplete, progress→/roadmap) collapsed to 1 | [continue-learning](continue-learning-migration-verification.md) |
| 3 | **Roadmap** | LSM Resume + path-aligned week builder | technology-flatten + count-chunk week generation | [roadmap](roadmap-migration-verification.md) |
| 4 | **Browse** | projection APIs (`/domains`, `/paths`, `/lessons/{id}/context`) | flat framework listings on two legacy routes (now redirects) | [browse](browse-migration-verification.md) |
| 5 | **Search** | `/content/search` (ancestry-enriched) | flat results with no hierarchy context | (in browse report) |
| 6 | **Notifications** | unchanged (verified clean) | none needed — no client-side progression logic present | (in browse report) |

**Server foundation** (the only computers of state/shape):
- `services/learner_state.py` — the sole computer of learner state (Track, Position, Resume, scoped
  Progress, server XP, streak, Unlocks, Recommendations). All pure functions of stored activity;
  derive-don't-cache.
- `services/content_projection.py` — the sole projector of the canonical hierarchy (published-pruned,
  slug-path addressed, ancestry breadcrumbs; client-side grouping is impossible by construction).
- APIs: `GET /learner/state`, `/learner/resume`; `/content/technologies/{tech}/domains`,
  `/content/domains/{tech}/{path}`, `/content/paths/{tech}/{…}/{path}`, `/content/lessons/{id}/context`,
  `/content/frameworks/{id}/resolve`. All contract-frozen with schema-freeze tests.

## 2. Defects discovered & fixed (beyond original scope)

1. **`all_caught_up` resume gap** — a learner who completed everything available fell through the
   resume reason ladder to `track_start`, reading as a brand-new learner. Found by the mandated
   4-scenario verification (scenario C), not by chance. Fixed: added a terminal `all_caught_up` reason
   (propagated through the Python tuple, the TS type, and the Dashboard label). This is the reason the
   scenario-based verification gate exists.
2. **Client still computing level-fill math** — after XP/level were moved server-side, the Progress
   page was still computing `in_level`/`level_pct` from `next_level_at` client-side (a partial ADR 0021
   violation). Fixed: added `in_level`/`level_pct` as server-computed fields on `xp()`; client now
   renders them verbatim. **Note:** these four edits (service, test, TS type, page) had been made in a
   pre-compaction turn but were **not persisted to disk** — re-verification against the running stack
   caught the discrepancy (`KeyError: 'in_level'`) and they were re-applied. Verifying against reality,
   not memory, is what surfaced this.
3. **Duplicated sibling-fetch / client-derived navigation** (inventory B3) — the lesson viewer AND the
   practice workspace each fetched all siblings and derived prev/next by array index. Fixed: both now
   consume server-computed `prev`/`next` from `/lessons/{id}/context`; `sortChapters`/`chapterIndex`
   derivation deleted from both.
4. **Second flat-listing route survived** (inventory B4, second location) — `/learn/frameworks/[fwId]`
   still did its own `listLessons` fetch + `LEVEL_ORDER` bucket sort, reachable from the sitemap and the
   interview back-link. Fixed: new `resolve_framework()` + `GET /content/frameworks/{id}/resolve` resolves
   a framework id to its canonical slug-path; the page is now a pure redirect. Dead `contentService.getFramework`
   removed.
5. **Sitemap walked the legacy flat hierarchy** — emitted `/learn/technologies/{slug}` and
   `/learn/frameworks/{id}` URLs (double client-redirect hops for crawlers) via the transitional
   `/technologies/{slug}/frameworks` endpoint. Fixed: `sitemap.ts` now walks the published-pruned domain
   tree and emits canonical `/learn/{tech}/{domainPath}/{pathSlug}` URLs directly, with correct
   multi-level domain nesting (verified on `frontend-development/react`).
6. **ADR number collision** — the Learning State Model was drafted as ADR 0018 but 0018 was already the
   Mentor OS skill-graph ADR (referenced by number in project-plan.md, CHANGELOG, and ~20 code files).
   Fixed: renumbered the LSM to **ADR 0021** (`docs/decisions/0021-learning-state-model.md`), updated all
   16 LSM-only references, added a renumber note; confirmed every remaining "ADR 0018" now refers only to
   the skill graph, no dangling links to the old filename.

## 3. Verification evidence

**Environment note:** native `uv run pytest` is blocked on this machine by a Windows Application
Control policy on `xxhash`'s compiled DLL (pulled transitively via `langsmith`→`langgraph`→`langchain_core`);
reinstall/pin/`uv sync` all reproduce it, while unrelated native deps (`bcrypt`, `pydantic_core`) load
fine — so it is an environment sandbox issue, not a code fault. The slim Docker runtime image has no
`pip`/`uv`/`pytest`. Verification therefore ran against the **rebuilt, healthy Docker stack** (the
project's source-of-truth per CLAUDE.md) plus native `py_compile`.

- **Builds:** `docker compose up -d --build backend frontend` — clean on every iteration; both
  containers report **healthy**. The frontend build runs a full `next build` (`tsc` gate ON), so a
  green build is a green type-check of every frontend change.
- **Service-level (direct DB, real seeded content):** projection tree for `python` (fundamentals +
  fastapi, nested) and `javascript` (fundamentals + `frontend-development ▸ react`, proving multi-level
  domain nesting); `lesson_context` server-computed prev/next correct on a 6-lesson path; `resume`/`xp`
  contracts match the frozen key sets (`in_level`/`level_pct` present); `resolve_framework` returns the
  correct slug-path.
- **HTTP (through the running apps):** all frontend surfaces (`/learn/*`, `/search`, `/roadmap`,
  `/progress`, `/dashboard`, both legacy redirects) return `200`; all backend projection/state endpoints
  return `200`; `/learner/state` correctly returns `401` unauthenticated; `/sitemap.xml` emits only
  canonical URLs (24 `/learn/` entries, zero legacy/redirect-hop routes).
- **Logs:** backend logs clean — no errors/exceptions/tracebacks after the final rebuild.
- **Frozen contracts:** schema-freeze tests updated in lock-step (`test_learner_state.py`,
  `test_content_projection.py`) so a future contract drift fails the build.

## 4. Legacy logic removed (full list)

- 3 competing "continue" mechanisms → 1 canonical Resume (localStorage `learn.lastLesson` +
  `LAST_LESSON_KEY` export, roadmap first-incomplete derivation, progress→/roadmap redirect).
- Client XP system on the Progress page (`LEVEL_TITLES`, `XP_PER_LEVEL`, `levelInfo()`, level-fill math).
- Duplicated client-side prev/next sibling derivation in the lesson viewer and practice workspace.
- Two flat framework-listing routes → redirects (`/learn/technologies/[techSlug]`,
  `/learn/frameworks/[fwId]`); their hardcoded `learning_level`/`LEVEL_ORDER` bucket vocabularies gone.
- Roadmap technology-flatten + count-chunk week generation → path-aligned weeks.
- Flat `/search` (no ancestry) → ancestry-enriched.
- Sitemap flat fan-out → domain-tree walk.
- Dead `contentService.getFramework`.

## 5. Remaining risks

- **Track is still technology-slug only.** ADR 0021's structured `{technology, domain_path, framework}`
  Track lands with the **Onboarding** surface migration (not in this milestone); until then the deeper
  Track levels are inferred from the learner's actual Position ancestry. Documented in `learner_state.py`.
  Low risk — legacy values are tolerated by design.
- **Roadmap `roadmap_data` JSON blob is retained as a cache in v1** (inventory A8), a deliberate call —
  task done-flags already sync FROM `LessonProgress` only. Full derivation is a v2 candidate, not a v1
  gap.
- **No new automated end-to-end learner journey test** was added (the sandbox blocks native pytest here);
  contracts are covered by schema-freeze unit tests + live HTTP smoke. Running the full `uv run pytest`
  suite in CI (where the DLL policy does not apply) before the React P3 release is recommended.
- **Leaderboard scope** (platform vs track, inventory C3) remains an open product call, explicitly out
  of LSM v1 scope — no code depends on resolving it now.

## 6. Production readiness

**Ready for the release branch, pending a CI pytest run.** All changes are presentation/read-model layer
only (ADR 0021 is almost entirely a read-model over existing stored data — LessonProgress, attempts,
schedules, sessions); no schema migration, no destructive operation, no change to the canonical model or
admin hierarchy. Every legacy URL still resolves (redirects), so there is no learner-visible breakage.
The one caveat is the environment-specific inability to run native pytest locally — CI runs it in a clean
Linux image where the `xxhash` DLL policy does not exist.

## 6b. Post-acceptance walkthrough (owner-gated, 2026-07-25)

After acceptance, an owner-set gate required a **full end-to-end learner walkthrough on the running
app** before the React P3 release. Driven in a real browser (Playwright, desktop + mobile 375px)
across five seeded learner states — **14/14 green**. It surfaced three more learner-visible defects,
all fixed with regression tests (details in
[`lx-walkthrough-verification.md`](lx-walkthrough-verification.md)):

1. The caught-up dashboard card was unreachable dead code — a finished learner saw nothing.
2. A caught-up learner's progress collapsed to the platform-global % (ADR 0021 violation) — the
   scope anchor is now separated from the navigation Position.
3. Empty (zero-published-lesson) paths appeared as unlocked next-steps — `unlocks` now prunes them.

These are the same class the migration targets (a computed state not surfaced; hierarchy flattening).
The walkthrough spec (`frontend/e2e/lx-walkthrough.spec.ts`) is permanent infra.

## 7. Recommendation — React P3

React Path 3 has been held at **Generated → Pool → STOP** (not synced, not published) pending exactly
this milestone. The Learner Architecture is now complete: a newly-published React path will render through
the canonical projection (Browse tree, path-aligned roadmap weeks, scoped progress, ancestry search) —
the mixed-stream roadmap bug that triggered this whole workstream cannot recur, because no learner surface
flattens the hierarchy any more.

**Recommendation: proceed to the React P3 release** (CCSS sync → publish → production verification),
after a CI pytest run confirms green on a clean image. This is the next roadmap milestone; it needs no new
design decision.
