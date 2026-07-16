## Context

`infra/terraform/` was written on a machine without git access and abandoned mid-way,
out of a reasonable fear that running it would damage production. It has sat unapplied
since 2026-07-06 while four documents drifted away from reality in the meantime.

The live box was audited on 2026-07-15 (`docs/ops/ec2-server-inventory.md`) and probed
again on 2026-07-16. Established facts, which supersede any conflicting doc:

- **Region/AZ** `eu-north-1` / `eu-north-1b`; **t3.small**, 2 GB RAM; Ubuntu **26.04**.
- **One disk.** A 50 GiB gp3 root volume, ~21% used. Postgres is the `praxis924_pgdata`
  Docker named volume on it (~81 MB). **There is no data EBS volume.**
- **Security group** `launch-wizard-1` (console-made); `ufw` inactive on the host.
- **28 hand-made dumps** in `~/praxis924/backups/`, 2026-07-08 → 2026-07-16, on-box only.
  Recent ones ~250–313 KB and growing steadily; a few early ones are 20-byte failures.
- **No cron.** No `BACKUP_S3_BUCKET` in `.env`. No S3 bucket. No instance IAM role.
- A **one-time off-box copy** (29 dumps + `.env`, integrity-checked) was taken
  2026-07-16 to the maintainer's laptop. It does not recur.

The driver is dated: when the AWS free tier expires, the project must stand up in a new
account. Two constraints shape everything below. First, **Terraform CLI is not
installed** on the maintainer's machine, so the module — including the alignment edits
made on 2026-07-16 — has **never been parsed, let alone planned**. Second, the
maintainer is learning Terraform through this work, so the design favours legible,
reviewable steps over clever automation.

## Goals / Non-Goals

**Goals:**
- Make the specs match the audited box, so no operator is misled again.
- Get the module to a state where `terraform validate` and `plan` have actually run.
- Close the backup gap for real: bucket + IAM role + `BACKUP_S3_BUCKET` + cron, with a
  restore proven by execution.
- Rehearse the new-account migration once, while the current box is healthy.
- Keep the module's scope boundary explicit so "one click" is never overclaimed.

**Non-Goals:**
- **`terraform import` of the live box.** The single highest-risk action available, with
  no upside for a migration that creates fresh resources anyway. Explicitly excluded.
- Changing what runs on the live box beyond adding an IAM role and a cron entry.
- Migrating production's Postgres onto a dedicated EBS volume. Worth doing, but it is
  DB surgery on the crown jewels and deserves its own change.
- Automating the app layer (Ansible, cloud-init, secrets manager). Later, if ever.
- Route53 / DNS-as-code.

## Decisions

**Fix the specs via propose→apply→sync, not by hand-editing `openspec/specs/`.**
The repo's workflow makes `specs/` source of truth, mutated only through the change
flow. These are factual corrections, but corrections to a source of truth are exactly
what the flow exists to govern. Alternative — a quick hand-edit — was rejected: it
would be a fifth undocumented drift, in the file meant to prevent drift.

**Keep the data EBS in the module, gated behind `create_data_volume` (default `true`).**
The module never manages the live box, so matching prod's single-disk shape buys
nothing; a fresh account should get the layout that doesn't lose the DB with the root
volume. The toggle preserves the ability to mirror prod deliberately. Alternative —
remove the data volume to mirror reality — was rejected as encoding a known defect.

**Take the Ubuntu AMI as one input (`ubuntu_lts`) and derive the codename from it.**
The AMI name filter needs codename and number to agree (`resolute` + `26.04`; 26.04 is
"Resolute Raccoon", released 2026-04-23). A mismatch returns **no AMI silently** rather
than erroring — an expensive failure to debug. Hardcoding the codename was rejected as
the exact trap that made the module's original `noble`/24.04 filter wrong for this box.
A first attempt exposed two variables (`ubuntu_release` + `ubuntu_version`) with a
`validation` block on each; **testing proved that insufficient** — `noble` + `26.04`
passes both list-membership checks and still matches nothing. Cross-variable validation
would work (Terraform ≥1.9), but a single input with a `local` codename map is better:
it makes the invalid state unrepresentable rather than merely rejected.

**Solve the backup chicken-and-egg with Terraform, not by hand.**
`db-backup-s3.sh` needs a bucket and a role; Terraform already declares both, with
versioning, encryption, public-access block, and lifecycle expiry. Creating them by
hand would mean two more untracked console resources and would waste the module's first
genuinely useful application. This makes learning Terraform and fixing the 🔴 backup gap
the same task, which is the strongest reason to sequence it this way.

