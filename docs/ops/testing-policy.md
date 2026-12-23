# Testing Policy — verification effort scales with change scope

**Status:** BINDING (owner ruling, 2026-08-02). Applies to every session in this repo.
**One line:** **Edit fast → verify narrow → freeze wide → merge everything.**

> **The rule:** *Do not run release-grade validation for edit-loop changes.*

## ⛔ Deployment gate — LOCAL FIRST (owner ruling, 2026-08-06)

**No UI change is pushed straight to production.** Every feature follows this order, and
step 5 is a hard stop:

1. Implement the change.
2. **Rebuild the local Docker images** (`docker compose up -d --build <service>`).
3. **Verify on `localhost:3000` — with screenshots.** (Use `127.0.0.1:3000` to be certain
   you are hitting Docker and not a stray native dev server on the same port.)
4. Fix everything found locally.
5. **Owner's local approval.** Only then push to `main`.
6. Wait for CI, then a maintainer manually dispatches **Deploy** (`.github/workflows/deploy.yml`).
7. Verify the production deployment (bundle/endpoint probe — a green deploy is not proof).

> **"Production is for final confirmation, not the first review."**

Approval is **per change**; an earlier approval never carries to the next one. This
REVERSED an earlier same-day "deploy first, review on the server" instruction — this
section is the current rule. Note that a push to `main` does **not** deploy by itself —
Deploy is `workflow_dispatch` only — but every push to `main` runs CI and publishes new
images to GHCR, and the next dispatched deploy ships whatever `main` holds, docs-only
commits included. Treat a push to `main` as production-bound.

### Shared checkouts are banned for production-bound work (owner, 2026-08-06)

**One workstream ⇒ one worktree ⇒ one branch ⇒ its own CI.** Two sessions sharing a
checkout on `main` produced a live incident: one session was holding its commits pending
the owner's approval, the other pushed its own work, and **the held commits went with
it** — a version the owner had explicitly rejected reached `origin/main`. *Holding your
own push is not protection on a shared branch.*

The same day, the same cause produced a second defect: a rename was committed for the
files while its import fixes sat uncommitted in the shared tree, so `origin/main` had
tests importing modules that no longer existed. Local runs passed (they saw the
uncommitted fixes); CI went red — and because Deploy is manual-only, that
red build is the only reason the rejected version never deployed.

Before every commit on any shared tree: `git status -sb` **and** `git log --oneline -1`.
HEAD is not where you left it.

## Why this exists

Foundation arcs (Journey Authority, Onboarding) genuinely earned full validation — they
changed contracts that everything else reads. The failure was **carrying that habit into
small work**: running the full backend suite, the full Playwright matrix and a Docker
rebuild after *every* commit on a UI or copy change.

That is not extra safety. It is the same signal re-derived at 20× the cost, and it makes the
machine unusable while it runs — the owner observed the system slowing to a crawl during a
long session. A slow loop also costs quality indirectly: when verification is expensive,
fewer iterations happen.

**This policy does not reduce what gets verified before merge. It reduces how often the
expensive verification is repeated on its way there.**

---

## The four levels

### Level 0 — Edit loop · target **10–30s** · after every small change

| Run | Command |
|---|---|
| Frontend types | `cd frontend && npx tsc --noEmit` |
| Backend syntax | `cd backend && python -m py_compile app/<changed>.py` |
| The affected test file only | `cd backend && uv run pytest app/tests/test_<affected>.py -q` |

**Never at this level:** Docker rebuild · any Playwright · full pytest.

### Level 1 — Slice validation · target **2–5 min** · when a logical slice is complete

Everything from Level 0, plus the tests that **touch what you changed**:

```bash
cd backend && uv run pytest app/tests/test_<area>*.py -q       # the area, not the suite
```

Pick scenarios by **blast radius, not by habit**. A Dashboard CTA change runs the dashboard
tests and the Journey Authority integration. It does **not** run onboarding.

> ⚠️ **The acceptance e2e specs cannot run at this level, and that is deliberate.**
> `e2e/support/learner.ts` gates every acceptance run on `EXPECTED_GIT_COMMIT` matching the
> `git_commit` reported by `/health`. A natively-run backend reports `"unknown"`, so the gate
> refuses — correctly: it exists so a suite can never silently pass against a stale build.
> That makes these specs **L2 instruments**, not L1 ones; they need a rebuilt, versioned
> stack. Corrected 2026-08-02 after the policy's own first use put `test:e2e:fast` here and
> it refused to run.

