# Design brief — target taxonomy for the V2 curriculum

**Status:** BRIEF — input for a design session, no implementation
**Precedes:** the v2-curriculum gate (see `docs/project-plan.md`)
**Depends on:** [ADR-0011](../decisions/0011-content-v2-domain-hierarchy.md) — schema frozen, V2 complete
**Last reconciled:** 2026-07-22

---

## 0. The decided principle

> **Technology is the highest-level learning object. Categories organize discovery,
> Domains organize knowledge.**
>
> Put plainly: **categories help learners *discover* technologies; domains help learners
> *master* them.**

Everything below follows from those two lines. The schema already supports it with **no
migration** — this brief exists because the *generator* needs a target taxonomy, not because
the architecture needs a change.

---

## 1. What is the stable product identity?

**Technology.** It is the thing a learner enrols in for years, and the thing every long-lived
artifact hangs off:

```
Python
├── Course (Domains → Learning Paths → Lessons)
├── Projects
├── Exercises
├── Knowledge Feed
├── Interview questions
├── Bookmarks
├── Progress
└── Version history
```

`Programming`, `Cloud`, `Frontend` are **not** that thing. A learner follows Python, not
Programming; bookmarks React, not Frontend. If a category were a structural node, every
future feature would have to answer an awkward question — does the Knowledge Feed belong to
Programming or to Python? Does a certificate say Programming? — and the product identity
blurs. Keeping categories out of the hierarchy means those questions never arise.

**Schema consequence:** `Technology` stays the root. It has no parent and will not gain one.
Adding a level above it is the V3 migration ADR-0011 was written to avoid.

---

## 2. What belongs *inside* that identity?

Structural, and therefore in the hierarchy:

| Concept | Level | Notes |
|---|---|---|
| **Domain** | under Technology, nests to any depth | knowledge specialization; branch XOR leaf (D9) |
| **Learning Path** (`Framework`) | under a leaf Domain | an ordered progression |
| **Lesson** (`ContentItem`) | under a Learning Path | 4 sections + exercises |
| Projects, Knowledge Feed, versions | attach to Technology | future; not catalog structure |

---

## 3. What is navigation metadata?

`Programming`, `Cloud`, `Frontend`, `AI`, `Mobile`, `Data` — **discovery**, not structure.

They should let `/learn` render:

```
Programming        Cloud            Frontend
  Python             AWS              React
  C                  Azure            Vue
  Rust               GCP              Angular
```

…without any of those group headings existing as a catalog node.

**Proposed (additive, next backend window):**

```
Technology
  category   e.g. "Programming Language" | "Cloud Platform" | "Frontend Framework"
  tags       e.g. ["backend", "ai", "automation", "data"]
```

Worked examples:

| Technology | category | tags |
|---|---|---|
| Python | Programming Language | backend, ai, automation, data, scripting |
| React | Frontend Framework | frontend, spa, typescript |
| AWS | Cloud Platform | cloud, devops, infrastructure |

**Open question for the session:** `TaxonomyEntry` already exists — a curated
technology/framework/library reference with `aliases`, `kind` and a self-referencing
`parent_id`, deliberately decoupled from the catalog tables and used by
`taxonomy_service.classify`. Should `category` reuse it, or be a plain column on
`Technology`? Reusing it gives curation and alias-matching for free; a column is simpler and
keeps discovery metadata next to the thing it describes. **Do not wire `TaxonomyEntry` into
the catalog hierarchy** — that is option 3 (a level above Technology) wearing a disguise.

---

## 4. What is curriculum structure?

Domains → Learning Paths → Lessons, already built. The session's real output is the
**target shape** the generator should aim at, per technology archetype:

```
AI Engineering                    Python
├── Core                          ├── Core
├── Prompt Engineering            ├── Web
├── Agents                        ├── Data
├── RAG                           ├── Automation
└── Evaluation                    ├── AI
                                  └── Testing

AWS                               React
├── Compute                       ├── Core
├── Storage                       ├── State Management
├── Networking                    ├── Routing
└── Security                      └── Performance
```

Note all four are **one level of Domains**, which is what the generator emits today. Depth
is available when a technology genuinely needs it (Python → Web → {Flask, Django, FastAPI}
as sub-domains rather than paths) — the session should decide whether depth is opt-in per
technology or something the generator proposes.

### 4b. The falsification test — levels are not domains

If a proposed taxonomy comes out looking like:

```
C Programming
├── Basics
├── Intermediate
└── Advanced
```

then it has recreated **course levels**, not **knowledge domains**, and the model has failed.
Difficulty is already expressed elsewhere — `Framework.learning_level`
(Foundation/Intermediate/Professional) and `ContentItem.level`. A Domain that encodes
difficulty duplicates that and structures the catalog on the wrong axis.

