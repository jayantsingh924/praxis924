# Praxis924 — Terraform (AWS single-EC2)

Infrastructure-as-code for the deployment described in
[`docs/11_aws_ec2_deployment_plan.md`](../../docs/11_aws_ec2_deployment_plan.md).
It replaces the **manual** "Phase 1: provision EC2" clicking — nothing else.

> **New to this? Follow [`GETTING_STARTED.md`](GETTING_STARTED.md)** — click-by-click
> from installing Terraform to a running box (and how to adopt an existing server
> without losing data).

## What it manages (and what it does NOT)

| Managed by Terraform | NOT managed here |
| --- | --- |
| EC2 instance, Elastic IP, security group | **App deploy** → `.github/workflows/deploy.yml` (CD) |
| A **separate persistent data EBS** (Postgres/Redis survive instance replacement) | **In-server config drift** after boot → re-run bootstrap / edit by hand |
| First-boot bootstrap: swap, Docker, Nginx (from the committed config), repo clone | **TLS** (`certbot`) → manual post-apply step (needs live DNS) |
| | **`.env` / secrets** → never baked in; copy them to the box yourself |

> This is a **skeleton to evaluate**, not a turnkey prod stack. Read every file
> before `apply`. If you already provisioned by hand, adopting this means either
> `terraform import`-ing the existing resources or a teardown+recreate (data risk).

## Prerequisites

- Terraform ≥ 1.6, AWS CLI configured (`aws configure`) with an IAM user (not root).
- An **existing** EC2 key pair (`key_name`).
- AWS Budgets + billing alerts set (see docs/11 — free tier is credit-based now).

## Usage

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # then edit (git-ignored)
terraform init
terraform plan       # READ the plan — confirm nothing is being destroyed
terraform apply
terraform output public_ip   # -> A record + DEPLOY_HOST secret
```

After `apply`, finish the manual steps the boot script prints
(`/var/log/praxis924-bootstrap.log` on the box):
1. Copy a real `.env` to `/home/ubuntu/praxis924/.env`.
2. Point DNS at the Elastic IP.
3. `sudo certbot --nginx -d <domain> -d www.<domain>`.
4. Push to `main` → the CD pipeline builds & starts the app.

## Data safety — read before you touch state

- Postgres/Redis data lives in Docker named volumes, which the boot script places
  on the **separate `aws_ebs_volume.data`** (via Docker `data-root` on `/mnt/data`).
  Rebuilding/replacing the instance does **not** delete it.
- That volume and the Elastic IP carry `lifecycle { prevent_destroy = true }`, so
  `terraform destroy` will **error out** rather than wipe your DB. To intentionally
  remove them, delete the `prevent_destroy` line first — deliberately.
- The boot script `mkfs`'s the data volume **only if it has no filesystem** (mounts
  by label otherwise), so re-attaching an existing volume never reformats it.
- Changing `ami`/`instance_type`/`root_*` may **replace** the instance. The data
  volume survives, but confirm the `plan` shows the DB volume unchanged.

## Remote state

Local state is fine for a first solo trial. For anything real, enable the S3 +
DynamoDB backend in [`versions.tf`](versions.tf) so state is encrypted, versioned,
and lock-protected — and never lands in git (already covered by `.gitignore`).
