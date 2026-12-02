# 0013. The Coverage Principle: the four-section rubric is a pinned contract

**Status:** Accepted
**Date:** 2026-07-22
**Origin:** Scoping the Sections milestone, immediately after the Python Fundamentals Lessons
layer was frozen ([ADR 0012](0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md))

## Context

With 62 lesson plans frozen, the next layer is Sections. The natural instinct was to give
Sections the same treatment Lessons got: let the planner propose a variable number of sections
per lesson, each with its own stated purpose, then review and apply them.

The system does not work that way, and the gap is structural rather than cosmetic.
`SectionType` is a four-value **Postgres enum** (`main_explanation`, `practical_explanation`,
`key_principles`, `summary`) and `content_generation.SECTION_PLAN` is a hardcoded list of those
same four with fixed authoring instructions. Every lesson receives exactly these four, in this
order. There is no proposal step to review, because nothing about a lesson's section *shape* is
ever decided — only its content.

Moving to variable sections would mean changing the enum (migration), generating `SECTION_PLAN`,
and updating the lesson viewer, `admin-service`, and `instagram-share`. It would also break
`pool_service`: the portable content-pool Markdown format *encodes* the four headings in
`SECTION_HEADINGS` and reverse-maps them on import, so a variable shape breaks the export/import
round-trip and the DevPedia compatibility that format exists to provide.

Beyond cost, variable sections work against what made the Lessons layer succeed. A fixed rubric
makes 248 sections comparable to one another and reviewable at scale. If the shape of every
lesson were itself an AI decision, review becomes a separate judgement call per lesson,
comparison becomes impossible, and quality drifts — the exact failure the freeze workflow exists
to prevent.

## Decision

> ### Coverage Principle
> Every approved lesson objective must be demonstrably covered by the four fixed sections, and
> every section must contribute directly to that objective. The four-section rubric is a pinned
> contract. Sections represent **instructional roles**, not topic buckets.

> ### Strain-Evidence Clause
> If a lesson cannot adequately cover its objective within the four-section rubric, record it as
> evidence for future curriculum evolution rather than changing the rubric immediately.

**1. The rubric is pinned.** `SectionType`'s four values and their order are a contract in the
same sense as `target_count` and the capability list in
[ADR 0010](0010-exercise-identity-slot-key-vs-uuid.md). Changing them re-keys every existing
section and needs a migration strategy, not a preference.

**2. Sections are roles, not buckets.** `main_explanation` is not "the first third of the
topic"; it is the explanatory role. A section that merely holds leftover subject matter, rather
than performing its role toward the objective, fails this principle even if its prose is good.

**3. Coverage is checked against the objective, not the title.** Following ADR 0012's Review
Principle, section review compares generated content against the lesson's approved *objective*
and *excluded topics*. A section set whose titles look complete but leaves an objective clause
unaddressed is a failure, and only objective-level checking detects it.

**4. Excluded topics are enforced downward — on what a section TEACHES, not on which words
appear.** A lesson's exclusions bind its sections. Lesson 7 of *Control Structures and Functions*
excludes `TypeVar`, `Generic`, `Protocol`, `TypedDict`, general `Union`, and `mypy`; no section
may *teach* them. Enforcement is **semantic, not lexical** — a raw keyword grep is the wrong test,
for two reasons the golden sample surfaced:

- A term may be **named without being taught** — "type checkers (mypy, pyright) consume
  annotations" mentions mypy without teaching it. Naming an out-of-scope tool once is acceptable;
  a *"Tooling workflow"* subsection walking through `mypy <file>` and CI integration is not.
- A term may be **structurally required to define an in-scope concept** — `Optional[X]` *is*
  `Union[X, None]`, so a lesson teaching `Optional` cannot avoid the word `Union`. A lexical ban
  ("no `Union`") on such a lesson asks the impossible.

Exclusions are stored as **concise keyword tokens** (`TypeVar`, `Generic`, `Protocol`,
`TypedDict`, `Union`, `mypy`) — NOT reworded into prose to dodge the false positive. Rewording the
token is the wrong fix: it broke the checker once, which then keyed on the wrong word (`"general"`
out of `"general Union types…"`) and silently stopped checking `Union` at all. The token stays
precise; the *classifier* supplies the semantics. `services/exclusion_check.py` sorts each
occurrence into TEACHING / INCIDENTAL / DEFINITIONAL / BOUNDARY_ACK and flags only TEACHING.

The generation prompt still tells the model to avoid excluded topics *entirely* — aim high — but
the review bar is "was it taught", judged by the classifier plus a human, not by keyword count. A
violation is a section that instructs the learner in an excluded topic; an incidental mention, a
definitional reference, or a boundary declaration is not.

**4a. Exclusions are opt-in, and their absence is not permission.** A lesson carries exclusions
only where it has a genuine reserved-topic boundary or overlap risk (e.g. *Function Annotations*
reserving advanced typing and `mypy`; a future SQLite lesson reserving databases). Most lessons —
Variables, Strings, Loops, Dictionaries, Exceptions — need none, and inventing artificial ones is
noise. **Absence of exclusions means "no explicit reserved-topic boundary", NOT "anything goes".**
Every section is still bound by its lesson objective, its Learning Path boundary, and the
curriculum hierarchy, whether or not an exclusions list is present. Exclusions add a constraint;
they never remove the ones already implied by the lesson's place in the tree.

**5. Strain is recorded, not accommodated.** When four sections genuinely cannot carry an
objective — e.g. a lesson needing three worked examples against one `practical_explanation`
slot — the reviewer records it rather than expanding the rubric. Accumulated strain records are
the evidence that would justify revisiting this ADR. Architecture changes on evidence, not
instinct.

## Consequences

- **The Sections milestone is coverage mapping, not section planning.** The workflow is:
  generate 4 sections → coverage check → excluded-topics check → human review → apply → freeze.
  The proposal artifact is the objective→section coverage map plus the exclusions list, not a
  proposed section structure.
- **Two checks do not exist yet and must be built.** Nothing today maps objective clauses to
  sections or enforces a lesson's exclusions. Until they exist, coverage is a manual review step.
- **`validate_lesson_plan` is the wrong home for them.** It is shape-and-count only and has no
  access to the approved artifact. Coverage checking needs the frozen plan
  (the frozen plan in `content_pool/`, [ADR 0015](0015-content-pool-is-the-canonical-faithful-curriculum-store.md)) as an input — consistent with ADR
  0012 treating that file, not the database, as the record.
- **A strain log needs somewhere to live.** Without a durable home, clause 5 degrades into
  "reviewers grumble and nothing changes", which is worse than having no clause: it would let the
  rubric look validated when it was merely unchallenged.
- **This ADR is revisitable by design.** It is pinned, not permanent. Accumulated strain evidence
  is the intended trigger for reopening it.
