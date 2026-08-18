# EC2 Production Server — Full Inventory & Runbook

> **Everything that lives on the Praxis924 production box, in one place.**
> Last audited: **2026-07-15** (via SSH, live). Re-audit after any infra change —
> every command used to gather this is listed at the bottom, so the whole document
> can be regenerated in ~5 minutes.

---

## 1. Instance identity

| Property | Value |
|---|---|
| Instance ID | `i-061fe1c8e3d1db2c3` |
| Type | **t3.small** (2 vCPU Xeon Platinum 8259CL, 2 GB RAM) |
| Region / AZ | **eu-north-1** (Stockholm) / `eu-north-1b` |
| AMI | `ami-0aba19e56f3eaec05` (Ubuntu) |
| Public IP | **13.49.14.173** (Elastic IP — DNS points here) |
| Private IP | `172.31.32.68` |
| Security group | `launch-wizard-1` |
| Hostname | `ip-172-31-32-68` |

## 2. Access

| What | Detail |
|---|---|
| SSH | `ssh -i praxis924.pem ubuntu@13.49.14.173` |
| Key pair | `praxis924.pem` (keep in `~/.ssh/`, **never** in synced folders like Downloads) |
| Login user | `ubuntu` (1 key in `authorized_keys`) |
| `deploy` user | Exists (in `sudo` group) but **unused** — empty home, no `authorized_keys`. CD connects as `ubuntu`. Vestigial; remove or wire up deliberately. |
| Root login | Via `sudo` from ubuntu (cloud-init default) |
| AWS console | Manual ops only. [`infra/terraform/`](../../infra/terraform/) exists but is an **unapplied skeleton** (no state, doesn't manage this box), so treat every console action as unguarded (see CLAUDE.md warnings) |

## 3. OS & resources

| Property | Value |
|---|---|
| OS | **Ubuntu 26.04 LTS**, kernel `7.0.0-1008-aws x86_64` |
| CPU | 2 vCPU |
| RAM | **2 GB** (tight — ~1.1 GB used at audit; the 4 containers + nginx fit but there is little headroom) |
| Swap | **4 GB** swapfile at `/swapfile` (in fstab) |
| Time sync | chrony |

## 4. Storage — ⚠️ READ THIS

**There is only ONE disk: a 50 GB gp root EBS volume (`nvme0n1`).**
**There is NO separate data EBS volume** — CLAUDE.md's claim that "the DB lives on
a separate data EBS volume" is **wrong** as of this audit. The Postgres data lives
in a Docker named volume **on the root disk**. If the root volume or instance is
lost, the database is lost with it (see Backups, §10).

| Mount | Device | Size | Used at audit |
|---|---|---|---|
| `/` | `nvme0n1p1` | 48.9 G | **9.3 G (20 %)** — after the 2026-07-15 cleanup (was 79 %) |
| `/boot` | `nvme0n1p13` | 1 G | 18 % |
| `/boot/efi` | `nvme0n1p15` | 106 M | 7 % |

**2026-07-15 cleanup:** pruned the dead **Docker build cache (28.2 GB)** and
unused images (0.5 GB) left over from when images were built on-box — deploys
now pull from GHCR, so nothing rebuilds here. If usage creeps up again, re-run:

```bash
sudo docker builder prune -af
sudo docker image prune -af          # in-use images are kept automatically
```

## 5. Network, ports & firewall

- **Security group** `launch-wizard-1` is the only firewall — **ufw is inactive** on the host.
- Publicly listening: **22** (sshd), **80/443** (nginx).
- Loopback-only (never exposed): `127.0.0.1:3000` frontend, `:8000` backend, `:5432` Postgres, `:6379` Redis — all via docker-proxy.

## 6. Domain, TLS & nginx

| Property | Value |
|---|---|
| Domain | **praxis924.com**, **www.praxis924.com** |
| TLS | Let's Encrypt via **certbot** (nginx plugin) |
| Cert expiry at audit | 2026-10-03 (**auto-renews** — `certbot.timer` runs 2×/day; verify with `systemctl list-timers | grep certbot`) |
| nginx | 1.28.3 (Ubuntu package, host-level — NOT in Docker) |
| Live config | `/etc/nginx/sites-available/praxis924` (symlinked into `sites-enabled/`) |
| Old backup | `sites-available/praxis924.bak.20260708T103708Z` |

### nginx config state & known drift
The live config is the **minimal certbot-managed variant**, NOT the fuller
committed [`docs/ops/nginx/praxis924.conf`](nginx/praxis924.conf). Differences:

- ✅ `location /` → `127.0.0.1:3000` (frontend)
- ✅ `location /api/` → `127.0.0.1:8000` — **no trailing slash** (the classic outage trap; see CLAUDE.md)
- ✅ `location /api/v1/messaging/ws` — WebSocket Upgrade block. **Added manually 2026-07-15** (was missing since launch → live messaging never worked in prod until then). Pre-edit backup: `/tmp/praxis924.nginx.bak.*` on the box (lost on reboot; the real canonical source is the committed conf).
- ❌ Missing vs committed conf: rate-limit zone (`limit_req`), security headers, `client_max_body_size 100m` (uploads > ~1 MB may 413!), gzip settings.

**On any server rebuild:** re-apply the committed conf (fill in the domain), keep
certbot's TLS lines, then `sudo nginx -t && sudo systemctl reload nginx`.
The deploy workflow **warns** (does not fail) if the WS block ever disappears.

## 7. Docker stack

| Component | Version |
|---|---|
| Docker Engine | 29.1.3 (Ubuntu package) |
| Docker Compose | 2.40.3 (plugin) |
| Note | `docker` requires **sudo** for the ubuntu user (not in docker group) |

### Running containers (all restart-always, all healthy at audit)

| Container | Image | Port (loopback) |
|---|---|---|
| `praxis924_frontend_app` | `ghcr.io/jayantsingh924/praxis924-frontend:latest` | 3000 |
| `praxis924_backend_app` | `ghcr.io/jayantsingh924/praxis924-backend:latest` | 8000 |
| `praxis924_db_app` | `pgvector/pgvector:pg16` | 5432 |
| `praxis924_redis_app` | `redis:7-alpine` | 6379 |

**Prod runs pre-built GHCR images** (`docker-compose.prod.yml`), not on-box builds.
Stale locally-built images from the on-box-build era were pruned 2026-07-15;
only the in-use images above remain.

### Docker named volumes (the actual data)

| Volume | Contents | Size at audit |
|---|---|---|
| `praxis924_pgdata` | **PostgreSQL data — the crown jewels** (learner progress, generated lessons, users) | 81 MB |
| `praxis924_uploads` | Uploaded datasets/files served at `/uploads` | 405 KB |
| `praxis924_redisdata` | Redis persistence (LLM cache — expendable) | 192 B |

`docker compose down -v` here = **wipe production**. Never run it on this box.

## 8. Application checkout & config

| Property | Value |
|---|---|
| Path | `/home/ubuntu/praxis924` |
| Remote | `git@github.com:jayantsingh924/praxis924.git` |
| Branch | `main` (CD does `git reset --hard origin/main` — never hand-edit tracked files here) |
| Compose files | `docker-compose.yml` + `docker-compose.prod.yml` (prod overlay → GHCR images) |
| Secrets | `.env` in the checkout root (git-ignored, survives deploys) |

### `.env` keys present (names only — values live ONLY on the box)
`ADMIN_EMAIL` `ADMIN_FULL_NAME` `ADMIN_PASSWORD` `COMPOSE_PROJECT_NAME`
`DATABASE_URL` `DBOS_CONDUCTOR_KEY` `DBOS_SYSTEM_DATABASE_URL` `ENV` `FRONTEND_URL`
`GEMINI_API_KEY` `GEMINI_MODEL` `GROQ_API_KEY` `GROQ_MODEL` `HF_MODEL` `HF_TOKEN`
`NVIDIA_API_KEY` `NVIDIA_MODEL` `POSTGRES_DB` `POSTGRES_PASSWORD` `POSTGRES_USER`
`REDIS_URL` `SECRET_KEY` `SEED_POOL_DIR` `SMTP_FROM_EMAIL` `SMTP_HOST`
`SMTP_PASSWORD` `SMTP_PORT` `SMTP_USER` `SMTP_USE_TLS`

**If this box dies, the `.env` dies with it** — keep an offline copy of the values
in a password manager.

### Ops scripts in the checkout (`scripts/`)
`check_migration_drift.sh` · `check_volume_identity.sh` (executable) ·
`db-backup.sh` · `db-backup-s3.sh` · `db-restore.sh` · `db-restore-s3.sh` ·
`verify_generation.sh` · `verify_grounding.sh`

## 9. Databases (inside `praxis924_db_app`)

| Database | Purpose |
|---|---|
| `practiceai` | Main application DB (SQLAlchemy models, pgvector embeddings) |
| `practiceai_dbos_sys` | **DBOS durable-workflow state** (generation pipeline) — in-process, not a separate service |

## 10. Backups — ⚠️ SCHEDULED LOCALLY, STILL NOT OFF-BOX

> **Corrected 2026-08-16 (SSH-verified).** `root`'s crontab now runs a nightly local backup —
> this was NOT true at the 2026-07-16 audit below and nobody updated this section when it
> changed. Off-box (S3) copy and a restore drill are still genuinely open; don't re-flag the
> local-scheduling gap as if it still exists.
>
> **Status (2026-08-17): local backup ✅ complete · off-site S3 backup 🟡 DEFERRED · restore
> drill 🔴 DEFERRED.** See `docs/project-plan.md` §4 Critical for the full breakdown, incl. why
> the S3 piece can't be finished by SSHing into this box (IAM role scoping — §9.1 below). This
> note is documentation only — no bucket, IAM policy, `.env` value, or cron line has been added.

**Current state (verified 2026-08-16 via SSH):**
```
$ sudo crontab -l
0 2 * * * cd /home/ubuntu/praxis924 && /bin/bash scripts/db-backup.sh >> /var/log/praxis924-backup.log 2>&1
```
Running successfully every night since at least 2026-08-09 (checked the log + the dumps
themselves — sizes growing steadily, 704K → 1.1M, no error lines). Disk at 21% used (38G free),
so the 7-day local retention in the script isn't a near-term risk. **Still open:**
1. **No off-box copy.** `BACKUP_S3_BUCKET` is unset in the box's `.env`; `db-backup-s3.sh` (which
   already exists and just calls `db-backup.sh` + `aws s3 cp`) has never run. A lost root
   volume/instance still takes every local dump down with it, same disk as Postgres (§4).
