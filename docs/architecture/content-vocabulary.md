# What is a Learning Path? — the content vocabulary

**Status:** DRAFT for review — definitions from the 2026-07-22 design discussion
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

After finishing one, a learner can *do something they could not do before*. It is a
course or module, not a topic and not a chapter title.

**Good:** `Python Basics` · `Program Flow` · `Functions and Modular Programming` ·
`Flask Web Development` · `Data Analysis with Pandas`

**Bad:** `Introduction to Python` · `Variables` · `Introduction to Flask`

Stored as `Framework` in the schema — a legacy name from V1. **The UI says "Learning
Path"; the table says `frameworks`.** Do not let the table name suggest that a Learning
Path is a software framework: `Flask Web Development` is a Learning Path, and Flask is
merely its subject.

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

---

## Open questions — these need a decision, they are not settled here

1. **5–15 or 10–20 lessons per path?** The existing prompts say 10–20; the definition
   above says 5–15. They disagree, and the generator currently targets the former.
2. **Is `Program Flow` a path or a lesson inside `Python Basics`?** It passes Test 1
   narrowly (conditionals, loops, break/continue, comprehensions, iteration protocol).
   The answer sets the granularity for every technology that follows.
3. **Does a path always sit in exactly one domain?** Assumed yes throughout, and the
   schema enforces it — worth stating explicitly as pedagogy, not just as a constraint.
4. **Minimum viable path size.** Is a 3-lesson path ever legitimate, or should it be
   merged? Currently nothing enforces a floor.

---

## Consequences once approved

- The planner prompt replaces its "not a concept" prohibition with these positive tests,
  including the "Introduction to…" rule which is what actually caught the real failures.
- The syllabus generator inherits the same vocabulary, so paths and lessons stop
  overlapping.
- Human authors and the AI are finally held to one definition — the current data shows
  they were not.
