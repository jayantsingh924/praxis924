# Architecture Principles (A1–A5)

**Status:** Foundational · owner-declared · **canonical home for these rules**
**Established:** 2026-08-05 → 2026-08-07, during the Dashboard and WS1 (Lesson Experience) arcs
**Applies to:** every surface — Dashboard, Lesson, Practice, Lucy, Roadmap, admin, and any
future client (mobile, notifications, email, widgets)

These five are not style preferences. Each one was ratified after a concrete defect that cost
real work, and each is stated so a violation is *checkable*, not a matter of taste.

`docs/DOGFOOD_BACKLOG.md` references them; it is not their home. A working list is where
principles go to be forgotten.

---

## A1 — One Authority, Many Consumers

> **Truth is derived in exactly one place. Every other surface renders it.**
> Never `Resume calculates X` **and** `Mentor Notes calculates X` **and** `Dashboard calculates X`.

**Why it exists.** Two components deriving the same truth is the single largest source of
"the app contradicts itself" bugs. It is also invisible in review: both derivations look
correct in isolation, and they only disagree in production, months later, on an edge case.

**How it is enforced in practice.**
- A consumer bug is fixed **in the consumer**, never by adding a rule to the Authority.
- Presentation layers over an authority are sanctioned (a composer over a plan); **rival
  derivers are not**.
- Before designing anything, name the authority and enumerate the consumers.

**Cases that produced it.** Journey Authority (sole "what next"); Dashboard renders and never
derives; `track_scope` (one definition of relevance). Then two live violations found while
applying it: Mentor Notes and the resume card would have disagreed about the current lesson,
and checkpoint membership was being derived independently by the lesson viewer *and* the
practice list — the second of which had been added, with a comment claiming the duplication
was deliberate, hours earlier.

---

## A2 — One Fact, One Home

> **Every learner fact has exactly one canonical home on screen.** No duplicate facts unless
> repetition serves a learning purpose.

| Information | Canonical home |
|---|---|
| lessons completed · streak · current lesson · XP · level | **Mentor Notes** |
| completion % · remaining lessons | **Progress** |
| chronological history | **Recent** |
| today's task | **Mission** |

**Why it exists.** A1's presentation-side twin: **A1 stops two components *deriving* the same
truth; A2 stops two components *displaying* it.** Duplicate facts read as either a bug or
padding, and they double the surface area of every future copy change.

**Check this table before building any new feature.** It is why "6 lessons remaining" was
removed from the Mentor Notes fact list even though the owner's own sketch included it — the
Progress card already owned that number.

---

## A3 — The canonical learner journey belongs to Journey Authority

> **Dashboard, Lesson, Practice and Lucy all CONSUME the journey. No screen invents a journey
> step.**

**Why it exists.** A journey step gated in the frontend is a step the Authority does not know
about — so every other surface disagrees with it, and the Authority becomes incomplete rather
than authoritative. In the owner's words when ruling R9: *"Agar Journey Authority ko hi nahi
pata ki learner ko next kya karna hai, to phir Authority incomplete hai."*

**Consequence, accepted deliberately.** Adding a journey step means **amending the act
vocabulary** — a contract change with a ruling behind it, not a code change. That is the cost,
and it is the point. See ADR 0021 Amendment 2 (`take_checkpoint`), where the closed vocabulary
was reopened once, on an explicit owner ruling.

---

## A4 — Design tokens express meaning, not appearance

> **A token names a role. `Lucy md` means "accompanying presence" — not `96px`.**

**Why it exists.** If `md` becomes 92px globally tomorrow, nothing breaks. But a surface that
writes `size={88}` has opted out of the system: the next screen invents its own value, and the
vocabulary that made the design coherent quietly stops meaning anything.

**How it changed a decision.** The lesson's Lucy card was too heavy, and the obvious fix was to
shrink her. A4 made the real question visible — the problem was **density, not scale** — so the
card lost padding and prose while her semantic role stayed `md`. Without A4 the raw `88` would
have survived and the Presence Constitution would have eroded one screen at a time.

---

## A5 — Content Integrity First

> **What a lesson says is what the learner sees.** No screen may silently drop, cut short,
> repeat or reorder lesson content. Styling may change how content looks, never what it says.

**Why it exists.** On 2026-12-30 we found that the Remember page turned its text into cards
with a line pattern and threw away every line that did not fit. 112 of 163 lessons lost text, and
43 of them lost code. Nothing failed and nothing looked broken, so nobody could notice.

**How it is enforced in practice.**
- Lesson text is rendered **once, whole**, by the Markdown renderer. A special look is a style on
  what was rendered; never pull lesson text apart and rebuild it from the pieces.
- Folding is allowed only when the page says that something is folded and one press opens it.
- `frontend/e2e/lesson-content-integrity.spec.ts` compares every published lesson with its
  source, letter by letter, and is part of `make verify`.

---

## Related canonical rules

These are lesson-flow contracts rather than architecture principles, but they are ruled and
frozen alongside the above:

- **R8** — *The learner declares that they have finished reading. The platform determines
  whether the lesson has been completed.* Reading is self-declared (scroll ≠ reading);
  understanding is evidenced.
- **R9** — The checkpoint is **mandatory to attempt**, never to pass. The quiz remains the
  evidence gate. Membership is defined by Lesson State Service and consumed everywhere else.

## The process that produced them

Recorded because it mattered more than any single fix — in one workstream it closed three items
by verification alone and moved a fourth to a different layer entirely:

> **1. Observe as a learner → 2. Verify the implementation → 3. Find the layer the problem
> actually lives in → 4. Change the smallest correct thing → 5. Measure → 6. Ship → 7. Freeze.**

A backlog item describes a **symptom someone experienced**, never a diagnosis.
