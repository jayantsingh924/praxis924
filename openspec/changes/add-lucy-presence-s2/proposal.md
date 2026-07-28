## Why

Lucy Everywhere Sprint 2 — the learning experience itself. Today Lucy owns the entry
journey (S1) and practice discovery (Topic Practice), but the place where learners spend
most of their time — the lesson and the challenge verdict — is mentor-silent: a lesson
opens with no connection to what the learner's evidence says, completes with no
acknowledgment of what changed, and a passed challenge shows a raw judge card.

**The owner's removal test governs every surface here** ("if Lucy were removed, would the
learner lose something important?"). Each surface below states its answer explicitly —
decorative Lucy is rejected by design.

## What Changes

- **One read-only endpoint** `GET /mentor/lesson-context/{lesson_id}` — the lesson's
  taught skills annotated with the caller's evidence state (bulk `get_state_views`, TP-7
  reason codes, TP-8 snapshot) + the lesson's eligible challenge (D6 gates). Zero writes,
  zero schema changes, ~3 queries.
- **Lesson intro by Lucy** (lesson viewer, top): what this lesson teaches *in canonical
  skill terms* and where the learner's evidence stands on it — exploratory framing below
  the floor (D-1), decay-honest when faded, "new ground" when untouched.
  *Removal test: without it the learner loses the connection between this lesson and
  their own evidence — the core mentor value.*
- **Lesson outro by Lucy** (lesson viewer, completed state): acknowledgment + the honest
  next action — this lesson's challenge when eligible ("confirm it in code", D-3 nudge)
  else the next lesson.
  *Removal test: without it the learner loses the "what now, and why" — they're left with
  a checkmark instead of direction.*
- **Challenge feedback reframed** (practice workspace verdict card): Lucy frames the
  existing judge output — verdict, feedback, sub-scores — and adds the evidence meaning of
  a pass ("this counts as code evidence toward {skill}") strictly from context data.
  **No second LLM evaluation (Article III, F4)** — presentation of the same verdict.
  *Removal test: without it the learner loses what the pass MEANS for their skill graph.*
- **Next recommendation after the lesson**: the outro's next-action IS this item —
  composed from the lesson's eligible challenge and the existing sibling-lesson
  navigation; no new selection logic (the planner remains the only recommender of
  cross-lesson priorities).

### Explicitly NOT in this change

No LLM calls (all Sprint-2 surfaces are hot paths — Article VI.1; the cached lesson-outro
LLM variant stays a Sprint-3+ option per F1). No planner or policy changes. No daily-plan
page, readiness, or summaries (Sprint 3). No dashboard/nav work (Sprint 4). No writes.

## Capabilities

### Modified Capabilities
- `lucy-presence`: extends from the entry journey to the learning loop — lesson intro,
  lesson outro with next action, and evidence-framed challenge verdicts.

## Impact

- Backend: `api/v1/mentor.py` + a small `mentor_delivery` (or practice_service) read
  composition; schema-freeze test; unit tests for gates/annotation/read-only proof.
- Frontend: lesson viewer intro/outro cards; workspace verdict reframe; `lucy-voice.ts`
  grows a lesson-surface section (still the single copy home).
- e2e: lesson-surface walkthrough (fresh learner: intro "new ground" framing → complete →
  outro next-action; verdict frame), desktop + 375px.
- Risk: low-moderate — the lesson viewer is high-traffic; intro/outro are additive cards
  with the presence card's silent-absence discipline (fetch failure ⇒ no card, never an
  error surface).
