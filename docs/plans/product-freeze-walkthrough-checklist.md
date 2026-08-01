# Product Freeze Walkthrough — the owner's checklist

**Purpose:** the last gate before a phase is declared complete. Walk the product as a
**learner**, not a developer — no code, no DevTools, no logs. The question is never
"does it work", it is **"do I want to learn here?"**

**Current use:** the **Learning Journey Foundation** (Step 1 + 2A–2E). Everything is
built; only this pass remains. **No code is written while it is pending.**

---

## Before you start

- Stack: `docker compose up -d` → **http://localhost:3000** (four healthy containers).
- **A genuinely fresh account** — register through the UI. Onboarding is Phase 1 of the
  walk, so do not reuse an existing learner.
- Budget **30–45 minutes**. Rushing it defeats the point: the defects this catches are
  felt, not seen.
- Somewhere to write. Three marks per screen (below) plus notes.

## The three things you score on every screen

| Dimension | Scale | The question |
|---|---|---|
| **Cognitive load** | 😌 very clear · 🙂 clear · 😕 busy · 😵 too much | how much work is it to know what this screen wants? |
| **Emotion** | 🙂 · 😕 · 😡 · 🤔 | what did that moment make me feel? |
| **Trust** | ✔ / ✘ | *"do I believe this sentence?"* — anything that reads as **"that's just the AI talking"** gets a ✘ and a quote |

Cognitive load matters most on the **dashboard** — density that a builder stops noticing
is exactly what a first-time learner runs into.

---

## Phase 1 — First impression · ~5 min

Fresh account, straight through onboarding.

- Does onboarding feel **inviting**?
- Do I know **what this product does** by the end of it?
- Is Lucy a **mentor** — or a **mascot**?

## Phase 2 — Learning · ~15–20 min

Read one lesson **genuinely**. No skipping ahead, no skimming to reach the next control.

- Is the reading comfortable?
- Did the **checkpoint** feel natural, or like an interruption?
- Was the **quiz** flow smooth?
- Was the **review** actually helpful — did I learn, or was I just shown a verdict?
- Was the **finish moment** satisfying?

## Phase 3 — Practice / memory · ~10–15 min · **the most important phase**

Deliberately try to break the platform's memory:

1. answer one question **wrong**
2. answer one **right**
3. **refresh**
4. **log out and back in**
5. come back to the lesson

One question throughout: **does the system remember me?**

## Phase 4 — Dashboard · ~5 min

1. Do I know **where I am**?
2. Do I know **what the next step is**?
3. Are **Lucy and the dashboard saying the same thing**?

---

## The seven questions — ask on every screen

| # | Question | What a failure looks like |
|---|---|---|
| 1 | Do I know **where I am**? | a position I can't place in the journey |
| 2 | Do I know **what's next**? | more than one candidate, or none |
| 3 | Did it **remember me**? | work reset, blank state, or a claim that ignores what I just did |
| 4 | **Duplicate guidance**? | two surfaces saying the same thing in different words |
| 5 | **Dead end**? | nothing to press but browser-back |
| 6 | Is Lucy **one character**? | warm and knowing here, generic or product-voiced there |
| 7 | Did it feel like an **LMS**? | pages, cards and buttons — instead of someone paying attention |

## Observe — but do NOT fail the Foundation on these

These are known, owned by later phases. Note them (they are roadmap input); don't let
them block the freeze:

- **Dashboard competing voices (audit H2).** The host greeting can still say "Let's
  gather some evidence" while the Continue card already knows where you stopped.
  → **Step 5, Dashboard IA** — the first job after the Foundation closes.
- **Practice surface.** Acknowledged as the weakest today. → its own phase.
- **The 10/10 path (parked, 2D).** All-correct learners get the result and the breath but
  no teaching beat, because nothing slipped. Deliberately unbuilt — does it read thin?

---

## The verdict test

At the end, one honest sentence:

> 🙂 **"I want to learn here."** → the Foundation is doing its job.
> 😕 **"Technically fine, but I don't feel like studying."** → the emotional rhythm is
> still weak somewhere, and that is a real finding, not a soft one.

## After the walk — write the review BEFORE any code

30–60 minutes, no editor open. This ordering is the point: momentum after a walkthrough
pulls straight into fixing, and the review is where the *pattern* behind the friction
becomes visible.

```
Top 5 things I loved
Top 5 friction points
Anything that broke trust        (quote the sentence)
Anything that felt magical
Foundation verdict:  ✅ Complete  ·  🟡 Minor fixes  ·  ❌ Reopen
```

- **✅** → declare complete, freeze it in [`phase-freeze-register.md`](phase-freeze-register.md),
  then start Step 5 (Dashboard IA).
- **🟡** → fix exactly what the walk surfaced — **no new features** — re-walk, then freeze.
- **❌** → the phase reopens; the review says which slice and why.
