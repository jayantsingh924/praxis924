# Dashboard Deletion Proposal — Sprint 2, first deliverable (2026-08-05)

> **STATUS (2026-08-05, end of day): ✅ ACCEPTED — Sprint 2 First Pass passed the
> owner's 3-second test on production** (clarity, truthfulness, contradictions,
> simplicity, hierarchy, production quality: all pass). Owner's four follow-up
> observations, routed by scope:
> 1. Lucy's greeting is generic → **Sprint 4 (Mentor Experience)** — progress-aware
>    presence copy is literally that sprint's theme; not patched piecemeal here.
> 2. Greeting vs Mentor Notes role overlap (motivation vs diagnosis) → **Sprint 4**,
>    same reasoning — role separation is a voice/presence design decision.
> 3. XP tile visual weight → **done in this pass** (amber → muted; XP stays, stops
>    shouting).
> 4. Recently (grouping + track badges) → praised, no action.
> Plus one future-sprint note (owner: "abhi zaroori nahi"): visually unify Lucy and
> Mentor Notes into one section.
>
> Original status: RULED (R1–R5, all approved) and IMPLEMENTED — slices
> (a) `1be86d6`, (b) `151d103`, (c) `91f8736`, plus a verification-caught 375px
> responsive fix. Net −247 lines, zero additions beyond the one quiet zero-state line.
> Verified in browser at 1280px and 375px on new-account and active-account states;
> owner's own 3-second test on production is the final acceptance.
>
> Standing Sprint 2 rules from the ruling: the **three-questions rule** (every element
> answers "where am I / what next / how am I progressing" or doesn't belong) and **no
> replacement syndrome** (deleted space stays empty unless an addition independently
> earns its place).
>
> Original brief: every element classified *REMOVE / MERGE / RELOCATE / RENAME /
> UNTOUCHED* with justification against the 3-second clarity test. Mantra:
> **"Remove. Don't add."**
>
> **The 3-second test** (owner): a learner landing on the dashboard must, within three
> seconds, know (1) where they are, (2) what to do next, (3) how to do it — one primary
> action, no competing voices.
>
> **Frozen constraints this proposal works inside:** the Dashboard IA contract (D1–D7,
> tag `dashboard-ia`) — temporal-only hierarchy, Journey Authority consumer, no
> structural browse; and the Learner State freeze (2026-08-05). Nothing here re-derives
> state. Where a change would alter the IA contract's element *order*, it is flagged as
> an owner ruling under freeze condition 4 (intentional redesign), not assumed.

## Current inventory → classification

| # | Element (code) | Classification | Justification |
|---|---|---|---|
| 1 | **Today's Journey / Continue card** (`todays-journey`) | **UNTOUCHED** | The page's answer to all three 3-second questions. Sole primary CTA (D3). Recently hardened; leave it alone. |
| 2 | **Lucy greeting** (`LucyHost`, voice-only) | **UNTOUCHED** | One voice line, contract D2. The mentor's presence *is* the differentiator. |
| 3 | **Zero-state stat tiles** — "Evidence collected 0 / First insight: After lesson one / Consistency: Starting" | **REMOVE** | Three tiles of nothing for exactly the learner who most needs clarity. Lucy's greeting already says "I'm still learning how you learn" — the tiles repeat it as furniture, and this block produced the contradictory-copy class twice. A new learner's dashboard should be: journey card + Lucy. Nothing else claims attention. |
| 4 | **Active-state tile: "Completion %"** | **REMOVE** | Duplicate fact: tile 1 already shows `Python Basics 1/9`; tile 2 renders the same number as a percentage. Two tiles, one fact — delete the derived one. |
| 5 | **Active-state tiles: path progress, XP/Level, Streak** | **UNTOUCHED** (3 tiles remain) | Real, distinct, earned numbers; each answers "where am I" differently (position / accumulation / habit). |
| 6 | **Mentor Notes card** (`MentorNotesCard` + "Practice it now") | **UNTOUCHED** in content; **owner ruling requested on position** | The owner's Sprint 2 scope names "mentor prominence." Today it sits 4th, below the stat tiles. Proposal: swap blocks 3↔4 so the mentor's insight outranks raw numbers. This changes the IA contract's 1-2-3-4-5 order → explicitly an intentional-redesign ruling, not assumed. |
| 7 | **"Your week, as I measured it"** (`LucyNarrative` inside `LucyMentorHome`) | **REMOVE from dashboard** (stays on /progress) | Verified duplicate: the identical component renders on `/progress` ("the story in Lucy's words," its stated home). On the dashboard it is a second Lucy-analysis block directly under Mentor Notes — two mentor voices back-to-back, and the weekly retrospective is temporal *history*, which /progress owns. One surface, one copy. |
| 8 | **Readiness card** (inside `LucyMentorHome`) | **RELOCATE to /progress** | Readiness is a measurement trend, not a "what now" — same argument as #7. Keeps the dashboard's mentor block to exactly one thought + one action. |
| 9 | **Recently / timeline** (`LucyTimeline recent={3}`) | **UNTOUCHED** | Three items, labeled, honest, freshly battle-tested. Lucy's visible memory earns its slot. |
| 10 | **Leaderboard tab** (+ "Follow Friends" empty state) | **REMOVE from dashboard** | Social comparison is not the learner's journey (the owner's earlier IA pass deleted the peer-activity feed with exactly this reasoning — this tab is the same idea wearing a tab). Leaderboard remains reachable from social surfaces; the dashboard stops hosting it. |
| 11 | **Badges tab** (`BadgesPanel`) | **REMOVE from dashboard** (already lives on /progress) | Verified duplicate: `AchievementGrid` renders on `/progress` with full context (XP, ring, streak). The tab's own "View all" button already points there — the dashboard copy is an admission it belongs elsewhere. |
| 12 | **Shortcut chips** — "Your Roadmap", "Mock Interview" | **UNTOUCHED** | The quiet structural escapes the IA contract requires (D3); with #10/#11 gone they become the only tab-row survivors — **RENAME the row's visual treatment** (plain chips, no tab semantics) since nothing toggles anymore. |
| 13 | **Credo line** — "Nothing here is guessed. Everything grows from evidence." | **REMOVE** | It speaks about the product to the learner. True — but the dashboard should *demonstrate* it, not claim it. Manifesto lines belong in marketing surfaces. (Owner-taste call; cheap to keep if loved.) |
| 14 | **Install prompt banner / beta banner** | **UNTOUCHED** | Functional, already suppressed on focus surfaces, not dashboard-owned. |

