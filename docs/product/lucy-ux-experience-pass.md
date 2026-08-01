# Lucy — UX Experience Pass

**Status:** Design pass. Not research, not a constitution, not behaviour.
**Date:** 2026-07-30
**Question it answers:** *How do learners remember Lucy after they close the browser?*
**Constraint from the owner:** do not redesign the mentor. Redesign the experience **around** her.

---

## §0 — The reframe this pass starts from

**The Constitution never said Lucy should be forgettable.**

It governs *behaviour* — when she speaks, when she withholds, what she may never do. It says
nothing about her face, her voice, her first meeting, the shape of the room she lives in, or
whether the product feels authored by anyone.

Per the freeze line (laws §5.2a), **illustration, copy, micro-interaction and art direction are
experiment layer.** They iterate freely. So almost nothing in this document is blocked by the
work of the last two weeks — the blocker is craft, not law.

That matters, because the natural (wrong) conclusion from "Lucy feels forgettable" is *"the
Constitution made her boring."* It didn't. She is behaviourally correct and visually anonymous,
and those are independent problems.

---

## §1 — The diagnosis, stated once

> **Praxis924 is a dashboard that contains Lucy. It should be a place where Lucy already is.**

The difference is **authorship**. Right now every surface is authored by *the product*: cards,
sections, headings, a settings-shaped voice. Lucy is a resident, not the host. Nothing on screen
would change if she were deleted — except a small grey figure in a corner.

Three exhibits, all from the current build:

**Exhibit A — she introduces herself as someone else.**
The onboarding card reads *"Hi — I'm Lucy"* next to a **sparkle icon**, while the actual dog sits
in the far corner, unconnected. The character is a bystander at her own introduction. This is the
single most damaging screen in the product: the one moment whose entire job is to establish who
she is, establishes that she is a UI element.

**Exhibit B — the voice is a positioning statement, not a person.**
> *"I'm your mentor here. Not a chatbot with a syllabus — a mentor."*

A mentor does not announce that they are a mentor. This is marketing copy in the character's
mouth, and any LLM could have written it about itself. There is nothing here you would recognise
as *hers* if the name were removed.

**Exhibit C — onboarding is a form wearing a conversation.**
Question → 4 cards → Continue. Question → Continue. Question → Continue. The owner's original
requirement — *"I don't want onboarding to be a form"* — is currently unmet.

---

## §2 — What actually makes a character memorable

Reusing the Phase 1 corpus rather than re-researching it. Across every product studied, the thing
people remembered was **never animation quality**:

| Product | What made it memorable |
|---|---|
| Duolingo | **One identical voice everywhere** — in-app, push, social. Duo is one continuous relationship, not a widget that appears |
| Finch | **Ownership.** You name the bird. It is *yours*, and no two people have the same one |
| Superhuman | **One rare, beautiful moment** (Inbox Zero) that users describe to other people, unprompted |
| Khan Kids | **You collect things FOR the characters** — achievement reframed as care for someone |
| Headspace | **One warm, consistent human voice** across hundreds of hours |

The common mechanism is **authorship plus one describable moment**. Not motion. Not fidelity.
Not cuteness.

Applied here, the test is brutal and simple:

> **What would a learner say to a friend the day after using Praxis924?**
>
> Today the honest answer is *"it's a nice dark learning dashboard."* Nobody says a sentence with
> a character in it, because nothing gave them one.

---

## §3 — Five lenses

What each of the named designers would say, walking through this build cold.

### Apple
*"You have two representations of the same character on one screen. Pick one and delete the
other."* Material honesty is the whole discipline: one thing, one representation. They would also
say **the first run is the product** — the introduction screen is not a step before the app, it
*is* the app's opening shot, and it currently spends its budget on three paragraphs of prose.

### Duolingo
*"Your character has no voice."* Duo's power is that the voice is identical in the app, in a push
notification and on social — you would recognise it with the avatar removed. Lucy's copy is
currently indistinguishable from any assistant's. They would also note that Duo is **never**
represented by an abstract icon. Not once.

### Superhuman
*"Where is the moment people screenshot?"* Their entire delight budget is spent on one rare screen
that people show other people. Praxis924 spreads a little polish evenly and therefore has no peak.
They would ask what the Inbox-Zero-equivalent is here — and note that one already exists in the
behaviour and is currently invisible (§4, Move 4).

### Linear
*"Personality doesn't require a mascot — it requires taste."* Linear is intensely memorable with
no character at all: density, speed, restraint, opinionated defaults. Their diagnosis would be that
Praxis924's chrome is generic-dark-SaaS, so the mascot is carrying the entire identity load alone
and losing. **Fix the room and the character stops having to shout.**

### Game UX
*"You built a HUD, not a place."* Characters are memorable when they **occupy space with the
player** — same world, same physics. Lucy currently lives in a 96px strip outside the content,
which reads as an overlay, not a companion. They would also say the first 60 seconds must contain
**agency, not exposition**: the player does something small and the world responds.

---

## §4 — The moves

Ordered by leverage. The first three are deletions or rewrites — no new systems.

### Move 1 — One Lucy. Delete the sparkle. *(highest leverage, costs nothing)*

Everywhere Lucy speaks, **the dog is the speaker**. No abstract mark, no sparkle avatar, no
alternative representation — in onboarding, the presence card, the chat page, the sidebar entry,
notifications, empty states.

This is a deletion, not a design. It is the single highest-value change in this document, and the
reason is Exhibit A: the character currently loses her own introduction to an icon.

### Move 2 — The first meeting is a scene, not a card

Today: a card explains her, then buttons. The reframe: **she is already there when you arrive.**