### Level 2 — Feature freeze · target **10–20 min** · ONCE, when the feature is done

```bash
# Rebuild FIRST — the acceptance specs verify the running build, so they must run against it.
export GIT_COMMIT=$(git rev-parse --short HEAD)
export EXPECTED_GIT_COMMIT=$GIT_COMMIT
docker compose up -d --build                                    # migrations + smoke
cd backend && uv run pytest -q                                  # full suite
cd frontend && npm run test:e2e:full                            # desktop + mobile
```

`make verify` scripts this (rebuild with `GIT_COMMIT`/`EXPECTED_GIT_COMMIT` set, full pytest,
integration, migration check, Playwright); see [testing.md](../getting-started/testing.md).

Both e2e tiers (`:fast`, `:slice`, `:full`) belong here for the same reason: without
`EXPECTED_GIT_COMMIT` set to the commit you actually rebuilt, they refuse to run.

This is what Journey Authority correctly did — **once, at the freeze**, not per commit.

### Level 3 — Merge gate · target **20–30 min** · before merging to `main`

Everything in Level 2, plus the migration-drift check and the version gate. CI enforces
this independently (`ci.yml` on PRs to `main`), so the local run is for fast feedback, not
for permission.

---

## The table

| Change | Verification |
|---|---|
| Copy / UI / styling | Compile + the one relevant Playwright scenario |
| Backend logic | Targeted pytest (the affected file) |
| Cross-module | Slice suite (Level 1) |
| Contract / schema change | Slice suite **+** migration check |
| Feature freeze | Full validation (Level 2) |
| Merge | Everything (Level 3) |

---

## Playwright tiers

The Playwright specs are not one unit. Tiers are wired as npm scripts so a tier is one command:

| Tier | Script | Contents |
|---|---|---|
| Fast | `npm run test:e2e:fast` | `journey-authority`, desktop only |
| Slice | `npm run test:e2e:slice` | `journey-authority` + `onboarding-regression`, desktop |
| Full | `npm run test:e2e:full` | every spec, desktop **and** mobile |

Ad-hoc selection stays available and is often the right answer:
`npx playwright test e2e/lucy-dashboard.spec.ts --project=desktop`.

---

## Docker rebuild — the biggest single cost

A frontend rebuild runs `next build` and takes **~10 minutes** on this machine. Rebuild
**only** when the image contents actually change:

- backend dependency (`pyproject.toml`) · migration · `Dockerfile` · compose/env · build config
- **or when the owner is about to verify visually** (see below)

**Do NOT rebuild for:** UI copy, styling, component logic, docs.

### Use native dev for the edit loop

This is what makes "no rebuild" workable rather than merely cheaper. Docker is the source of
truth for anything shipped, but the edit loop should not pay for it:

```bash
docker compose up -d db redis          # keep these two
docker compose stop frontend           # free port 3000
cd frontend && npm run dev             # hot reload, no rebuild
```

`make dev` is the scripted variant: it keeps `db` + `redis` in Docker and runs **both** backend
and frontend natively with hot reload ([commands.md](../getting-started/commands.md)).

Rebuild the image at the **slice boundary**, when the owner wants to verify at
`127.0.0.1:3000`. That reconciles this policy with the owner's standing preference to verify
through Docker — the preference is about *what he looks at*, not about how many times the
image is rebuilt on the way there. Mind the native-dev port-shadowing trap: a stray native dev
server can answer on `localhost:3000` instead of Docker — verify at `127.0.0.1:3000` (step 3 of
the deployment gate) and free the ports with `make kill`.

### Verify the rebuild actually took

A container restarting is **not** proof the new code shipped. On 2026-08-02 a rebuild failed
silently (output was redirected to `/dev/null`, `&&` short-circuited) and a second failed on
a container-name conflict — in both cases the container restarted and the image timestamp
looked fresh while serving **stale code**. Confirm the change reached the bundle:

```bash
docker compose exec -T frontend sh -c \
  'grep -rlo "<a string from your change>" .next/static/chunks | head -3'
```

---

## What this policy does NOT relax

- **Anything visual still needs a real viewport.** `next build` type-checks; it says nothing
  about layout. Measure at 375px and desktop, or drive the app.
- **Reasoning is not verification for browser behaviour.** Hydration, layout, clipping and
  clamping bugs are found by probing computed style in a running browser, never by reading
  JSX. Worked example with the three defects it caught: `docs/project-plan.md` §6.5.
- **Full validation before merge is unchanged.** CI runs it regardless.
