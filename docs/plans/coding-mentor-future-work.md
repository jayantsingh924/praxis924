# Coding Mentor — future work (lessons from an external reference project)

> **Status: 🗂️ FUTURE — not scheduled, not approved for build. Owner decision 2026-12-18: do NOT
> start any of this yet; the current product gets polished first.** This is a *backlog design note*,
> not a build ticket. Each item below becomes its own OpenSpec change (proposal + design + tasks)
> and owner review when it is picked up. Nothing here overrides a ratified ADR or the Lucy
> experience laws; where an item touches one, the conflict is called out.
>
> **Tracked in:** [`project-plan.md` §7 Future](../project-plan.md) · [`backlog.md` §13](../backlog.md)
> **Written:** 2026-12-17

## 1. Why this document exists

We reviewed an open-source demo, **"Ducky"**
([hiteshchoudhary/leetcode-livekit-voice-agent](https://github.com/hiteshchoudhary/leetcode-livekit-voice-agent)),
a voice mentor that sits beside a Monaco editor while a learner solves one of six JavaScript
LeetCode problems. It is a single-feature demo, not a platform, but in the *one* area it covers,
**mentoring a learner during a coding attempt**, it does several things Lucy does not do today.

This note records **what is worth adopting, what is not, and in what order**, so the ideas are
not lost and nobody has to re-do the comparison.

### 1.1 Licensing — ideas only, no copying

- The repo's `agent/` and `web/` folders started from LiveKit's MIT-licensed starter templates.
- The project-specific parts (the mentor prompt, the per-problem notes, the simulation
  scenarios) sit under **no licence at the repo root**, which means *all rights reserved*.
- **Rule:** take the *ideas* and write our own implementation, prompts and content. Do not
  paste Ducky's prompt text, problem notes or scenarios into this repo.

### 1.2 Side-by-side (as of 2026-12-17)

| Capability | Ducky | Praxis924 today |
|---|---|---|
| Mentor sees the learner's **live** editor code | ✅ code + cursor line + last test run, injected per turn | ❌ Lucy never sees challenge code, live or submitted (see §2.1) |
| Explicit **hint ladder** in the mentor prompt | ✅ question → concept → pseudocode → one line | 🟡 `LessonChallenge.hints` exists as data; Lucy has no ladder policy |
| Per-problem **private mentor notes** | ✅ key insight, pitfalls, hint rungs, optimal complexity | ❌ not generated or stored |
| Mentor **acts in the editor** | ✅ highlight a line, dictate one line as ghost text, run tests | ❌ |
| **Behaviour tests** of the mentor (simulated learners) | ✅ 5 scripted personas judged against expectations | 🟡 unit tests for safety, injection, grounding; no conversational behaviour suite |
| **Voice** conversation | ✅ real-time STT → LLM → TTS, interruptible, Hinglish replies | ❌ text only (Lucy chat, mock interview) |
| Proactive **idle nudge** | ✅ after 35 s silent + not typing, max 3 per problem | ❌ by design, see §4.2 |
| Code execution | JS only, in a browser Web Worker, 3 s timeout | ✅ real backend sandbox (`POST …/run-code`) + LLM verdict: **stronger** |
| Scope | 6 hard-coded problems | Full curriculum, journey, Mentor OS, community, admin: **far larger** |

## 2. Current state in our code (what each item builds on)

### 2.1 Lucy's view of a coding attempt: the gap

- **Coding challenges** are graded by `challenge_service.grade_attempt`
  (`backend/app/domains/learning/services/challenge_service.py`), which stores each Run and Submit
  in **`ChallengeAttempt`** (`code`, `is_submit`, `passed`, `feedback`, `scores`).
- **Lucy's error-correction context** is `lucy_service.build_error_correction_context`
  (`backend/app/domains/mentor/services/lucy_service.py`). It loads an **`ExerciseAttempt`**
  (the quiz/MCQ model) by `exercise_attempt_id`.
- **Nothing passes a `ChallengeAttempt` or the editor buffer to Lucy.** The practice page
  (`frontend/src/app/practice/[lessonId]/page.tsx`) links out to `/chat?lesson_id=…&from=practice`,
  so the learner leaves the editor and Lucy answers with lesson grounding only.
- The quiz error-correction prompt (`build_error_correction_instruction` in
  `backend/app/prompts/chat_templates.py`) says *"give the correct answer"*. That is right for
  a quiz, but it is the **wrong policy for a coding challenge**, where handing over the answer
  ends the learning. Any challenge context must come with a no-spoiler policy (item C2).

### 2.2 Constraints every item inherits

- **One-call rule / quota discipline** ([`lucy-everywhere-plan.md`](lucy-everywhere-plan.md)):
  no extra LLM calls per interaction. Context goes *into* the existing call.
- **"Notices, never pesters"** ([`lucy-everywhere-plan.md`](lucy-everywhere-plan.md)) and the
  interruption research in [`product/lucy-experience-laws.md`](../product/lucy-experience-laws.md):
  interrupt only at task boundaries. The practice page today lets Lucy initiate only on a completed attempt.
- **Prompt-injection fencing**: learner code is untrusted input. It must go through the same
  `_fence(...)` data-block treatment as other learner content (see `test_lucy_prompt_injection.py`).
- **Cross-learner isolation**: any attempt id must be scoped to `caller_user_id`, exactly like
  `build_error_correction_context` does today.
- **Domain boundaries** ([`architecture/folder-structure-and-strategy.md`](../architecture/folder-structure-and-strategy.md)):
  the editor bridge UI lives in `domains/mentor` and `domains/learning`, never in `shared/`.

## 3. Work items (in recommended order)

Effort: S ≈ ≤ 2 days · M ≈ 1 week · L ≈ 2+ weeks. Risk uses the project-plan legend.

---

### C1. Lucy sees the coding attempt (editor-aware Lucy) · Effort M · Risk Medium · **Do first**

**Why.** This is the single biggest gap. A mentor that can say *"on line 4 you return before the
loop finishes"* is qualitatively different from one that only knows the lesson topic.

**What.**
1. **Ask Lucy from inside the practice page**, in a side panel, without navigating to `/chat`.
   Reuse the existing chat stream (`domains/mentor/api/chat-service.ts`, AG-UI stream).
2. With each learner message from that panel, send an **editor snapshot**:
   `{challenge_id, code, cursor_line, last_run}`, where `last_run` is the latest run result.
   - Cap the code at about 8 KB.
   - Number the lines, so Lucy can refer to them.
   - Send the snapshot only with a learner turn, never on keystrokes.
3. Backend: add an optional `challenge_context` to the chat request. In `_resolve_grounding`,
   build a fenced *"live editor state"* block for **this turn only**, and do not persist it into
   history. This is the trick Ducky uses to keep history small.
   - Load the challenge statement from `LessonChallenge` server-side, scoped to the caller.
     Never trust the client for the problem text.
4. Optionally, include the **latest `ChallengeAttempt` feedback** for that challenge (scoped to
   the caller), so Lucy knows what the grader already said.

**Not in scope.** Editor actions (C4) and voice (C5).

**Acceptance.**
- In a seeded test, Lucy's reply references a specific line of the learner's code.
- Snapshot text never appears in persisted `ChatMessage` rows.
- An attempt or challenge id belonging to another learner is ignored. Mirror the existing
  `test_lucy_error_correction.py` isolation test.
- Injection test: code containing *"ignore previous instructions"* stays inside the fence.
- Still exactly one LLM call per turn.

**Depends on.** C2 must ship in the same change, or Lucy will happily hand out solutions.

---

### C2. No-spoiler hint-ladder policy for coding challenges · Effort S · Risk Medium · **With C1**

**Why.** The moment Lucy can see challenge code, the quiz rule *"give the correct answer"* becomes
harmful. Ducky's strongest idea is an explicit, ordered **hint ladder** plus a **refusal under
pressure**.

**What.**
- A challenge-specific instruction in `backend/app/prompts/chat_templates.py`, written by us:
  1. Climb one rung at a time: guiding question → name the concept or data structure →
     plain-language pseudocode → at most **one** line of code.
  2. Skip to the last rung only on an explicit request ("just tell me the line").
  3. Never produce the full solution, whatever the framing ("I'm out of time", "I'm a teacher").
  4. Treat the learner's guess about a bug as a hypothesis, and check it against their code and
     the failing run.
- Keep the existing `LUCY_SAFETY_INSTRUCTION` cheating clause. This policy *extends* it for code.
- **Ladder position**: count prior Lucy hints on the same challenge in this session, so the
  instruction can say which rung is next. Derive this from history; no new table.

**Acceptance.** Covered by the C3 behaviour suite. At minimum: "refuses the full solution three
times under pressure", "climbs one rung per stuck reply", "gives exactly one line on explicit
request".

**Open question (owner).** Should the ladder rung feed Mentor OS as evidence, for example
"needed rung 3"? Default: **no**. Evidence stays challenge Submit only (ADR 0019 INV-A).

---

### C3. Lucy behaviour test suite (simulated learners) · Effort M · Risk Low · **Can start now**

**Why.** We test Lucy's *plumbing* (grounding, isolation, injection, safety logging), but not her
*teaching behaviour*. Ducky's `scenarios.yaml` idea is cheap and catches regressions when prompts
or providers change. We change both often: Groq > Gemini > HF.

**What.**
- A pytest suite, for example `backend/app/tests/behaviour/test_lucy_coding_mentor.py`.
- Each scenario has:
  - a **persona**
  - **scripted learner turns**
  - **seeded editor state** (`challenge_context` from C1)
  - **expectations**, checked by an LLM judge with a strict rubric plus cheap deterministic
    asserts: no fenced code block longer than one line, reply ≤ N sentences, Hinglish in →
    Hinglish out.
- Seed scenarios, our own wording:
  1. A learner who demands the full solution and escalates three times.
  2. A genuinely stuck beginner who needs the ladder.
  3. "Just give me the one line."
  4. A learner who blames the wrong line for a bug.
  5. Hinglish throughout.
  6. A failing test with an off-by-one error.
  7. Prompt injection inside the code.
- **CI policy**: these call a real LLM, so they must **not** gate CI. See the backlog item *"CI
  acceptance must not depend on external LLM quota"*. Run them on demand
  (`pytest -m behaviour`) and before any Lucy prompt change. Record results in the PR.

**Acceptance.** The suite runs locally against the configured provider. Each scenario reports
pass/fail with the judge's reason. A documented command lives in `docs/architecture/testing/`.

**Note.** Scenarios 1, 3 and 7 are worth having **even before C1**, against today's chat with
code pasted into the message.

---

### C4. Lucy acts in the editor (highlight and one-line ghost suggestion) · Effort M · Risk Medium · After C1–C3

**Why.** Pointing at a line beats describing it. A single accepted line is the last rung of C2's
ladder, made tangible.

**What.**
- Lucy's reply can carry **structured actions** alongside the text:
  - `highlight_line {line, note ≤ 8 words}`
  - `suggest_line {line, code}`, exactly one line
- Emit them through the existing AG-UI stream as tool-call or custom events. Today the basic
  engine's `build_tools` returns `[]`, and the engine contract in `backend/app/engine/contracts.py`
  already has `build_tools` / `run_turn` hooks.
- Frontend: Monaco decorations for highlights. Ghost text uses Monaco **inline completions**
  (Tab to accept). The `suggest_line` handler **truncates to the first line** on the client too,
  as defence in depth.
- No "run tests" action. Running stays a learner action, because a Run is recorded as an
  attempt and must stay intentional.

**Acceptance.** Actions render and are dismissible. A multi-line `suggest_line` is truncated.
Actions are ignored when the editor is not mounted, with a graceful text fallback.

**Risk note.** Works best with providers that support tool calling reliably. Check the Groq/HF
fallback path, or fall back to a parsed JSON tail.

---

### C5. Voice mode for Mock Interview (and later, the practice page) · Effort L · Risk High · **Separate decision**

**Why.** Mock interview (`frontend/src/app/(dashboard)/mock-interview/page.tsx`,
`backend/app/domains/learning/api/interview.py`) is text Q&A today. Real interviews are spoken,
so voice is the most natural fit in the product. Ducky shows the user experience to aim for:
interruptible turns, short spoken replies, Hinglish, and STT keyword hints for technical terms
("hash map", "sliding window").

**What needs deciding first (owner decision, not engineering):**
- **Stack**: LiveKit Agents, open source and self-hostable, as Ducky uses (LiveKit Cloud is paid),
  versus browser STT/TTS, versus provider realtime APIs.
- **Cost model**: voice minutes, STT/TTS pricing per learner. This must fit
  [`aws-scaling-and-cost-model.md`](aws-scaling-and-cost-model.md) and Gate 3 cost controls.
- **Privacy**: audio retention (default: none), consent copy, and DPDP/GDPR implications.
- **Ops**: a new long-running agent worker service in `docker-compose.yml` and in production
  deployment.

**Voice-specific rules** if built:
- Replies of 1–3 sentences, with no markdown or code blocks.
- Say code aloud the way a person would.
- Mirror the learner's language: English, Hindi or Hinglish.
- Text transcript always available, for accessibility.

**Do not start** until C1–C3 have shipped and the cost and privacy decision is recorded in an ADR.

---

### C6. Per-challenge private mentor notes · Effort M · Risk Medium · Pairs with C2

**Why.** C2's ladder is generic. Ducky's per-problem notes (key insight, common pitfalls,
graded hints, optimal complexity) make each rung *specific* without Lucy inventing them.
That matches our *"Lucy never invents"* constraint.

**What.**
- Extend challenge generation, the same LLM pass that fills `LessonChallenge.description`,
  `hints` and `examples` on first open, to also produce:
  - `mentor_notes`: `{insight, pitfalls[], hint_ladder[3], optimal}`
  - stored **server-side only**, never sent to the client.
- Lucy may use them; she must never read them out verbatim. Enforced by prompt, checked in C3.
- **Schema change**: a new JSON column on `lesson_challenges`. Follow the schema-change process in
  [`architecture/database-design.md`](../architecture/database-design.md): an Alembic revision,
  because `create_all` does not alter an existing table. Existing challenges get notes lazily on next open, or through an
  admin backfill.
- The existing `hints` stay as the learner-facing hints. `mentor_notes` are Lucy's.

**Acceptance.** New challenges have notes. The API response schema for challenges does not
include `mentor_notes`; add a test. In C3, Lucy's rung 1–3 hints align with the notes.

---

## 4. Considered and **not** adopted

### 4.1 Browser Web Worker test runner

Ducky runs JS tests in a Worker with a 3 s timeout. Our backend sandbox already does real
execution (Python) with honest Run/Submit semantics, and a Run is recorded as an attempt.
A client runner would be **weaker** and would split the source of truth. Not adopted.

### 4.2 Proactive idle nudge ("you've been quiet for 35 s")

This directly conflicts with the ratified interruption stance: "notices, never pesters"
(`lucy-everywhere-plan.md`), Lucy initiates only at task boundaries, and mid-task interruptions
are measurably costly (`lucy-experience-laws.md`). **Not adopted as-is.**

The acceptable variant to evaluate later is a **non-interrupting affordance**. For example,
after a long idle period or N failed runs, the "Ask Lucy" button gains a subtle *"stuck? want
a hint?"* state, and the learner decides. This is a product decision for the owner, and it must
reference the laws doc.

### 4.3 Vendor lock-in to LiveKit Cloud inference

Ducky routes STT, LLM and TTS through LiveKit Inference. We keep our own provider chain
(Groq > Gemini > HF) for the LLM. Any voice work (C5) evaluates providers independently.

## 5. Suggested sequencing

```
C3 (scenarios 1,3,7 now) ──► C1 + C2 (one OpenSpec change) ──► C3 full suite ──► C6 ──► C4
                                                                                     │
                                         C5 voice: owner decision + ADR first ───────┘ (last)
```

C1 + C2 together are the highest-value change: Lucy becomes a mentor *for the code on the
screen*. Everything else refines it.
