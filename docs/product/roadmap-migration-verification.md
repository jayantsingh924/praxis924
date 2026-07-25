# Roadmap Migration — Verification Report (surface 3 of 6, highest risk)

**Date:** 2026-07-25 · **Verdict: PASS** · Pattern: the Dashboard reference migration.

## What changed (the technology-flattening defect, fixed at the source)

| | Before (retired) | After |
|---|---|---|
| Lesson selection | whole technology flattened, sorted by `learning_level` → interleaved unrelated paths ("Python Basics + FastAPI in one stream") | **canonical order**: domain tree (order_index) → leaf's paths (order_index) → lessons (order_index); unpublished paths pruned |
| Week building | count-based ceil-division across the whole list — week boundaries arbitrary | **path-aligned**: a week belongs to exactly ONE learning path; long paths split into `· part n` of ≤5 lessons (frozen design call) |
| Week headers | first lesson's title | **the path's name** — the roadmap reads as the curriculum's own structure |
| Continue CTA | feature-local first-incomplete-task | already migrated to the canonical Resume (surface 2) |
| Unlock | sequential weeks (kept) | unchanged mechanism — but weeks now COINCIDE with path boundaries, so week-unlock projects the LSM's `completed_path → next path` rule |

## Legacy deleted in the same PR

`_published_lessons_for_track` (technology flatten + learning_level sort), `_build_roadmap_from_lessons`
(count-chunking), and the now-unused `LEARNING_LEVEL_ORDER` import. Task/week contract preserved
(additive `path_slug` only) so `_sync_lesson_progress` / `_recompute_weeks` work unchanged.

## Verification

- **Unit (3 tests, green):** canonical ordering (`fundamentals → branch leaf`), pruning, 2/7/3-lesson
  seed → weeks `[2, 5, 2, 3]` with `Oop · part 1/2`, and a per-task boundary proof (every task's lesson
  belongs to its week's path).
- **Mixed-technology learner:** the builder walks ONLY the track technology's domain tree by
  construction — cross-technology leakage is structurally impossible; the multi-track learner's
  Resume may point elsewhere (by design, surface 2).
- **Live (real DB):** track=python → weeks titled by python paths only; track=javascript → react paths
  only, in canonical order.
- Existing saved roadmaps: `_is_lesson_based` upgrade path regenerates them on next GET when the
  track has published lessons — old count-chunked blobs self-heal.

## Learner-visible changes (intentional)

Weeks renamed to path names (`Week 03: FastAPI — Getting Started` style); week count now follows the
curriculum's structure, not the profile's timeline preference (timeline remains a profile field; its
role returns with the structured-Track onboarding step).