The shape (not the copy):
- The screen opens on her, at rest, in the room. Not a modal. Not centred on a card.
- **One line.** Not three paragraphs. Whatever the first line is, it must be something only she
  would say — see Move 3.
- The learner does something small and immediately: a single reply, a single choice — **agency
  before exposition** (Game UX lens).
- Everything the current onboarding asks for gets asked **later, in her voice, one at a time**,
  spread across the first session rather than stacked into a wizard.

The success test: someone who skips every word should still come away able to say *"there's a dog
that teaches you."*

### Move 3 — Give her a voice you would recognise with the name removed

The current copy explains her role. A voice does the opposite: it shows the role by how it talks.

Concretely, three rules to write against:
1. **She never describes herself.** No "I'm your mentor", no "I'm not a chatbot". A mentor is
   established by conduct, and the Constitution already makes her conduct distinctive — the copy
   should let that speak instead of pre-empting it.
2. **She talks about the work, not the relationship.** This is A3 (attention at the act, not the
   person) reused as a *voice* rule, where it happens to also be good writing.
3. **Short. Specific. No hedging stacks.** Her rarest asset is that she only speaks when something
   is true — the sentences should sound like that costs her something.

**Gap, named honestly:** there is no voice document. Not a constitution — a page of "she says this,
she never says that", with 20 real examples. Without it, every future string drifts back to
assistant-default.
**→ Delivered 2026-07-30:** [`lucy-voice-guide.md`](lucy-voice-guide.md) (PROPOSED, awaiting
owner sign-off), including the 20 paired examples and an audit of shipped copy against it.

### Move 4 — Make the signature moment visible

Superhuman's lesson: concentrate the budget. **The moment already exists and nobody sees it.**

When a learner fails, improves, and passes, Lucy turns to the artefact and names what changed —
*evidence, not praise.* That is genuinely unusual. Almost no learning product will tell you that a
first-attempt pass is **not** an achievement.

But today it is a small line of text in a results panel below the fold, and every observation run
so far has missed it entirely. **It should be the most designed moment in the product** — the
thing a learner screenshots.

*(Design only. The behaviour, the thresholds and the evidence rule are frozen and must not change —
what changes is how much presence the moment is given when it fires.)*

### Move 5 — Make the room hers

Linear's lens: if the chrome is generic, the character carries the identity alone.

Cheap, high-signal candidates — none of which touch behaviour:
- **Empty states in her voice**, from her point of view, rather than "No conversations yet."
- **Loading and waiting** framed as her waiting, not a spinner (A7 already says waiting is a
  communicative surface — this is a craft opportunity the behaviour work opened and nobody used).
- **One environmental signal** that the room is hers rather than a template — a consistent motif,
  a considered surface treatment, something that is not default-dark-SaaS.
- **Typography and density with a point of view.** This is where Linear's memorability actually
  lives.

### Move 6 — Resolve the visual mismatch

The owner has a cinematic reference (hoodie Lucy) and the app renders a small geometric SVG. Those
are two different characters, and the gap is doing real damage: the reference sets an expectation
the product cannot meet in its own corner.

**This needs an owner ruling, not a guess** — the two directions are genuinely different products:

| Direction | Means | Cost |
|---|---|---|
| **A — Illustrated character** | The cinematic reference becomes the real Lucy; the SVG is a placeholder to be replaced | Real illustration + rigging; a character sheet; the states re-expressed in that style |
| **B — Geometric character** | The SVG *is* Lucy, refined into a deliberate mark rather than a sketch; the cinematic art becomes marketing-only | Much cheaper; risks the "nice icon" ceiling the owner is already hitting |

*Note against my own instincts:* A5 says presence does not require fidelity, and the state-readability
work proved states can be read at 72px. That is an argument that **B can work** — but it is an
argument about *presence*, not about *memorability*, and this document is about the second. They are
different problems and the evidence for one does not settle the other.

---

## §5 — The three moves that would break something

Named so they are rejected on purpose rather than tried and reverted.

| Tempting | Why it breaks |
|---|---|
| Lucy follows the cursor / reacts to clicks | She would be attending to **the learner** rather than the work (A-4), and claiming attention the learner did not give (A6). It is also the fastest way to make her feel like a toy |
| Tail wag / excited reaction on success | Affect display about the learner's performance — A3, C-3. This is exactly the "🎉 Great job!" reflex the whole project exists to avoid |
| Lucy walks across the screen / appears with a flourish | TR-1: she does not enter and does not exit. An entrance implies she was absent |

**The distinction that keeps all of this coherent:** make the *world* expressive, and keep *her*
behaviour restrained. A quiet character in a room with a point of view reads as composed. A quiet
character in a generic dashboard reads as an icon. Right now she is the second, and the fix is the
room — not louder behaviour.

---

## §6 — Sequence

1. **Move 1** (delete the sparkle) — a deletion, immediate, no new systems.
2. **Move 6 ruling** (illustrated vs geometric) — **owner decision**, and it gates the rest of the
   visual work.
3. **Move 3** (voice document with real examples) — gates every string written after it.
4. **Move 2** (first meeting as a scene) — the highest-value single screen.
5. **Move 4** (the signature moment) — cheapest path to something a learner would describe.
6. **Move 5** (the room) — ongoing.

**One honest note on evidence:** everything in this document is design judgement, not measurement.
The observation protocol exists precisely because the difference between "memorable" and "we like
it" is a thing only outsiders can settle — and running those sessions on the *current* build is
still worth doing, because *"nice dashboard"* from five strangers is exactly the finding that would
make this pass urgent rather than optional.
