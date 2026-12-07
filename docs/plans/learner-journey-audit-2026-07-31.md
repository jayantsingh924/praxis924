# Learner Journey Audit — 2026-07-31

**Sprint:** Learner Journey Audit (owner-directed, 2026-07-31). **Audit only — nothing
in this report has been implemented.** Every claim below was verified against the code
(file:line cited) — this is what the product actually does, not what the screenshots
suggested. Scope: the first-time learner walkthrough **Onboarding → Dashboard → Lesson
→ Quiz → Practice → Challenge → Chat → back to Dashboard**.

**Severity:** 🔴 Critical (blocks learning) · 🟠 High (confusing) · 🟡 Medium (polish) ·
🟢 Low (future).

**Headline:** the owner's assessment holds — architecture ~9.8, journey ~7. The engine
and its voice are sound; the journey breaks at **state persistence, completion
semantics, and dead ends**. Three of the owner's hypotheses were confirmed with root
causes *deeper* than the symptom; the counts: **4 critical, 7 high, 6 medium, 3 low**.

---

## 🔴 Critical — blocks learning

### C1. Answered quiz state is NEVER persisted or restored — the "reset" is real, and it's a backend gap
The owner's #5 ("maine complete kiya tha… reset?!") confirmed, with a deeper cause than UI:
- `ExerciseItem` keeps every bit of answer state in component-local `useState` — nothing
  hydrates prior answers (`domains/learning/components/exercise-item.tsx:78-89`).
- **The API cannot return attempts even if the UI wanted them**: `progress-service.ts:50-73`
  has only `recordAttempt` (POST); `backend/app/api/v1/progress.py:84-102` has **no GET**
  for exercise attempts. (Challenges DO have `listAttempts` — the asymmetry proves the gap.)
- The practice quiz progress bar (`answeredCount/gradeableIds.size`,
  `app/practice/[lessonId]/page.tsx:139,542-548`) therefore shows **0/N on every reload,
  even for a completed lesson** — the learner's work visibly vanishes.
- MCQ options are Fisher-Yates reshuffled per mount (`exercise-item.tsx:49-56,89`), so a
  revisited quiz doesn't even look like the same quiz.
**Why critical:** the product's core promise is "the system remembers and understands you."
A quiz that forgets the learner's answers on refresh contradicts the promise at the exact
moment evidence is created. Fix requires a backend read path + hydration, not copy.

### C2. Lesson completion is unreachable from the lesson itself
- The lesson viewer has **no "mark complete" control anywhere** (verified against the whole
  render tree; a comment at `app/practice/[lessonId]/page.tsx:137-138` claims a manual
  control exists — it does not).
- The ONLY completion path in the app: answer **all** gradeable exercises in the practice
  workspace → auto `setComplete` (`app/practice/[lessonId]/page.tsx:324-338`).
- Consequences: a learner who reads a lesson end-to-end (a legitimate learning act) never
  completes it, never sees `LucyLessonOutro` (`learn/lessons/[lessonId]/page.tsx:549` gates
  on `lessonCompleted`), and the Continue card never advances. Completion is silently
  coupled to the quiz without the learner ever being told the rule (`"Answer all N graded
  questions to complete the lesson"` appears only *inside* the workspace, `:534-540`).
**Why critical:** the completion state machine's entry gate is invisible from the surface
where learning happens.

### C3. The challenge result is a dead end — Lucy names a next step the UI cannot take
- The AI Result panel contains **zero links or buttons**
  (`app/practice/[lessonId]/page.tsx:821-851`). `verdictNext()` renders *"Next: carry this
  into the following lesson while it's fresh."* as **plain text** (`:846`,
  `domains/mentor/lib/lucy-voice.ts:225-231`) — the mentor prescribes an action and the interface offers
  no way to perform it. Exits require finding the header back-arrow or tab-switching.
- The challenge LIST also ends without an onward block (`:628-664`); the quiz tab got one
  (`:557-593`, added because it "previously dead-ended") — the same fix never reached the
  challenge side.
**Why critical:** this is the emotional peak of the journey (learner just passed an
AI-graded challenge, `LucyCelebration` fires) — and the journey stops. A trust break:
Lucy says "do X", X is impossible.

