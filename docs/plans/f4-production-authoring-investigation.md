# F4 investigation — is production authoring intentional, and which option fits?

Status: **investigation/design only — no code changed, no production action, nothing committed.**
Scope per `docs/project-plan.md` (F3→F2→F4 sequence) and
[`docs/architecture/content-lifecycle-audit.md`](../architecture/content-lifecycle-audit.md) F4
finding: *"Generation is not environment-gated. `CONTENT_AUTHORING_ENV` gates exactly one thing —
`/sync/push`. Every generate route works in production, so production can author content it is
then forbidden to canonicalise."*

## 1. Generation endpoints that work in production today

All of these are plain admin routes with `require_admin` only — no environment check. All write
the DB directly (`backend/app/api/v1/admin.py`):

| Route | What it does |
|---|---|
| `POST /frameworks/{fw_id}/generate-metadata` | AI-drafts framework name/description |
| `POST /frameworks/{fw_id}/plan-lessons` | AI-plans a whole Learning Path's lesson list |
| `POST /frameworks/{fw_id}/apply-lesson-plan` | Creates lesson draft rows from an approved plan |
| `POST /frameworks/{fw_id}/generate-all` | Bulk-generates every lesson in a Learning Path |
| `POST /content/{content_id}/optimize` | Improves `raw_content` seed text |
| `POST /content/{content_id}/generate` | Generate/regenerate one lesson (standard or `use_research=true`) |
| `POST /content/{content_id}/fill-gaps` | Token-frugal regenerate of missing sections/exercises |
| `POST /content/{content_id}/challenges/regenerate` | Regenerates the coding-challenge set |
| `POST /content/sections/{section_id}/revise` (+`/preview`) | AI-revise one section |
| `POST /content/{content_id}/revise` | AI-revise a whole lesson into a draft (`LessonRevision`) |
| `POST /content/exercises/{exercise_id}/revise` | AI-revise one exercise |
| `POST /content/generate-batch` | Bulk research-or-standard generation across many lessons |

That is the **entire admin content-authoring surface** — not a peripheral feature. It's what the
`/admin/content/{id}` page and the framework-level "Generate all" button call.

## 2. What `CONTENT_AUTHORING_ENV` actually gates today

Exactly **one** enforcement point, `admin.py:206` inside `sync_push`:

```python
if not settings.CONTENT_AUTHORING_ENV:
    raise HTTPException(403, "Push (DB → canonical pool) is disabled: this is not an authoring environment.")
```

Plus one read-only reporting use, `content_sync.capabilities()`:

```python
authoring = bool(settings.CONTENT_AUTHORING_ENV)
return {"can_pull": True, "can_push": authoring, "environment": "authoring" if authoring else "production"}
```

`SyncPanel.tsx` reads `capabilities()` and shows an `environment` badge (production =
emerald-colored badge, not an error/warning state) — so the frontend already has language for
"you are in production" and treats it as a normal, expected state, not something to warn about.
Confirmed by grep: `CONTENT_AUTHORING_ENV` does not appear anywhere in `content_generation.py`,
`generation_workflow.py`, or any of the 12 routes in §1.

## 3. Is production authoring an intentional requirement, or just possible?

**Evidence points to "currently real and relied-upon", not merely "technically possible."** Three
independent signals, found without needing to ask:

1. **`docs/ops/sre-troubleshooting-playbook.md` Play 8** is an entire runbook for "DBOS
   Lesson-Generation Workflow Stuck in `generating`/`PENDING`" — its resolution steps assume
   generation workflows run against the live system and get operationally stuck there. A
   playbook doesn't get written for a capability nobody uses.
2. **This very investigation's earlier phase** (the "G8 production verification" done in this
   session) used a real production admin account to run `POST /admin/content/{id}/generate?use_research=true`
   against `praxis924.com` and got a coded refusal — i.e., production generation is something an
   operator actually does today, not a theoretical gap.
3. **`docs/project-plan.md` Gate 2** ("Generate the v2 curriculum") frames the *initial* curriculum
   build as "Production is an empty baseline. Generate a high-quality Python curriculum..." —
   the original curriculum-building plan for this project was written assuming generation
   happens against the deployed database.

So this is not "a route nobody gates, discovered by an audit" in the sense of dead/accidental
exposure — it is an **actively exercised operational capability that nothing was ever written to
formally decide whether to keep**. That changes the shape of the decision: Option A is not
"closing an oversight," it is "turning off something people currently do."

## 4. Option A — disable generation/regeneration in production

**What breaks:** every route in §1, for every admin logged into the production instance. Concretely:
- An admin cannot fix a bad lesson in place on prod (no `/revise`, `/content/{id}/generate`,
  `/fill-gaps`) — any correction must happen in the authoring environment, then flow through
  pool → Git → CI → CD, which (per `docs/plans/aws-ec2-deployment-plan.md` / CD notes in
  CLAUDE.md) redeploys the **whole stack** for a one-lesson text fix.
- Bulk operations (`generate-all`, `generate-batch`, `plan-lessons`) — the primary way new
  Learning Paths get populated per Gate 2 — could no longer run against production at all.
- Play 8 in the SRE playbook becomes moot for production (nothing to get stuck), but the same
  class of workflow still needs to exist and be debuggable in the authoring environment.
