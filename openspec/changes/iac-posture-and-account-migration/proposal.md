## Why

Three source-of-truth documents describe infrastructure that does not exist, and one
describes a safety net that was never built. A 2026-07-15 live audit
(`docs/ops/ec2-server-inventory.md`) plus a 2026-07-16 follow-up disproved both:

- The specs say **"there is no Terraform or other IaC in this repo"**. `infra/terraform/`
  has existed since 2026-07-06 — as an **unapplied skeleton** with no state, managing
  nothing.
- The specs say the database **"lives on a separate data EBS volume"**. It does not.
  Postgres is the `praxis924_pgdata` Docker named volume on the **single 50 GiB root
  disk**. Losing the root volume or the instance = total, unrecoverable data loss.
- `prod-readiness` requires **"Automated Daily Database Backups"** via a 02:00 UTC cron.
  **No cron exists.** 28 dumps were found on the box, all created by hand, all living
  only on the disk they are meant to protect.

Each of these makes an operator more confident than the facts justify — the precise
failure mode CLAUDE.md's destructive-ops warnings exist to prevent. Meanwhile the real
driver is dated: when the AWS free tier expires, the project must stand up in a new
account. That is a migration the repo currently claims it can do and cannot.

## What Changes

- **Correct the specs to the audited truth.** Replace the "no IaC" requirement and the
  data-EBS claim in `deployment`; reconcile `prod-readiness`'s backup requirement with
  reality. **BREAKING** (documentation contract): the previously stated data-volume
  topology and backup automation were never true — anything relying on them is invalid.
- **Introduce an `infrastructure-as-code` capability** covering what `infra/terraform/`
  is and is not: an unapplied skeleton for standing up a *fresh* account; infra layer
  only; does not manage the live box; `import` is the one path that can destroy data.
- **Close the backup gap.** `db-backup-s3.sh` cannot run today: `BACKUP_S3_BUCKET` is
  absent from `.env`, no bucket exists, and the box has no instance IAM role. Provision
  bucket + role, wire the variable, schedule it, and verify a dump actually lands
  off-box.
- **Make `db-backup.sh`'s deletion honest.** It prunes `-mtime +7` unconditionally; on
  2026-07-16 that would have removed five 2026-07-08 dumps. Rolling retention is correct
  *once backups are scheduled and off-box* — not before, and never as a surprise.
- **Rehearse the account migration while the current box is healthy** — validate → plan
  → apply in a throwaway account → restore → verify → tear down. The day the free tier
  expires is the worst possible day to run this for the first time.
- **State the honest scope of "one click."** Terraform covers infra only. DNS/Route53,
  `.env` secrets, repo clone, Compose, Nginx/certbot, and the data-EBS mount stay manual
  (~45 min, documented).

## Capabilities

### New Capabilities
- `infrastructure-as-code`: What `infra/terraform/` provisions, its unapplied-skeleton
  status, its deliberate scope boundary (infra only), its `prevent_destroy` guardrails,
  the import hazard, and the rehearsed new-account migration path.

### Modified Capabilities
- `deployment`: The "EC2 host infrastructure is provisioned manually, with no automated
  protection for the data volume" requirement is wrong twice — IaC exists (unapplied),
  and there is no data EBS volume to protect. Replace with the audited topology: a
  single root disk holding both Postgres and the OS, no IaC guarding the live box.
- `prod-readiness`: "Automated Daily Database Backups" describes a 02:00 UTC cron that
  does not exist, and permits backups to a "local ... directory" — which is the actual
  failure mode, since local *is* the disk being protected. Require off-box durability
  and restore verification, and state the unmet reality plainly.

## Impact

- **Specs**: `openspec/specs/deployment/spec.md` (Purpose + the infra requirement),
  `openspec/specs/prod-readiness/spec.md` (backup requirements).
- **Docs already corrected this session** (must stay consistent): `CLAUDE.md`,
  `docs/ops/ec2-server-inventory.md` §2/§10/§13.
- **Docs still carrying the false claim**: `openspec/config.yaml` (line ~19, "optional
  Terraform IaC"), `openspec/changes/safe-db-migration-deploy/design.md` (line ~21).
- **Code**: `infra/terraform/*` (aligned to the audit this session: `eu-north-1`/`b`,
  50 GiB root, Ubuntu 26.04 via a new `ubuntu_lts` var with the codename derived, new
  `create_data_volume` toggle). Terraform 1.15.8 is now installed; `fmt` and `validate`
  pass and the `admin_cidr` / `ubuntu_lts` guardrails were proven to fire. **`plan` has
  still never run** — no AWS credentials exist on this machine, so the AMI lookup, the
  security group, and every resource shape remain unverified against AWS.
  `scripts/db-backup.sh` (prune), `scripts/db-backup-s3.sh` (blocked).
- **AWS**: a new S3 bucket + instance IAM role in the live account; nothing else on the
  running box changes. No `terraform import` of live infra is in scope.
- **Risk**: the one-time off-box copy taken 2026-07-16 (29 dumps + `.env`) is **not**
  a fix — it does not recur. This stays 🔴 until S3 + cron exist and a restore is proven.
