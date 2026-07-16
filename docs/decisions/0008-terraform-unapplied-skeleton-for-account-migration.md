# 0008. Terraform is an unapplied skeleton for fresh accounts, and never imports the live box

**Status:** Accepted
**Date:** 2026-07-16

## Context
`infra/terraform/` was added on 2026-07-06 and then abandoned mid-way: the work happened on a
machine without git access, and the author stopped rather than risk `apply` damaging production.
It has sat unapplied ever since — no state, managing nothing.

In the ten days that followed, the repo's own documentation drifted away from the box it
described. A live audit on 2026-07-15 ([`docs/ops/ec2-server-inventory.md`](../ops/ec2-server-inventory.md))
and a follow-up on 2026-07-16 established the facts, which contradicted **six** files:

- The specs and `CLAUDE.md` said *"there is no Terraform or other IaC in this repo."* It has
  existed since 2026-07-06.
- The specs, `CLAUDE.md`, `CHANGELOG.md`, and the deployment plan said the database lives on a
  **separate data EBS volume**. It does not. The host has exactly one disk — a 50 GiB gp3 root
  volume — and Postgres is the `praxis924_pgdata` Docker named volume on it. Losing the root
  volume or the instance loses the database.
- `prod-readiness` required *"Automated Daily Database Backups"* via a 02:00 UTC cron. No cron
  exists. 28 hand-made dumps were found on the box, dated 2026-07-08 → 2026-07-16, living only
  on the disk they are meant to protect.
- `CHANGELOG.md` described a `user_data` that sets Docker's `data-root` on the data volume,
  installs Nginx from the committed config, clones the repo, and does *mkfs-only-if-empty*. The
  actual [`user_data.sh`](../../infra/terraform/user_data.sh) does none of these and says so.

Every one of these makes an operator more confident than the facts justify — the exact failure
mode CLAUDE.md's destructive-ops warnings exist to prevent. Meanwhile the real driver is dated:
when the AWS free tier expires, the project must stand up in a new account. The module was
aligned to the audit on 2026-07-16 and validated for the first time (`fmt`, `validate`, and the
`admin_cidr` guardrail proven to fire). `terraform plan` has still never run — there are no AWS
credentials on the maintainer's machine.

## Decision
**Terraform's job is standing up a *fresh* AWS account. It does not, and will not, manage the
live box.**

1. **The module stays unapplied against production, and every doc says so.** Its `prevent_destroy`
   guards protect nothing today. Console actions on the running box remain unguarded and
   unreviewable — there is no `terraform plan` diff to read first.
2. **`terraform import` of the live box is rejected outright**, not merely discouraged. It is the
   only workflow here that can destroy real data.
3. **Scope is the infra layer only.** No VPC (adopts the default), no DNS/Route53, no repo clone,
   no `.env`, no Compose, no Nginx/certbot, no mount or `mkfs` of the data volume. `apply` yields a
   bootstrapped but empty box; the app layer is ~45 minutes of documented manual work. "One click"
   is infra-only and must never be claimed otherwise.
4. **The module provisions a dedicated data EBS by default** (`create_data_volume`, default
   `true`) even though the live box has none, because a fresh account should get the layout that
   doesn't lose the DB with the root volume. The toggle preserves the ability to mirror prod
   deliberately.
5. **The Ubuntu AMI takes one input.** `ubuntu_lts = "26.04"`; the codename (`resolute`) is derived
   from a `local` map in [`main.tf`](../../infra/terraform/main.tf).
6. **The first real `apply` is scoped to the S3 backup bucket and instance IAM role** in the live
   account — the two resources that unblock off-box backups. Real value, near-zero blast radius,
   and a genuine plan to read.
7. **The migration is rehearsed before it is needed** — `apply` → restore → verify → destroy in a
   throwaway region, while the current box is still healthy.

## Alternatives considered

**Import the live box into Terraform state.** The obvious reading of "manage infra as code", and
rejected as the highest-risk action available. The module has known drift from the box (no data
volume, `launch-wizard-1` security group, `ufw` inactive), so a post-import `plan` would not come
out clean; a plan showing "replace" on the instance would destroy the database. It also buys
nothing for the actual goal — a new account creates fresh resources regardless.

**Remove the data EBS to mirror production exactly.** Superficially "honest", but it encodes a
known defect into the thing meant to fix it. The module never manages the live box, so matching
its shape has no benefit.

**Two AMI variables (`ubuntu_release` + `ubuntu_version`), each list-validated.** Implemented
first, then **disproved by testing**: `noble` + `26.04` passes both membership checks and matches
**no AMI silently** rather than erroring — the precise failure the validation was written to
prevent. Cross-variable validation would work (Terraform ≥ 1.9), but deriving the codename from a
single input makes the invalid state unrepresentable instead of merely rejected. Hardcoding the
codename was rejected as the original trap: it left the filter on `noble`/24.04 for a box running
26.04.

**Create the S3 bucket and IAM role by hand.** Faster today, but adds two more untracked console
resources to an account that already suffers from them, and wastes the module's first genuinely
useful application. Doing it through Terraform makes "learn Terraform" and "fix the 🔴 backup gap"
the same task.

**Rehearse in a second AWS account.** Strictly better coverage — it is the only way to prove
cross-account bucket access. Rejected for now because new credentials, quota approvals, and a new
key pair are enough friction to postpone the rehearsal indefinitely. A different region gives a
genuine end-to-end test for cents. The gap is accepted and recorded.

## Consequences

**Easier.** A new account can be stood up from code instead of console archaeology. The backup
gap gets a real fix (bucket + role + `BACKUP_S3_BUCKET` + cron) rather than another manual habit.
Reviewing infra changes for a fresh account means reading a plan, not trusting a memory.

**Harder.** The account is now *half*-managed — the bucket and role are Terraform's, the box is
not. That is more confusing than either extreme, and every doc must say which is which. Anyone
expecting `terraform apply` to reproduce a working Praxis924 will be disappointed; the app layer
is deliberately outside it.

**Foreclosed.** Terraform will not protect the running box. Its `prevent_destroy` guards are
inert here, and the only path to changing that — `import` — is rejected. Production keeps its
database on the root volume; off-box backups reduce that risk but do not remove it. Migrating
prod's Postgres onto a dedicated volume is DB surgery on the crown jewels and deserves its own
ADR and its own change.

**Unverified at the time of writing.** `terraform validate` passes; `terraform plan` has never
run. The AMI filter, the security group, the IAM policy, and every resource shape remain
unchecked against AWS. This ADR records a decision, not a working system.
