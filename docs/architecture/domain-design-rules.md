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
- **Typical learning paths** — **8–10**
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
- **Typical learning paths** — **2–3**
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

### Web Development

- **Purpose** — teach learners to build modern web applications and APIs using Python.
- **Exit criteria** — the learner can design, build, secure and deploy production-ready
  web applications and REST APIs.
- **Expected capabilities**
  - Build server-side web applications
  - Design REST APIs
  - Work with databases and ORMs
  - Authentication & authorization
  - File uploads
  - Background jobs
  - Deployment basics
- **Typical learning paths** — **4–6**
- **Common mistakes**
  - **Splitting by framework** — ❌ `Flask`, ❌ `Django`, ❌ `FastAPI`. Frameworks are
    lessons and examples, never paths. Correct shape:

    ```
    Web Development
    ├── Python Web Fundamentals
    ├── REST API Development
    ├── Authentication & Security
    ├── Database Integration
    └── Deployment
    ```

### Data & Analysis

- **Purpose** — teach learners how to collect, process, analyse and visualise data using
  Python.
- **Exit criteria** — the learner can solve real-world data analysis problems using
  Python.
- **Expected capabilities**
  - Data loading · cleaning · transformation
  - Analysis
  - Visualisation
  - Reporting
- **Typical learning paths** — **3–5**
- **Common mistakes**
  - **Splitting by library** — ❌ `Pandas`, ❌ `NumPy`, ❌ `Matplotlib`. Libraries are
    implementation details. Correct shape:

    ```
    Data & Analysis
    ├── Working with Data
    ├── Data Cleaning
    ├── Data Analysis
    ├── Visualization
    └── Reporting
    ```

### Automation

- **Purpose** — teach learners to automate repetitive work and integrate Python with
  operating systems, files and external services.
- **Exit criteria** — the learner can automate real-world workflows.
- **Expected capabilities**
  - File automation · Excel automation · email automation
  - Web scraping
  - Scheduling
  - API integration
  - CLI tools
- **Typical learning paths** — **3–5**
- **Common mistakes**
  - **Splitting by target** — ❌ `Excel Automation`, ❌ `Gmail Automation`,
    ❌ `Selenium Automation`. Correct shape:

    ```
    Automation
    ├── File Automation
    ├── System Automation
    ├── Web Automation
    ├── API Automation
    └── Command Line Tools
    ```

### AI & Machine Learning

- **Purpose** — teach learners to build intelligent systems using modern machine learning
  and generative AI.
- **Exit criteria** — the learner can develop, evaluate and deploy practical AI solutions.
- **Expected capabilities**
  - Prepare datasets
  - Train and evaluate models
  - Build LLM applications
  - Prompt engineering · RAG
  - AI deployment
- **Typical learning paths** — **4–6**
- **Common mistakes**
  - **Splitting by framework** — ❌ `TensorFlow`, ❌ `PyTorch`, ❌ `LangChain`.
    Frameworks stay inside lessons. Correct shape:

    ```
    AI & Machine Learning
    ├── Machine Learning Fundamentals
    ├── Model Development
    ├── Generative AI
    ├── LLM Applications
    └── AI Deployment
    ```

---

## The rule this produces

> ## 🧭 A domain is split by **capability** — never by tool, topic or difficulty.
>
> ## A learner should never need to complete **two Learning Paths to gain one capability**.
>
> ## **Technology Independence Rule** — Learning Paths describe *enduring capabilities*, not today's implementation tools.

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

## The Technology Independence Rule

> **Learning Paths describe enduring capabilities, not today's implementation tools.**

If Flask died in five years, `Flask Web Development` dies with it. `REST API Development`
does not — its lessons simply change. The same holds for `TensorFlow` vs
`Model Development`, `pytest` vs `Software Testing with Python`.

This is the only rule that protects the curriculum from **time** rather than from bad
naming, and it applies to every technology — React, AWS, Docker, Kubernetes.

It also invalidated examples in an earlier draft of the vocabulary document, which had
listed `Flask Web Development`, `Data Analysis with Pandas` and `Testing with pytest` as
*good*. They fixed the size problem and introduced a worse one. Corrected there, and it
is now Test 6.

## All six Python domains are defined

Nothing further blocks regeneration. The next planner run is the first that can be judged
against a complete specification.