**Apply the bucket + role to the LIVE account, without importing the live box.**
`terraform apply` from empty state creates only what is in the config. Scoping the
first real apply to the S3 bucket and IAM role (via `-target`, or a separate state)
adds no EC2/EIP/volume and cannot touch the running box. This is the smallest possible
first apply: real value, near-zero blast radius, and a genuine `plan` to read.

**Fix `db-backup.sh`'s prune by documenting it, not deleting it.**
Rolling retention is correct once backups are scheduled and off-box. The defect is that
it deletes silently while that chain does not exist — on 2026-07-16 it would have
removed five 2026-07-08 dumps. Alternative — removing the prune — was rejected: the
50 GiB root disk previously hit 79% full, so unbounded local dumps are their own risk.

**Rehearse in a throwaway region of the same account, not a second account.**
A new account means new credentials, quota approvals, and a new key pair — friction
that in practice postpones the rehearsal indefinitely. A different region gives fresh
default-VPC infra and a genuine end-to-end `apply`→restore→verify→destroy at a few
cents. It does not exercise cross-account backup access; that gap is accepted and
noted.

## Risks / Trade-offs

- **The module has never been parsed; the 2026-07-16 edits are unverified.** →
  Install Terraform and run `validate` before anything else. Treat the current files as
  a draft, not a working module.
- **`terraform apply` on the live account creates real, billable resources.** → Scope
  the first apply to the bucket + IAM role, read the full plan, and confirm the resource
  count matches expectation before typing `yes`.
- **Attaching an IAM role to the running instance is a live change.** → It is additive
  (the instance has no role today) and requires no restart, but it is the only task here
  that touches production. Do it deliberately, verify with `aws sts get-caller-identity`
  from the box, and confirm the stack is still healthy afterwards.
- **A backup that has never been restored is a hope, not a backup.** → The rehearsal
  must restore a real dump onto a fresh host and serve traffic from it. Until then the
  29 off-box dumps are unproven.
- **Rehearsing in one region does not prove cross-account restore.** → Accepted. Note it
  in the runbook so the real migration budgets time for bucket access.
- **The `.env` copy pulled on 2026-07-16 is plaintext secrets on a laptop.** → Move to a
  password manager and delete the local copy; it holds `SECRET_KEY`,
  `POSTGRES_PASSWORD`, and live provider keys. Related: the SSH key lives in
  `Downloads/`, against the inventory's own §2 guidance, and may be cloud-synced.
- **This change fixes documents and provisioning, not the topology.** → Production still
  keeps its database on the root volume. Off-box backups reduce that risk; they do not
  remove it. The volume migration stays a named, deferred follow-up rather than an
  implied one.

## Migration Plan

Sequenced so that the risk drops before anything interesting happens:

1. **Durability first.** Secrets to a password manager; SSH key out of `Downloads/`.
   These need no Terraform and remove the largest standing risk.
2. **Truth.** Land the spec corrections and sweep the remaining false claims in
   `openspec/config.yaml` and `safe-db-migration-deploy/design.md`.
3. **Make the module real.** Install Terraform; `fmt`, `validate`, and read a `plan`.
4. **Smallest useful apply.** Bucket + IAM role in the live account; attach the role;
   set `BACKUP_S3_BUCKET`; run `db-backup-s3.sh`; confirm the object lands in S3.
5. **Schedule it.** Cron the S3 backup; verify a run happens unattended.
6. **Rehearse.** Full `apply` in a throwaway region → restore → verify → tear down,
   removing guarded resources by hand.

**Rollback:** every step is additive and independently reversible. The bucket and role
can be deleted (the bucket only after relaxing `prevent_destroy`); the instance role can
be detached; the cron entry removed. Nothing in this plan replaces, resizes, or
reformats a live resource, so there is no path here that loses data.

## Open Questions

- Where is `praxis924.com` registered, and does the migration need DNS-as-code or is a
  manual A-record change acceptable? (Manual is assumed; TTL should be lowered first.)
- Does the free tier expire on a known date? That sets the deadline for the rehearsal.
- Should the rehearsal restore into a *new* account after all, to prove cross-account
  bucket access — the one thing a same-account region test cannot cover?
- Should the `deploy` user (sudo, no keys, unused — inventory issue #5) be removed while
  the IAM role is being added, or left for a separate cleanup?
