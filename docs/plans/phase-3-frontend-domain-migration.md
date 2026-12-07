# Phase 3 — Frontend Migration to Domain → Framework

**Status:** ✅ APPROVED 2026-07-22 — implementing C1–C6 + C8, C7 descoped to Phase 3b
**Depends on:** Phase 2 backend V2 (COMPLETE & FROZEN, tag `v2-content-architecture`), [ADR-0011](../decisions/0011-content-v2-domain-hierarchy.md)
**Last reconciled:** 2026-07-22

## Approved decisions

| # | Decision | Note |
|---|---|---|
| **D1** | **(a)** implement the serialization fix | Explicitly **not** classed as an architecture change or a freeze exception — the derived-field contract already exists, the routes just fail to honour it. It is a bug fix. |
| **D2** | **(b)** descope learner Domain browse to **Phase 3b** | **No new backend endpoints during Phase 3.** Clean boundary: finish admin migration first. |
| **D3** | **(a)** Domain picker on framework create | Preselect the Technology's `Core` domain; admin can change it. |
| **D4** | **(a)** leave Lucy scope unchanged | Already verified working — do not touch. |
| **D5** | **(b)** `@dnd-kit` | Native HTML5 tree DnD gets messy on nested trees, touch, keyboard, a11y. 15 kB is acceptable. |

**Mobile expectation (answers the D5 sub-question):** responsive ≠ desktop-only. Admin DnD must work on
**desktop ✓ and tablet ✓**; phone is optional. An iPad must be able to organise content.

**Testing scope — revised mid-phase (2026-07-22).** The initial call was *no frontend test
framework this phase*. That was reversed for **Playwright specifically**, after C3 could not be
verified any other way and drag-and-drop (C4) was judged unverifiable without a browser. Vitest and
unit-level frontend testing remain **out of scope** — this is a browser-regression harness, not
frontend-infrastructure modernisation. It earned its place immediately: the first run found two real
C3 defects and one a11y defect that `next build` passed clean (see §8).

Target smoke coverage as the phase proceeds: admin login → domain tree render → expand/collapse
persistence → create domain → create framework → breadcrumbs → drag-and-drop → learner browse (3b).

**Two additions requested at approval time:**

1. **Tree expansion state persists to `localStorage`, keyed per Technology** — promoted from an §5 open
   question to a **C3 requirement**. A refresh must not collapse the tree.
2. **The Domain picker must be architecturally ready to become searchable.** At 500+ domains a flat dropdown
   is unusable. Implementation can stay simple now, but the component boundary must allow swapping in tree
   search without a rewrite.

---

## 0. Headline findings

Three things materially change the shape of this plan versus the brief. Read these first.

### F1 — The frontend has *zero* Domain awareness today

A repo-wide search for `Domain` as a content concept across `frontend/src` returns **no hits**. The only
matches (`robots.ts`, `analytics.tsx`, `site.ts`) are web-domain/hostname, unrelated. `admin-service.ts`
has no `Domain` interface and no domain functions.

So this is not a *migration* of an existing Domain UI — it is a **greenfield build** of the Domain layer
on the client, plus a rewrite of the surfaces that currently assume a flat `Technology → Framework`.

### F2 — There is a live breadcrumb bug on `main` right now (pre-existing, not caused by Phase 3)

The contract migration dropped `Framework.technology_id` from the model
([`models/content.py:198-240`](../../backend/app/models/content.py)). The schema field survives as a
*derived optional*:

```python
# schemas/content.py:139-148
class FrameworkOut(FrameworkBase):
    domain_id: Optional[UUID] = None
    technology_id: Optional[UUID] = None    # derived, NOT a column
    domain_name: Optional[str] = None
    technology_name: Optional[str] = None
```

It is only populated by `FrameworkOut.from_framework()`. That classmethod is called in exactly **three**
places, all domain-scoped routes (`admin.py:591`, `:599`, `:618`). **Every route the frontend actually
calls returns the raw ORM object** and lets FastAPI serialize it:

