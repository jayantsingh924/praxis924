## Context

Pure composition over shipped primitives: `lesson_challenges.skill_id` (the topic index),
`StateView` (rung/provisional/state), D6 eligibility gates, `stats_for_user`-style attempt
annotation. The Recommendation Policy constitution is binding; the design's job is to keep
this slice boring.

## Decisions

### TP-1 — Discovery is skill-first over ALL canonical skills with eligible content

`GET /practice/skills` lists every canonical skill that has ≥1 eligible challenge —
including skills the learner has never touched (state annotates as `unknown/silent`, and
D-1 framing makes that honest: "find out where you stand"). *Alternative — only tracked
skills:* rejected; Topic Practice is a discovery surface, and hiding untouched topics
would make it a mirror of the dashboard instead of a practice catalogue. Conservatism
(R6) applies to CLAIMS, not to content visibility.

### TP-2 — Eligibility is exactly the D6 gates, evaluated server-side

Eligible challenge ≡ `lesson.status == published AND challenge.is_generated == True` —
the same non-negotiable pair `_attach_challenges` ships. Never an ungenerated challenge
(first-open 503 trap). Framework-specific skills are excluded from the index (canonical
tier only — the controlled vocabulary is the learner-facing taxonomy).

### TP-3 — S4 ordering is computed in SQL-stable Python, not the database

Order: unsolved-first → difficulty rank (Easy < Medium < Hard) → `(lesson_id,
order_index, id)` tie-break. "Unsolved" is per-caller, so the sort happens after
annotation, in Python, over an already-bounded list (a skill's eligible pool is dozens,
not thousands). Deterministic for identical inputs — same list on refresh (mirrors
INV-36's spirit).

### TP-4 — The API ships state DATA; the frontend owns policy COPY

Responses carry `rung`, `provisional`, `state`, `attempts` — never pre-baked English.
D-1/D-3 copy lives in one frontend module (`practice-framing.ts`) mapping
`(rung, provisional)` → framing tier, so wording iterates without an API change and the
copy rule has exactly one home. The API contract is the policy-relevant *facts*.

### TP-5 — Bulk annotation, two queries per request

`GET /practice/skills`: one aggregate over eligible challenges grouped by skill (+counts),
one over the caller's passing submits grouped by skill. Detail endpoint: one for the
skill's eligible challenges (joined to lesson id/title), one for the caller's attempts
over those challenge ids (new `challenge_repository.stats_for_user_by_challenges`). No
per-row queries; presence-endpoint discipline applies.

### TP-7 — Explainability via reason codes (owner enhancement E1, required)

Every skill entry carries deterministic `reason_codes` — machine facts, mapped to
sentences ONLY in the frontend framing module (TP-4 extended). Code set, derived from the
already-annotated StateView (no extra queries, no diagnosis run on this surface):

| code | derived when |
|---|---|
| `NO_EVIDENCE` | no state row / zero attempts |
| `BUILDING_EVIDENCE` | attempts > 0 but rung < soft (below assertion floor) |
| `WEAK_SKILL` | state == weak AND rung ≥ soft (evidence-backed weakness) |
| `NO_CHALLENGE_EVIDENCE` | provisional == True (MCQ-only — nudge toward code) |
| `DECAY_REVIEW` | p_known ≥ 0.6 AND retrievability < 0.7 (mirror of the diagnosis decay rule) |
| `ON_TRACK` | none of the above |

Codes are additive-only vocabulary (schema-freeze test covers them). The UI's "Why am I
seeing this?" renders from codes + counts — never free text from the API.

### TP-8 — Recommendation snapshot metadata (owner enhancement E2)

Both responses carry `policy_version` (the ratified policy identity,
`recommendation-policy-v1`), `generated_at` (UTC), and the response is derivable from
those + the learner's stream — so "kal kuch aur recommend hua tha" is reproducible by
replaying state at that time. No new persistence: discovery is a stateless read; durable
per-item tracking already exists on plan items (`recommendation_id`, D35).

### TP-9 — Empty state is discovery, never blankness (owner enhancement E3)

A zero-evidence learner sees the full topic catalogue with every card in exploratory
framing under a header of the form "Explore these topics to start building evidence" —
no claims, full discoverability (Conservatism applies to claims, not visibility). The
index API is learner-independent in its *content* (TP-1), so this is a framing rule, not
a data rule; the spec pins it so the UI can never regress to an empty screen.

### TP-6 — Routing: `/practice` index + `/practice/topics/[skillId]`, workspace untouched

Next.js resolves the static `topics` segment before the dynamic `[lessonId]`, so the
existing workspace keeps its URL space. A challenge card links to
`/practice/{lessonId}?challenge={challengeId}` — the workspace already exists; if it lacks
challenge preselection via query param, adding it is in scope as a parameter, not a
redesign. Mobile rules from CLAUDE.md apply (no fixed heights without variants, wrap-safe
toolbars, bottom-nav clearance).

## Risks / Trade-offs

- **Thin pools look thin** (a skill may have ~6 challenges today). Policy: show real
  counts, never fake depth — pool growth is a content decision (recorded in the V2
  drafts). Accepted.
- **Two curricula only** — .NET/Vue arrive via adapter mappings and appear here with zero
  code change (the index is data-driven). That is the point.
- **Response schema is a new public learner contract** — schema-freeze test included so
  additive-only evolution is enforced from day one.