2. **No restore drill, ever.** `db-restore.sh`/`db-restore-s3.sh` exist and are unexercised.
3. The box's own IAM role (`Praxis924-CloudWatch-Agent-Role`) is deliberately scoped to
   metrics/logs only — confirmed via a live `aws s3 ls` / `aws sts get-caller-identity` call from
   the box, which correctly denies `s3:ListAllMyBuckets`. **Provisioning a bucket + a scoped
   `s3:PutObject`/`GetObject` policy needs AWS console/CloudShell access with an admin identity —
   it cannot be done by SSHing into the box itself**, same constraint documented for CloudWatch
   alarms in `ops/cloudwatch-monitoring.md` §7.

<details>
<summary>Original 2026-07-16 audit (kept for history — no longer describes current state)</summary>

At the 2026-07-15/07-16 audit: **no cron jobs existed** (user or root, beyond system
certbot/e2scrub) and there was **no separate data volume** (§4). The backup **scripts**
existed (`scripts/db-backup*.sh`, incl. S3 variants) but nothing ran them automatically.

**Dumps DID exist** — 28 of them in `~/praxis924/backups/`, dated 2026-07-08 →
2026-07-16, created by hand (roughly per the generate→publish→export batch habit).
Recent ones were ~250-310 KB and growing steadily; a few early ones were 20-byte
(failed/empty) artifacts. So the gap was never "nobody dumps the DB" — it was:

