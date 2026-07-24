# Canonical Product Decisions — Praxis924

**Status: FROZEN.** This document is the source of truth for the platform's *information
architecture* and content ontology. It is decided **top-down, from product design** — it is
**never** derived from, or justified by, the current database or code. If the implementation
diverges from this document, **the implementation is wrong**: write a migration plan (see
[`docs/plans/`](../plans/)), do not edit this model to match reality.

> **Read this before any task that touches the content hierarchy, placement, naming, or
> curriculum ontology** (seeding a new framework/path, moving content, admin tree work).
> The recurring failure this prevents: pattern-matching a placement ("React is big → a
> Technology") instead of *recalling* the frozen decision.

---

## 1. The five conceptual levels

```
Technology  →  Domain (area)  →  Framework (library)  →  Learning Path  →  Lessons
```

| Level | What it is | Examples |
|-------|-----------|----------|
| **Technology** | A language / platform / runtime ecosystem. **Only** a language or platform — never a library. | Python, JavaScript, .NET |
| **Domain** | An area of practice *within* a technology. A self-nesting tree; a node is a **branch** (holds sub-domains) **xor** a **leaf** (holds paths) — never both (invariant D9). | Fundamentals, Web Development, Frontend Development, Backend, Data Science, AI/ML, Tooling, Testing |
| **Framework** | A specific library / framework / tool inside a domain. | FastAPI, React, Next.js, React Native, Node.js, ASP.NET Core |
| **Learning Path** | One course / syllabus (a basics→advanced sequence) for a framework. | "Getting Started with FastAPI", "Components & Rendering" |
| **Lesson** | One unit inside a path (4 sections + exercises). | "Your First Component" |

**A library/framework is NEVER a Technology.** React, Next.js, React Native, FastAPI, ASP.NET
Core are all **Frameworks**. A Technology is a language or platform only.

## 2. Frozen placements

```
Python
├── Fundamentals            (domain)
├── Web Development         (domain) ── FastAPI            (framework) ── Path 1..N
├── Data Science           (domain)
└── AI / ML                (domain)

JavaScript
├── Fundamentals           (domain) ── (paths attach directly — Fundamentals is not a library)
├── Frontend Development    (domain) ┬─ React              (framework) ── Path 1..N
│                                    ├─ Next.js            (framework) ── (future)
│                                    └─ React Native       (framework) ── (future)
├── Backend                (domain) ── Node.js             (framework, future)
└── Tooling                (domain)

.NET
└── Web Development         (domain) ── ASP.NET Core        (framework) ── Path 1..N
```

Rules that follow from this and are **not** re-decided per task:
- **React / Next.js / React Native** → JavaScript ▸ Frontend Development. Sibling frameworks.
- **FastAPI** → Python ▸ Web Development. **ASP.NET Core** → .NET ▸ Web Development.
- **Node.js** (future) → JavaScript ▸ Backend.
- A domain that represents an *area* (Fundamentals) may hold learning paths **directly**; a
  domain that groups *libraries* (Web Development, Frontend Development) is a **branch** whose
  leaves are the frameworks.

## 3. How the conceptual model maps onto the DB schema

The schema is `Technology → Domain (tree) → Framework → ContentItem(lesson)` — it has **four**
stored levels, while the conceptual model has **five**. The mapping (forced by the schema, in
which a `Framework` row owns a syllabus of lessons) is:

| Conceptual level | Stored as |
|------------------|-----------|
| Technology | `Technology` |
| Domain (area) | `Domain` — **branch** (has `parent_domain_id` children) |
| Framework (React, FastAPI) | `Domain` — **leaf** (child of the area branch) |
| Learning Path (Path 1) | `Framework` (the schema entity — one syllabus of lessons) |
| Lesson | `ContentItem` |

So **the schema `Framework` entity = a Learning Path**, and **a conceptual Framework (React) =
a leaf `Domain`**. A conceptual framework is a *leaf domain* precisely because it will hold
**several** learning paths over time (React: Components & Rendering, then Hooks & Effects, then
State Management …), and each path is its own schema-`Framework` with its own syllabus.

> If a future product decision needs a conceptual Framework to be a single first-class entity
> (so "React" is one row with paths beneath it), that is a **schema change** introducing a
> distinct `LearningPath` level — it must be proposed explicitly (OpenSpec change), never
> assumed. Until then, the leaf-domain mapping above is canonical.

## 4. Naming rules

- Slugs are the business identity (never the UUID); unique **among siblings** only.
- Technology names are the platform's real name (JavaScript, not "JS").
- A framework's leaf-domain name is the library's real name (React, Next.js, ASP.NET Core).
- A learning path name describes the course ("Components & Rendering"), not "Path N".

## 5. Governance

1. **This model is frozen and top-down.** Do not redesign it from the codebase, and do not ask
   whether a *decided* placement is correct — recall it from here.
2. **Divergence ⇒ migration, not model change.** A flat or wrong DB layout is an *implementation
   gap*; fix the data with a migration plan, leave this document unchanged.
3. **Genuinely new structure** (a new technology, a new area domain, a new schema level) is a
   real product decision — surface it to the owner; only *then* amend this document.

## Appendix — known implementation gaps (as of 2026-07-24)

Tracked for migration in [`docs/plans/hierarchy-canonical-migration-plan.md`](../plans/hierarchy-canonical-migration-plan.md):
- **FastAPI** sits under a flat `fastapi` leaf-domain directly under Python — missing the
  **Web Development** area branch. Should be Python ▸ Web Development ▸ FastAPI ▸ paths.
- **ASP.NET Core** sits under a flat `aspnet-core` leaf-domain — should be .NET ▸ Web
  Development ▸ ASP.NET Core ▸ paths.
- **JavaScript Fundamentals** (`javascript-fundamentals`, holds JS Path 1 & 2 directly) is
  **acceptable** — Fundamentals is an area, not a library, so paths attach directly. (Optional
  slug tidy `javascript-fundamentals` → `fundamentals` for cross-technology consistency.)
- **React** — **resolved** (2026-07-24): now JavaScript ▸ Frontend Development ▸ React ▸
  Components & Rendering. (It had been wrongly created as its own Technology.)
