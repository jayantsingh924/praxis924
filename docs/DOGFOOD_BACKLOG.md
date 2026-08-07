# Dogfooding backlog

**This file is the single source of truth for UX observations collected during real usage.
Chat history is not.** The conversation that produced these items is too long to be a
reliable record, and a requirement that lives only in a transcript is a requirement that
gets lost.

## The rule (owner, 2026-08-07)

> Every dogfooding observation must be added to this file. **Before starting any work, read
> this file. After completing work, mark the item Done with the commit hash.** Never rely on
> chat history as the source of truth.

## Core product principle (owner, 2026-08-07)

> **The learner should never have to tell the system what the system can already infer.**

If Mentor OS has enough evidence, it decides. This is the lens for every item below, and it
is why several of them are product decisions rather than polish:

| Instead of | Do this |
|---|---|
| "Finish Reading" button | detect lesson completion from evidence |
| learner manually confirms progress | quiz and challenge prove mastery |
| Lucy forgets where the learner came from | Lucy always preserves learning context |
| bookmarks live only inside a lesson | saved content is available globally |

The owner's framing of the underlying problem: *"The biggest issue isn't UI. It's **flow
continuity**."* Review the journey (Dashboard → Lesson → Lucy → Quiz → Challenge → Dashboard),
do not fix screens independently.

## Working agreement — TWO modes, do not mix them

**Mode A — dogfooding polish** (items D1–D4). The learner experience is approved and frozen:
apply observations, do not redesign. No layout, spacing, typography, card, Lucy, colour,
navigation or animation changes beyond what the item names. Reuse existing components.

**Mode B — beta UX arc** (items D5+, opened 2026-08-07 by the owner's real-learner mobile
review). These are explicitly *"product/UX review items, not cosmetic polish"* — several
require changing flows, and some require an ADR or an owner ruling before any code. **Mode B
does not license redesign-at-will:** an item is in scope only when it is picked up by name.

Each item carries the observation (what was noticed while actually using the product), not a
solution. The solution is decided when the item is picked up.

## Status key

`[ ]` open · `[~]` in progress · `[x]` done (commit hash required) · `[-]` dropped (say why)

---

## Open

- [ ] **D4 — The lesson header has awkward vertical rhythm; the top of the page feels empty.**
  ⭐ **NEXT TASK** (owner, 2026-08-07). *"The next dogfooding task is no longer the rail. It is
  the lesson content/header spacing and reading rhythm."*
  *Observation:* the stack before the article starts —
  `progress line → Back → toolbar → badges → TITLE` — reads as five separate bands, and the
  spacing between them is uneven. The page's top portion feels empty as a result.
  *Constraint:* this is the same dogfooding mode — spacing and rhythm only, no redesign of
  the toolbar, no removing controls, no new components. Measure before and after.
  *Explicitly NOT part of this:* the chapter rail. [[D1]] is closed.
  *Note:* the beta review below independently reported "large empty space at top" of the
  lesson page. Same observation — it stays D4, do not open a duplicate.

- [ ] **D2 — The right rail should become a learning companion rail, not just chapters.**
  *Observation (owner, 2026-08-07):* with chapters on the right, the left side of a wide
  screen now feels empty. A rail holding only a chapter list does not justify that space.
  *Direction (NOT approved for build — recorded so it is not lost):* Chapters → Lesson
  progress → Notes → Resources, stacked in the one rail.
  *Explicitly deferred by the owner:* "**Lekin abhi nahi.**" The current goal is to polish
  the existing learner page, not to grow it. Do not start this without a fresh instruction.

- [ ] **D3 — Header actions and the chapter rail compete for attention.**
  *Observation (owner, 2026-08-07):* the toolbar row (❤ · 🔖 · Lucy · Notes · Share ·
  Fullscreen) and the right rail are two separate command surfaces on the same screen.
  *Direction (NOT approved for build):* fold Lucy and the lesson actions into the right
  rail's ecosystem, so there is one companion surface instead of two.
  *Explicitly deferred by the owner:* "**Lekin abhi nahi.**" Depends on [[D2]] landing
  first — the rail has to be a companion rail before actions can live in it.

---

# Beta UX review — real learner testing on mobile (owner, 2026-08-07)

Collected by the owner using the app *as a learner, not as a developer*. Grouped by surface.
Numbering is permanent; items are referenced from commit messages.

**⚠️ = collides with an existing frozen decision. Needs an owner ruling BEFORE code.**
Flagging these is not a refusal — a frozen contract is changed by a new ruling, never quietly
by a UX task.

## 1. Dashboard

- [ ] **D5 — Lucy's state is stale; she is still showing the onboarding message.**
  *Observation:* after completing three lessons Lucy said the same thing as on day one.
  *Direction:* Lucy evolves on evidence — lessons completed, streak, current topic, "building
  consistency". *"Lucy should never feel static."*
  *Note:* the Observation Engine already derives these registers; this is likely a
  consumption gap on the dashboard, not new derivation. Check before building anything.

