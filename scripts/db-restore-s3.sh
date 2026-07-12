#!/usr/bin/env bash
# Praxis924 — restore the latest S3 backup onto THIS box.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# The other half of db-backup-s3.sh: on a brand-new EC2 (even in a different AWS
# account), pull the latest off-box dump from S3 and load it into the running
# stack. This is step 3 of the account-move / VPS-migration exit plan
# (docs/plans/aws-ec2-deployment-plan.md → "Migration exit plan").
#
# Prereqs: the stack is up (docker compose up -d) and the box can read the bucket
# (instance IAM role with s3:GetObject, or `aws configure`d creds).
#
# Config (env or .env at repo root):
#   BACKUP_S3_BUCKET   required
#   BACKUP_S3_PREFIX   optional, default: db
#   AWS_REGION         optional
#
# Usage: scripts/db-restore-s3.sh [s3-key-or-blank-for-latest]
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .env ]; then
  set -a; . ./.env; set +a
fi

: "${BACKUP_S3_BUCKET:?Set BACKUP_S3_BUCKET in .env or the environment}"
BACKUP_S3_PREFIX="${BACKUP_S3_PREFIX:-db}"

command -v aws >/dev/null 2>&1 || { echo "aws CLI not found." >&2; exit 1; }
region_args=()
[ -n "${AWS_REGION:-}" ] && region_args=(--region "$AWS_REGION")

SRC="${1:-s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/latest.sql.gz}"
mkdir -p backups
DEST="backups/from-s3-latest.sql.gz"

echo "Downloading $SRC ..."
aws "${region_args[@]}" s3 cp "$SRC" "$DEST"

echo "Restoring into the running stack ..."
scripts/db-restore.sh "$DEST"
echo "Done. Verify: docker compose restart backend && curl -fsS http://127.0.0.1:8000/health/ready"
