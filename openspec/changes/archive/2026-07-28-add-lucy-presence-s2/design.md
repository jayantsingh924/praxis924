## Context

Sprint 2 brings Lucy into the learning loop. Constitutional citations per surface (ADR
0023 Article VII) and the owner's removal test are stated inline. One new read-only
endpoint feeds all three surfaces; everything else composes shipped pieces.

## Decisions

### S2-1 — One context endpoint for the whole lesson surface

`GET /mentor/lesson-context/{lesson_id}` (auth-bound, published-lesson-gated like every
learner lesson route):

```
{
  policy_version, generated_at,                  // TP-8 snapshot
  lesson_id,
  skills: [{ skill_id, name, state, rung,        // the lesson's taught skills
             provisional, attempts, reason_codes }],   // (content_item_skills → bulk
                                                       //  get_state_views → TP-7 codes)
  challenge: { challenge_id, title } | null      // this lesson's eligible challenge
}                                                //  (D6 gates, deterministic pick)
```

Three queries: taught skills, bulk state views, eligible challenge. Read-only by
construction. Intro, outro, and verdict-frame all consume this one response — one fetch
per lesson visit, cached client-side for the page's lifetime.
[Articles II.2, VI.4 · reuses TP-7/TP-8 vocabulary unchanged]

### S2-2 — Intro framing is the practice-framing module's vocabulary, extended

The intro says two things, both facts: (1) what this lesson teaches, in canonical skill
names; (2) where the learner's evidence stands, using the SAME framing tiers Topic
Practice ships (exploratory below soft; decay-honest; provisional-as-early-signal; "new
ground" for no-evidence). No new claim types are invented — the lesson surface reuses the
ratified copy rules so Lucy cannot say something here she wouldn't say on /practice.
*Removal answer: the learner loses their evidence-position for the lesson.*
[Articles II.2-3, VI.1; D-1/D-3]

### S2-3 — Outro's next action is composed, never selected

Priority (pure composition, no new recommender): this lesson's eligible challenge
(D-3 nudge: "confirm it in code") → else next sibling lesson (the viewer's existing
neighbor data) → else back to the lesson list. The planner remains the only cross-lesson
prioritizer; the outro never reaches outside the lesson's own scope for a recommendation.
*Removal answer: the learner loses direction at the exact moment they're ready to act.*
[Prime directive; Article II.1]

### S2-4 — Verdict reframe adds meaning, never judgment

The workspace verdict card gains Lucy's frame: her mark + one deterministic line derived
from (verdict, lesson-context skill): pass ⇒ "this counts as code evidence toward
{skill}" (or, untagged lesson ⇒ no evidence line — NULL-honesty); fail ⇒ Article V
no-guilt framing ("the judge's notes below are the useful part — evidence isn't a
verdict on you"). The judge's feedback/sub-scores render exactly as today. **No second
LLM call — banned (Article III.1, F4).**
*Removal answer: the learner loses what the result MEANS for their skill graph.*

### S2-5 — Silent-absence discipline on a hot page

The lesson viewer must never degrade because Lucy couldn't load: context-fetch failure ⇒
no cards (presence pattern), lesson renders exactly as today. The intro renders only
after data arrives — no skeleton flash (ambient presence doesn't shout).
[Article I; the shipped `useMentorPresence` discipline]

## Owner refinements at approval (2026-07-28 — binding)

### S2-6 — Intro connects Past → Current → Next Milestone

The intro is a three-beat arc, all composed from data the viewer already holds (previous
sibling lesson + its completion state, this lesson, next sibling / path progress):
*"Tumne {prev} samajh liya → aaj {current} → iske baad {next milestone}."* When the
previous lesson isn't completed, the past beat softens honestly (never claims completion
that didn't happen). Zero backend additions — sibling/progress data is already fetched.

### S2-7 — Outro always offers up to THREE explained choices

Continue the path (next lesson) · Try the challenge (when eligible) · **Review a weak
skill** — shown ONLY when a taught skill's reason codes include `WEAK_SKILL` or
`DECAY_REVIEW` (links to its Topic Practice page). Lucy explains each choice in one line;
she never forces one. Fewer than three render when data doesn't support them — options
are earned by evidence, not padded.

### S2-8 — Every verdict follows What happened → Why it matters → What next

The frame's fixed skeleton: WHAT (verdict, judge's words untouched) → WHY (evidence
meaning for the tagged skill; NULL-honest when untagged) → NEXT (one composed action).
Maintained for pass and fail alike (fail's WHY = the judge's notes are the value; no
guilt).

### The Lucy Presence Test (owner, global for S2–S5)

Every surface must answer YES to all three, and the PR review note records the answers:
**Is it truthful? Is it useful? Is it actionable?** A surface that is only motivational
gets removed.

## Risks / Trade-offs

- Lesson viewer is the highest-traffic page — one added fetch, silent-absent on failure,
  no layout shift for the article body (intro card above content, fixed placement).
- Untagged lessons (most of the catalogue today) get a skill-less intro — the copy
  handles it honestly ("this lesson isn't wired into my skill map yet") rather than
  hiding Lucy, so coverage growth lights it up naturally. Removal test still passes: the
  outro's next-action works for every lesson.