1. Nothing was scheduled — dumps happened only when someone remembered.
2. They only ever lived on the box. A dump on the root disk dies with the root
   disk, which is also where Postgres lives (§4). It protects against `DROP TABLE`,
   not against losing the instance.

**Off-box copy taken 2026-07-16:** all 29 dumps + `.env` pulled to the maintainer's
laptop and integrity-checked. That was a **one-time manual action** and did not recur.
</details>

### ⚠️ `db-backup.sh` deletes on every run
Line ~20 prunes `-mtime +7`, i.e. **any dump older than 7 days, unconditionally**.
On 2026-07-16 that would have removed the five 2026-07-08 dumps. Rolling retention
is fine once backups are scheduled and off-box; run it knowingly, not by surprise.
To dump without pruning, run the `pg_dump` line directly (note `sudo` — §7).

**Current real risk: a lost root volume = total data loss.** Recommended minimum:

```bash
# on the box — schedule a nightly S3 backup (verify the script's bucket config first)
crontab -e
# 0 3 * * * cd /home/ubuntu/praxis924 && ./scripts/db-backup-s3.sh >> /home/ubuntu/backup.log 2>&1
```

(Local memory/process note: `scripts/db-backup.sh` is also supposed to run after
each generate→publish→export batch — see auto-memory.)