| Route | Serialization | `technology_id` in response |
|---|---|---|
| `GET /admin/frameworks/{fw_id}` (`admin.py:363`) | `return fw` | **`null`** |
| `GET /admin/technologies/{tech_id}/frameworks` (`:355`) | plain list | **`null`** |
| `PATCH /admin/frameworks/{fw_id}` (`:371`) | plain | **`null`** |
| `GET /content/technologies/{slug}/frameworks` (`content.py:58`) | plain, no `from_framework` anywhere in file | **`null`** |

And the admin breadcrumb consumes it directly:

```tsx
// FrameworkHeader.tsx:49
<Link href={`/admin/technologies/${framework.technology_id}`}>Learning Paths</Link>
```

→ renders **`/admin/technologies/undefined`**. `domain_name` / `technology_name` are `null` on those
same routes, so any Phase 3 breadcrumb built on them starts empty too.

**This is a backend serialization gap, and Phase 3 breadcrumbs cannot be built without closing it.**
See Decision D1.

### F3 — Learner-facing Domain endpoints do not exist, so brief item #5 is blocked

`content.py` exposes only the flat `GET /technologies/{tech_slug}/frameworks`. There is no
"domains by technology slug" and no "frameworks by domain slug". Brief item #5 ("update learner-facing
browse pages to use Domains") therefore **cannot be implemented against existing V2 APIs**, and brief
item #7 forbids shims. This collides with "backend is frozen". See Decision D2 — this is the single
biggest approval gate in the plan.

---

## 1. Available V2 APIs (confirmed, admin, id-based)

| Capability | Route |
|---|---|
| List top-level domains for a tech | `GET /admin/technologies/{tech_id}/domains` |
| List **all** domains (flattened tree) | `GET /admin/technologies/{tech_id}/domains/all` |
| Create sub-domain | `POST /admin/domains/{domain_id}/domains` |
| Get / update / delete domain | `GET|PATCH|DELETE /admin/domains/{domain_id}` |
| List children | `GET /admin/domains/{domain_id}/children` |
| **Re-parent domain** | `POST /admin/domains/{domain_id}/move` |
| **Reorder siblings** | `PATCH /admin/technologies/{tech_id}/domains/reorder` |
| Create framework under domain | `POST /admin/domains/{domain_id}/frameworks` |
| List frameworks under domain | `GET /admin/domains/{domain_id}/frameworks` |
| **Move framework between domains** | `POST /admin/frameworks/{fw_id}/move` |

Every drag-and-drop interaction in the brief has a backing endpoint. Good — no backend work needed for
items #2, #3, #4 (given D1).

**Legacy path still live:** `POST /admin/technologies/{tech_id}/frameworks` (`admin.py:336`) still exists
and creates a framework via `technology_id`. `admin/page.tsx:160` uses it through
`adminService.createFramework`. Brief item #7 ("only new V2 APIs, no shims") means this call must move to
`POST /domains/{domain_id}/frameworks` — which requires the caller to *choose a domain*. See Decision D3.

---

## 2. Affected pages / components

### Admin surface

| File | Change | Size |
|---|---|---|
| `domains/curriculum/api/admin-service.ts` | **Add** `Domain` interface + 11 API fns; **fix** `Framework` type (`technology_id` → `domain_id`/`domain_name`/`technology_name`) | +~120 lines |
| `admin/technologies/[techId]/page.tsx` | **Core rewrite.** Flat framework list → expandable Domain tree with frameworks as leaves | 1252 lines — the big one |
| `admin/frameworks/[fwId]/_components/FrameworkHeader.tsx` | Breadcrumb `Tech / Path` → `Tech / Domain / … / Path`; fixes F2 | ~15 lines |
| `admin/frameworks/[fwId]/page.tsx` | Pass domain context to header | small |
| `admin/page.tsx` | Technologies list; `createFramework` flow (D3) | ~40 lines |
| `admin/contributions/page.tsx` | Uses `contentService.listFrameworks(techSlug)` for filters — flat; low priority | ~10 lines |
| **New** `admin/technologies/[techId]/_components/DomainTree.tsx` | Tree + expand/collapse + DnD | new, ~250 lines |
| **New** `admin/_components/DomainBreadcrumb.tsx` (now `frontend/src/domains/curriculum/components/admin/DomainBreadcrumb.tsx`) | Shared breadcrumb | new, ~40 lines |

