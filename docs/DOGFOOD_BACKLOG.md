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

_(none — add new observations here as they are noticed)_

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
  *Commit:* `32bd9ea`
  *Deliberately NOT changed (flagged for the owner):* the mobile chapter drawer still slides
  in from the left, and the toggle still uses the `PanelLeft*` icons. Both are visible
  changes beyond "sidebar relocation" and were excluded by the frozen-page rule. Say the
  word and either is a one-line change.

---

## How to add an item

```markdown
- [ ] **D<n> — <one-line observation, in the words it was noticed in>**
  *Observation:* what happened during real usage, and why it mattered.
  *Constraint:* anything the owner froze or required.
```

Number items `D1`, `D2`, … and never renumber — items are referenced from commit messages.
