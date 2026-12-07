# ADR 0031 — The Dashboard / Learning Journey separation

**Status:** Accepted (owner-designed, 2026-08-07)
**Related:** ADR 0025 (Mission Composer), ADR 0030 (Plan Projection), the One Question
Rule, the redesign brief (`docs/plans/ljx-redesign-brief-learning-journey.md`).

## The invariant — one sentence each

> **Dashboard answers: "What deserves my attention today?"**
> **Learning Journey answers: "Where am I becoming better?"**

Every designer and developer decision starts from these two sentences.

## The split

| | Dashboard | Learning Journey |
|---|---|---|
| Question | What deserves my attention **today**? | Where am I **becoming better**? |
| Nature | Decision screen | Learning screen |
| Tempo | Dynamic — changes daily | Persistent — evolves slowly |
| Role | Session start | Learning progression |
| Holds | Today's Mission · Lucy's briefing · reviews due · resume · achievements | Position · journey visualization · milestones · history · projection · rhythm |

## Rules

1. **Routing test.** Every future feature is classified before it is built: if it
   answers *"aaj kya karna hai?"* it belongs to the Dashboard; if it answers *"main
   kahan hoon / aage kya?"* it belongs to the Learning Journey. Same data, different
   questions.
2. **The Dashboard never renders the full roadmap.**
3. **The Learning Journey never duplicates Today's Mission.** It may offer one entry
   point ("Go to today's session") — a doorway, not a copy.
4. **Lucy's voice splits by page.** Dashboard-Lucy briefs the day ("Aaj 22 minute ka
   session hai"). Journey-Lucy narrates position ("You're currently in API
   Fundamentals"). One Lucy, two registers — never mixed on one screen.
5. **The learner never sees backend nouns.** Mission, Plan, Projection, Calendar,
   Roadmap, "Week N" are system vocabulary. The learner sees today, their place, their
   path, their history.

## Why

Both pages consume the same authorities (Journey Authority, Mentor OS, Mission
Composer, Plan Projection). Without this invariant they drift toward rendering the same
information twice, and the product collapses into two overlapping dashboards — the exact
failure the 2026-08-07 redesign review caught. The separation is what lets one
architecture serve two distinct human moments: *deciding* and *becoming*.

## Consequences

- A feature request that answers both questions is split, not duplicated.
- Review checklists for either page cite the sentence pair; a PR that moves a surface
  across the boundary needs this ADR amended first.
- The redesign (Direction D, "The Journey") builds on this: its hero states position,
  never the day's briefing.

## Amendment 1 (owner, 2026-08-07) — the final IA, and "Your Plan" retired

**The defining sentence (add to every design review):**

> **A learner should never leave the Journey page feeling that they viewed a
> curriculum. They should leave feeling that they advanced through one.**

**Final IA — three screens, never overlapping:**

| Screen | Voice | Holds |
|---|---|---|
| **Dashboard** | "Good evening. Today's focus. Continue learning." | The decision moment |
| **Journey** | "Your journey → current chapter → today's step → the road ahead" | The story of becoming |
| **Library** (learn/roadmap-of-everything) | "Everything available." | The catalogue |

**"Your Plan" is retired as a surface.** The v5 prototype dissolved it: the page IS the
plan — the chapter shows today's steps as part of the story. The Plan Projection engine
(ADR 0030) is unchanged; only the standalone UI section and its name go.

**Rule 3 refined (was: "Journey never duplicates Today's Mission").** The chapter MAY
show today's steps — they are the story's present tense — but as narrative lines, not
an action list: the page keeps exactly ONE call to action ("Continue →"). Per-item
CTAs, skip buttons and mission chrome belong to the Dashboard's decision surface.

---

## Amendment 2 — the Journey is a narrative surface, not a curriculum browser

**Status: accepted 2026-08-08. Written after v1 shipped the exact thing this ADR already
forbade.**

### What happened

v1 rendered the whole track above the hero:

```
Getting Started with FastAPI   0/6
Modules and Packages           0/7
Best Practices                 0/8
Python Basics                  1/9
Control Structures             0/10
Object-Oriented Programming    0/12
        ↓  (hero, somewhere below the fold)
```

Owner's reading: *"Ye Journey nahi rahi. Ye Roadmap ban gayi hai."* The page stopped
answering *"where am I becoming better?"* and started answering *"here is your syllabus."*

**This ADR already contained the law it broke** — *"a learner should never leave feeling
they viewed a curriculum"* — so **restating the philosophy is not the fix.** The
philosophy was never missing. It was unenforceable. Amendment 2 exists to make it fail a
test instead of failing a review.

### Root cause

Two defects in `journey-story.tsx`, and the second is the interesting one:

