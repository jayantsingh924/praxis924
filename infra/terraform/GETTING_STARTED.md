# Getting started with the Praxis924 Terraform

Step-by-step, follow-along guide to go from "files exist" to "infra running" —
**and how to do it without nuking data**. Read [`README.md`](README.md) once for the
big picture; this file is the click-by-click.

> **Golden rule:** Terraform only does what `terraform apply` tells it. Nothing here
> touches AWS until step 6. Always read the `plan` before you `apply`.

---

## 0. What you'll end up with

A fresh Ubuntu EC2 + Elastic IP + firewall + a **separate data disk**, booted with
Docker/Nginx and your repo cloned. It does **not** deploy the app (that's the CD
pipeline) and does **not** set up TLS or `.env` (manual steps 7).

**Cost warning:** this creates real, billable AWS resources. Set an AWS Budget +
billing alert first (see `docs/11_aws_ec2_deployment_plan.md`). `t4g.small` + a small
EBS is cheap but **not** free forever.

---

## 1. Install Terraform

- **Windows:** `winget install HashiCorp.Terraform`  (or `choco install terraform`)
- **macOS:** `brew install terraform`
- **Linux:** see https://developer.hashicorp.com/terraform/install

Verify:
```bash
terraform version    # expect >= 1.6.0
```

## 2. Install + configure AWS CLI

- Install: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
- Create an **IAM user** (not the root account) with programmatic access and
  permissions to manage EC2/VPC/EBS/EIP. Then:
```bash
aws configure
# paste Access Key ID, Secret Access Key, default region (e.g. ap-south-1)
aws sts get-caller-identity   # confirms creds work
```

## 3. Create an EC2 key pair (for SSH)

Pick a name and create it; save the private key somewhere safe.
```bash
aws ec2 create-key-pair --key-name praxis924-key \
  --query 'KeyMaterial' --output text > ~/.ssh/praxis924-key.pem
chmod 600 ~/.ssh/praxis924-key.pem
```
(`praxis924-key` is what you'll put in `key_name` below.)

## 4. Fill in your variables

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
```
Edit `terraform.tfvars` (it's git-ignored — never commit it):
- `key_name` → the key pair from step 3 (`praxis924-key`)
- `allowed_ssh_cidr` → **your** public IP as `x.x.x.x/32` (find it: `curl ifconfig.me`).
  Never `0.0.0.0/0`.
- `repo_url` → your GitHub repo URL. Public HTTPS works out of the box; a private repo
  needs a deploy key on the box (see step 7).
- `domain` → e.g. `praxis924.com` (used in the Nginx `server_name`).
- `instance_type` + `instance_architecture` must match: `t4g.small`/`arm64` (default) or
  `t3.small`/`amd64`.

## 5. Initialise + sanity-check

```bash
terraform init        # downloads the AWS provider
terraform fmt         # tidy formatting (optional)
terraform validate    # catches syntax/type errors — this is what we couldn't run for you
```

## 6. Plan, then apply

```bash
terraform plan        # READ IT. Expect only "+ create" lines, no "- destroy".
terraform apply       # type 'yes' to build
```
When it finishes:
```bash
terraform output public_ip     # the Elastic IP
terraform output ssh_command
```

## 7. Finish the manual steps (Terraform can't do these safely)

The boot script logs progress to `/var/log/praxis924-bootstrap.log` on the box.

1. **SSH in:** `ssh -i ~/.ssh/praxis924-key.pem ubuntu@<public_ip>`
2. **Private repo?** add a deploy key so the box can pull:
   `ssh-keygen -t ed25519 -f ~/.ssh/deploy -N ""` → add `~/.ssh/deploy.pub` as a
   read-only Deploy Key in GitHub → set the repo's `origin` to the SSH URL.
3. **Drop a real `.env`** at `/home/ubuntu/praxis924/.env` (scp it up — never bake secrets in).
4. **First start:** `cd /home/ubuntu/praxis924 && docker compose up -d --build`
   (or just push to `main` and let the CD pipeline do it).
5. **DNS:** point the domain's A record at the Elastic IP.
6. **TLS:** `sudo certbot --nginx -d <domain> -d www.<domain>`
7. **Wire CD:** set the `DEPLOY_*` repo secrets to this box (`DEPLOY_HOST` = the Elastic IP).

---

## Adopting your EXISTING (manually-built) server — read this

If you already have a running server, `terraform apply` as-is will build a **second,
separate** box. To bring the existing one under Terraform instead, you must `import`
each resource so Terraform adopts it rather than recreating it. This is fiddly and
**risky** — do it deliberately, not in a hurry.

Rough shape (IDs from the AWS console / CLI):
```bash
terraform import aws_instance.app           i-0123456789abcdef0
terraform import aws_eip.app                eipalloc-0123456789abcdef0
terraform import aws_security_group.web     sg-0123456789abcdef0
terraform import aws_ebs_volume.data        vol-0123456789abcdef0   # if you even have a separate data disk
```
Then `terraform plan` and **inspect every diff**. Terraform will want to "fix"
anything that differs from the `.tf` files — if a planned change would **replace** the
instance or **recreate** a volume, STOP: that can destroy data. Options: adjust the
`.tf` to match reality, add `lifecycle { ignore_changes = [...] }`, or accept a
carefully planned migration (snapshot the DB volume first).

> Honest take: if your current box doesn't already keep the DB on a separate EBS,
> importing won't magically move it. The cleanest path is often: snapshot/back up the
> DB → let Terraform build a fresh box → restore the DB there → cut DNS over. More work,
> far less chance of a mid-import data loss.

---

## Day-2: changing things safely

- **Any change:** edit `.tf` → `terraform plan` → read → `terraform apply`.
- **Watch for "forces replacement"** in the plan on `aws_instance.app` — that terminates
  and recreates the box. The **data EBS is separate and has `prevent_destroy`**, so the
  DB survives, but the box's local state (anything not on `/mnt/data`, and un-pushed
  changes) is gone. Re-run the manual steps 7 after replacement.
- **Never** hand-edit tracked files on the server (CD does `git reset --hard`).

## Tearing down (on purpose)

```bash
terraform destroy
```
This will **error** on the data volume and Elastic IP — that's the `prevent_destroy`
guard doing its job. To actually remove them, delete the `prevent_destroy` lines in
`main.tf` first, and **back up the DB before you do** (`docker compose exec db pg_dump ...`).

## Remote state (do this before it's a team thing)

Local `terraform.tfstate` is fine for a solo first run but easy to lose/leak. Enable the
S3 + DynamoDB backend block in [`versions.tf`](versions.tf) so state is encrypted,
versioned, and lock-protected.

---

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `no valid credential sources` | `aws configure` not done / wrong profile. |
| `InvalidKeyPair.NotFound` | `key_name` doesn't exist in this region (step 3). |
| `UnauthorizedOperation` | IAM user lacks EC2/VPC/EBS permissions. |
| SSH times out | `allowed_ssh_cidr` isn't your current IP (`curl ifconfig.me`). |
| App won't start after boot | `.env` missing on the box, or repo clone failed (private repo needs the deploy key) — check `/var/log/praxis924-bootstrap.log`. |
| Plan wants to replace the instance | An immutable field (AMI/type) changed — expected; confirm the data volume is untouched before applying. |
