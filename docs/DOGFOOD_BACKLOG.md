# Dogfooding backlog

**This file is the single source of truth for UX observations collected during real usage.
Chat history is not.** The conversation that produced these items is too long to be a
reliable record, and a requirement that lives only in a transcript is a requirement that
gets lost.

## The rule (owner, 2026-08-07)

> Every dogfooding observation must be added to this file. **Before starting any work, read
> this file. After completing work, mark the item Done with the commit hash.** Never rely on
> chat history as the source of truth.

## Working agreement — dogfooding mode

The learner experience is **approved and frozen**. In this mode we apply observations from
real usage; we do not redesign. Unless an item explicitly says otherwise, do NOT change
layout, spacing, typography, cards, Lucy, lesson content rendering, colors, navigation, or
animations. Reuse existing components — prefer moving existing layout over rewriting.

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
