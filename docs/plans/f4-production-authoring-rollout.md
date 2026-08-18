# F4 rollout/transition plan — moving production to a pure-consumer model (Option A)

Status: **plan only — no code changed, no production action, nothing committed.** This document
does not implement anything; it defines what must be true before Option A (gate generation on
`CONTENT_AUTHORING_ENV`, per `docs/plans/f4-production-authoring-investigation.md`) can be turned
on without breaking a workflow that is currently in live use.

Decision this plan executes against (`docs/project-plan.md`, F4, 2026-08-14): **directionally
Option A, sequenced behind this bridge — not implemented now.**

---

## 1. Authoring environment reliability

**Question:** does the authoring environment reliably do everything production currently does?

**What already exists and is proven:** `docs/curriculum/authoring-lifecycle.md` documents an
official, already-used pipeline —
`Blueprint → Generate (seed script + DBOS) → Self-Review/Repair → Course Audit → Integrity
Validation → Export Canonical Pool → Git Commit → CI → CCSS Pull (production)` — and states it
"is the exact chain that produced the verified 2026-07-25 production baseline." So for **building
a new curriculum end-to-end**, the authoring path is not hypothetical — it has already shipped a
real baseline this way.

**What is NOT yet proven equivalent — the actual gap:**

1. **No fast single-lesson fix loop.** The documented lifecycle is a bulk, staged pipeline for a
   whole Learning Path. The production workflow F4 investigated (admin sees one bad lesson,
   clicks Regenerate/Revise, done in seconds) has no documented authoring-side equivalent that is
   that fast. Today, replicating it in authoring means: fix in the authoring DB → export pool →
   commit → CI → CD redeploys the **whole stack** (per CLAUDE.md's CD notes) for a one-lesson
   text change. That is a real latency and process regression, not just a location change.
2. **No formally designated authoring machine.** `CONTENT_AUTHORING_ENV` defaults `false`
   everywhere (`.env.example`, `docker-compose.yml`) and the config comment says "Set true ONLY
   on the authoring machine" — but no doc names *which* machine that is today, who has access to
   it, or what happens if that person/machine is unavailable. This is a single-point-of-failure
   risk that must be resolved before admins are told "go there instead."
3. **LLM provider parity unverified.** Generation quality/availability depends on which providers
   (`GROQ_API_KEY` → NVIDIA → Gemini → HF, per `LLMService`'s failover) are configured on the
   authoring machine vs. production. If the authoring machine has weaker/rate-limited keys, a
   "quick fix" there could be slower or fail over to the dev-fallback placeholder — worse than
   what production could do today.
4. **Research pack access.** Research-grounded generation is scoped by `research_state_for_framework`
   against a specific framework's pack; a pack built once (in whichever environment it was built)
   does not automatically exist elsewhere. If prod-only fixes to research-grounded lessons stop
   being possible, the authoring machine needs its own path to the same packs (or its own
   independently-built ones), which is a real operational question, not a given.

**Reliability verdict: NOT yet established.** Proven for bulk new-curriculum builds; unproven for
the fast single-lesson-fix case that is the actual thing Option A would take away.

---

## 2. Promotion path — production-authored content back to the canonical pool

**Constraint carried forward from F1/F2/F3, explicitly, per the request:**

- **F1** established that content living only in the DB with no pool manifest is `unmanaged` —
  invisible to sync, not merely `db_ahead`. Any promotion path must land content somewhere CCSS
  can see it, not just somewhere on disk.
- **F2** established that `serialize_db_lesson` (the only function that produces pool content)
  carries **zero research provenance** — and that this is *safe by design* only because
  provenance is never fed into `canonical_lesson_hash`. **Any promotion path built for this
  rollout inherits that same gap by construction**: content generated or fixed in production,
  once promoted through the canonical pool, will lose citations/`use_research`/pack
  license-version-trust exactly as F2 documented for the authoring→pool direction. This is not a
  new problem to solve here — it is F2's existing, deferred problem recurring at a second entry
  point. **Do not attempt to solve it inside this rollout; flag it and point back to F2's
  pre-scoped `openspec/changes/pool-research-provenance-snapshot/` change** if/when it becomes
  material (i.e., once production-authored research-grounded content is common enough to matter).
- **F3** established that the legacy `/pool/export` route (Markdown+quiz-YAML) is now
  **deprecated (410)** and was never a real candidate anyway — wrong format, silently
  incompatible with the canonical JSON pool. F3 removed it from the admin UI; nothing here should
  resurrect it or route around its deprecation.

**What a promotion path needs, conceptually (not designed in detail here — this is scoping, not
implementation):**

1. **A read path out of production**, producing the same canonical JSON shape
   `serialize_db_lesson`/`export_content_pool.py` already use — no new serialization format,
   reuse the existing one.
2. **A safe hand-off to the authoring environment.** Two shapes are possible, both requiring their
   own design decision (deferred, not decided here):
   - (a) an admin-triggered "export selected scope as canonical JSON" action, downloaded and
     hand-carried into the authoring machine's `content_pool/`, then a normal `/sync/push` from
     there; or
   - (b) a documented manual procedure operating on a production DB export/replica, run by
     someone with authorized access, given CLAUDE.md's standing caution that production's DB
     sits on an unbacked-up root volume with no separate data disk.
3. **The same CI content gate** (`ci_content_gate.py`) must validate anything promoted this way
   before it reaches Git — no shortcut that lets prod-authored content skip the checks
   authoring-originated content already goes through.
4. **Explicit non-goal:** reconnecting promoted research citations to a *live*, re-groundable
   pack. Per F2, a research pack is built per-environment against that environment's own
   Tavily/Jina quota — this is structurally impossible, not merely undesigned.

**This section is scoping only.** The actual promotion mechanism is new code and needs its own
OpenSpec change (see §6) — it is explicitly **not being designed in detail or implemented here**.

---

## 3. Admin transition — workflow, notice, and fallback

Before any gating change ships:

1. **Identify who actually uses production generation today.** §1's finding (SRE playbook Play 8,
   this session's own G8 verification against real prod, the original Gate 2 plan) shows it's a
   real workflow, but not who specifically relies on it day-to-day. This needs a direct check
   with whoever operates production, not an inference from docs.
2. **Give a heads-up window, not a surprise cutover.** State the change, the reason (F1's
   unmanaged/duplicate-content problem, F4's investigation), and the date it takes effect, with
   enough lead time for anyone using the current workflow to adjust.
3. **Publish the replacement workflow before cutover, not after.** At minimum: how to get
   authoring-machine access, how long a single-lesson fix now takes end-to-end (bulk pipeline +
   CD redeploy vs. today's instant in-place fix), and who to ask if something breaks.
4. **Define the fallback for the transition period.** If the promotion path (§2) is not ready by
   the time gating is considered, the fallback is: **do not gate yet.** Nothing in this rollout
   should ship generation-gating ahead of a working replacement — that would recreate exactly the
   "convenient workflow removed, no usable replacement" failure mode the owner flagged when
   deferring implementation.
5. **Update the SRE troubleshooting playbook.** Play 8 (stuck production generation workflows)
   should be re-scoped to the authoring environment once production can no longer originate
   generation — left as-is, it will describe a scenario that can no longer occur in production,
   which is confusing for whoever's on call.

---

## Prerequisites before Option A can be enabled

- [ ] A designated, documented authoring machine (or environment) exists, with an owner and a
      documented access process — not an ad hoc "whoever set the env var locally."
- [ ] LLM provider keys on the authoring machine are verified equivalent (or acceptable) to
      production's, so a fix made there isn't materially slower/lower-quality.
- [ ] A working promotion path (§2) exists and has been used at least once for a real
      production-originated fix, end-to-end, including passing the CI content gate.
- [ ] The F2 provenance-loss caveat is explicitly documented as a known limitation of the
      promotion path (not silently absorbed) — surfaced wherever the promotion action is
      triggered, e.g. "citations/research grounding will not be preserved."
- [ ] Admins/operators have been notified with the replacement workflow published, per §3.
- [ ] The SRE playbook's Play 8 has been reviewed/updated for the new model.

## Safe rollout sequence

1. Confirm current production-authoring usage with whoever operates it (§3.1) — do not proceed on
   assumption alone.
2. Stand up / formally designate the authoring environment and verify provider parity (§1).
3. Build and prove the promotion path once, on a real (or realistic-copy) case, including passing
   `ci_content_gate.py` (§2) — this is a genuinely new OpenSpec-scoped change, not something to
   improvise inline.
4. Publish the admin transition doc + heads-up window (§3.2–3.3).
5. **Only then**, gate the 12 routes listed in the F4 investigation on `CONTENT_AUTHORING_ENV`
   (a small, mechanical change once the above is true — same shape as the existing `/sync/push`
   guard, applied to each route).
6. Update the SRE playbook (§3.5) and `docs/architecture/ccss-developer-contract.md` /
   `docs/curriculum/authoring-lifecycle.md` to reflect that production is now a pure consumer for
   generation too, not only for pool writes.

## Rollback plan

- The gating change itself (step 5 above) should be a single, easily-revertible code change
  (env-check additions on top of existing routes, no data migration) — if the promotion path
  proves unreliable in real use after cutover, revert the gating commit and production authoring
  resumes exactly as it works today. No data is destroyed or restructured by gating alone.
- If the promotion path itself produces a bad import (fails CI gate, corrupts a scope), that is
  contained to Git/the pool — nothing pushes to production without passing through
  `ci_content_gate.py` and a human `/sync/pull`, so a bad promotion cannot reach learners without
  a second, separate mistake (an admin approving a bad pull). This is the existing CCSS safety
  net, unchanged by this plan.
- Content already generated in production before cutover is unaffected either way — this plan
  only changes what's possible going forward.

## GO / NOT READY criteria

**NOT READY today** — every prerequisite above is unchecked. Concretely, GO requires:

- ✅ **GO** only when: authoring machine designated + provider parity verified + promotion path
  built and proven once end-to-end + admin notice published with a working replacement workflow +
  F2 caveat documented at the promotion action + SRE playbook updated.
- ⛔ **NOT READY** if any of the following: promotion path doesn't exist yet or hasn't been proven
  on a real case; no one has confirmed with production's actual operators that the replacement is
  workable for them; the heads-up window hasn't run its course; or the authoring machine's
  provider keys are weaker than production's without an accepted mitigation.

## Which parts require separate OpenSpec changes

1. **The promotion/reconciliation path itself (§2)** — new code (export action or documented
   procedure + wiring into the existing CI gate), not a config toggle. Needs its own change, e.g.
   `openspec/changes/production-content-promotion-path/`. This is the one genuinely new piece of
   engineering this rollout depends on.
2. **The generation-route gating (step 5)** — small and mechanical once prerequisites are met, but
   still touches 12 routes and their tests; scope it as its own change, e.g.
   `openspec/changes/gate-production-generation/`, kept separate from #1 so gating can be reverted
   independently of the promotion tooling.
3. **F2's `pool-research-provenance-snapshot`** (already pre-scoped, deferred) — not required to
   ship Option A, but becomes materially more relevant once the promotion path exists, since it's
   the second entry point where provenance loss would recur. Flagged here for sequencing
   awareness only; still not scheduled.

## Explicit non-goals of this rollout plan

- Does not implement the promotion path, the gating, or any admin-facing UI change.
- Does not touch production.
- Does not commit anything.
- Does not resolve F2 — the provenance-loss gap is inherited, documented, and deliberately left
  for its own (already-scoped, deferred) change.
- Does not touch the 200 `javascript/core` duplicate lessons (F1, unrelated cleanup item).

---

**Summary:** production authoring stays exactly as it works today until every prerequisite above
is checked. The next concrete piece of engineering work — if this rollout is pursued — is
scoping and building the promotion path (§2, §6.1), not the gating change itself.