- [ ] **D6 — Dashboard hierarchy is wrong; Lucy should be first.**
  *Observed order:* Where you left off → Today's Mission → Lucy → Mentor Notes → Progress →
  Recent Activity.
  *Wanted:* Lucy Hero → Today's Mission → Continue Learning → Progress → Recent Activity.
  *Consistent with* the Sprint 2 ruling "mentor above stats" — this extends it, not reverses it.

- [ ] **D7 — The "Where you left off" card is too large for what it does.**
  *Direction:* compact resume card. It should not own that much vertical space.

- [ ] **D8 — Mentor Notes is redundant next to Lucy's greeting.**
  *Direction:* consider merging greeting + notes into one intelligent card.
  *⚠️ Check first:* ADR 0026 defines these as distinct registers. Merging them may be a
  register change, not a layout change.

- [ ] **D9 — The Progress card shows numbers with no interpretation.**
  *Observation:* "3/9 · Level 3 · 800 XP" means nothing to a learner.
  *Wanted:* "One-third complete · 6 lessons remaining · building consistency."

## 2. Lucy chat

- [ ] **D10 — Lucy has no way back to where the learner came from.** ⭐ *owner: "Biggest issue."*
  *Observation:* Lucy opens from dashboard, lesson, quiz, review and mission — and once inside
  there is no return path. *Wanted:* "Return to Lesson / Quiz / Dashboard", preserving the
  originating context.

- [ ] **D11 — Lucy does not continue from the lesson the learner is in.**
  *Observation:* she already knows the lesson; opening chat should continue it, not ask
  generic questions.
  *Note:* `ChatSession.lesson_id` grounding and the LessonProgress inference already exist —
  verify whether this is a grounding bug or an opener-copy problem before designing anything.

- [ ] **D12 — The chat input and Send button heights do not match.** (The only pure polish
  item in this batch.)

- [ ] **D13 — Lucy should become multimodal (screenshots, pasted code, images, files).**
  *⚠️ Architectural:* `_chat` fails over across Groq → NVIDIA → Gemini → HF, and those four do
  **not** share an image API. Multimodal either breaks the failover chain or needs a declared
  capability-aware path. Needs a design decision, not an implementation ticket.

- [ ] **D14 — Lucy ends the conversation instead of continuing the learning.**
  *Observation:* saying "Thanks" ended it. *Wanted:* "Want one quick practice question?",
  "Ready to continue the lesson?", "Need another example?"

## 3. Lesson page

- [ ] **D15 — The Lucy card on the lesson page needs to be concise.**
  *Observation:* floating Lucy image + too much text + oversized card.

- [ ] **D16 — The Summary section reads like a second lesson.**
  *Wanted:* a quick revision, not a re-teach.
  *Note:* Summary is one of the four generated sections — this may be a generator-prompt
  change, which makes it a curriculum item, not a frontend one.

- [ ] **D17 — "Finish Reading" asks the learner to confirm what the system can infer.** ⭐
  *Observation:* *"What happens if I never press it?"* / *"I can simply lie."*
  *Wanted:* completion determined from evidence — reading progress, quick check, quiz, challenge.
  *⚠️ FROZEN CONTRACT:* the Journey state machine and Journey Authority define how a lesson
  advances, and the Authority is the SOLE authority on "what next". This is the highest-value
  item in the review **and** the one most likely to break a ratified contract. Needs an owner
  ruling + almost certainly an ADR amendment first.

- [ ] **D18 — Quick Check is skippable, so learners skip it.**
  *Wanted:* a mandatory checkpoint before continuing. *⚠️ Same frozen contract as [[D17]].*

- [ ] **D19 — Previous/Next lesson cards sit at the end of the lesson content.**
  *Observation:* progression is offered before anything has been proven.
  *Wanted:* progression after quiz/challenge. *⚠️ Same frozen contract as [[D17]].*

- [ ] **D20 — Discussion is incomplete: posts do not reach an admin.**
  *Owner's instruction: finish it or hide it.* **Beta blocker** — a control that silently does
  nothing is worse than no control.

- [ ] **D21 — Suggest Edit has a popup but no completed backend flow.**
  *Owner's instruction: finish it or hide it.* **Beta blocker**, same reason as [[D20]].

## 4. Quiz

- [ ] **D22 — The quiz is a long scrolling form; on mobile it is tiring.**
  *Wanted:* one question per screen — `Question 1/10 → Submit → immediate feedback → Next`,
  with Previous/Next navigation.

- [ ] **D23 — A wrong answer is only marked wrong; the quiz does not teach.**
  *Wanted:* incorrect → explain why → Lucy teaches → retry → correct.

