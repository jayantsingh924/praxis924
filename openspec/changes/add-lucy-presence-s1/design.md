## Context

Sprint 1 is the entry journey: welcome → conversation → goal → starting frame. Everything
is frontend presentation over existing contracts (onboarding PATCH, learner projection,
presence). Constitutional citations per surface are listed — review checks them (ADR 0023
Article VII).

## Decisions

### S1-1 — The wizard's state machine survives; only its skin changes

`/onboarding` keeps its exact steps, fields, validation, and PATCH payload. The
re-presentation wraps each step as a Lucy exchange: Lucy's prompt (deterministic), the
existing input control, and on selection a one-line acknowledgment keyed on the chosen
value from a copy map. *Alternative — rebuild onboarding as a message-thread UI:* rejected;
higher risk on the most fragile funnel, zero data gain (F2's whole point).
[Articles I.1, VI.1]

### S1-2 — `lucy-voice.ts`: one copy module for the entry journey

The `practice-framing` pattern extended: prompts, acknowledgments (keyed by
goal/experience/track/focus/timeline values), welcome copy, starting-frame copy — all in
one testable module. No sentence lives in a component. Copy rules enforced there: no
mastery language anywhere in Sprint 1 (the learner has zero evidence by definition), no
exclamation-mark cheerfulness inflation, honesty lines verbatim from Article V.
[Article VI.4]

### S1-3 — Welcome is a beat, not a gate

The welcome renders as the first step of `/onboarding` (step 0), not a separate route —
no new redirect logic in the auth flow, nothing else to keep consistent. Skippable
("let's just start") because a mentor who forces a speech isn't one.
[Articles I.3, V.1]

### S1-4 — The starting-plan frame is navigation, not recommendation

Cold-start learners have no plan (correct — no evidence). The dashboard's warming-up card
gains a Lucy-framed starting point: the chosen track's first path and its first lesson,
read from the learner projection (public catalogue data). The copy explicitly separates
knowledge kinds: *"I don't know your skills yet — but I know the curriculum. Start here;
from your first lesson onward, I start learning you."* No mastery claim, no fabricated
personalization — prime-directive compliant because the catalogue IS something Mentor OS
knows. Learners WITH evidence see the existing plan card unchanged.
[Prime directive; Articles II.2, V.1]

### S1-5 — Zero backend changes, enforced

No new endpoints, no field changes, no writes beyond the existing PATCH. The e2e test
asserts the PATCH payload shape is byte-compatible with today's (the wizard's contract
freeze).

## User flow

```
Register ──► /onboarding
             ┌────────────────────────────────────────┐
             │  [Lucy avatar]                          │
             │  "Hi — I'm Lucy. I'm your mentor here. │
             │   I don't know you yet. That changes    │
             │   the moment you start."                │
             │            [ Meet Lucy → ] [ Skip ]     │
             ├────────────────────────────────────────┤
             │  L: "What brings you here?"             │
             │  ( goal options — existing )            │
             │  L-ack: keyed to choice                 │
             │  … experience · track · focus · time …  │
             └────────────────────────────────────────┘
                              │ PATCH (unchanged)
                              ▼
             Dashboard — warming-up card, Lucy-framed:
             "I know the curriculum; I don't know you
              yet. Start: {first path → first lesson}.
              From your first answer on, I'm learning."
```

## Risks / Trade-offs

- First-run funnel is sensitive — mitigations: state machine untouched (S1-1), PATCH
  contract frozen by test (S1-5), e2e covers the full path both viewports.
- Copy volume is the real work; concentrating it in `lucy-voice.ts` keeps review a
  read-through, not a component hunt.