- Any admin muscle-memory of "log into prod, hit Generate, fix it now" stops working — this is a
  **UX/workflow regression for admins**, not just a code change, until/unless the authoring
  environment is made just as convenient to reach.

**What it fixes:** removes F4 and, structurally, prevents F1 (`unmanaged`/`db_ahead` content) from
recurring — if production literally cannot create new DB-only content, there is nothing left to
go untracked. This is the option that matches the CCSS/Contract §9 design as written: "only
AUTHORING environments may write the canonical pool" already implies production is meant to be a
pure consumer; Option A just closes the one door contract §9 forgot to gate.

## 5. Option B — accept production authoring, define a reconciliation/promotion workflow

**What "safely promote DB-only content" would require, concretely:**
- The content already has a faithful serializer: `serialize_db_lesson` (used by both
  `export_content_pool.py` and CCSS). Nothing new needs inventing for *what* to export.
- What's missing is *where it goes*. `/sync/push` is explicitly 403'd from production
  (Contract §9) and F3 just removed the other candidate — the legacy `/pool/export` route — from
  the admin UI entirely (it produced the wrong, Markdown format anyway, so it was never a real
  option). **There is currently no supported mechanism to get DB-only content out of production
  and into the authoring environment.** Building one would mean either:
  (a) a new "export selected scope as canonical JSON" admin action in production (read-only,
  produces a downloadable bundle an operator hand-carries into the authoring machine's
  `content_pool/`, then runs `/sync/push` there), or
  (b) a documented manual DB-read procedure (e.g., a script run against a prod DB export) —
  heavier, and CLAUDE.md already flags prod's DB as sitting on an unbacked-up root volume, so
  anything that touches it needs care.
- Either way, this is **new code and a new workflow**, not a policy toggle — Option B is not
  "leave it as is," it is "formalize and safety-net what's currently an unmanaged side door."
- **Interacts directly with F2 (deferred):** research-grounded content generated in production and
  later promoted through this new path would lose its citations/provenance on the way — same gap
  F2 investigated, now recurring at a second entry point. If Option B is chosen, F2's
  `provenance.json` design becomes more urgent (its trigger condition, "when research-grounded
  content is regularly flowing through Content Pool → Git → Production," would already be met in
  the *reverse* direction).

## 6. Effect on research-generated drafts and normal generated content

| | Option A | Option B |
|---|---|---|
| Normal (non-research) generation in prod | Blocked — must originate in authoring | Continues; needs the new promotion path to become canonical, or stays `db_ahead`/`unmanaged` forever like today's 120+200 lessons |
| Research-grounded generation in prod | Blocked — `use_research=true` can never be requested in prod at all (moot: G8's refusal logic becomes unreachable, not wrong) | Continues to work exactly as G8 already verified (coded refusal when no pack, else generates); promoting the result loses provenance unless F2 is picked back up |
| The 200 `javascript/core` duplicate lessons (F1, unrelated) | Not retroactively fixed by either option — still needs its own cleanup, as already agreed | Same — out of scope here too |

## 7. Consistency with the existing Pool / CCSS / deployment flow

**Option A is the consistent one.** The whole design this repo already has —
`CONTENT_AUTHORING_ENV` naming, Contract §9 ("only AUTHORING environments may write the canonical
pool"), `import_content_pool`'s draft-only default guarded specifically so accidental publishing
can't happen (F5), the CI content gate validating the pool before it ever reaches prod — is built
around a **one-directional trust flow**: authoring → pool → Git → CI → CD → production, with
production as a pure consumer. F1's 120+200-lesson pile of invisible/unmanaged content is the
direct, observed consequence of the one gap in that design (generation). Option B does not
contradict the architecture, but it requires building a second, currently-nonexistent
promotion/reconciliation flow to make production a legitimate *second* place content can
originate from — meaning Option B is "extend the architecture," Option A is "finish enforcing the
architecture that's already been assumed and documented everywhere else."

## 8. Recommendation

**Recommend Option A, directionally — but flag it as a rollout decision, not a flip-the-switch fix,
because of §3's finding that production authoring is currently a real, relied-upon workflow.**

Reasoning:
- Every other piece of this system (Contract §9, the CI gate, F5's careful default, the
  `/sync/push` 403, even this session's own F3 work) already assumes production is a consumer
  only. Option A is the one that makes the architecture internally consistent rather than adding
  a second, less-guarded path for content to enter the system.
- Option B does not remove any risk — it *adds* a new export mechanism whose entire job is
  letting content leave the one environment (production, unbacked-up root volume, no separate
  data disk per CLAUDE.md) that this project has repeatedly flagged as the one to be careful with.
- **But do not implement Option A as an immediate flip.** §3 shows admins genuinely use
  production generation today (SRE playbook, and literally this session's own verification work).
  Turning it off without warning would break a live workflow with no replacement path ready. If
  Option A is chosen, it needs a short bridge: confirm with whoever operates production today
  that authoring-environment access is practical for them, give a heads-up window, *then* gate.
- **This is still fundamentally the user's call**, exactly as flagged before starting: if the
  actual product requirement is "an admin sitting in production can fix a lesson right now,"
  Option A breaks that requirement outright, and Option B (with its added export tooling) is the
  only option that preserves it.

No code changed, no production action taken, nothing committed in this investigation.
