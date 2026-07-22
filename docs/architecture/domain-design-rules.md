# What makes a good Domain? — domain design rules

**Status:** DRAFT — template, the capability rule and two worked domains approved
2026-07-22; four Python domains still need filling in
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

> ## 🧭 A domain is split by **capability** — never by tool, topic or difficulty.
>
> ## A learner should never need to complete **two Learning Paths to gain one capability**.

The second line is what makes the first operational. The first says *how to divide*; the
second gives the test for when a division is wrong.

Ask of any proposed split: *do these two paths grant different capabilities?* If both
lead to the same sentence in "a learner can ___", they are one path with more lessons.

```
WRONG                              RIGHT
Testing & Quality                  Testing & Quality
├── Unit Testing with unittest     └── Software Testing with Python
└── Testing with pytest                ├── Why testing
                                       ├── unittest
two paths, one capability              ├── pytest
                                       ├── Fixtures · Mocking · Coverage
```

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

## Decisions (2026-07-22)

**`Typical learning paths` is a REVIEW HEURISTIC, not a generation target.** It stays out
of the planner prompt for now. Telling the planner "Fundamentals = 7–10" makes it chase
the number and manufacture paths to hit it — the identical failure mode to the old
"10–20 lessons" guidance, which produced padding until it was corrected. The sequence is:

```
observe  ->  measure  ->  rule          not          guess  ->  hardcode
```

If several planning runs keep landing at 3 paths for Fundamentals, *then* the range earns
its way into the prompt, with evidence behind it.

**`Object-Oriented Programming` belongs in Fundamentals.** OOP is a *language
capability*, not an ecosystem. Web Development, Data & Analysis, AI and Automation are
ecosystems — places Python gets applied. OOP is something every Python developer needs
regardless of which ecosystem they end up in, which is precisely the Fundamentals exit
criterion.

That generalises: **a domain is an ecosystem or a body of universal knowledge; it is
never a language feature.**

## Still open

1. The four undefined Python domains — Web Development, Data & Analysis, Automation,
   AI & Machine Learning. Same five-field template. **Nothing is regenerated until all
   six are defined.**