## 11. Deploy pipeline (how code reaches this box)

1. Push to `main` on GitHub → **CI** (`ci.yml`: backend tests, frontend build, migration-drift check).
2. CI green → **CD** (`deploy.yml`): SSHes to this box, `git reset --hard origin/main`, `docker compose up -d` (pulls GHCR images), runs migration pre-flight, health-checks, **warns if the nginx WS block is missing**.
3. nginx/TLS are **not** touched by CD — host-managed only.
4. Secrets for CD live in GitHub repo settings: `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH` (+ optional `DEPLOY_PORT`).

## 12. System services & scheduled jobs

| Unit | Role |
|---|---|
| `docker.service` + `containerd.service` | Container runtime (restart-always brings the stack up on reboot) |
| `nginx` | Reverse proxy + TLS termination |
| `certbot.timer` | TLS renewal, 2×/day |
| `chrony` | NTP |
| `amazon-ssm-agent` (snap) | AWS Systems Manager (console session access fallback) |
| `e2scrub_all` (cron.d) | ext4 maintenance (stock) |
| `apparmor`, `apport`, `acpid` | Stock Ubuntu |

## 13. Known issues / action list (as of 2026-07-15)

| # | Issue | Severity | Fix |
|---|---|---|---|
| 1 | **No off-box DB backups** + no separate data volume. **Correction 2026-08-16: local scheduling is now solved** — `root`'s crontab runs `db-backup.sh` nightly and has been succeeding (§10) — this row is narrower than it used to be: it's the OFF-BOX copy + restore drill that's still missing | 🔴 High | `db-backup-s3.sh` still can't run: `BACKUP_S3_BUCKET` is absent from `.env` (§8), no bucket exists, and the role needs a scoped `s3:PutObject` policy. **Correction 2026-07-18:** this row previously said "the box has no instance IAM role" — that is no longer true; `Praxis924-CloudWatch-Agent-Role` is attached and verified (see [cloudwatch-monitoring.md](cloudwatch-monitoring.md) §3). So: create bucket + attach S3 policy to the *existing* role, then cron it (§10). Quickest partial mitigation is AWS Backup EBS snapshots, which need no box-side change at all. **None of this can be done by SSHing into the box** — the role deliberately can't list/create buckets; needs AWS console/CloudShell with an admin identity |
| 2 | ~~Root disk 79 % full (28 GB dead build cache)~~ | ✅ Fixed 2026-07-15 | Pruned to 20 % used (§4) |
| 3 | nginx drift vs committed conf (no rate-limit, no `client_max_body_size` → big uploads 413) | 🟠 Medium | Re-apply committed conf around certbot lines (§6) |
| 4 | ~~Docs claim a separate data EBS volume exists — it does not~~ Docs fixed 2026-07-16 (CLAUDE.md, CHANGELOG, deployment plan, ADR 0008). **The underlying risk remains**: Postgres is still on the root disk | 🟠 Medium | Attaching a data volume + migrating `pgdata` is DB surgery on the crown jewels — needs its own change, not a doc edit |
| 5 | `deploy` user half-configured (sudo, no keys, unused) | 🟡 Low | Delete it, or move CD onto it with least privilege |
| 6 | 2 GB RAM with ~800 MB available | 🟡 Low | Watch under load; t3.small → t3.medium is the cheap fix |
| 7 | Smoke-test users `ws-e2e-*@example.com` accumulate in prod DB per run | 🟡 Low | Periodic cleanup query |

## 14. Re-audit cheat-sheet (run these to regenerate this doc)

```bash
# identity (IMDSv2)
TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id  # etc.

lsb_release -d && uname -rm && uptime -p          # OS
free -h && swapon --show && nproc                  # resources
lsblk && df -h && cat /etc/fstab                   # storage
sudo docker ps -a && sudo docker volume ls && sudo docker system df -v   # docker
sudo docker images
cd ~/praxis924 && git log -1 --oneline && git status --short && grep -oE '^[A-Z_]+' .env | sort
sudo certbot certificates && systemctl list-timers | grep certbot
sudo ufw status && sudo ss -tlnp
crontab -l; sudo crontab -l; ls /etc/cron.d/
sudo docker exec praxis924_db_app psql -U <user> -l
```
