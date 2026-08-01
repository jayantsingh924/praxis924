# Emotional Journey Audit — 2026-07-31

**Companion to** [`learner-journey-audit-2026-07-31.md`](learner-journey-audit-2026-07-31.md)
(the technical/journey audit; all file:line evidence lives there). This audit asks a
different question at each beat: **what does the learner FEEL — guided, flat, or
abandoned?** Ratings: 💚 guided · 😐 flat (correct but emotionally silent) · 🔴 abandoned.
Audit only; nothing implemented.

The owner's bar: *"does the learner feel guided rather than abandoned?"* — and the
standard for "guided" is emotional **continuity**: each moment acknowledges what just
happened and points at what comes next.

| # | First-time moment | What actually happens | Feels | Why |
|---|---|---|---|---|
| 1 | First contact (onboarding) | Lucy greets, 3 short questions, "getting to know you", completion beat, lands on dashboard | 💚 | The one fully-designed emotional arc in the product today |
| 2 | First dashboard | Greeting + warming-up line + "let's gather some evidence" CTA | 💚 | Honest cold-start; no fake numbers |
| 3 | First lesson open | Lucy intro line, objectives, clean reading view | 💚 | Framed, purposeful |
| 4 | First checkpoint answered — **correct** | Bare "correct" feedback, no Lucy | 😐 | The learner's first evidence EVER is created and nobody notices; audit M4 |
| 5 | First checkpoint answered — **wrong** | 7-step correction register, "Ask Lucy about this" | 💚 | The best moment in the product — failure is met with more care than success |
| 6 | Finishing reading the lesson | …nothing. No outro (gated on completion they don't have), no acknowledgment, a "Practice this lesson" feature-card | 🔴 | The first "I did something" moment lands in silence; audit C2 — they aren't told reading isn't "done" |
| 7 | Entering practice | Full-screen workspace, feature copy, no Lucy bridge | 😐 | Functional, mentor-less; the owner's "You understood the idea — now prove it" is missing (audit H3) |
| 8 | Finishing the quiz | Header pill flips to "Complete"; sub-line changes | 🔴 | The ladder's biggest milestone renders as a UI attribute, not an event; no result moment, no "what this means", no handoff (audit H5) |
| 9 | Reopening the quiz later | Everything is blank again, options shuffled | 🔴 | Worst emotional beat in the product: the system that promises to remember has visibly forgotten (audit C1) |
| 10 | First challenge attempt — fails to run | LUCY_EDITOR beat: "Read the error's last line first" | 💚 | Right register, right cost |
| 11 | First challenge — **passed** | Verdict, Lucy WHY, celebration with real evidence facts… then a text sentence naming a next step with no control | 🔴 | Peak emotion → dead end; the celebration writes a cheque the UI can't cash (audit C3) |
| 12 | Returning next day | Continue card + *because* line; Mentor Notes narration; map with next actions | 💚 | Slice 2/3 built exactly this; the return is now the strongest part of the loop |
| 13 | Returning after 10 days | DECAY observation → "was solid, starting to fade"; chat opener invites | 💚 | Honest, unguilty (C9-compliant — no streak shaming) |
| 14 | Opening chat mid-struggle | Opener knows the struggling skill; replies carry observations | 💚 | New in Slice 3C |
| 15 | Wanting to act on chat's advice | No link back to the lesson; no way out but the sidebar | 😐 | The conversation guides, the surface abandons (audit H6) |
| 16 | Clicking Mock Interview | alert() placeholders | 🔴 | An invited surface that is fake — active trust damage (audit C4) |

## The pattern

**Praxis924 is emotionally excellent at *observation* moments and emotionally absent at
*completion* moments.** Failure, return, decay, struggle — all met with a designed
register. Finishing anything — reading, quiz, challenge — lands in silence or a dead
end. The product currently comforts better than it celebrates, and it celebrates better
than it *concludes*.

That is precisely what the Completion State Machine fixes structurally: contract D6
makes every state **transition** an owned emotional beat with an onward control, so
"finish moments" stop being pill-flips. The owner's example — *"Nice. PATCH requests are
making sense now. The next lesson builds directly on this. Continue →"* — is a D6
transition line for `quiz_done`, and it is authorable today from evidence the engine
already holds (correctness + the next lesson's identity). No new machinery needed beyond
Steps 1–3.

## Three-review rule (owner, 2026-07-31 — recorded as binding)

> No page is complete until it passes: **1. Technical Review** (correctness,
> architecture, evidence) · **2. Learner Journey Review** (can a first-time learner
> naturally continue — no confusion, dead ends, duplicate actions, state loss?) ·
> **3. Emotional Review** (does the learner feel guided rather than abandoned?).

This table is the baseline for review #3; re-walk it after each Foundation step lands.