### C4. Mock Interview is non-functional scaffolding, reachable from the dashboard
- `app/(dashboard)/mock-interview/page.tsx`: hardcoded questions (`:8-13`),
  `alert("Recording started…")` (`:109`), `alert("Response submitted successfully!…")`
  (`:31`), external `lh3.googleusercontent.com` avatar images (`:43,:67`), **no Lucy, no
  links, no router calls** — fully dead-ended.
- It is one of the three dashboard SHORTCUTS (`dashboard/page.tsx:68`) — a first-time
  learner is actively invited into a fake surface.
**Why critical:** one click from the dashboard lands on a surface that breaks every
product promise at once (honesty, evidence, mentor presence). Ship-blocker for beta:
either wire it (the backend `/interview/turn` exists) or remove the shortcut.

---

## 🟠 High — confusing

### H1. The completion state machine is fragmented and unnamed (owner #8)
- Two persisted booleans (`completed`, `challenge_passed` — `progress-service.ts:7-12`)
  and one skill-state vocabulary (`unknown/weak/developing/strong`) coexist with **no
  mapping and no learner-facing model**.
- `challenge_passed` renders in exactly ONE place — an `md:`-and-up pill in the workspace
  header (`app/practice/[lessonId]/page.tsx:473-477`). Not on the lesson, rail, dashboard,
  or /progress. (`markChallengePassed` is never called client-side — `progress-service.ts:59-60`.)
- `/progress` captions mere completion as **"lessons mastered"**
  (`(dashboard)/progress/page.tsx:166`) — an overclaim by the product's own C8 standard.
- Owner's proposed ladder (Lesson → Quiz → Review → Practice → Mastered) has no
  counterpart in the model; designing it is product work that precedes any Learning Page
  implementation.

### H2. Dashboard cognitive overload — 9 stacked blocks, no hierarchy (owner #1)
Render order today: LucyHost(plan) → MentorNotes → weekly narrative → readiness →
LearningMap → Timeline → Continue → shortcuts → Library → Stats → Leaderboard/Badges
(`dashboard/page.tsx:227-455`). Three blocks (plan, notes next-step, Continue) all answer
"what do I do now" in different registers. The owner's target hierarchy (Today +
Continue / Lucy / Progress / everything-else) requires an IA pass, not new components.

### H3. Practice has no motivation register — the bridge sentence is missing (owner #6)
- The lesson→practice CTA is feature-copy, not mentor-copy: "Practice this lesson — N
  interactive exercises plus an AI-graded coding challenge…"
  (`learn/lessons/[lessonId]/page.tsx:733-736`).
- Inside the workspace, `LucyCompactCard` is explicitly excluded (`lucy-compact-card.tsx:8-9`)
  and no Lucy line frames entry. The owner's "You understood the idea. Now prove it in
  code." moment has no home. (Registers exist for verdicts/failures — entry is the gap.)

### H4. Topic Practice is unreachable — a whole surface behind a circular door
- `/practice` (index) and `/practice/topics/[skillId]` are absent from the sidebar, mobile
  nav, dashboard shortcuts, and lesson viewer (`(dashboard)/layout.tsx:45-59`,
  `dashboard/page.tsx:65-69`).
- The only in-app entrances: Lucy's lesson outro weak-skill link (`lucy-lesson-frame.tsx:143`)
  — which requires `lessonCompleted`, which requires the practice workspace (C2) — and
  Mentor-Notes/map links for learners who already have evidence. A first-time learner
  cannot discover Topic Practice at all.

### H5. No finish moment after the quiz — completion is a pill, not an event (owner #7/#9)
- Completing the quiz flips header pills (`app/practice/[lessonId]/page.tsx:468-472,499-503`)
  and swaps a sub-line. No aggregate result ("4/5 — here's the one to look at"), no Lucy
  beat, no Finish → dashboard/continue-path handoff. The onward block (`:561-593`) is a
  static always-present list, not a response to the completion event.
- The owner's preferred presentation (checkpoint → modal/drawer quiz → result → back to
  lesson) is an explicit alternative to today's always-embedded rendering
  (`learn/…/page.tsx:517-529` inline checkpoints + workspace list) — decide before the
  Learning Page build.

