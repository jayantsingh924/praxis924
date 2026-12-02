# Learner Projection — how the canonical curriculum projects to learners (Navigation v2)

**Status:** PROPOSED — for owner freeze. **No implementation until frozen** (CCSS discipline).
**Companions:** [canonical-product-decisions.md](canonical-product-decisions.md) (the canonical model) ·
[learner-experience-gap-analysis.md](../product/learner-experience-gap-analysis.md) (per-screen gaps).

This document defines the ONE projection of the canonical hierarchy into learner APIs and every learner
surface. It is learner-facing architecture: once frozen, any frontend (web, mobile, desktop) renders it.

## Governing invariants

1. **The server projects; the client renders.** Learner APIs return the canonical hierarchy already
   grouped and ordered. **Client-side grouping/derivation of hierarchy is banned** — otherwise web,
   mobile and desktop each re-implement (and drift on) the same rules.
2. **The projection follows the canonical chain, always:**
   `Technology → Domain (specialization) → Framework (library) → Learning Path → Lesson.` No learner
   surface may skip a level or flatten across one.
3. **Business identity is the slug path** (R1) in every learner URL and API address. UUIDs are internal.
4. **Published-only, pruned:** a node (domain/framework/path) appears to learners only if it
   transitively contains ≥1 published lesson.
5. **Learner-state is hierarchy-aware:** any stat, resume point, unlock or breakdown shown to a learner
   resolves its lesson's ancestry server-side — never "global" and never raw-ID-only.
   *(Storage note, per [canonical-product-decisions §3]: today a conceptual Framework is stored in a
   leaf `Domain` row and a Learning Path in a schema-`Framework` row. The projection speaks CANONICAL
   language; the resolver maps to storage internally. When the future schema adds first-class entities,
   the projection contract does not change — that is the point of freezing it.)*

## 1. The frozen learner API projection (additive; existing flat endpoints become transitional)

| Call | Returns |
|---|---|
| `GET /content/technologies` | technologies (slug, name, icon, published-path count) |
| `GET /content/technologies/{tech}/domains` | that technology's **domain tree** (branches with children, leaves with framework summaries), pruned per invariant 4, ordered by `order_index` |
| `GET /content/domains/{tech}/{domain-path}` | one domain: if **branch** → child domains; if **leaf** → its **frameworks (libraries)** |
| `GET /content/frameworks/{tech}/{domain-path}/{framework}` | the framework's **learning paths**, ordered (each: slug, name, outcome, level, lesson count, learner's completion) |
| `GET /content/paths/{tech}/{…}/{path}` | the path's **lessons**, ordered, with per-lesson completion state |
| `GET /content/lessons/{tech}/{…}/{path}/{lesson}` | the lesson (existing `ContentLearnerOut`) + its full ancestry breadcrumb |

Every response includes its **ancestry breadcrumb** (slugs + names up to the technology). Response
shapes are **additive-only** once frozen (schema-freeze test, same as CCSS).

## 2. Surface projections (all read the same spine)

- **Onboarding:** Choose Technology → Choose Specialization (domain tree) → Choose Framework → Start.
  Saves a structured track `{technology, domain_path, framework}` (legacy technology-only tolerated).
- **Dashboard:** one "Continue" card rendering the server resume point as
  `Python ▸ Web Development ▸ FastAPI ▸ Path 4 ▸ Lesson 3` + library grouped by specialization.
- **Roadmap:** scoped to the track's framework; **weeks align to Learning Path boundaries** (never
  count-chunked across paths); headers = path names; technology view is a specialization picker.
- **Browse:** technologies → domain tree → framework → paths → lessons; breadcrumbs everywhere.
- **Search:** each result carries its ancestry breadcrumb (`JWT → Python ▸ Web Development ▸ FastAPI ▸
  Path 5 ▸ Lesson 4`); filters by technology/specialization.
- **Continue Learning:** **server decides** — one `GET /progress/resume` (derived: latest lesson
  activity → next incomplete lesson in its path → next path in the leaf). localStorage is at most an
  offline hint, never the source.
- **Completion:** path end → "start next path in this leaf"; leaf end → specialization-complete moment.

## 3. Learner State Projection — audit results (code-verified 2026-07-25) and required alignment

| Subsystem | Today (keys) | Gap | Required |
|---|---|---|---|
| Progress summary | GLOBAL total — completion % counts **every published lesson platform-wide** | A Python learner's ring will sink every time React ships | Scope primary % to the learner's track; add per-path breakdown (a `framework_progress` helper already joins the full hierarchy — promote it from email-only to the API) |
| XP / level | **client-derived** (`lessons*100 + correct*25` in the page) | Un-authoritative, inconsistent across surfaces | Server-computed XP in the summary response |
| Streak / active days | user_id + dates | none — hierarchy-agnostic by nature | keep as-is |
| Achievements | global thresholds only | fine for v1; per-track achievements later | keep; design per-track set post-v2 |
| Activity / heartbeat | user_id + raw lesson_id | acceptable (resolver can derive ancestry) | keep; resume endpoint reads it |
| Review queue | raw lesson_id | acceptable at lesson grain | surface later (Mentor OS) |
| Unlock rules | roadmap week-ordinal over a technology-flattened list | inherits the roadmap flattening | fixed by path-aligned roadmap (§2) |
| Notifications | flat type+payload, no content keys | low priority | include ancestry in future learning notifications |
| Resume | **localStorage only; no server resume exists** | cross-device broken | `GET /progress/resume` (derived, no new state) |

## 4. Sequencing (owner-set; curriculum authoring paused at React P3)

```
1. Freeze this projection            ← blocked on owner review
2. Backend learner APIs (§1) + resume + track-scoped summary   (additive; schema-freeze tests)
3. Dashboard   4. Roadmap   5. Browse   6. Search   7. Continue Learning
8. Resume curriculum: React P3 freeze/ship, then P4 → React complete → Next.js
```
React P3 is **generated and captured to the canonical pool at STOP** (commit `db0aed7`; validated by
CI's content gate) but **not synced to production and not published**, so no learner sees new content
through the flat navigation. Release runbook:
[`ops/release-window-react-p3-challenge-evidence.md`](../ops/release-window-react-p3-challenge-evidence.md).

## Open design calls for the freeze review

1. **Track shape on the profile:** structured `{technology, domain_path, framework}` (proposed) — needs
   a small migration; legacy technology-only value remains readable.
2. **Primary completion % scope:** learner's framework track (proposed) vs technology.
3. **Roadmap week size:** one path may span multiple weeks by lesson count (proposed cap ~5 lessons/week)
   — but never two paths in one week.
4. **URL scheme:** full slug-path (`/learn/python/web-development/fastapi/...`, proposed) vs shortened.