## What remains after all rulings (the 3-second dashboard)

```
1. Today's Journey card        ← the one primary action
2. Lucy (one voice line)
3. Mentor Notes (one thought, one "Practice it now")   [pending order ruling: above tiles?]
4. Three real tiles (position · XP · streak)           [zero-state: nothing at all]
5. Recently (3 labeled items)
6. Two quiet chips (Roadmap · Mock Interview)
```

Six things, one voice, one CTA. A brand-new learner sees exactly two: the journey card
and Lucy.

## Deletion accounting

- **Removed outright:** zero-state tile block (3 tiles), Completion% tile, weekly
  narrative (dashboard copy), Leaderboard tab + Follow Friends block, Badges tab,
  credo line — **7 elements deleted, 0 added.**
- **Relocated:** readiness → /progress.
- **Renamed/reshaped:** tab row → plain chips.
- **Untouched:** journey card, Lucy, 3 real tiles, Mentor Notes (content), Recently,
  shortcuts, banners.

## Owner rulings requested (before any code)

1. **R1 — Mentor prominence:** approve swapping Mentor Notes above the stat tiles?
   (IA-contract order change → intentional-redesign condition.)
2. **R2 — Zero-state:** approve "nothing at all" for the no-evidence state (vs. keeping
   one single quiet line)?
3. **R3 — Leaderboard:** approve full removal from dashboard (stays reachable
   elsewhere), or demote further (e.g., a chip) instead?
4. **R4 — Credo line:** delete or keep?
5. **R5 — Slice order:** proposal is one slice per ruling-group: (a) removals #3/#4/#13,
   (b) tabs #10/#11/#12, (c) mentor block #6/#7/#8. Each slice: L0 typecheck + one
   targeted browser pass at 375px and desktop, per the testing policy — no full-matrix
   runs for card deletions.