### H6. Chat cannot send the learner back — grounding names a lesson it won't link
- The grounded banner ("Grounded in this lesson — Lucy already knows…",
  `chat/page.tsx:557-562`) has **no link to the lesson**. No back control exists; the
  launcher self-hides on `/chat` and the corner body is absent (`lucy-launcher.tsx:49`,
  `lucy-shell.tsx:49-51`). After Slice 3C invites the learner in ("Want to work through it
  together?"), chat has no way to hand them back to the work.

### H7. Empty-quiz practice state is a hard dead end
- `EmptyState "No quiz for this lesson"` replaces the entire fragment including the onward
  block (`app/practice/[lessonId]/page.tsx:596`) — only exit is the header arrow. A
  generated-without-exercises lesson strands the learner.

---

## 🟡 Medium — polish

### M1. "based on what?" → one "Why?" accordion (owner #2)
Current: a text toggle revealing seeds + per-observation dismiss (`lucy-mentor-home.tsx`).
Owner direction: a single `▼ Why?` accordion holding evidence/attempts/pattern/confidence/
dismiss. Same information architecture, calmer affordance. (Keep C4 dismiss one tap deep.)

### M2. Map rows: status primary, action secondary (owner #3)
Today status (`w-28`) and the action word (`w-14`) sit as visual peers
(`lucy-learning-map.tsx`). Owner direction: status reads first, action is the quiet
follow-through ("Needs reinforcement → Practice →").

### M3. Focus mode strips every onward path
All post-content blocks — outro, practice CTA, prev/next, sources, discussion — are
`!focusMode`-gated (`learn/…/page.tsx:474-609`). A reader who finishes a lesson in focus
mode reaches silence; the mode designed for finishing a lesson has no finish.

### M4. Correct answers get no Lucy beat
The `LucyMark` lead exists only on wrong MCQs (`exercise-item.tsx:303-308`); a correct
answer gets bare feedback. Per A3 this must stay work-directed and unceremonial — but a
consistent register (wrong → 7-step, correct → one quiet evidence line) is currently half-built.

### M5. Lesson viewer has no semantic exit
Back is `router.back()` (`:395`) — history-dependent; no breadcrumb to the path/framework
page, no dashboard link. Deep-linked learners (from chat citations, DMs) can strand.

### M6. Onboarding mid-flow abandonment + silent roadmap failure
No exit affordance mid-flow (deliberate, `:140-144` — worth an owner re-confirm), and
`roadmapService.generate().catch(() => {})` (`onboarding/page.tsx:125`) swallows failure —
the learner lands on a dashboard whose roadmap silently never generated.

---

## 🟢 Low — future

- **L1.** Option reshuffle per mount (`exercise-item.tsx:49-56`) — once C1 persistence
  exists, displayed attempts need a stable order.
- **L2.** `/roadmap` and `/profile` have zero Lucy presence (`roadmap/page.tsx`,
  `lucy-shell.tsx:54-62`) — decide their registers in the Lucy-everywhere pass (owner #10).
- **L3.** `/learn` and `/practice` empty states are text-only with no action
  (`learn/page.tsx:105-109`, `practice/page.tsx:130-134`).

---

## What was confirmed vs corrected (owner hypotheses → evidence)

| Owner said | Verdict |
|---|---|
| #1 dashboard overload | ✅ Confirmed — 9+ blocks, 3 competing "do this now" voices (H2) |
| #2 Why-accordion | ✅ Direction recorded (M1) |
| #3 status vs action | ✅ Confirmed (M2) |
| #4 Continue because | ✅ Working as designed — no issue found |
| #5 quiz resets | ✅ Confirmed, **worse than suspected**: no backend read path exists (C1) |
| #6 practice motivation | ✅ Confirmed — no entry register at all (H3) |
| #7 quiz presentation | ✅ Real decision needed — embedded today, modal/drawer is a design choice (H5) |
| #8 completion confusion | ✅ Confirmed — fragmented, unmapped, one overclaim (H1) |
| #9 dashboard return | ✅ Confirmed — no finish event (H5) |
| #10 Lucy everywhere | ✅ Gaps inventoried: challenge result, topic practice, roadmap, correct answers, quiz results (C3, M4, L2) |

## Suggested fix order (for owner review — NOT started)

1. **C1** attempts read-path + hydration (backend + frontend; the trust-critical one).
2. **C2 + H1 together** — they are one design: the completion state machine, learner-visible.
3. **C3 + H5 + H6** — the finish/handoff moments (one "journey close" pass).
4. **C4** — wire or remove Mock Interview before any beta walkthrough.
5. **H2** dashboard IA pass · **H3** practice entry register · **H4** navigation entry.
6. M/L items ride along with the Learning Page arc they touch.

Per the owner's rule: **Learning Page work starts only after this report is reviewed.**
