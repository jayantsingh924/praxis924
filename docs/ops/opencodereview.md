# OpenCodeReview (OCR) in Praxis924

**Advisory AI code review — never a merge gate.** That is a measured decision, not a
preference: see [Trial evaluation](#trial-evaluation-first-510-prs) for the PR #41
numbers behind it. OCR (github.com/alibaba/open-code-review, Apache-2.0,
~16k ⭐, Alibaba's battle-tested internal reviewer open-sourced) reviews git diffs in a
3-stage pipeline — **plan** (AI lists suspected issues) → **investigate** (AI agent reads
real code via search/file tools to verify each suspicion) → **filter** (only *confirmed*
issues are reported). That verify-then-report design is the whole point: far fewer false
alarms than one-shot AI review, at ~1/9 the tokens of a general-purpose agent.

## What runs where

| Surface | How | When |
|---|---|---|
| Local CLI | `ocr review --from origin/main --to HEAD` | Before every push (last free safety net — a `main` push deploys prod) |
| GitHub PR | `.github/workflows/pr-review.yml` | Automatically on every PR targeting `main`; posts inline comments + a sticky summary on the PR |

The PR workflow is **review-only, no deploy**: it triggers on `pull_request`, while
the image jobs in `ci.yml` are push-to-main gated, so it can never redeploy production.

## Setup (one-time)

1. **Local:** `npm i -g @alibaba-group/open-code-review`, then `ocr config provider` →
   custom/OpenAI-compatible → base URL `https://api.groq.com/openai/v1` → your
   `GROQ_API_KEY` → model `llama-3.3-70b-versatile`. Verify with `ocr llm test`.
2. **CI:** add repo secret `OPENAI_API_KEY` (Settings → Secrets and variables → Actions).
   The workflow file does the rest.

   > **Why OpenAI in CI and not Groq.** The action hardcodes `max_tokens=58888` per
   > request — it is not configurable (`llm.max_tokens` is not a valid key and
   > `llm_extra_body` does not override it), so the model must allow ≥58888 completion
   > tokens. gpt-4o-mini caps at 16384; Groq's free tier caps the whole *request* at
   > 8000 TPM while the reviewer sends ~62000 per file. `gpt-5-mini` allows 128k and
   > works. Also: `llm_extra_body` MUST be `"{}"` for any OpenAI-compatible endpoint —
   > the action defaults it to the Anthropic-only `{"thinking": {"type": "disabled"}}`,
   > which Groq rejects with a 400 that the tool misreports as "check your API key".

## Operating rules

- **Use OCR on feature branches / PRs before merge.** It cannot protect direct pushes
  to `main` — no PR, no review. Prefer branch → PR → read OCR comments → merge.
- **Provider is Groq (free tier).** Big diffs can hit TPM limits (429) — retry after a
  minute or review commit-by-commit (`ocr review --commit <hash>`). Don't point it at a
  paid provider casually: one 4-file commit review ≈ 280K tokens.
- **The same Groq key powers the app's LLM features** (generation, Lucy) — heavy
  `ocr scan` runs eat the shared quota.
- **Empty result = clean.** `review_filter_task: []` in the session means all suspicions
  were investigated and dismissed, not that the tool did nothing. Inspect any session in
  the browser with `ocr viewer`.
- **Self-update is on by default** — each run background-checks npm for a newer version.
  Set `OCR_NO_UPDATE=1` to pin. CI pins `alibaba/open-code-review@v1.8.1` explicitly.

## Merge-gate policy

OCR is an **advisory reviewer, never a required check**. LLM judgment can be wrong;
blocking merges on it converts false positives into outages of your own velocity.
The deterministic gates stay primary, and they already run on every PR via `ci.yml`
(`pull_request` trigger): pytest, the canonical-content gate, the migration-drift
check, frontend lint, and `next build` (type-check).

When enabling branch protection on `main` (GitHub → Settings → Branches):
- Require a PR before merging.
- Mark the **CI jobs** (`Backend (lint & tests)`, `Frontend (lint & build)`) as
  required status checks.
- Do **NOT** mark `PR Review (OpenCodeReview)` as required.
- Deploy flow is manual-only: merging a PR runs CI; a trusted maintainer must separately dispatch production deploy
  exactly as before.

## Trial evaluation (first 5–10 PRs)

OCR earns permanence with data, not marketing claims. For each of the first 5–10
PRs, fill this table. "Duplicate of CI" is the killer metric — a finding that lint,
type-check, or tests would have caught anyway is zero added value. "Caught something
tests missed" is the only column that justifies keeping the tool.

| PR | Findings | Actionable | False positives | Duplicate of CI | Caught something tests missed? | Time spent reading |
|----|----------|------------|-----------------|-----------------|-------------------------------|--------------------|
| #41 | 216 (4 runs) | 11 (~5%) | ~40 disproved outright; ~120 more were style/test/script noise or deliberate decisions | 0 | **Yes — 3** | ~1 full triage pass |

### What PR #41 actually showed (2026-08-01)

**Verdict: keep, tuned — but it is only worth its cost if Claude triages it.** 216
comments is unusable for a solo reviewer, and a bot you stop reading is worse than none
because it manufactures assurance.

- **Severity is weakly informative and inverted at the top.** high/critical precision was
  ~28% against a 5% baseline, so severity carries *some* signal — but **both `critical`
  findings were false**: a Markdown XSS in a component that has no `rehype-raw`, and a
  "crash" on an already-guarded expression. Only 4 of the 11 real defects were labelled
  high; the rest arrived as medium or low.
- **It earned its keep on three finds nobody else would have made:** a
  `setState`-inside-updater double-fire (a real React bug, latch read from a stale
  closure), a missing focus trap under `aria-modal="true"`, and two dead-code sites
  surfaced by verifying its claims.
- **Biggest noise source: it cannot know house conventions.** Frozen contracts, the
  absence of an i18n layer, deliberately verbose comments, the Voice Guide, fail-open
  reads — roughly 60 findings were settled decisions reported as defects.
- **It does not gate on findings today** (PR #41's check passed with 86 of them,
  including a "critical"), and `continue-on-error: true` now makes that explicit rather
  than incidental.

### Tuning applied after PR #41

| Change | Where | Effect |
|---|---|---|
| `continue-on-error: true` | `pr-review.yml` | Advisory by construction, not by accident |
| `route_severity_below: low` + `route_categories: style,documentation` | `pr-review.yml` | 216 inline → ~130 on the same PR, with 10 of 11 real finds still inline. Routing is **fail-open** — findings move to the sticky summary, never dropped |
| House rules | `.opencodereview/rule.json` + `.opencodereview/praxis924.md` | Auto-discovered from the repo root; `merge_system_rule: true` keeps the built-in checks and adds ours. Every rule in it was written against a specific false finding |

`route_severity_below` is `low` rather than `medium` on purpose: most real finds here
arrived as medium, so routing medium would have demoted 6 of the 11 out of inline view.

If signal-to-noise stays poor after the trial: `npm uninstall -g @alibaba-group/open-code-review`,
delete `.github/workflows/pr-review.yml`, `.opencodereview/`, and this doc. Deletion is a
valid outcome.

## Daily workflow (branch → PR → merge)

```bash
git checkout main && git pull origin main
git checkout -b feature/<name>            # or fix/<name>
# ... develop, commit (path-scoped adds, not `git add .`) ...
ocr review --from origin/main --to HEAD   # optional local pre-flight
git push origin feature/<name>            # then open a PR against main
```

On the PR: CI (tests/build/lint/drift) and OCR run **in parallel**. Read OCR's inline
comments in "Files changed" + its sticky summary; for each finding decide valid /
false positive / duplicate-of-CI, fill the evaluation tracker (~2 min), fix and push
(PR re-reviews automatically), then merge.

**Merging a PR = a push to `main` = production deploy.** During any deploy freeze or
release soak window, hold merges exactly like direct pushes. Emergency hotfix with
admin bypass (direct commit to `main`) stays available for a solo maintainer — but it
skips both reviewers, so keep it for real emergencies.

## Useful commands

```bash
ocr review --from origin/main --to HEAD   # review unpushed commits (pre-push habit)
ocr review --commit <hash>                # review a single commit
ocr scan --path backend/app/services      # full-file audit of a directory (no diff)
ocr viewer                                # browse saved review sessions in the browser
ocr rules                                 # inspect/debug review rules
ocr config model                          # switch model
```

## One-line pitch (for onboarding someone)

> "Alibaba's open-source AI reviewer: it takes a git diff, has the AI form suspicions,
> then makes the AI read the actual code to verify each one, and only reports what's
> confirmed — runs in the terminal and automatically on GitHub PRs."

Docs: open-codereview.ai/docs · Repo: github.com/alibaba/open-code-review
