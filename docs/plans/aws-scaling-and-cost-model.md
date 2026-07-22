# AWS Scaling & Cost Model — how Praxis924 should be billed as usage grows

> **Status:** 📋 Decision brief — no work started, nothing committed to.
> **Created:** 2026-07-22 · **Owner:** Jayant Singh
> **Question this answers:** *"AWS me aisa kaise hota hai jisme bill users ke aane ke hisaab se
> aaye?"* — i.e. can we move from a flat monthly server bill to a usage-proportional one?
>
> **Read this before** any infra change that touches hosting shape (Fargate, Lambda, autoscaling,
> managed DB). It exists so that discussion doesn't restart from zero.
>
> **Related:** [`project-plan.md` §5.5 / §5.11 / §5.15](../project-plan.md) (hosting, scaling, cost
> rows) · [`aws-ec2-deployment-plan.md`](aws-ec2-deployment-plan.md) (how today's box was built) ·
> [`ops/ec2-server-inventory.md`](../ops/ec2-server-inventory.md) (what's actually running) ·
> [`decisions/0008-terraform-unapplied-skeleton-for-account-migration.md`](../decisions/0008-terraform-unapplied-skeleton-for-account-migration.md)

---

## 1. The premise, corrected

**AWS never bills "per user."** There is no such meter. It bills for one of two things:

1. **Resource-time** — how long a server, DB, or volume *existed*, whether or not anyone used it.
2. **Per-request + per-GB-second** — you pay only while code actually executes.

So "bill should follow users" really means: **can we move Praxis924 from model (1) to model (2)?**
That is a question about *architecture*, not about a billing setting. This document answers it.

---

## 2. What we pay today

| Item | Detail |
| --- | --- |
| Instance | **t3.small** — 2 vCPU, 2 GB RAM, `eu-north-1b` (Stockholm) |
| Storage | 50 GiB gp3 **root volume — the DB lives here**, no separate data EBS |
| Network | 1 Elastic IP (attached, so no idle charge) |
| Shape | Flat. **Identical bill at 0 users and at 500 users.** |
| Rough order | **~$20–25/month** (approximate — re-check the AWS pricing calculator; prices change and this was not read from a live bill) |

The variable cost that *already* scales with usage is **LLM provider spend**, not infrastructure —
and that is controlled in-app (Redis response cache, provider failover, capped `source`, Lucy daily
turn limits). Infra is the *fixed* part; the LLM bill is the *elastic* part.

> ⚠️ **A cost decision must not quietly become a data-loss decision.** The DB is on the single root
> volume with no scheduled backups ([`project-plan.md` §5.13](../project-plan.md)). Any migration
> discussed here moves or recreates that volume. **Fix backups first** — see §7.

---

## 3. The three billing models

| Model | AWS shape | Bill behaviour | Rewrite cost |
| --- | --- | --- | --- |
| **A. Always-on** *(today)* | EC2 + Docker Compose + host nginx | Flat; idle time is paid for | None |
| **B. Elastic containers** | **ECS Fargate** + ALB + Aurora Serverless v2 + ElastiCache Serverless | Per **task-second**; capacity follows load | **Low** — containers survive |
| **C. True per-request** | Lambda + API Gateway + Aurora SLS v2 | Per request + GB-ms; ~zero when idle | **High** — breaks core subsystems |

Model **C** is what "pay only when a user arrives" literally means. Model **B** is the practical
approximation of it for an app shaped like ours.

---

## 4. Why Model C (Lambda) does not fit Praxis924

These are blockers grounded in this codebase, not generic serverless caveats:

- **WebSocket messaging.** `/api/v1/messaging/ws` holds a persistent connection per client. Lambda
  cannot. It would require API Gateway WebSocket API and rewriting `ws_manager.py` fan-out into
  `postToConnection` calls — a real rearchitecture of direct messaging.
- **The Redis pub/sub backplane.** `messaging_events.py` publishes and `ws_manager.py` **subscribes
  as a long-lived listener**. Lambda has no long-lived process to hold that subscription, so the
  cross-worker fan-out pattern collapses, not just relocates.
- **DBOS lesson generation.** Runs in-process, backed by Postgres, and takes **minutes** (4 sections
  × review loops + exercises). Lambda's hard ceiling is **15 minutes**, and DBOS expects a durable
  long-lived process. This would have to become Step Functions or a Fargate task either way.
- **Cold starts.** A FastAPI app importing LangChain/LangGraph realistically cold-starts in seconds.
  For a learner opening a lesson, that is a visible regression.

**Not a blocker:** pgvector — Aurora Serverless v2 supports it, so the RAG layer would port cleanly.

**Conclusion:** Model C is not a near-term option. Revisit only if messaging and generation are
ever redesigned for other reasons.

---

## 5. Why serverless would likely cost *more* at beta scale

Per-request pricing wins when traffic is **spiky with large idle gaps**, or at scale with genuine
scale-to-zero. Neither describes a beta with tens-to-low-hundreds of learners:

- Beating a **~$20/month flat** bill with metered pricing is hard once you add ALB/API Gateway,
  a managed DB floor, and managed Redis — each has its own baseline.
- Aurora Serverless v2 and ElastiCache Serverless have **minimum capacity floors**; they are cheaper
  than a big fixed DB, not cheaper than a shared 2 GB box.
- The rearchitecture cost (weeks) is real, and would be spent *instead of* the beta gates.

**The honest summary:** at our scale, serverless buys elasticity we don't need yet, at a price
premium, funded by engineering time we need for Gates 0–4.

---

## 6. Recommendation — staged, with triggers

### Stage 0 — Now (pre-beta): stay on EC2, cut the fixed bill without touching architecture
- [ ] **Move to `t4g.small` (Graviton/ARM)** — same 2 vCPU / 2 GB, meaningfully cheaper than
      `t3.small`. Needs multi-arch Docker images; verify every base image has an `arm64` variant
      before committing to it.
- [ ] **Savings Plan or Reserved Instance** (1-year) once the instance type is settled — large
      discount vs on-demand, zero architectural change. *Do this after the `t4g` decision, not
      before — a commitment locks the instance family.*
- [ ] **AWS Budget + billing alarm** — closes the [`project-plan.md` §5.15](../project-plan.md) gap;
      protects against a runaway LLM or infra bill regardless of hosting model.

### Stage 1 — Before/at beta: measure, don't guess
- [ ] **Establish a capacity baseline** — how many concurrent learners does one `t3/t4g.small`
      actually serve? This is the open item in [`project-plan.md` §5.11](../project-plan.md), and
      **every decision below depends on it.** Load-test lesson browsing, Lucy streaming, and
      concurrent generation separately — they stress different resources.
- [ ] **Record the outcome** as an explicit decision: *"single box is sufficient for beta"* or
      *"we need Stage 2 before beta."* §5.11 currently sits 🔴 with no decision recorded either way.

### Stage 2 — When traffic is genuinely variable: ECS Fargate, **not** Lambda
Trigger: sustained CPU/memory pressure, or traffic with a real day/night ratio worth scaling to.
- Containers stay as-is (the Compose services port to task definitions).
- **ALB supports WebSockets** → messaging keeps working.
- DBOS keeps a long-lived task → generation keeps working.
- Scale task count on CPU/request metrics; bill becomes per running task-second.
- Pairs naturally with **Aurora Serverless v2** (pgvector-capable) and **ElastiCache Serverless**,
  which also finally moves the DB **off the root volume** — a resilience win, not just cost.

### Stage 3 — Optional, independent of the above: frontend to the edge
Static/SSR frontend on CloudFront (+ S3 / Amplify) is genuinely cheap per-request and closes the
**no-CDN** gap in [`project-plan.md` §5.10](../project-plan.md). This can be done *without* touching
the backend, and is the one place where "pay per visitor" applies cleanly today.

---

## 7. Hard prerequisite before any migration

**Do not move hosting before backups are real.** Today: backup scripts exist, nothing runs them,
`BACKUP_S3_BUCKET` is unset, no bucket exists, and the DB is on the instance root volume
([`project-plan.md` §5.13](../project-plan.md), [`ops/ec2-server-inventory.md` §10](../ops/ec2-server-inventory.md)).
Any migration involves recreating or detaching that volume. Migrating first would mean performing
the single most data-destructive class of operation with **no tested restore path**.

Order is non-negotiable: **backups + verified restore drill → capacity baseline → hosting change.**

---

## 8. Open questions for the next discussion

- What is the actual current monthly bill? (Read from Cost Explorer — §2's figure is an estimate.)
- Expected beta concurrency — tens, or hundreds? This alone decides Stage 2's timing.
- Is `eu-north-1` right long-term, or should the region follow the learner base? *(Region migration
  is effectively a rebuild — decide before committing to a Savings Plan.)*
- Do we adopt IaC for real before any of this, or keep clicking? See
  [ADR 0008](../decisions/0008-terraform-unapplied-skeleton-for-account-migration.md) — a Fargate
  migration performed by hand, unversioned, would be a significant step backwards.

---

## 9. Decision log

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-07-22 | **Stay on EC2 for beta**; no serverless migration | Model C blocked by WS + Redis pub/sub + DBOS (§4); Model B premature until capacity is measured (§5) |
| 2026-07-22 | Cost reduction, if wanted now, goes via **Graviton + Savings Plan**, not re-architecture | Same result on the bill, zero architectural risk (§6 Stage 0) |
