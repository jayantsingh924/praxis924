# Learning Journey — Redesign Brief (UI sprint, 2026-08-07)

> **No code during this sprint** (owner ruling). This brief exists to make the design
> time productive: it names the real failure, fixes the target, distills what the
> reference products actually do, and puts three genuinely different directions on the
> table to kill or keep.

## 1. The failure, named honestly

The page renders **the architecture's org chart**. Every authority we built got its own
section — Mission (Composer), Journey (Authority), Plan (Projection), Rhythm (calendar),
Roadmap (curriculum). That is a faithful UI of the *system*, not of the *learner*.

The compression pass made it **smaller**, not **different**. Shrinking five heroes still
leaves five heroes. Owner's rating captures it: backend direction 9.5/10, this screen
5–6/10.

**Rule this sprint enforces:** *the learner never meets our authorities.* They meet one
mentor who happens to be backed by them.

## 2. The target — a feeling, not a layout

Opening Learning Journey, in five seconds, the learner should think:

> **"Lucy already knows where I am, and I know exactly what to do now."**

Everything below is judged against that sentence. A section that does not produce it is
secondary by definition — including sections we are proud of.

## 3. What the references actually contribute (mechanics, not vibes)

| Product | The one mechanic worth stealing |
|---|---|
| **Superhuman** | One thing on screen, and the next thing only after you finish. Never a menu of five equal options. |
| **Things 3 / Sunsama** | "Today" is a *place*, not a filter. Everything else is deliberately behind a wall. |
| **Linear** | Density without noise — no cards; rows, keyboard-first, one accent colour used sparingly. |
| **Duolingo** | The path *is* the interface. Progress is spatial, not a percentage. |
| **Headway** | A session has a beginning and an end — "12 minutes, then you're done" beats an infinite list. |
| **Arc / Apple Notes** | Chrome disappears. The content is the UI; navigation is summoned, not resident. |
| **Notion / GitHub Projects** | (Cautionary) endless nesting of equal-weight blocks — **exactly our current failure mode.** |

Shared conclusion: **the ones that feel like products commit to ONE object on screen.**
Ours commits to five.

## 4. Three directions (pick one to prototype, kill the others)

### Direction A — "The Session"
A conversation opener, not a dashboard. The page is Lucy addressing the learner; the
roadmap is somewhere you *go*, not something you scroll past.

```
  Good evening, Jayant

  Today's session is about 25 minutes.
  You left off in FastAPI — Dependency Injection.

        [ Start the session ]

  after this   Authentication · Database · Testing
  ─────────────────────────────────────────────
  See the full journey ›
```
*Strength:* maximal focus; the mentor is the interface.
*Cost:* the roadmap becomes a second screen — a real IA decision, not a tweak.

### Direction B — "The Path"
Duolingo's lesson: the journey is spatial. One vertical spine; the learner's position is
a place on it, today's work is the lit node, the future is visible but dimmed.

```
        ●  Getting Started            done
        ●  What FastAPI Is            done
      ▶ ◉  Dependency Injection       ← you are here · 25 min
        ○  Authentication
        ○  Database
        ○  Testing                    unlocks after Authentication
```
*Strength:* progress becomes felt, not reported; no percentages, no cards.
*Cost:* long tracks need chunking; reviews and checkpoints must live on the spine
without cluttering it.

### Direction C — "Today, then everything"
Things 3's model. Today is a **place** with a hard boundary; the rest is behind one
deliberate door.

```
  TODAY                                      25 min
  ─────────────────────────────────────────────────
  ▸ Dependency Injection      lesson      12 min
  ▸ Review: Path Parameters   review       5 min
                                    [ Start ]

  ── everything else ──────────────────────── ›
```
*Strength:* smallest change from where we are; strongest focus per pixel.
*Cost:* least distinctive — closest to "a nice task list".

## 5. Non-negotiables the redesign inherits

A visual redesign must not reopen decided architecture. Any direction must keep:

- **One next action per screen** — one element the learner cannot mistake.
- **No lateness anywhere** (JS-1/D3): no due-dates as pressure, no missed, no behind.
- **Lucy translates, never interprets** (JS-7/8/9): she may say only what Mentor OS
  observed, in the engine's order, hedged to the strength of the evidence.
- **Every claim evidence-backed; absence is silence** (Article V) — the screen may never
  invent a number, a rhythm, or a promise to fill space.
- **Consumers never derive** (D7): the redesign changes presentation only. Authorities,
  endpoints and invariants stay exactly as they are.

If a direction requires breaking one of these, that is an ADR conversation, not a UI
decision.

## 6. What I need from the owner to move

1. **Which direction** (A, B, C, or a hybrid) — or a mockup of your own to work from.
2. **Does the roadmap stay on this page?** Direction A moves it off; that is the biggest
   IA fork here and it cannot be deferred.
3. **Is a greeting acceptable?** ("Good evening, Jayant") — it is buildable truthfully:
   the time budget is real and Lucy's greeting rules already exist (earned greeting,
   once-per-day latch). But it is a voice decision, not a layout one.

## 7. Sequence

```
design decisions (this brief, owner)  →  one direction prototyped as static HTML for
review  →  owner approval  →  implementation against the unchanged APIs  →  local
Docker + screenshots  →  approval  →  push
```

No implementation begins until the direction is chosen. The backend and Mentor OS work
is unaffected — every direction above consumes the same `/mentor/mission`,
`/learner/schedule` and `/learner/state` payloads that already exist.
