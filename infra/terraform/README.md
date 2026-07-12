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
| EC2 instance | Ubuntu 24.04, t3.small/t4g.small, gp3 root, instance IAM role |
| **Data EBS volume** | The Postgres/pgvector volume — `prevent_destroy` guarded |
| Elastic IP | Stable public IP for DNS — `prevent_destroy` guarded |
| **S3 bucket** | Off-box DB backups (versioned, encrypted, lifecycle-expired) — `prevent_destroy` |
| IAM role/profile | Lets the box push backups to S3 **without keys on disk** |

It intentionally does **not**: create a VPC (adopts the default), clone the repo,
write `.env`, or mount/format the data EBS (auto-`mkfs` would wipe the DB — that
step is manual, first-time only).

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
terraform import aws_instance.app        i-0abc...
terraform import aws_ebs_volume.data     vol-0abc...
terraform import aws_eip.app             eipalloc-0abc...
terraform import aws_s3_bucket.backups   praxis924-backups
# ...then `terraform plan` until it shows no destructive diff.
```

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
