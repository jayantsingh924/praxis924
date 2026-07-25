# Browse surface migration — verification

**Surface 4 of the Learner Architecture migration** (learner-projection.md, ADR 0021). Executed
under the Execution Mode Directive — no per-surface sign-off gate; verified and shipped.

## What changed

- **New canonical route** `frontend/src/app/(dashboard)/learn/[techSlug]/[[...slugPath]]/page.tsx`
  — one catch-all that renders the whole projection chain (tree → domain branch/leaf → path lesson
  list) via `contentService.getDomainTree/getDomain/getPath`. Pure renderer: no client-side
  grouping, ordering, or pruning — all three come from the server (invariant 1).
- **Legacy routes retired to redirects** (old links / bookmarks / crawlers keep working, no 404s):
  - `/learn/technologies/[techSlug]` → `/learn/{techSlug}` (already done in an earlier chunk).
  - `/learn/frameworks/[fwId]` → resolved server-side (new `resolve_framework()` /
    `GET /content/frameworks/{fwId}/resolve`) to the canonical slug-path and redirected. This
    page previously duplicated grouping logic (`LEVEL_ORDER` bucket sort, its own
    `listLessons(fwId)` fetch) — inventory item B4, second location. Deleted in the same change.
- **Dashboard** technology card link updated to the new route.
- **Search** results now carry a server-derived `breadcrumb` (Technology ▸ Domain ▸ Path),
  rendered above each result.
- **Sitemap** (`app/sitemap.ts`) rewritten to walk the same published-pruned domain tree the
  Browse route renders, instead of the flat legacy `/technologies/{slug}/frameworks` endpoint —
  it now emits canonical `/learn/{tech}/{domainPath}/{pathSlug}` URLs directly (no redirect hop
  for crawlers), and correctly walks multi-level domain nesting (verified on the React path,
  `frontend-development/react`).

## Verification (live, against the running Docker stack + real seeded content)

Native `uv run pytest` was blocked on this machine by a Windows Application Control policy on
`xxhash`'s compiled extension (transitively pulled in by `langsmith` via `langgraph` →
`langchain_core`) — confirmed unrelated to this change (reinstall, version pin, and a clean
`uv sync` all reproduce it identically; unrelated native deps like `bcrypt`/`pydantic_core` load
fine). The Docker runtime image has no `pip`/`uv`/`pytest` (intentionally minimal). Verification
therefore ran directly against the rebuilt, healthy Docker stack:

- `docker compose up -d --build backend frontend` — both images build clean; the frontend build
  runs a full `next build` (`tsc` type-check included) with zero errors.
- Direct-DB service calls (`content_projection.domain_tree/path/lesson_context`,
  `resolve_framework`) against real seeded content:
  - `python` → `fundamentals` (`python-basics`, 1 lesson) + `fastapi` (2 paths, 6 lessons each).
  - `javascript` → `javascript-fundamentals` (flat) + `frontend-development ▸ react` (nested
    domain, proves multi-level walk).
  - `lesson_context` on a 6-lesson path returns correct server-computed `prev`/`next` for a
    mid-list lesson (`Updating Resources (PUT & PATCH)` ↔ `Validation, Response Models & Error
    Handling`) — clients never derive navigation.
  - `resolve_framework` on `python-basics`'s path id returns
    `{tech_slug: "python", domain_path: "fundamentals", path_slug: "python-basics"}`.
- Live HTTP through the actual FastAPI app (not just in-process): `/content/technologies/python/domains`,
  `/content/lessons/{id}/context`, `/content/search?q=python`, `/content/frameworks/{id}/resolve`
  all return correct, contract-shaped JSON.
- Live HTTP through the actual Next.js app: `/learn/python`, `/learn/python/fastapi`,
  `/learn/python/fastapi/building-rest-apis-with-fastapi`, `/learn/technologies/python` (redirect),
  `/learn/frameworks/{id}` (redirect), `/search`, `/roadmap` all return `200`.
- `/sitemap.xml` inspected directly: emits `/learn/python`, `/learn/javascript`,
  `/learn/python/fundamentals/python-basics`, `/learn/python/fastapi/getting-started-with-fastapi`,
  `/learn/javascript/frontend-development/react/components-and-rendering`, and per-lesson
  `/learn/lessons/{id}` — zero legacy-route or redirect-hop URLs.
- `/learner/state` correctly rejects unauthenticated calls (`401`), confirming the auth gate is
  intact after rebuild.

## Legacy logic removed

- `/learn/technologies/[techSlug]/page.tsx` — flat framework listing, hardcoded `learning_level`
  buckets → pure redirect.
- `/learn/frameworks/[fwId]/page.tsx` — flat lesson timeline, hardcoded `LEVEL_ORDER` buckets, its
  own `listLessons(fwId)` fetch → pure redirect via `resolve_framework`.
- `contentService.getFramework` — dead code after the above (its only caller was the page just
  retired).
- `app/sitemap.ts`'s flat framework/technology fan-out → domain-tree walk.
- Orphaned `LAST_LESSON_KEY` doc-comment left over from the Continue Learning migration (B1).

## Result

Browse surface migrated, legacy logic removed in the same change, no learner-visible regressions
(redirects preserve every old URL). Proceeding to the next surface per the Execution Mode
Directive — no sign-off gate, no intermediate report.
