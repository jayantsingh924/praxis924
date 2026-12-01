# AWS EC2 Deployment Plan

This runbook deploys Praxis924 to one Ubuntu EC2 instance with Docker Compose,
host-level Nginx, Let's Encrypt TLS, PostgreSQL, and Redis. It is designed for a
low-traffic launch and for later migration to another VPS without application
changes.

## Important Free Tier note (2026)

AWS accounts created on or after July 15, 2025 use a credits-based Free Plan.
It ends after six months or when the credits are exhausted, whichever happens
first. Treat "free for six months" as a budget target, not a guarantee. Configure
AWS Budgets and billing alerts before creating resources.

Useful official references:

- [AWS EC2 Free Tier usage](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html)
- [AWS Free Tier FAQs](https://aws.amazon.com/free/free-tier-faqs/)
- [AWS T4g free trial](https://aws.amazon.com/ec2/faqs/)

As of July 2026, `t4g.small` provides 2 GiB RAM on ARM and has a 750-hour monthly
trial through December 31, 2026. Verify eligibility and the end date in the AWS
console before launch. Use `t3.small` if ARM availability or compatibility is a
problem. Avoid `t3.micro` for on-server image builds: 1 GiB RAM is too tight for
this Next.js and Python build without significant swap pressure.

## Target architecture

```text
Browser -> Route 53/domain DNS -> EC2 Elastic IP
        -> Nginx :80/:443
           |-- /       -> 127.0.0.1:3000 (Next.js)
           `-- /api/*  -> 127.0.0.1:8000 (FastAPI)

Docker Compose private network
  frontend -> backend -> PostgreSQL/pgvector
                      -> Redis
```

Only ports 22, 80, and 443 are public. Compose binds application and data ports
to `127.0.0.1`, so PostgreSQL, Redis, FastAPI, and Next.js are not directly
reachable from the internet.

## Phase 0: decisions and secrets

Required inputs:

- Production domain, for example `praxis924.com`
- AWS region, preferably close to users
- EC2 instance choice: `t4g.small` preferred, `t3.small` fallback
- GitHub repository access method: deploy key or fine-grained token
- AI provider keys, if production AI features are enabled
- Admin email and a unique admin password

Create an AWS Budget with email alerts at 50%, 80%, and 100% of the intended
monthly spend. Enable MFA on the AWS root user and use an IAM admin user for
daily work.

## Phase 1: provision EC2

1. Launch Ubuntu Server 26.04 LTS ("resolute"). *The live box runs 26.04; this step
   said 24.04 until 2026-07-16.*
2. Allocate and associate an Elastic IP.
3. Use at least 25-30 GiB gp3 storage. *The live box has 50 GiB, which is what
   `infra/terraform/` now defaults to — Docker images and build cache filled a smaller
   disk to 79% once (inventory §4).*
4. Security group inbound rules:
   - TCP 22 from the administrator's IP only.
   - TCP 80 from `0.0.0.0/0` and `::/0`.
   - TCP 443 from `0.0.0.0/0` and `::/0`.
5. Do not open 3000, 5432, 6379, or 8000.
6. Configure the UFW firewall on the host:
   ```bash
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow 22/tcp
   sudo ufw allow 80/tcp
   sudo ufw allow 443/tcp
   sudo ufw --force enable
   sudo ufw status
   ```


Configure 2-4 GiB swap on a 2 GiB instance:

```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

Install the runtime:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl git nginx certbot python3-certbot-nginx
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
newgrp docker
docker version
docker compose version
```

## Phase 2: deploy the application

```bash
sudo mkdir -p /opt/praxis924
sudo chown "$USER":"$USER" /opt/praxis924
git clone https://github.com/jayantsingh924/praxis924.git /opt/praxis924
cd /opt/praxis924
cp .env.example .env
chmod 600 .env
```

Set these production values in `.env`:

```dotenv
ENV=production
SECRET_KEY=<at-least-32-random-characters>
POSTGRES_PASSWORD=<unique-database-password>
DATABASE_URL=postgresql+psycopg://postgres:<same-password>@db:5432/praxis924
DBOS_SYSTEM_DATABASE_URL=postgresql://postgres:<same-password>@db:5432/praxis924_dbos_sys
DBOS_CONDUCTOR_KEY=
BACKEND_CORS_ORIGINS=["https://YOUR_DOMAIN"]
NEXT_PUBLIC_API_URL=https://YOUR_DOMAIN/api/v1
ADMIN_EMAIL=<admin-email>
ADMIN_PASSWORD=<unique-admin-password>
```

Generate secrets on the server:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Build and start:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8000/health/ready
curl -I http://127.0.0.1:3000/
```

The frontend API URL is compiled into its image. If the domain changes, update
`NEXT_PUBLIC_API_URL` and rebuild the frontend.

## Phase 3: Nginx and HTTPS

The canonical, ready-to-deploy config is committed at
[`docs/ops/nginx/praxis924.conf`](../ops/nginx/praxis924.conf) — copy it rather than
retyping:

```bash
sudo cp docs/ops/nginx/praxis924.conf /etc/nginx/sites-available/praxis924
# then edit YOUR_DOMAIN in the file
```

> ⚠️ **Never put a trailing slash on the `/api` `proxy_pass` target.**
> `proxy_pass http://127.0.0.1:8000/;` rewrites `/api/v1/...` → `/v1/...` and
> every API call 404s (this caused the `/learn` "Not Found" outage). Use
> `proxy_pass http://127.0.0.1:8000;` — no trailing slash. This lives on the
> server (`/etc/nginx/sites-available/praxis924`), **not** in the container, so
> a server rebuild can silently reintroduce the bug — re-copy the committed file.

For reference, the config is:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name YOUR_DOMAIN www.YOUR_DOMAIN;

    client_max_body_size 100m;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_read_timeout 300s;
    }

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable it, point the domain's A record to the Elastic IP, then issue TLS:

```bash
sudo ln -s /etc/nginx/sites-available/praxis924 /etc/nginx/sites-enabled/praxis924
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d YOUR_DOMAIN -d www.YOUR_DOMAIN
sudo certbot renew --dry-run
```

## Phase 4: validation

- Open `https://YOUR_DOMAIN` and complete login.
- Confirm `https://YOUR_DOMAIN/api/v1/` routes to FastAPI.
- Check `docker compose ps`; all services must be healthy.
- Check `docker compose logs --tail=100 backend frontend`.
- Confirm ports 3000, 5432, 6379, and 8000 are unreachable externally.
- Reboot EC2 once and verify all containers return automatically.
- Test one database backup and restore before launch.

## Phase 5: backups and operations

To configure automated daily database backups on the host at 02:00 AM, add a crontab entry for the deployment user:
```bash
crontab -e
```
Add the following line to the crontab:
```cron
0 2 * * * /opt/praxis924/scripts/db-backup.sh >> /var/log/praxis924-backup.log 2>&1
```

Make sure the backup and restore scripts have execution permissions:
```bash
chmod +x /opt/praxis924/scripts/db-backup.sh
chmod +x /opt/praxis924/scripts/db-restore.sh
```

A backup on the same EC2 disk is not sufficient. Copy backups off the instance (S3 is recommended). Keep at least seven daily backups (older backups are pruned automatically by the script).

Operational commands:

```bash
cd /opt/praxis924
git pull --ff-only
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 backend frontend
docker system prune -f
```

Before each deployment, create a database backup. Do not run `docker compose down
-v` in production because `-v` deletes the database and Redis volumes.

## Phase 6: GitHub Actions deployment (implemented)

CD is implemented in `.github/workflows/deploy.yml` (see also CLAUDE.md
"Deploy & infra"). Actual flow:

1. `ci.yml` runs the backend tests and the frontend build on every push/PR to `main`.
2. A trusted maintainer manually dispatches `deploy.yml` on `main` after reviewing CI.
   Merges, CI completions, and fork pull requests do not deploy automatically.
3. The server runs `git reset --hard origin/main` (mirrors `main`) and
   `docker compose up -d --build`.
4. The workflow health-checks `http://127.0.0.1:8000/health` (and the frontend on
   `:3000`) and fails the deploy if they do not come up.

Required repository secrets:

- `DEPLOY_HOST`
- `DEPLOY_USER`
- `DEPLOY_SSH_KEY`
- `DEPLOY_PATH` (e.g. `/home/ubuntu/praxis924`)
- `DEPLOY_PORT` (optional; defaults to 22)

The deploy job references a GitHub `production` environment — require reviewer approval
and store `DEPLOY_*` values as environment secrets. Verify those settings in GitHub before
enabling production dispatch. Never store `.env` or production credentials in source control.
Because the box is reset to `origin/main`, never hand-edit tracked files on the server.

## Migration exit plan

To move to Hetzner, Hostinger, Oracle Cloud, or another VPS:

1. Provision Ubuntu, Docker, Nginx, and TLS on the new host.
2. Clone this repository and transfer `.env` securely.
3. Restore the latest PostgreSQL backup.
4. Start Compose and verify health checks.
5. Lower DNS TTL, point DNS to the new IP, and monitor.
6. Keep the old server read-only until validation completes.

The application containers and data format remain unchanged; the migration is
primarily backup/restore plus DNS switching.

## Move to another AWS account

The "exit plan" above is VPS-agnostic. Moving to a **different AWS account**
specifically is now scripted on both ends:

- **Off-box backups** — [`scripts/db-backup-s3.sh`](../../scripts/db-backup-s3.sh)
  runs the local dump and pushes it to S3, and
  [`scripts/db-restore-s3.sh`](../../scripts/db-restore-s3.sh) pulls the latest
  dump back on a fresh box. A backup that lives only on the EC2 disk dies with the
  account, so this off-box copy is what makes an account move safe (it closes the
  gap Phase 5 warns about). Auth is via an **instance IAM role** — no AWS keys in
  `.env`. Add the daily cron on the box:
  ```cron
  15 2 * * * /opt/praxis924/scripts/db-backup-s3.sh >> /var/log/praxis924-backup-s3.log 2>&1
  ```
  and set `BACKUP_S3_BUCKET` (and optionally `AWS_REGION`) in `.env`.
- **Infra as code** — [`infra/terraform/`](../../infra/terraform/) creates the
  EC2 + optional data EBS + security group + Elastic IP + S3 backup bucket + IAM role in
  any account with `terraform apply`, instead of clicking through the console.
  Crown-jewel resources carry `prevent_destroy`. See its
  [README](../../infra/terraform/README.md) and
  [ADR 0008](../decisions/0008-terraform-unapplied-skeleton-for-account-migration.md).
  **It has never been applied and `terraform plan` has never run** — review the plan
  line by line before applying. It covers the **infra layer only**: everything in
  Phase 2+ below (mount, clone, `.env`, Compose, Nginx/certbot, DNS) stays manual, so
  this is not a one-click Praxis924.
  **Note:** the module provisions a dedicated data EBS by default (`create_data_volume`),
  which the live box does **not** have — prod keeps Postgres on the root disk. A new
  account gets the safer layout; that is a deliberate divergence, not a reproduction.

Procedure:

1. **Old account:** run `scripts/db-backup-s3.sh` and confirm the dump lands in S3.
2. **New account:** point your AWS credentials at it, edit
   `infra/terraform/terraform.tfvars` (new `key_name`, your `admin_cidr`, a new
   globally-unique `backup_bucket_name`), and `terraform apply` with **fresh state**
   (a new backend key per account). **Do not `terraform import` the live box** — it is
   the only path here that can destroy real data, and it buys nothing for a migration
   that creates fresh resources anyway (ADR 0008).
3. **New box:** mount the data EBS if you provisioned one (`mkfs` ONCE — verify the
   device name first; Terraform deliberately never formats it), clone the repo, drop
   `.env` (set `BACKUP_S3_BUCKET` to the `backups_bucket` output),
   `docker compose up -d --build`.
4. **Restore:** `scripts/db-restore-s3.sh` — grant the new account cross-account read
   on the old bucket, or `aws s3 cp` the object across first.
5. **Cutover:** lower DNS TTL, point the A record at the new Elastic IP, validate
   (Phase 4), then decommission the old account. Keep the old box read-only until
   validation completes.