- [ ] **D24 — Lucy disappears during the quiz.**
  *Wanted:* she stays reachable — "Hint", "Explain", "I'm stuck".

- [ ] **D25 — The quiz should control progression.**
  *Owner's proposed flow:* Lesson → Quick Check → Quiz Pass → Challenge Unlock → Challenge
  Pass → Lesson Complete → Next Lesson.
  *⚠️ DIRECT CONFLICT:* the ratified state-machine contract says **the challenge never gates
  mastery** (it records a `challenge_proven` marker instead). This proposal makes the challenge
  a gate. One of the two has to change — owner ruling required, no code either way until then.

## 5. Terms tab

- [ ] **D26 — The Terms tab is not worth its place; many lessons have no glossary.**
  *Candidates to replace it:* Revision · Cheat Sheet · Common Mistakes · Memory Aids · Key
  Concepts — *"something learners will actually revisit."*

## 6. Saved content

- [ ] **D27 — Likes, bookmarks and notes go in and are never findable again.**
  *Wanted:* a global **My Library** — Saved Lessons · Notes · Bookmarks · Liked Content —
  reachable from Dashboard/Profile. Direct application of the core principle: saved content is
  global, not lesson-local.

## 7. Author profile

- [ ] **D28 — Clicking an author opens a near-empty profile.**
  *Wanted:* other lessons, bio, experience, courses, contributions — *"otherwise remove the
  click action."* Removing the click is an acceptable resolution.

## 8. The meta item

- [ ] **D29 — Flow continuity: every screen feels disconnected.** ⭐ *owner: "The biggest issue
  isn't UI."*
  *Observation:* Dashboard → Lesson → Lucy → Lesson → Quiz → Dashboard reads as six unrelated
  screens rather than one journey.
  *This is the epic that D5–D28 are symptoms of.* Do not treat it as a ticket; treat it as the
  acceptance test for the others. When D10/D11/D17/D25 are resolved coherently, D29 closes.

---

## In progress

_(none)_

## Done

- [x] **D1 — Chapter rail sits on the left; it should be on the right.**
  *Observation:* while reading, the chapter list on the left pulls the eye away from the
  start of each line. On the right it stays available without competing with the text.
  *Constraint given:* reuse the existing component, position change only, page otherwise
  pixel-identical.
  *Resolution:* flex `order` on the two existing children of the lesson layout — no
  component, styling, or DOM-order change. Kept DOM order nav-then-content so keyboard and
  screen-reader behaviour is unchanged.
  *Commits:* `32bd9ea` (move), `974aca2` (spacing), `28800f0` (visual polish)
  *Follow-up observation (same session):* the move alone was not production quality — the
  page split into two unrelated areas. Pre-existing cause, newly visible: the reading column
  grows (`lg:flex-1`) while its text is capped at the measure, so surplus width became dead
  space *between* the columns (40px gap at 1440 but 400px at 1920). Fixed by capping the
  column at the same `max-w-4xl` token its measure already uses and centring the pair with
  `lg:justify-center`. Gap is now a constant 40px at every width; reading width unchanged.
  *Third pass (visual polish, owner observations):* rail aligned to the lesson title
  (`lg:mt-32`, measured 208 vs 207); subtle bordered container using the page's own panel
  tokens; 15rem → 17rem so chapter titles stop truncating; `.reading-scroll` makes the
  reading column's scrollbar dimmer so it no longer reads as the rail's.
  *Deliberately NOT changed (flagged for the owner):* the mobile chapter drawer still slides
  in from the left, and the toggle still uses the `PanelLeft*` icons. Both are visible
  changes beyond "sidebar relocation" and were excluded by the frozen-page rule. Say the
  word and either is a one-line change.
  *Trade-off — RULED, closed:* at 1280/1440 the wider rail took 32px from the reading column
  (760 → 728). Owner ruled 2026-08-07: **272px is locked.** "Readability practically affect
  nahi ho raha hai, lekin chapter names bahut better dikh rahe hain." Do not re-open this
  with a `2xl:` breakpoint.
  *Rail height — RULED:* the panel looks tall and empty at the bottom. **Leave it.** That
  space is deliberate: it is where [[D2]]'s companion rail (progress, notes, resources,
  lesson files, related lessons) will live. Filling or shrinking it now would have to be
  undone.
  **Status: APPROVED by the owner 2026-08-07 — the chapter rail is COMPLETE. No further
  polish.** Any new rail work needs a new item, not another pass on D1.

---

## How to add an item

```markdown
- [ ] **D<n> — <one-line observation, in the words it was noticed in>**
  *Observation:* what happened during real usage, and why it mattered.
  *Constraint:* anything the owner froze or required.
```

Number items `D1`, `D2`, … and never renumber — items are referenced from commit messages.
