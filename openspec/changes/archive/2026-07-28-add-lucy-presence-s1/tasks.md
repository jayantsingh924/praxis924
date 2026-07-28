> Owner-approved program (Lucy Everywhere, Sprint 1) — implementation GREENLIT with the
> Sprint-0 constitution in force (ADR 0023; design cites articles per surface). Binding:
> zero backend changes, zero LLM calls, onboarding state machine + PATCH contract frozen,
> copy only in `lucy-voice.ts`.

## 1. Copy module

- [x] 1.1 `frontend/src/lib/lucy-voice.ts`: welcome copy, per-step prompts, acknowledgment maps (goal/experience/track/focus/timeline values), starting-frame copy — Article V honesty lines verbatim
- [x] 1.2 Unit tests: every selection value has an acknowledgment; no banned words (mastery claims) anywhere in entry copy; honesty lines present

## 2. Onboarding re-presentation

- [x] 2.1 Welcome beat as step 0 of `/onboarding` (skippable), Lucy avatar + intro
- [x] 2.2 Wrap existing steps as Lucy exchanges (prompt above, existing control, ack below on selection) — state machine and validation untouched
- [x] 2.3 Contract freeze: e2e/unit assertion that the completed-onboarding PATCH payload shape is identical to today's

## 3. Starting-plan frame

- [x] 3.1 Dashboard warming-up card: Lucy-framed starting point (chosen track's first path + first lesson from the learner projection); evidence-holders keep the existing plan card unchanged
- [x] 3.2 Copy separates knowledge kinds explicitly (curriculum-known vs learner-unknown) per S1-4

## 4. Verification

- [x] 4.1 Full suite + `next build` green
- [x] 4.2 e2e: register → welcome → conversation (all steps) → dashboard frame; desktop + 375px; zero runtime errors; no horizontal overflow
- [x] 4.3 Dev walkthrough on real stack; screenshots for the owner review

## 5. Close-out

- [x] 5.1 validate --strict · PR · CI · owner merge call · archive after deploy
- [x] 5.2 plan/CHANGELOG close-out; Sprint 2 OpenSpec follows the same pattern
