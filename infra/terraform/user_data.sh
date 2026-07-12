#!/usr/bin/env bash
# Praxis924 — first-boot bootstrap (installs runtime only).
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# Deliberately minimal and IDEMPOTENT-ish. It installs Docker/Nginx/certbot and
# sets up swap, matching Phase 1 of docs/plans/aws-ec2-deployment-plan.md. It does
# NOT touch the data EBS (no mkfs — that would wipe the DB), does NOT clone the
# repo, and does NOT write .env. Those steps stay manual/secure (Phase 2+).
set -euxo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update && apt-get upgrade -y
apt-get install -y ca-certificates curl git nginx certbot python3-certbot-nginx

# Docker
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  usermod -aG docker ubuntu || true
fi

# Swap (helps on-box Next.js/Python builds on a 2 GiB instance)
if [ ! -f /swapfile ]; then
  fallocate -l 4G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Firewall
ufw --force default deny incoming || true
ufw --force default allow outgoing || true
ufw allow 22/tcp || true
ufw allow 80/tcp || true
ufw allow 443/tcp || true
ufw --force enable || true

echo "Bootstrap done. Next (manual): mount the data EBS, git clone, drop .env, docker compose up -d --build, restore backup, nginx+certbot."