1. **Asymmetric curation.** The future was capped (`future.slice(0, 3)`); the past was
   not (`past.map(...)`). Curation was applied to one half of the spine and forgotten on
   the other.
2. **Section membership is positional, not earned.** `past = stops.slice(0, idx)` puts
   every stop that *sorts* before the chapter into the settled past — including ones the
   learner never opened. v1 fixed the **tick** to be earned and left the **classification**
   positional, so an untouched path rendered as history reading `0 of 6`.

The deeper cause: `journey_paths()` returns the whole track, and the component rendered
what it was given. **Backend data is not UI.** A projection endpoint answers "what
exists"; the surface decides what deserves the learner's eye. A component that renders
its payload one-to-one has no editorial layer, and every backend addition silently
becomes UI.

### The curation law (v2, binding)

The Journey shows **the learner's neighbourhood, not the catalogue.**

| Region | Contents | Cap |
|---|---|---|
| Past | **completed** stops only, most recent first | 2 |
| Chapter | the current stop, with identity + today's steps + the single CTA | 1 |
| Future | the next stops, in order | 3 |
| Ending | "The journey continues…" | always |

Rules that follow from it, each stated so it can be checked:

- **CL-1 — Past means finished.** A stop is past **iff** it is completed. An unstarted
  stop that sorts before the chapter belongs to the future, never to history. The page may
  never present unearned work as the learner's own past.
- **CL-2 — The chapter is visible without scrolling.** The current hero must be within
  the first viewport at 1440 **and** 375. Making the learner hunt for their present is the
  failure this amendment names.
- **CL-3 — No counts in the narrative.** `0 of 6` is LMS language and is emotionally
  dead; identity lines exist precisely to replace it. Progress counts live on
  Dashboard/Progress (single-home IA, rule A2). The chapter may show today's steps as
  prose.
- **CL-4 — Collapse, never enumerate.** Everything beyond the caps is not rendered
  shorter — it is **not rendered**. The catalogue already has a home: the Library.
- **CL-6 — A chapter always exists.** A Journey rendering only past, or only future,
  is an **invalid** state, not an empty one — `Past/Past/Past/Future` means the learner
  model is wrong, and silently rendering nothing turns a broken model into what looks
  like an empty page. Fail fast and loudly.
- **CL-5 — The spine is straight.** The curve was a symptom; stretching it across 20 stops
  made it obvious. Straight spine, ruled by the owner as Designer (2026-08-07),
  now folded in as v2 work rather than a deferred backlog item.

### Enforcement — the part that actually prevents recurrence

The e2e spec pins the law, not the pixels: at most 2 past + 1 chapter + 3 future stops;
zero `\d+ of \d+` strings anywhere on the page; the chapter heading inside the first
viewport at both widths; exactly one CTA. A future change that re-widens the page fails
the build instead of reaching the owner's screen.

### The principle this generalizes to (owner, 2026-08-08)

> **Every learner-facing surface owns its editorial model.**

One backend, four surfaces, four different answers — and none of them is the payload:

| Backend | 27 paths · 193 lessons · 480 exercises |
|---|---|
| **Journey** | 2 completed · 1 current · 3 next · "the journey continues…" |
| **Dashboard** | today's mission |
| **Progress** | mastery graph |
| **Library** | everything available |

A surface that renders its payload one-to-one has no editorial layer, so every backend
addition silently becomes UI — which is precisely how this page grew into a curriculum
browser without anyone deciding it should. The cap belongs in the **component**, and it is
asserted in a **test**. *"The backend returned N, so we showed N"* is not a design.

This is the companion to "one authority, many consumers": that rule stops a second
component **deriving** the same truth; this one stops a consumer **dumping** it.

### v2 scope

**P0 — Journey ≠ Roadmap:** current hero first · collapse distant history · collapse
distant future · past means completed.
**P1:** straight spine · stronger hero↔rail connection · remove counts · identity over
syllabus.

Out of scope: everything else. This is a correction, not a redesign — the v1 design
(one spine, past above, chapter on the line, future flowing out, one CTA) was approved and
stands.

---

## Amendment 3 — the IA divided responsibility, not workflow (owner, 2026-08-08)

**Status: accepted. ⚠️ SEQUENCE SUPERSEDED SAME DAY — see Amendment 4. v3 is built
FIRST, before Lucy Presence.**

### The correction to this ADR

> *"ADR yahan galat nahi, **incomplete** hai. ADR ne responsibility divide ki, lekin
> **user workflow divide nahi kiya.** Ye dono alag cheezein hain."*

This ADR gave each surface a clean responsibility (decision moment / story of becoming /
catalogue) and that division still holds internally. What it never checked is that a
learner does not hold three mental models. When someone clicks **Your Journey** they
expect one thing:

