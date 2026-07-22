# What makes a good Domain? — domain design rules

**Status:** DRAFT — template and two worked domains agreed 2026-07-22; four Python
domains still need filling in
**Depends on:** [content-vocabulary.md](content-vocabulary.md) — that document defines
*what* each level is; this one defines *how much* belongs in one
**Related:** [taxonomy brief](../plans/v2-curriculum-taxonomy-brief.md) (which domains
exist), [ADR-0011](../decisions/0011-content-v2-domain-hierarchy.md)

---

## Why this document exists

The vocabulary document settled *"what is a Learning Path?"* and the planner immediately
stopped producing lesson-sized titles. But it left the next question untouched:

> **How deep, and at what granularity, should a domain be broken up?**

Nothing currently distinguishes a domain holding 2 paths from one holding 12. Both are
"valid". Neither is necessarily *right*. The planner's current output is valid under the
vocabulary and still not obviously what a Python expert would design:

```
Fundamentals        Python Basics · Functions and Modular Programming · OOP
Testing & Quality   Unit Testing with unittest · Testing with pytest
```

The bar has moved. It is no longer *"did it produce valid Learning Paths?"* — that is the
minimum. It is now:

> **"Would a Python expert naturally organise Python this way?"**

---

## The template

Every domain must answer these five before any path is created inside it.

| Field | What it answers |
|---|---|
| **Purpose** | What this domain teaches, in one sentence |
| **Exit criteria** | What a learner can do once the whole domain is complete |
| **Expected capabilities** | The concrete abilities gained, as a list |
| **Typical learning paths** | A range, not a number — the balance signal |
| **Common mistakes** | The specific ways this domain gets mis-designed |

`Typical learning paths` is the field that does the real work. It is what makes a
2-path `Fundamentals` visibly wrong rather than merely small.

---

## Worked domains — Python

### Fundamentals

- **Purpose** — teach universal Python knowledge: what every Python developer needs
  regardless of which ecosystem they end up in.
- **Exit criteria** — the learner can comfortably build small Python applications
  without any external framework.
- **Expected capabilities**
  - Write Python programs
  - Read official documentation
  - Debug simple issues
  - Use the standard library
- **Typical learning paths** — **7–10**
- **Common mistakes**
  - Splitting by difficulty (`Basic Python`, `Advanced Python`) instead of by capability
  - Treating one concept as a path (`Variables`, `Program Flow`)
  - Stopping at 3 paths, which cannot cover the exit criteria above

### Testing & Quality

- **Purpose** — teach confidence in code.
- **Exit criteria** — the learner can write automated tests for a Python project.
- **Expected capabilities**
  - Write and run automated tests
  - Choose appropriate test boundaries
  - Use fixtures and mocking
  - Read a coverage report
- **Typical learning paths** — **2–4**
- **Common mistakes**
  - **Splitting by tool.** `Unit Testing with unittest` + `Testing with pytest` are two
    paths for one capability. The learner capability is *"I can test Python
    applications"*, not *"I know unittest"*. Correct shape:

    ```
    Testing & Quality
    └── Software Testing with Python
        ├── Why testing
        ├── unittest
        ├── pytest
        ├── Fixtures
        ├── Mocking
        └── Coverage
    ```

### Web Development · Data & Analysis · Automation · AI & Machine Learning

**Not yet defined.** These need the same five fields, and they are pedagogy decisions.
Deliberately left blank rather than guessed — a wrong `Typical learning paths` range
would steer the planner harder than no range at all, because the planner treats these as
targets.

---

## The rule this produces

**A domain is split by capability, never by tool, topic or difficulty.**

Ask of any proposed split: *do these two paths grant different capabilities?* If both
lead to the same sentence in "a learner can ___", they are one path with more lessons.

| Split by | Verdict |
|---|---|
| Capability | ✅ correct |
| Tool (`unittest` vs `pytest`) | ❌ one capability, one path |
| Topic (`Variables`, `Loops`) | ❌ lessons, not paths |
| Difficulty (`Basic`, `Advanced`) | ❌ wrong axis entirely |

---

## How to improve the planner from here

**Change one thing at a time.** Generate, review, identify the single largest issue, fix
that, regenerate. Changing fifteen things at once makes it impossible to attribute a
quality improvement to any of them — and the planner is now good enough that the
remaining problems are subtle.

The current largest issue, on the evidence above: **path count per domain**. Everything
the planner produces is individually valid; the balance is not yet right.

---

## Open — needs a decision

1. The four undefined Python domains above.
2. **Does `Typical learning paths` go into the prompt, or stay a review yardstick?**
   Putting it in makes the planner aim at it; that is powerful and also a way to force
   padding, which is exactly what the 10–20 lessons rule did before it was corrected.
3. **Is `Object-Oriented Programming` a Fundamentals path, or its own domain?** At 7–10
   paths, Fundamentals has room for it — but the question recurs for every language.
