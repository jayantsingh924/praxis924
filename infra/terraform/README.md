# Praxis924 — Terraform (infra skeleton)

> **Status: skeleton, not yet applied.** The live production box was provisioned
> by hand (see [`docs/plans/aws-ec2-deployment-plan.md`](../../docs/plans/aws-ec2-deployment-plan.md)).
> This module reproduces that infra as code so a **new AWS account** can be stood
> up with `terraform apply` instead of clicking through the console. Review every
> `terraform plan` before applying. Nothing here is battle-tested until you run it.

## What it creates

| Resource | Purpose |
|---|---|
| Security group | 22 (admin IP only), 80, 443 open; 3000/5432/6379/8000 stay private |
| EC2 instance | Ubuntu 26.04 LTS, t3.small/t4g.small, 50 GiB gp3 root, instance IAM role |
| **Data EBS volume** | The Postgres/pgvector volume — `prevent_destroy` guarded. **Optional** (`create_data_volume`) |
| Elastic IP | Stable public IP for DNS — `prevent_destroy` guarded |
| **S3 bucket** | Off-box DB backups (versioned, encrypted, lifecycle-expired) — `prevent_destroy` |
| IAM role/profile | Lets the box push backups to S3 **without keys on disk** |

## Scope — what this does NOT do

This is the **infra layer only**. `terraform apply` gets you a bootstrapped, empty
box; it is not a one-click Praxis924. Deliberately outside it:

- **No VPC** — adopts the account's default.
- **No DNS / Route53** — `praxis924.com`'s A record is pointed by hand at the
  `public_ip` output.
- **No app layer** — no repo clone, no `.env` (30+ secrets), no `docker compose up`,
  no backup restore, no Nginx/certbot. That's Phase 2+ of the deployment plan,
  roughly 45 minutes of documented manual work.
- **No mount/format of the data EBS** — auto-`mkfs` would reformat (= wipe) the
  volume on every re-attach. First-time init only, by hand.

## ⚠️ This is NOT a mirror of the live box

It encodes the infra the project *should* have, not exactly what production runs
today. Audited drift (see [`docs/ops/ec2-server-inventory.md`](../../docs/ops/ec2-server-inventory.md)):

| | Live box | This module |
|---|---|---|
| Data volume | **none** — Postgres is a Docker volume on the root disk (inventory §4, issue #4) | dedicated EBS, `prevent_destroy` |
| Security group | `launch-wizard-1` (console-made) | purpose-built, admin-only SSH |
| ufw | inactive | enabled by `user_data` |

The data-volume gap is the important one: on the live box **a lost root volume =
total data loss**. This module fixes that for a fresh account. Set
`create_data_volume = false` if you'd rather reproduce prod's current shape.

## Usage

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # then edit (key_name, admin_cidr, bucket)
terraform init
terraform plan       # READ THIS. Especially any "destroy"/"replace" lines.
terraform apply
terraform output     # public_ip, backups_bucket, ssh_hint, ...
```

Then finish the app layer manually per the deployment plan (Phase 2+): mount the
data EBS, `git clone`, drop `.env` (set `BACKUP_S3_BUCKET` to the `backups_bucket`
output), `docker compose up -d --build`, restore a backup, Nginx + certbot, DNS.

## Moving to a NEW AWS account (the whole point)

1. **Backups first.** On the old box: `scripts/db-backup-s3.sh` — confirm the dump
   lands in S3. That off-box copy is what makes the move safe.
2. In the **new account**: set AWS creds for it, edit `terraform.tfvars`
   (new `key_name`, `admin_cidr`, a new globally-unique `backup_bucket_name`),
   `terraform apply`. Use **fresh state** (new backend key) per account.
3. On the new box: `scripts/db-restore-s3.sh` pulls the latest dump from the OLD
   bucket (grant cross-account read, or `aws s3 cp` the object over first) and
   restores it.
4. Lower DNS TTL, point the A record at the new `public_ip`, validate, then tear
   down the old account.

### Adopting the EXISTING (hand-built) box instead of making a new one

Don't let `apply` create duplicates of live infra — `import` first:

```bash
terraform import aws_instance.app          i-061fe1c8e3d1db2c3
terraform import aws_eip.app               eipalloc-0abc...
terraform import aws_s3_bucket.backups     praxis924-backups
terraform import 'aws_ebs_volume.data[0]'  vol-0abc...   # only if create_data_volume = true
# ...then `terraform plan` until it shows no destructive diff.
```

**This is the one genuinely dangerous path here.** An empty state cannot touch the
live box — Terraform only manages what's in its state. Import changes that: a
post-import `plan` that shows "replace" on the instance or volume would destroy
real data. Read every line; `prevent_destroy` is the last line of defence, not the
first. Given the drift above, import will NOT come out clean without work.

## Testing it (do this BEFORE you need it)

The worst day to first run this is the day the old account expires. Rehearse while
the current box is still healthy — the whole test costs a few cents.

| Command | Touches AWS? | Cost | Use |
|---|---|---|---|
| `terraform validate` | no | free | syntax/type check |
| `terraform plan` | **read-only** | free | the safety net — always read it |
| `terraform apply` | yes, creates | ~$0.01/hr (t3.small) | the real test |

Full rehearsal: point creds at a throwaway account (or set an unused `region`),
`apply`, do the manual app steps, restore a backup, confirm the site serves, then
tear down. `terraform destroy` will **refuse** the EBS/EIP/bucket by design —
remove those by hand once you've confirmed you want them gone.

## Guardrails baked in

- `prevent_destroy` on the **data EBS**, **Elastic IP**, and **S3 backup bucket** —
  `terraform destroy` will refuse rather than nuke the crown jewels. This is the
  IaC safety net CLAUDE.md notes is missing today.
- `admin_cidr` validation refuses `0.0.0.0/0` on SSH.
- `ignore_changes = [ami]` so a newer Ubuntu AMI doesn't silently rebuild a live box.
- S3 backups: versioned + encrypted + public access blocked + lifecycle expiry.

## State

Local state by default. For anything real, switch to the S3 remote backend (block
is commented in `versions.tf`) so state isn't trapped on one laptop and can't be
lost. Never commit `*.tfstate` or `*.tfvars` (see `.gitignore`).