> *Main kahan hoon · kitna baaki hai · aaj kya karna hai · aage kya aayega · pichhle
> lessons kya the · kisi bhi chapter par jump kar sakta hoon?*

Splitting that across Journey, Library and Progress is correct engineering and wrong
product. A responsibility split is not automatically a **workflow** split, and this ADR
assumed it was.

### Journey v3 — Hero + Explorer on one page

**Not polish. A new product surface**, deliberately scheduled after Lucy rather than
competing with it, so it gets real discovery time.

| Fold | Contents |
|---|---|
| **1 — Hero** | Unchanged from v2: who you are becoming · today · one `Continue`. Approved, do not redesign. |
| **2 — Full Journey** | The complete graph: expand/collapse per path, lesson-level deep links, milestones, per-path progress bars, calendar navigation, restrained motion. |

### Rulings that come with it

- **R1 — URL: `/roadmap` → `/journey` (Option A).** The nav says "Your Journey", the URL
  says `/roadmap`. Everyone opening it — including this project's own sessions — expects
  both, which is a standing cause of the drift. One page, both folds. Option B (a separate
  "Roadmap" nav item) was rejected: it splits navigation.
- **R2 — The calendar lives on this surface, NOT on Progress.** *"Calendar **time
  navigation** hai. Progress **performance** hai."* Note this reverses the LJX Phase D
  ruling that the calendar is an evidence viewer, not an action surface — deliberately.
  `domains/learning/components/learning-calendar.tsx` still exists (currently imported by the roadmap page
  but never rendered — a dead import to clean up), so v3 does not start from scratch.
- **R3 — Progress numbers: none in the hero, bars in the explorer.** A per-path bar is
  **navigation metadata**, not motivation, so it does not violate single-home IA (rule A2)
  the way a hero percentage would. A2 stands; the hero stays free of counts (CL-3).
- **R4 — CL-1..CL-7 continue to govern FOLD 1 only.** The explorer is allowed to be
  exhaustive — that is its job. The caps exist so the *story* stays a story; applying them
  to a catalogue would be a misreading. Any v3 work states which fold a change belongs to
  before touching code.

### Sequence (owner) — SUPERSEDED, kept for the record

1. Fix the current Journey visual regressions → 2. Lucy Presence → 3. Journey v3.

*"Journey page Lucy ka stage hai, lekin Lucy product ka differentiator hai."*

**Replaced hours later by Amendment 4.** Recorded rather than deleted: the reasoning was
sound and may return once the Journey is genuinely finished.

---

## Amendment 4 — finish the Journey first (owner, 2026-08-08)

**Journey v3 is built BEFORE Lucy Presence.** The owner replaced their own sequencing
explicitly, and the reason is the useful part:

> *"Iska matlab **Journey complete nahi hui hai, sirf merge hui hai.**"*

Fifteen-plus review rounds each surfaced a different break — overlap, a bent rail, a
syllabus, a collapse, a missing explorer, dot misalignment, broken hierarchy. A feature
that needs a new review round per screenshot is not finished; it is being merged in
pieces. So the Journey does not hand over to Lucy until a **Definition of Done** passes.

### Definition of Done — all of it, or the Journey is not complete

| | Requirement |
|---|---|
| **A Hero** | no overlap · spacing · typography hierarchy · always above the fold · one CTA |
| **B Explorer** | start→end visible · expand/collapse · completed / current / locked nodes · milestones · lesson counts · click opens the lesson. **Two or three future items is not an explorer.** |
| **C Calendar** | revived as **navigation**, not decoration: a date opens that day's lesson and moves the explorer to the matching node |
| **D Motion** | expand/collapse · smooth scroll · current-node pulse · progress fill · line growth · hover. Subtle, never flashy |
| **E Navigation** | URL and page purpose agree. No mixed terminology |
| **F Visual QA** | desktop · laptop · tablet · mobile · ultrawide |
| **G Product QA** | the learner answers ALL of these without leaving the page: where am I · what have I completed · what's next · how long remains · what happens tomorrow · can I jump to another chapter · can I inspect a milestone |

**Any "no" in G means the Journey is not complete.** Then, and only then:
`Journey → Freeze → Lucy Presence`.

### Working mode for this phase (owner instruction)

> *"Discussion ke liye mat rukna. Agar implementation ke dauran koi UX ya engineering
> decision lena pade, to existing ADRs aur approved philosophy ke hisaab se **khud decision
> lo**. Sirf tab rukna jab **do equally valid product directions** hon jinmein owner ka
> product decision zaroori ho."*

So: decide from the ADRs, close bugs, polish and integration gaps end-to-end, and report
once — **"Journey complete"** — not every two hours. Escalate only a genuine fork.

**No Lucy, Mentor OS, Dashboard or other feature code in this phase.**
