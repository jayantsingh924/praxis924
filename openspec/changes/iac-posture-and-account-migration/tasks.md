## 1. Durability first (no Terraform needed — do this before anything else)

- [ ] 1.1 Move `C:\Users\jayan\praxis924-offbox-backup\praxis924.env.backup` into a password manager, then delete the local plaintext copy — it holds `SECRET_KEY`, `POSTGRES_PASSWORD`, `GROQ_API_KEY`, `SMTP_PASSWORD` and other live keys
- [ ] 1.2 Move `your-server-key.pem` out of `C:\Users\jayan\Downloads\` into `~/.ssh/` and confirm the folder is not cloud-synced (inventory §2 warns against exactly this)
- [ ] 1.3 Verify the 29 off-box dumps are intact and keep them until the S3 chain works: `gzip -t` each file in `C:\Users\jayan\praxis924-offbox-backup\`

## 2. Correct the source of truth

- [ ] 2.1 Apply the `deployment` delta: rewrite the "no IaC / data EBS" requirement to the audited topology (unapplied Terraform, single root disk, no data volume)
- [ ] 2.2 Fix `openspec/specs/deployment/spec.md` **Purpose** (line ~4) — it repeats both false claims and is not covered by the requirement delta
- [ ] 2.3 Apply the `prod-readiness` delta: off-box durability, proven restore, and the honest "currently unmet" status
- [ ] 2.4 Add the new `infrastructure-as-code` spec
- [ ] 2.5 Sweep the remaining false claims in the OpenSpec tree: `openspec/config.yaml` (~line 19, "optional Terraform IaC") and `openspec/changes/safe-db-migration-deploy/design.md` (~line 21, "there is no Terraform or other IaC in this repo")
- [x] 2.6 Grep the repo for `data EBS`, `separate data volume`, and `no Terraform`. **Done 2026-07-16 — this task's own list (2.5) was incomplete.** The myth lived in **six** files, not four; `CHANGELOG.md` and `docs/plans/aws-ec2-deployment-plan.md` were missed entirely. Re-run this grep after 2.5 and after any future edit; do not trust a hand-written list of locations
- [x] 2.7 Fix `CHANGELOG.md` — its Terraform entry described a `user_data` that sets Docker `data-root` on the data volume, installs Nginx from the committed config, clones the repo, and does mkfs-only-if-empty. It does **none** of these. Corrected 2026-07-16, plus an `[Unreleased]` entry for this work
- [x] 2.8 Fix `docs/plans/aws-ec2-deployment-plan.md` — said "Ubuntu 24.04" (prod runs 26.04), "25-30 GiB" (module now 50), and referred to the data EBS as if prod had one. Corrected 2026-07-16
- [x] 2.9 Write ADR 0008 recording the posture and its rejected alternatives. **This exists because `design.md` gets archived on sync** — burying the "why we never import" reasoning in `openspec/changes/archive/`. ADRs are permanent and indexed; the change docs are not

## 3. Make the Terraform module real (it has never been parsed)

- [ ] 3.1 Install Terraform (`winget install Hashicorp.Terraform`) and confirm `terraform version`
- [ ] 3.2 `terraform fmt -check` and `terraform validate` in `infra/terraform/` — this is the first time the 2026-07-16 edits are checked at all; fix whatever it reports
- [ ] 3.3 Create `terraform.tfvars` from the example: `key_name` (the real EC2 key pair name — confirm it in the AWS console), `admin_cidr` as your own `/32`, and a globally-unique `backup_bucket_name`
- [ ] 3.4 `terraform init`, then `terraform plan` — read every line and confirm it proposes ~10 creates and **zero** destroys; do not apply yet
- [ ] 3.5 Walk the plan output together as the Terraform learning step: state, diff, and why an empty state cannot touch the live box

## 4. Close the backup gap (smallest useful apply — bucket + IAM role only)

- [ ] 4.1 `terraform apply -target=aws_s3_bucket.backups -target=aws_iam_instance_profile.app` (plus the bucket's versioning/encryption/public-access/lifecycle resources) — confirm the plan adds no EC2, EIP, or EBS before typing `yes`
- [ ] 4.2 Attach the instance profile to the running instance `i-061fe1c8e3d1db2c3` (the only task here that touches production — additive, no restart)
- [ ] 4.3 From the box, verify the role works: `aws sts get-caller-identity` and `aws s3 ls s3://<bucket>/`; install the aws CLI first if absent (`sudo snap install aws-cli --classic`)
- [ ] 4.4 Add `BACKUP_S3_BUCKET` (and `AWS_REGION=eu-north-1`) to `.env` on the box — it is currently absent, which is why `db-backup-s3.sh` aborts on its first check
- [ ] 4.5 Run `sudo ./scripts/db-backup-s3.sh` and confirm the object lands in S3 — note this run's prune WILL delete the five 2026-07-08 dumps, which is acceptable only because task 1.3 preserved them off-box
- [ ] 4.6 Confirm the stack is still healthy after the role attach: `sudo docker ps` all healthy, and the site serves over HTTPS
- [ ] 4.7 Add the cron entry (`15 2 * * *`) and verify an unattended run actually uploads — check the next morning, do not assume

## 5. Document the deletion hazard

- [ ] 5.1 Add the `-mtime +7` prune warning to `scripts/db-backup.sh`'s header comment — it currently describes retention as pruning "old backups" without saying it deletes unconditionally on every run
- [ ] 5.2 Document the no-prune escape hatch (run the `pg_dump` line directly, with `sudo`) wherever the script is referenced

## 6. Rehearse the account migration (while the current box is still healthy)

- [ ] 6.1 Pick a throwaway region, set `region`/`availability_zone`, and use fresh state (a separate backend key or working dir) so the rehearsal cannot collide with task 4's state
- [ ] 6.2 Full `terraform apply` — record how long it takes and what breaks
- [ ] 6.3 Complete the manual app layer per `docs/plans/aws-ec2-deployment-plan.md`: mount the data EBS (`mkfs` ONCE — verify the device name first), clone, drop `.env`, `docker compose up -d`
- [ ] 6.4 Restore from the off-box dump via `scripts/db-restore-s3.sh` and confirm the app serves real data — this is the first time a Praxis924 backup has ever been proven restorable
- [ ] 6.5 Tear down: `terraform destroy` will refuse the EBS/EIP/bucket by design — remove them by hand once you have confirmed you want them gone
- [ ] 6.6 Write the rehearsal up in `docs/plans/aws-ec2-deployment-plan.md`: real elapsed time, every surprise, and the fact that a same-region test does not prove cross-account bucket access

## 7. Reconcile docs with what actually happened

- [ ] 7.1 Update `docs/ops/ec2-server-inventory.md` §10 and issue #1 once backups are scheduled and off-box — the 🔴 only clears when a restore has been proven, not when the cron is written
- [ ] 7.2 Update `CLAUDE.md`'s IaC paragraph if the posture changed (e.g. the bucket + role are now Terraform-managed while the box is not) — a half-managed account is more confusing than an unmanaged one, so say so explicitly
- [ ] 7.3 Answer the design's open questions in the proposal or a follow-up: DNS registrar, free-tier expiry date, cross-account rehearsal, and the vestigial `deploy` user (inventory issue #5)
- [ ] 7.4 Run `openspec validate iac-posture-and-account-migration` and `/opsx:sync` to merge the deltas into `openspec/specs/`
