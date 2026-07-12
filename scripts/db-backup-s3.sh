#!/usr/bin/env bash
# Praxis924 — off-box database backup to Amazon S3.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# A backup that lives only on the EC2 disk dies with the instance (or the whole
# AWS account). This script runs the standard local dump (scripts/db-backup.sh)
# and then copies the artifact OFF the box to S3 — so a fresh box in ANY account
# can `db-restore-s3.sh` and be whole again. This is the single most important
# thing for a "move accounts any day" posture (see the account-move Q in
# docs/plans/aws-ec2-deployment-plan.md → "Migration exit plan").
#
# Auth: on EC2, attach an INSTANCE IAM ROLE granting s3:PutObject/PutObject* to
# the bucket — do NOT put AWS keys in .env. The aws CLI picks the role up
# automatically. (The Terraform skeleton in infra/terraform/ provisions exactly
# such a role + bucket.)
#
# Config (env or .env at repo root):
#   BACKUP_S3_BUCKET       required, e.g. praxis924-backups
#   BACKUP_S3_PREFIX       optional, default: db
#   AWS_REGION             optional, region for the bucket
#   BACKUP_S3_STORAGE_CLASS optional, default: STANDARD_IA (cheaper for backups)
#
# Cron (daily 02:15, after the local 02:00 job in the deployment plan):
#   15 2 * * * /opt/praxis924/scripts/db-backup-s3.sh >> /var/log/praxis924-backup-s3.log 2>&1
#
# Usage: scripts/db-backup-s3.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# Load config from .env if present (never committed; git-ignored).
if [ -f .env ]; then
  set -a; . ./.env; set +a
fi

: "${BACKUP_S3_BUCKET:?Set BACKUP_S3_BUCKET (e.g. praxis924-backups) in .env or the environment}"
BACKUP_S3_PREFIX="${BACKUP_S3_PREFIX:-db}"
BACKUP_S3_STORAGE_CLASS="${BACKUP_S3_STORAGE_CLASS:-STANDARD_IA}"

command -v aws >/dev/null 2>&1 || {
  echo "aws CLI not found. Install it: sudo snap install aws-cli --classic  (or see AWS docs)" >&2
  exit 1
}

region_args=()
[ -n "${AWS_REGION:-}" ] && region_args=(--region "$AWS_REGION")

# 1. Produce the local dump (single source of truth for the pg_dump itself).
echo "[1/2] Local dump ..."
scripts/db-backup.sh

# 2. Upload the newest artifact + refresh a stable 'latest' key.
LOCAL="backups/latest.sql.gz"
[ -f "$LOCAL" ] || { echo "Expected $LOCAL after db-backup.sh — aborting" >&2; exit 1; }
# Resolve the symlink target so the S3 object name carries the real timestamp.
REAL="backups/$(readlink "$LOCAL" 2>/dev/null || basename "$LOCAL")"
KEY_TS="s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/$(basename "$REAL")"
KEY_LATEST="s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/latest.sql.gz"

echo "[2/2] Upload -> $KEY_TS"
aws "${region_args[@]}" s3 cp "$REAL" "$KEY_TS" --storage-class "$BACKUP_S3_STORAGE_CLASS"
aws "${region_args[@]}" s3 cp "$REAL" "$KEY_LATEST" --storage-class "$BACKUP_S3_STORAGE_CLASS"

echo "Done. Off-box copy in $KEY_LATEST"
echo "Retention: configure an S3 lifecycle rule on the bucket (Terraform does this)"
echo "rather than deleting client-side — it survives even if this box is gone."
