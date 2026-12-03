# Content V2 Architecture — the Domain hierarchy

Status: **frozen** as of the `content-domain-hierarchy` change (backend). This is the
single source of truth for how catalog content is structured. If code and this document
disagree, one of them is a bug — reconcile before building on top.

Proprietary © 2026 Jayant Singh <jayantsingh924@gmail.com>.

## 1. The hierarchy

```
Technology
  └── Domain                     (self-nesting tree; NEW in V2)
        └── Framework            (UI label: "Learning Path")
              └── ContentItem    (a "lesson")
                    ├── LessonSection ×4
                    └── Exercise ×N
```

- **Technology** — a top-level subject (Python, .NET, AI…).
- **Domain** — a specialization *inside* one technology (Web Development, Data Science,
  Core Language…). A **self-referencing tree**: a domain may nest under another domain
  (`parent_domain_id`) to arbitrary depth. This is the one structural entity V2 adds.
- **Framework** — an ordered course (Flask → Django → FastAPI). Re-parented in V2 from
  Technology onto **Domain**. Still called "Learning Path" in the UI. There is **no**
  separate Learning-Path entity — Framework *is* the learning path.
- **ContentItem / LessonSection / Exercise** — unchanged from V1; they key off
  `framework_id` and never reference anything above Framework.

## 2. Identity

- **Business identity is the slug path**: `technology_slug → domain_slug → framework_slug`
  (→ lesson slug). This is what URLs, SEO, the content pool, bookmarks, and AI prompts use.
- **UUIDs are a persistence + private-admin-console concern only** — never a public
  identity surface.
- **Slug uniqueness is sibling-scoped**: `UniqueConstraint(technology_id, parent_domain_id,
  slug)` for domains; `UniqueConstraint(domain_id, slug)` for frameworks. The same slug may
  recur under different parents.

## 3. Allowed relations

- Technology **owns** Domains (`Technology.domains`, cascade delete).
- Domain **may contain** child Domains (`Domain.children`) **XOR** Frameworks
  (`Domain.frameworks`) — see §4. Cascade delete flows down the whole subtree.
- Domain carries a denormalized, **immutable** `technology_id` on **every** node (including
  nested ones). Safe to denormalize precisely because it cannot drift — a domain never moves
  to another technology.
- Framework belongs to exactly one Domain (`Framework.domain_id`, NOT NULL). Its technology
  is derived: `framework.domain.technology`.
- Domain `kind` ∈ {`core`, `specialization`, `framework`, `library`, `tool`} — a validated
  string, **not** a Postgres enum.

## 4. Forbidden relations / invariants

- **A domain is a branch XOR a leaf (D9).** It holds sub-domains *or* learning paths, never
  both. Enforced in the service/repository layer (`create_domain` /
  `create_framework_under_domain` reject the mix), not by a DB constraint.
- **No `Framework.technology_id`.** The direct framework→technology column was **dropped**
  by the contract migration. Reaching the technology on a framework is *always*
  `framework.domain.technology`. A CI guard
  (`test_no_framework_technology_id_references.py`) fails the build if it is reintroduced.
- **A domain never changes technology.** Moves are within one technology only
  (`move_domain` / `move_framework` guard this, and reject cycles).
- **`target_count` (10) + the exercise capability list are a contract, not tuning knobs** —
  they define `slot_key`; see [ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md).

## 5. Migration history

The re-parent shipped as **expand → switch → contract**, so every commit stayed runnable
(the app was never mid-rename):

| Alembic revision | Phase | What it did |
|---|---|---|
| `d1a2b3c4e5f6` | **Expand** | Create `domains` (guarded); add `frameworks.domain_id` (nullable); backfill one `Core` top-level domain per technology and repoint frameworks; add `uq_framework_domain_slug`; relax `frameworks.technology_id` to nullable (deprecated). |
| `e2b3c4d5f6a7` | **Contract** | Set `frameworks.domain_id` NOT NULL; drop `uq_framework_tech_slug`; **drop `frameworks.technology_id`**. |

Both migrations are guarded (idempotent against `create_all`) and have real, data-preserving
`downgrade()`s. Both were verified up→down→up on a scratch Postgres with seeded data (zero
framework/lesson loss) before shipping. The production data migration runs off-hours behind a
verified backup, like the v2 baseline reset.

**"Core" is a migration artifact, not a permanent concept.** The backfill `Core` domain only
gives pre-existing frameworks a home. An admin is expected to regenerate real domains and move
frameworks out; the empty `Core` is then deletable. Nothing treats it as special or
auto-recreates it (except the transitional technology-scoped create shim, which lands new
frameworks in Core until the admin organizes them).

## 6. Extension points (designed-for, not yet built)

- **Deeper domain trees.** The schema already supports arbitrary nesting. Generation and the
  admin UI intentionally use **one** domain level today; adding depth is additive (a prompt
  change + expandable-tree UI), **no V3 migration**.
- **AI domain planner.** A two-tier generator (domains → paths → lessons) with evergreen,
  one-level domain generation is the natural next feature on this schema.
- **`Roadmap`** (curated ordering over the catalog) is deliberately **out of scope** here — a
  different axis that references existing domains/frameworks. It belongs in its own change
  against the learner-journey requirements (`users.roadmap_data`, `roadmap.py`, the Mentor
  Engine), not folded into the catalog structure.
- **Learner browse-by-domain, drag-drop reorder, breadcrumbs** — frontend work (Phase 3),
  built against this frozen backend.

## 7. Where the code lives

- Models: `backend/app/domains/curriculum/models/content.py` (`Domain`, `Framework`, `DOMAIN_KINDS`).
- Repository: `backend/app/domains/curriculum/repositories/content_repository.py` (Domain CRUD, D9 guard,
  tree cascade, `move_domain`/`move_framework`, `get_or_create_default_domain`).
- Admin API: `backend/app/domains/curriculum/api/admin.py` (Domain routes + `/domains/{id}/frameworks` +
  `/frameworks/{id}/move`).
- Schemas: `backend/app/domains/curriculum/schemas/content.py` (`DomainOut`, `FrameworkOut.from_framework`).
- Design record: `openspec/changes/content-domain-hierarchy/` (proposal, design, tasks,
  delta spec) — decisions D1–D12 and rules R1–R6.