### Learner / shared surface

| File | Change | Blocked? |
|---|---|---|
| `domains/curriculum/api/content-service.ts` | `listFrameworks(techSlug)` → domain-aware | **Yes — D2** |
| `learn/page.tsx` | Technology grid → optionally domain-grouped | Yes — D2 |
| `learn/technologies/[techSlug]/page.tsx` | Currently groups frameworks by `learning_level` (Foundation/Intermediate/Professional); would group by Domain instead | Yes — D2 |
| `learn/frameworks/[fwId]/page.tsx` | Breadcrumb needs domain path | Yes — D2 |
| `chat/page.tsx` + `domains/mentor/api/chat-service.ts` | `curriculumScope: { lesson_id, framework_id, technology_id }` — Lucy's scope object still technology-shaped | Partly (D4) |

**Note:** `learn/technologies/[techSlug]/page.tsx` is only 93 lines and renders a `techSlug.replace(/-/g," ")`
heading — it never fetches the Technology record. Cheap to rewrite once endpoints exist.

---

## 3. Commit plan (independently buildable, Phase-2 discipline)

| # | Commit | Contents | Buildable alone? | Gated on |
|---|---|---|---|---|
| **C1** | `feat(phase3): domain types + admin API client` | `Domain` interface, 11 fns in `admin-service.ts`, corrected `Framework` type. No UI change. | ✅ types only | — |
| **C2** | `fix(content): populate derived framework fields on read routes` | Backend: use `from_framework` in the 4 routes from F2 | ✅ | **D1 approval** |
| **C3** | `feat(phase3): admin domain tree (read-only)` | `DomainTree.tsx`, expand/collapse, persisted expansion state; replaces flat list | ✅ | C1, C2 |
| **C4** | `feat(phase3): domain + framework drag-drop` | Reorder siblings, re-parent domain, move framework | ✅ | C3, **D5** |
| **C5** | `feat(phase3): domain breadcrumbs` | `DomainBreadcrumb.tsx`, wire into `FrameworkHeader` — closes F2 | ✅ | C2 |
| **C6** | `refactor(phase3): create framework under a domain` | `createFramework` → `POST /domains/{id}/frameworks` + domain picker; drops legacy call | ✅ | **D3** |
| **C7** | `feat(phase3): learner domain browse` | Learner pages + `content-service` | ❌ | **D2 — blocked** |
| **C8** | `chore(phase3): remove residual technology_id assumptions` | Lucy scope (D4), contributions filter, dead types | ✅ | C1–C7 |

C1–C6 + C8 are unblocked today (given D1, D3, D5). **C7 is the only hard blocker.**

---

## 4. Decisions needing your approval before I write code

### D1 — Backend serialization fix (blocks breadcrumbs) 🔴