The question to ask instead:

> **"If this technology were a living knowledge hub, how would an expert mentally organize
> it?"**

For C that might yield Fundamentals · Memory & Pointers · Data Structures · File & System
Programming · Embedded · Build & Tooling · Debugging — or something else entirely. What
matters is that the split reflects **how the subject is organized**, not how a course happens
to be sliced.

### 4c. Session order — hardest case first

1. **C Programming** — no natural ecosystem split, so it stress-tests the model. If the
   taxonomy holds here it will generalise; if it collapses into levels, the approach is wrong
   and every later technology would have hidden it.
2. **Python** — multi-domain language
3. **React** — framework ecosystem
4. **AWS** — service/platform ecosystem
5. **AI Engineering** — rapidly evolving field

Deliberately *not* alphabetical or easiest-first: Python, React, AWS and AI Engineering all
suggest their own domains readily, which makes them poor validators. Starting with the
technology that offers no obvious answer is what proves the taxonomy is driven by educational
structure rather than by one technology's quirks.

---

### 4a. Surfaces are not hierarchy (post-beta note)

A Technology home page will eventually offer:

```
Python
├── Learn            → Domains → Learning Paths → Lessons
├── Projects
├── Interview Prep
├── Practice
├── Knowledge Feed
├── Roadmap
└── Community
```

**This is navigation, not catalog structure.** None of those become nodes in the Domain tree,
and none of them are Domains. They are *surfaces* over one Technology identity — which is
precisely why §1 keeps Technology as the product boundary: every one of them attaches
cleanly to `Python`, and none of them would have a sensible owner under `Programming`.

Recording it here because the resemblance is the trap. A future reader seeing an indented
list under a Technology will be tempted to model it as hierarchy; only `Learn` descends into
the catalog. `Roadmap` in particular is a *curated ordering over* the catalog on a different
axis (ADR-0011, D12) and belongs to the Mentor OS epic, not to this one.

## 5. What this changes downstream

- **`Core` stops being universal.** Today it is a migration artifact sitting in every
  technology (ADR-0011 §6). Under a real taxonomy it survives only where "Core Language" or
  "Fundamentals" is a genuine domain, and disappears elsewhere as frameworks are moved out.
  **Reducing dependence on `Core` is a measurable exit criterion for the curriculum gate.**
- **The syllabus generator needs a two-tier prompt** — propose domains, then paths within
  each — instead of emitting flat paths. This is the "AI domain planner" ADR-0011 lists as
  deferred-but-additive.
- **`/learn` gains grouping** once `category` exists. Learner browse is still V1-shaped and
  is Phase 3b work regardless (no learner Domain endpoints exist yet).

## 6. Explicitly NOT on the table

- A parent for `Technology`. Rejected: it is the V3 migration ADR-0011 exists to prevent, and
  it dissolves the product identity that Technology carries.
- Re-slugging existing technologies to demote them under category nodes. Slugs are business
  identity (ADR-0011 §7); that is a data migration and a URL break, not a content edit.
- Any change to Domain / Framework / Lesson structure. Frozen and complete.

---

## 7. V2 Python curriculum — migration policy (agreed 2026-07-22)

Six decisions, agreed before any curriculum work begins:

1. **Production curriculum stays untouched** until the V2 Python blueprint is approved.
   Production currently holds the V1 shape — 6 flat learning paths sitting in the migration's
   `Core` domain, 5 of them empty. Nothing is deleted, moved or regenerated there until there
   is an approved structure to move it *into*.
2. **The V2 Python curriculum is designed from scratch**, not derived by reshuffling what
   exists.
3. **New Learning Paths are created under the new domain taxonomy** — Fundamentals, Web
   Development, Data & Analysis, Automation, AI & Machine Learning, Testing & Quality.
4. **Only lessons that fit the approved structure naturally are migrated or recreated.** Fit is
   judged against the blueprint, not against the effort already spent generating them.
5. **Legacy V1 paths are archived/deleted after migration**, not before — so nothing is lost
   while the new structure is still provisional.
6. **The existing generated curriculum is NOT the canonical reference.** It is prior output to
   be salvaged from where useful, and it carries the defects the V2 baseline reset was called
   for in the first place: paths with no lessons, inconsistent depth, exercise kinds the planner
   no longer emits.

**Why 6 matters most:** the reference curriculum is what the syllabus generator will later be
trained to imitate. Treating existing output as the standard would teach the generator to
reproduce its own earlier mistakes — which is the specific failure this whole sequence exists
to avoid.

**Ordering consequence:** because production is frozen under (1) and the legacy paths survive
until (5), the V1 and V2 structures coexist during the transition. That is deliberate. The
`Core` domain remains on production until its contents have been re-homed.
