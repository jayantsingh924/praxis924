# Mission Current State Report — LJX Phase A discovery (2026-08-05)

> Step 1 of the owner's Phase A process: **verify before designing.** No design, no
> code — this reports what exists, verbatim from the repo at `b4298cd`. The Phase A
> design brief (Step 2) builds on these facts.

## 1. ADR 0025 — status

**Accepted (owner-ratified 2026-07-30), design-complete, code-absent.** The normative
contract exists at `docs/plans/mission-composer-contract.md` (267 lines: P1–P2, §F
foundation chain, D1–D10 + ruled OQs). Key bindings for Phase A:

- **P1** never stranded, never steered — every step has a visible reason, always
  declinable. **P2** onboarding personalizes the first mission; observation every one
  after.
- **D1/D10** mission is deterministic, **derived on read, day-pinned** — explicitly
  **no stored mission table**, no LLM; changes only via "Refresh Plan" or next cycle.
- **D2 v1 contents:** Continue Lesson + 1–2 engine recommendations (full
  because-chains) + 3–5 review MCQs; time budget is an upper bound, never a prediction.
- **D3** `because` required, `skippable` always true; cold start = honest warming-up.
- **D8/D9** closure is a deterministic reflection under promise-safety; **success =
  evidence produced, not items completed**; completion rate is never a KPI.
- Named implementation shape: **"Today's Mission dashboard card backed by
  `GET /mentor/mission`."**

## 2. `/mentor/mission` — does it exist?

**No.** Verified: zero hits for `mentor/mission`, `mission_composer`,
`MissionComposer`, `Today's Mission` across `backend/app` and `frontend/src` on main.
The "file mid-edit in Builder session" note (2026-07-30 memory) **never landed** — there
is no in-flight code to collide with. The coordination risk the owner flagged resolves
to: *the contract doc is the only artifact; Phase A starts from a clean slate against
it.*

## 3. The existing planner — and the report's headline finding

What exists today is the **Spec 5 Action Planner** (`planner_service`), a *different*
planner from the Mission Composer:

| | Spec 5 daily plan (built) | Mission Composer (ADR 0025, unbuilt) |
|---|---|---|
| Storage | **Persisted** `learner_daily_plan` row per UTC day (INV-36: stable within the day) | **No stored table** — derived on read, day-pinned (D1) |
| Unit | Skill items: `{skill_id, skill_name, kind, reason, est_minutes}` | Mission items: Continue Lesson + recommendations + review MCQs, each with `because` + `skippable` |
| Consumer today | Lucy presence only (`today_focus` in `/mentor/presence` → greeting, launcher dot, compact cards) — **no surface renders it as a task list** | None (unbuilt) |
| Anchors | Skills (via diagnosis buckets) | Acts (lesson to continue, recs, reviews) |

**⚠ Headline finding: the "one planner" ruling (LJX-R1) has TWO candidate spines that
do not currently agree.** The daily plan is skill-centric and persisted; the Mission
contract is act-centric and deliberately unstored. The Phase A design brief must
resolve this explicitly — candidate resolutions to put before the owner:
(a) Mission Composer *consumes* the daily plan as one input and becomes the single
learner-facing "today" (daily plan demoted to internal engine output);
(b) the daily plan is *superseded* by the composer (with presence's `today_focus`
re-pointed at the mission);
(c) both persist with a documented ownership split (risk: the two-planners drift this
whole arc exists to prevent).
Either way, **presence (`today_focus`) must end up reading the same spine the mission
renders** — otherwise Lucy's dot and the mission list can disagree about "today."

## 4. Existing response schemas Phase A will touch

- **Daily plan item** (in `learner_daily_plan.items` JSON): `skill_id`, `skill_name`,
  `kind` (`review|practice|varied_practice|fix_prerequisite|teach`), `reason`,
  `est_minutes` (+ plan-level `est_minutes`, `engine_version`, `rule_version`).
- **Presence** (`GET /mentor/presence`): `lead`, `warming_up`, `greeting_seed`,
  `today_focus[]` (PresenceItem: skill + attached in-track lesson/challenge links,
  `progressed`), `est_minutes`, `continuity[]`.
- **Resume/act** (`GET /learner/state`): `next_action {act, lesson_id, reason_code,
  certainty}` — the dashboard card's current source; remains the Authority for "the
  one next act" regardless of mission shape.
- **Roadmap** (`GET /roadmap`): track-validated weeks→tasks (lesson-linked). The
  Learning Journey's Mode 2/3 material; **not** a "today" source.
- **Recommendations** (`GET /mentor/recommendations`): derived on read, because-chains
  down to attempt ids — the engine output D2 says missions include. Track-scoped since
  the audit.
- **Review queue** (`GET /progress/review-queue`): due lessons, track-labeled — the
  source for D2's "3–5 review MCQs" selection.

## 5. Existing consumers that must not fork

- **Dashboard:** Journey card (Resume act — stays; mission never replaces the
  Authority's single-act answer), Lucy greeting (presence), Mentor Notes
  (observations). Phase A adds the compact mission render.
- **Learning Journey (roadmap page):** currently renders roadmap weeks only. Phase A
  adds the expanded mission render (Mode 1 / Today, default landing per charter).
- **Lucy presence:** greeting + launcher dot read `today_focus` — re-point per §3.

## 6. Cross-session / repo coordination facts

- Root checkout is on `docs/design-benchmark-chai` (parallel session); all LJX work
  stays in the `~/praxis924-main-wt` worktree on `main`. No mission-related files are
  mid-edit anywhere on main.
- A separate arc's memory notes GenAI curriculum work merged to a **local** main held
  ~22 commits ahead of origin (deliberate hold — push = deploy). Phase A
  implementation should confirm with the owner *when* that push lands relative to LJX
  slices, so the two arcs don't interleave on origin/main mid-slice.
- Frozen constraints unchanged: Journey Authority / Learner State / Track Scope
  (four-condition rule), Dashboard IA D7 (consumers never derive), Mentor Notes card,
  Voice Guide. The Mission Composer was *designed* as an ADR 0024 consumer — it fits
  inside these freezes by construction.

## 7. What Step 2 (design brief) must therefore contain

Per the owner's directive: the one-planner/two-renderers diagram grounded in §3's
resolution; every field documented (Mission, Headline, Reason, Tasks, Reviews,
Challenge, Progress, Completed/Empty/Loading states); the **Mission Philosophy**
section (should-never / should-always); state diagrams; acceptance = **5-second
confidence + 30-second execution** tests; implementation slices. Owner review before
any code.