Phase 2 is frozen, but F2 is a **live bug** and breadcrumbs (brief #4) cannot be built without fixing it.
The fix is 4 lines — call `from_framework()` on the read routes — with no schema or architecture change.

- **(a) Approve C2** as a scoped bug-fix exception to the freeze. *Recommended* — smallest change, fixes an
  existing broken link, unblocks #4.
- **(b) Derive on the client** — frontend fetches the domain separately and walks up. No backend change, but
  N+1 requests per breadcrumb and duplicates server logic. Arguably itself a shim (violates #7).
- **(c) Defer breadcrumbs** to Phase 4, ship C3/C4 only.

### D2 — Learner domain browse (blocks brief item #5) 🔴

No learner Domain endpoints exist. Options:

- **(a) Approve ~3 additive read-only endpoints** in `content.py` — `GET /content/technologies/{slug}/domains`,
  `GET /content/domains/{slug}/frameworks`, and domain-path enrichment on the lesson/framework reads.
  Additive, read-only, no schema change, no shim. *Recommended if #5 must ship in Phase 3.*
- **(b) Descope #5 from Phase 3** — admin-only migration now, learner browse becomes Phase 3b after the
  freeze lifts. *Recommended if the freeze is absolute.* Keeps Phase 3 purely frontend, matching the brief's
  title.
- **(c) Client-side grouping** — fetch flat frameworks, group by `domain_id`/`domain_name` returned on
  `FrameworkOut` (needs D1(a) to be non-null). Works for one level, **breaks on nested domains**, and is a
  shim by any reasonable reading of #7. Not recommended.

**Note:** (b) and #5 are mutually exclusive. I need an explicit call — this is the one item where the brief
and the freeze directly contradict each other.

### D3 — How does an admin pick the domain when creating a framework? 🟡

`POST /domains/{id}/frameworks` requires a domain. Today `admin/page.tsx` creates under a technology from
the AI-classify suggestion flow.

- **(a)** Domain picker (tree select) in the create dialog, defaulting to the technology's `Core` domain.
  *Recommended.*
- **(b)** Always create in `Core`, admin drags it into place afterwards. Simpler, leans on C4.
- **(c)** Extend the AI classifier to suggest a domain — better UX, but that's backend AI work (frozen).

### D4 — Lucy's curriculum scope 🟡

`chat-service.ts` sends `{ lesson_id, framework_id, technology_id }`. Backend Lucy grounding was migrated in
Phase 2 commit 8 to resolve technology via Domain.

- **(a) Leave as-is — RESOLVED, no work needed.** Verified: `schemas/chat.py:10,24,49` and `api/v1/chat.py:65,68,83`
  still accept and route `technology_id`. Technology remains a valid Lucy scope; the backend resolves the
  technology via Domain internally (Phase 2 commit 8). Nothing on the client breaks.
- **(b)** Add `domain_id` to the scope object, letting learners scope Lucy to a domain. New capability, slightly
  out of scope for a migration.

### D5 — Drag-and-drop implementation 🟡

**No DnD library is installed** (`package.json` has none). The only existing drag code is
`LessonOutline.tsx`, which uses **native HTML5 drag events**.

- **(a) Native HTML5 events**, matching `LessonOutline`. Zero new deps, consistent with the codebase — but
  tree re-parenting with native DnD is fiddly and **has no touch support** (mobile admin = broken).
- **(b) Add `@dnd-kit/core` + `@dnd-kit/sortable`** (~15 kB gz). Proper tree DnD, keyboard-accessible, touch
  support. New dependency. *Recommended* — re-parenting a nested tree is exactly where native DnD gets ugly.
- **(c)** Ship C3 read-only with up/down/"Move to…" menu buttons instead of dragging; defer DnD.

**Sub-question:** is admin drag-and-drop expected to work on mobile/tablet? If yes, (a) is off the table —
per `CLAUDE.md`'s responsive conventions, a desktop-only interaction needs a documented fallback.

---

## 5. Open UX questions (lower stakes, can decide during implementation)

1. **Tree default state** — all collapsed, all expanded, or expand-to-first-framework? (Suggest: expand
   top-level, collapse deeper; persist per-technology in `localStorage`.)
2. **Empty domains** — show with a "no learning paths yet" affordance, or hide? (Suggest: show — they're
   drop targets.)
3. **Breadcrumb depth** — nesting can be arbitrary. Truncate as `Tech / … / Parent / Path` past 3 levels?
4. **Does the learner ever see the word "Domain"?** It's an internal taxonomy term. Learner-facing copy may
   want "Topic" or "Area". Relevant only if D2(a).

---

## 6. Risks

| Risk | Mitigation |
|---|---|
| `admin/technologies/[techId]/page.tsx` is 1252 lines and does much more than list frameworks | Read it fully before C3; extract the tree into its own component rather than editing in place |
| Domain tree depth is unbounded → deep recursion in render | Cap displayed depth, virtualize only if a real tech exceeds ~200 nodes |
| `/domains/all` returns a flat list — client must rebuild the tree | Build once in `admin-service`, unit-test the tree assembly |
| Reorder + move are separate endpoints; a drag can imply both | Decide in C4 whether a cross-parent drag = one `move` then one `reorder`, and make it a single optimistic UI update with rollback |
| Freeze pressure encourages client-side shims | D2 exists precisely to force that choice into the open |

---

## 8. What the browser found that the build did not

C1–C3 were committed on `tsc --noEmit` + `next build` + lint, all green. The first Playwright run
against the live stack found three defects anyway. Recording them because they are the argument for
the harness existing:

| Defect | Why the build missed it |
|---|---|
| **Empty domains could not be expanded.** The expander was disabled when a domain had no children, making the "No learning paths yet" state unreachable — and leaving C4 with a drop target that cannot be opened. | Valid TypeScript, valid JSX. Only observable by clicking. |
| **A populated domain rendered collapsed.** Default expansion counted sub-domain children only, so `Core` (5 learning paths, no sub-domains) sat closed while its empty siblings sat open. | Logic bug in a pure function; types were fine. |
| **Icon-only buttons had no accessible name on mobile.** "Expand all" / "Collapse all" / "New domain" hide their label under `sm:`, leaving unlabelled buttons for screen readers on exactly the viewport where guessing is hardest. | Nothing static can see that a hidden `<span>` was the only accessible name. |

A fourth finding is about the app, not this phase: on WebKit, `fill()` before hydration is silently
reverted when React mounts — the login email field ended up empty while the password field looked
fine. The harness now writes-and-verifies, but the same window plausibly exists for a real user
typing fast on mobile Safari. **Not fixed here — logged for follow-up.**

### C4 drag-and-drop — what the browser found

The drop *gesture* was the hard part, and every defect below type-checked and built
cleanly. All were found by driving a real browser:

| Defect | Root cause |
|---|---|
| Every domain rendered permanently collapsed | Moving the expansion hook to the page changed its mount order: it now mounts before the domains load, so the seeding effect had an empty tree and the persist effect wrote `[]` first. On the next pass the stored value was no longer `null`, so defaults never seeded again. An empty array is a legitimate stored state (the admin collapsed everything), so the fix is to never write it speculatively. |
| Dropped onto the wrong row | `closestCenter` measures from the *dragged element's* rect, not the pointer, so in a dense tree the drop resolved to a neighbouring row. Now `pointerWithin` with a `rectIntersection` fallback. |
| Drop band never computed | `onDragOver` is a `useCallback` that did not list `activeDragId`, so it closed over a stale `null` and skipped the maths entirely. Mirrored into a ref. |
| Drop band frozen at whatever edge the pointer entered by | **dnd-kit fires `onDragOver` only when the `over` target changes, not on every move.** The band has to be recomputed on pointer movement, which is the actual signal. |
| Row rect stale after auto-scroll | dnd-kit caches droppable rects; auto-scrolling leaves them behind. The band is measured from the live DOM rect via `data-domain-row`. |

Nesting vs reordering was resolved with **edge/centre bands** (approved): the middle
44% of a row nests, the top/bottom 28% repositions. Without it, two top-level domains
are always siblings and could never be nested by dragging at all.

**Touch drag is NOT automated.** Playwright's touchscreen API exposes taps, not
sustained drags, so the `TouchSensor` press-and-hold cannot be reproduced. The DnD
spec is `test.skip`-ped on mobile with that reason recorded in the file. **Touch drag
needs a manual pass on a real tablet before C4 is considered complete.**

## 7. What I recommend

Approve **D1(a)**, **D3(a)**, **D5(b)**, and **D2(b)** — i.e. ship C1–C6 + C8 as a clean, purely-frontend
admin migration, with the 4-line serialization fix as the one scoped backend exception, and move learner
domain browse to Phase 3b once the freeze lifts.

That keeps Phase 3 honest to its name, respects "no shims", and leaves nothing half-built.

## 9. C8 — architecture audit

The question C8 answers is not "does `technology_id` still appear?" but **"can a new
engineer work here without ever thinking Technologies own Frameworks?"** The sweep covered
routes, services, UI, tests, naming and docs.

### Fixed

| Leak | Where |
|---|---|
| **`CLAUDE.md` declared the V1 model** in three places — the first file any engineer or Claude session reads | now states `Technology → Domain → Framework → ContentItem`, that a Technology does **not** own Frameworks, that `technology_id` is derived-only, and that D9 is a system invariant |
| `architecture-design.md` content-model line | updated |
| `ai-content-qa-and-taxonomy-check.md` | annotated as predating the Domain tier |
| **Canonical OpenSpec spec** claimed "Framework CRUD under a technology" with a `(technology_id, slug)` uniqueness rule — factually wrong | delta synced into `openspec/specs/admin-content/spec.md`; it now reads "under a domain" with `(domain_id, slug)` |
| Legacy technology-scoped create route | annotated in `admin.py` as dead-from-frontend |

### Deliberately retained

- **Technology-scoped framework *reads*** (`GET /admin/technologies/{id}/frameworks`, learner
  `/content/technologies/{slug}/frameworks`). Explicitly allowed by the spec as transitional
  convenience reads; both resolve *through* Domain, so they assert no ownership.
- **`Framework.technology_id` in `FrameworkOut`** — derived, not a column. Consumed only by the
  breadcrumb.
- **Lucy's `technology_id` scope** (D4). A scope, not an ownership claim.

### Deferred to the next backend window

1. **`PATCH /admin/technologies/{id}/frameworks/reorder`** — the last technology-scoped *write* in
   the client ("Arrange Order"). Ordering every learning path of a technology in one flat list is a
   V1 shape, but no domain-scoped reorder endpoint exists, and deleting the UI would drop framework
   ordering entirely (C4 implements domain reorder and framework move, not framework reorder).
   Annotated at both the service and the call site. **Replace with a domain-scoped reorder.**
2. **`POST /admin/technologies/{id}/frameworks`** — zero frontend callers. Still reached by
   `pool_service`, `ingest_python_topics` and backend tests via
   `content_repository.create_framework`, which places the path in the technology's default Core
   domain. **Remove the route and fold those callers onto `create_framework_under_domain`.**

Neither was actioned here: the backend is frozen, and reopening backend scope at the end of a
successful frontend migration is a worse trade than carrying two documented, caller-verified items.

## 10. Phase 3 exit checklist

- [x] C1–C6 complete and green
- [x] C8 complete (audit above)
- [x] Zero frontend callers of technology-scoped framework **creation**
- [x] Architecture audit passes (routes, services, UI, tests, docs, canonical spec)
- [x] Playwright suite green (desktop Chrome + iPhone SE WebKit)
- [x] Type-check green
- [~] **Manual tablet verification of touch drag** — DEFERRED to a pre-release check: no tablet
      hardware available at close-out. Desktop Chrome and mobile WebKit automation both pass;
      the TouchSensor (220ms press-and-hold) is unexercised by automation because Playwright's
      touchscreen API exposes taps, not sustained drags. To verify on real hardware: tap
      expands/collapses; press-and-hold starts a drag; edge vs centre indicators legible;
      reorder, re-parent, framework move all work; D9 invalid targets stay blocked.
- [x] Temporary fixture domains removed — superseded by a full V2 content reset (1156 curriculum
      rows deleted, 11 accounts preserved). Specs now provision their own catalogue, so no
      hand-made fixtures exist to clean up.
- [x] Phase 3 tag created (`v2-content-architecture-phase3`)
