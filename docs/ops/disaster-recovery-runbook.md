# Disaster Recovery Runbook

**Last drill: 2026-07-25 — PASSED** (evidence below). Owner: ops.

## What protects us today

| Layer | State |
|---|---|
| Daily local DB backup | ✅ **root cron, 02:00** on the box: `scripts/db-backup.sh` → `backups/praxis924_*.sql.gz`, validated (gzip -t + min-size), `latest.sql.gz` symlink, 7-day retention, log `/var/log/praxis924-backup.log`. (Earlier "nothing runs the scripts" note was stale.) |
| Pre-deploy backup | ✅ deploy runs `db-backup.sh` before each release |
| Canonical content | ✅ `content_pool/` in Git — the curriculum survives total DB loss independently |
| **Off-box copy** | ❌ **GAP.** Backups live on the same root volume as the DB — instance/volume loss loses both. See "Remaining gap" below. |

## Recovery procedure (drilled)

```
1. Fresh/repaired box: follow docs/plans/aws-ec2-deployment-plan.md (provision + clone + .env + deploy)
2. Restore:   psql: CREATE DATABASE praxis924; CREATE EXTENSION vector;
              gunzip -c backups/latest.sql.gz | docker compose exec -T db psql -U $POSTGRES_USER -d praxis924
3. Reconcile: CCSS pull for any scope the diff shows as pool_ahead/diverged
              (content newer than the backup lives in Git; the pull converges the DB to canonical)
4. Verify:    counts + published counts + student snapshot + CCSS Synced + integrity report
```

## Drill evidence (2026-07-25, on the production box, into `praxis924_drill`)

- Restore from `latest.sql.gz` (536K): **0 errors, 2 seconds**.
- Restored DB: **128 lessons, all published** — matches production.
- Learner data intact: **22 users, 11 attempts, 1 progress, 26 achievements, 0 broken refs** — identical to live.
- CCSS on the restored DB correctly showed **21 diverged** (the backup predated that day's content pull),
  proving step 3 is load-bearing and the diff engine detects backup-vs-canonical drift precisely.
- Drill DB dropped after verification; production untouched throughout.

## Objectives

- **RPO (data loss window): ≤ 24h** (daily 02:00 backup; content itself ~0 via Git — only learner rows
  written since the last dump are at risk).
- **RTO (restore only): ~2 minutes** (2s restore + verification). **RTO (full box loss): ~30–60 min**,
  dominated by provisioning + deploy per the deployment plan, not by the restore.

## Remaining gap — off-box backups (owner action, AWS console)

The scripts are ready (`scripts/db-backup-s3.sh` / `db-restore-s3.sh`); what's missing is AWS-side setup
that must be done in the console (no IaC applied, no AWS creds on dev machines):
1. Create a private S3 bucket (e.g. `praxis924-backups`), versioning on.
2. Attach an instance-role policy granting `s3:PutObject` on that bucket (extend the existing
   `Praxis924-CloudWatch-Agent-Role`).
3. On the box: add `BACKUP_S3_BUCKET=praxis924-backups` to `.env` and a second cron line
   `15 2 * * * cd /home/ubuntu/praxis924 && /bin/bash scripts/db-backup-s3.sh >> /var/log/praxis924-backup-s3.log 2>&1`
Until then, a root-volume loss loses DB **and** backups together — learner data would roll back to zero;
curriculum would survive via Git.
