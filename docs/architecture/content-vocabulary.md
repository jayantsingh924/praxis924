# What is a Learning Path? — the content vocabulary

**Status:** ✅ APPROVED 2026-07-22 — the single source of truth for content vocabulary.
The rules below are embedded in `backend/app/prompts/vocabulary.py` and imported by every
prompt that proposes structure, so this document and the prompts cannot drift.
**Applies to:** the planner prompt, the syllabus generator, every human author, and
every future technology
**Related:** [ADR-0011](../decisions/0011-content-v2-domain-hierarchy.md) (why the
hierarchy exists), [v2-curriculum-taxonomy-brief](../plans/v2-curriculum-taxonomy-brief.md)
(what goes in each domain)

---

## Why this document exists

The planner prompt already said *"a Learning Path is a course, not a concept"* and
*"broad enough to justify roughly 10-20 lessons"*. It was still violated — by the AI **and
by a human expert**, in the same way, on the same day:

```
Fundamentals    → Introduction to Programming & Python     (human-authored)
Fundamentals    → Introduction to Python                   (human-authored)
Web Development → Introduction to Flask                    (planner-authored)
```

All three are lesson-sized titles occupying a Learning Path slot. A rule that both a
domain expert and a large model break is not a compliance problem — the definition was
never precise enough to apply.

The specific gap: the old rule forbade **concepts** (Variables, Loops, Pointers).
"Introduction to Flask" is not a concept, so it passed — it is course-*shaped* but
lesson-*sized*. Prohibiting one failure mode does not define the thing.

---

## The six levels

```
Technology        Python
└── Domain        Fundamentals
    └── Learning Path   Python Basics
        └── Lesson      Variables and Data Types
            └── Section main_explanation · practical_explanation · key_principles · summary
                └── Exercise   ×10
```

### 1. Technology — the product identity

What a learner enrols in for years. The thing they follow, bookmark and return to.
Everything long-lived attaches here: progress, projects, knowledge feed, versions.

**Good:** `Python` · `React` · `AWS`
**Not:** `Programming`, `Cloud`, `Frontend` — those are discovery categories, not
learning objects. See the taxonomy brief §1.

### 2. Domain — a knowledge area

A branch of the subject an expert would recognise. Answers **"what part of this subject
is this?"** — never "how hard is it?".

**Good:** `Fundamentals` · `Web Development` · `Data & Analysis`
**Not:** `Basics` / `Intermediate` / `Advanced` — that is difficulty, already carried by
`Framework.learning_level` and `ContentItem.level`.

A domain is a **branch or a leaf, never both** (D9): it holds sub-domains or learning
paths, not both.

### 3. Learning Path — a coherent capability

> **A Learning Path represents a coherent learning capability, and usually contains
> 5–15 lessons.**
>
> **A Learning Path should represent something a learner would reasonably expect to
> complete over several study sessions, not in a single sitting.**

After finishing one, a learner can *do something they could not do before*. It is a
course or module, not a topic and not a chapter title.

**Every Learning Path belongs to exactly one Domain. No exceptions.** The schema enforces
it (`Framework.domain_id`), but it is stated here as pedagogy: a capability that would
sit naturally in two domains is a sign the domains are wrong, or that the path is really
two paths.

**Good:** `Python Basics` · `Functions and Modular Programming` · `Flask Web Development` ·
`Data Analysis with Pandas` · `Testing with pytest`

**Bad:** `Introduction to Python` · `Variables` · `Introduction to Flask` · `Program Flow`

`Program Flow` is the instructive one: it *sounds* like a path and is not. See the
decisions table — it is a competency cluster inside `Python Basics`, and it fails the
capability test.

Stored as `Framework` in the schema — a legacy name from V1. **The UI says "Learning
Path"; the table says `frameworks`.** Do not let the table name suggest that a Learning
Path is a software framework: **Flask is the primary subject of the Learning Path, not the
Learning Path itself.** The same pattern holds for every library and framework that
follows — `FastAPI Web APIs`, `Django Web Applications`, `Data Analysis with Pandas`.

### 4. Lesson — one sitting

One focused unit a learner completes in one go. Always has four sections and ten
exercises.

**Good:** `Variables and Data Types` · `Writing Your First Function` ·
`Handling Errors with try/except`
**Bad:** `Python Basics` (that is a path) · `Everything About Functions` (too broad)

### 5. Section — a lesson's four parts

Fixed and non-negotiable: `main_explanation`, `practical_explanation`, `key_principles`,
`summary`. Not an authoring choice — the generator produces exactly these four.

### 6. Exercise — a check

Ten per lesson, `mcq` only for new content. Each carries a `slot_key` which is its
business identity (ADR-0010).

---

## The tests

Apply these before creating anything. They are checkable, unlike "is this big enough?".

**Test 1 — the five-lesson test (Learning Path).**
Can you name **five distinct lessons** inside it, without any of them repeating the
path's own title? If not, it is a lesson, not a path.

- `Python Basics` → What is Programming, Installing Python, Your First Program, Syntax
  and Style, Variables. ✅ passes
- `Introduction to Python` → …the introduction. ❌ fails, it *is* one lesson

**Test 2 — the "Introduction to X" rule.**
A title beginning **"Introduction to…"** is almost always a lesson. An introduction is
one sitting. If the subject genuinely needs a whole path, name the capability instead:

| Instead of | Write |
|---|---|
| Introduction to Flask | Flask Web Development |
| Introduction to Python | Python Basics |
| Introduction to Testing | Testing with pytest |

**Test 3 — the capability test.**
Finish the sentence: *"After this path, a learner can ______."* If the blank can only be
filled with "…understand what X is", it is a lesson.

**Test 4 — the difficulty test (Domain).**
If a domain's name is a difficulty band, the taxonomy is wrong. See the taxonomy brief §4b.

**Test 5 — the independence test.**
Would a learner bookmark this on its own, and expect it to stand alone?

- `Python Basics` ✅ · `Functions and Modular Programming` ✅
- `Introduction to Python` ❌ — it reads as the *first lesson of* something else

This is the test that catches titles which pass the others on a technicality: a path has
to be a destination, not an entry point to a different destination.

---

## Decisions (settled 2026-07-22)

| Question | Decision |
|---|---|
| 5–15 or 10–20 lessons per path? | **5–15.** 10–20 forced artificial padding: a well-designed `Flask Web Development` is ~8 lessons (basics, routing, templates, forms, database, auth, APIs, deployment). Demanding 20 would inflate it. |
| Is `Program Flow` a Learning Path? | **No — it is a lesson cluster inside `Python Basics`.** It fails the capability test: *"after Program Flow a learner can…"* has no strong answer, while *"after Python Basics…"* does. It is a competency cluster, not a capability. |
| Can a path sit in more than one domain? | **No. Exactly one, no exceptions.** Stated in §3. |
| Is there a minimum lesson count? | **No numeric minimum.** A path that naturally yields only three lessons has failed the five-lesson and capability tests, and is probably not a path — a quality rule, not an arithmetic one. |

## Consequences

- The planner prompt replaces its "not a concept" prohibition with these positive tests,
  including the "Introduction to…" rule which is what actually caught the real failures.
- The syllabus generator inherits the same vocabulary, so paths and lessons stop
  overlapping.
- Human authors and the AI are finally held to one definition — the current data shows
  they were not.
