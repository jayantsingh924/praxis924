#!/usr/bin/env bash
# Praxis924 — pull-based deploy: CI builds the images, this server downloads and runs them.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Run every few minutes by praxis924-deploy.timer (scripts/systemd/). When origin/main moves:
#   wait for CI to pass -> download the images -> back up the database -> switch -> check -> roll back if unhealthy.
#
# It stops and waits for a person when the change contains a database migration, because
# rolling back images does not roll back a schema. Nginx and curriculum are never touched.
#
#   auto-deploy.sh            deploy if there is something new
#   auto-deploy.sh --force    download and restart the newest commit, even if already deployed
#   auto-deploy.sh --mark-deployed   record the current checkout as live, after a deploy by hand
#   auto-deploy.sh --status   show what is deployed and the last result
#
# Private images need `docker login ghcr.io` once, as the user that runs this script.
# Install a COPY outside the checkout: this script moves the checkout while it runs.
set -uo pipefail

APP_DIR=${APP_DIR:-/opt/praxis924}
CORE_DIR=${CORE_DIR:-$APP_DIR/praxis924-core}
ENV_FILE=${ENV_FILE:-$APP_DIR/.env}
STATE_DIR=${STATE_DIR:-$HOME/.praxis924-deploy}
GITHUB_REPO=${GITHUB_REPO:-jayantsingh924/praxis924}
IMAGE_PREFIX=${IMAGE_PREFIX:-ghcr.io/jayantsingh924/praxis924}
HEALTH_TRIES=${HEALTH_TRIES:-40}
HEALTH_WAIT=${HEALTH_WAIT:-3}
MIN_FREE_KB=${MIN_FREE_KB:-4000000}
MAX_ATTEMPTS=2
# Job names in .github/workflows/ci.yml. The image jobs publish what this script downloads.
REQUIRED_CHECKS=("Backend (lint & tests)" "Frontend (lint & build)" "Build image (backend)" "Build image (frontend)")

mkdir -p "$STATE_DIR"
say() { echo "$*"; }

# Send a plain-text alert email using the app's existing .env SMTP + ADMIN_EMAIL settings.
# Deduplicated via $STATE_DIR/last-alert so a persistent HOLD/FAILED does not spam every tick.
send_alert() {
  local msg="$1"
  local last_alert_file="$STATE_DIR/last-alert"
  local last_alert=""
  [ -f "$last_alert_file" ] && last_alert=$(cat "$last_alert_file" 2>/dev/null || true)
  if [ "$msg" = "$last_alert" ]; then
    return 0
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    say "alert skipped: python3 not found"
    return 0
  fi
  if python3 - "$ENV_FILE" "$msg" <<'PY'
import os
import smtplib
import socket
import sys
from email.message import EmailMessage

env_path, alert_msg = sys.argv[1], sys.argv[2]
cfg = {}
if os.path.isfile(env_path):
    with open(env_path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            cfg[key.strip()] = val

def get(name, default=""):
    return (os.environ.get(name) or cfg.get(name) or default).strip()

to_email = get("ALERT_EMAIL") or get("ADMIN_EMAIL")
smtp_host = get("SMTP_HOST")
if not to_email or not smtp_host:
    print("alert skipped: ADMIN_EMAIL/ALERT_EMAIL or SMTP_HOST not configured")
    sys.exit(2)

smtp_port = int(get("SMTP_PORT", "587"))
smtp_user = get("SMTP_USER")
smtp_password = get("SMTP_PASSWORD")
smtp_from = get("SMTP_FROM_EMAIL") or smtp_user or "no-reply@praxis924.local"
smtp_use_tls = get("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes", "on")

status = alert_msg.split(":", 1)[0].strip()
host = socket.gethostname()
mail = EmailMessage()
mail["Subject"] = f"[Praxis924 Deploy] {status} on {host}"
mail["From"] = smtp_from
mail["To"] = to_email
mail.set_content(f"Host: {host}\n\n{alert_msg}\n")

with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
    if smtp_use_tls:
        server.starttls()
    if smtp_user:
        server.login(smtp_user, smtp_password)
    server.send_message(mail)
PY
  then
    printf '%s' "$msg" > "$last_alert_file"
  else
    rc=$?
    [ "$rc" -ne 2 ] && say "alert email failed (exit $rc)"
  fi
}

result() {
  local msg="$*"
  say "$msg"
  echo "$(date -Is) $msg" > "$STATE_DIR/last-result"
  case "$msg" in
    HOLD:*|FAILED:*) send_alert "$msg" ;;
    OK:*) rm -f "$STATE_DIR/last-alert" ;;
  esac
}

if [ "${1:-}" = "--status" ]; then
  echo "deployed: $(cat "$STATE_DIR/deployed" 2>/dev/null || echo unknown)"
  echo "last:     $(cat "$STATE_DIR/last-result" 2>/dev/null || echo none)"
  exit 0
fi
FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1

exec 9> "$STATE_DIR/lock"
flock -n 9 || { say "another deploy is running"; exit 0; }
cd "$APP_DIR" || exit 1

if [ "${1:-}" = "--mark-deployed" ]; then
  echo "$(git rev-parse HEAD) $(git -C "$CORE_DIR" rev-parse HEAD)" > "$STATE_DIR/deployed"
  rm -f "$STATE_DIR/failed"; result "OK: marked $(git rev-parse --short HEAD) as deployed by hand"; exit 0
fi

for repo in "$APP_DIR" "$CORE_DIR"; do
  if [ -n "$(git -C "$repo" status --porcelain --untracked-files=no)" ]; then
    result "HOLD: tracked files were edited on the server in $repo"; exit 1
  fi
  git -C "$repo" fetch --quiet origin main || { say "fetch failed for $repo, will retry"; exit 0; }
done
NEW=$(git rev-parse origin/main); NEW_CORE=$(git -C "$CORE_DIR" rev-parse origin/main)
# What is RUNNING, not what is checked out: a reboot mid-deploy leaves the two different.
[ -f "$STATE_DIR/deployed" ] || echo "$(git rev-parse HEAD) $(git -C "$CORE_DIR" rev-parse HEAD)" > "$STATE_DIR/deployed"
read -r OLD OLD_CORE < "$STATE_DIR/deployed"
KEY="$NEW $NEW_CORE"

if [ "$KEY" = "$OLD $OLD_CORE" ] && [ $FORCE = 0 ]; then exit 0; fi

read -r F_PUB F_CORE F_COUNT < <(cat "$STATE_DIR/failed" 2>/dev/null; echo)
ATTEMPTS=0; [ "${F_PUB:-} ${F_CORE:-}" = "$KEY" ] && ATTEMPTS=${F_COUNT:-0}
if [ $FORCE = 0 ] && [ "$ATTEMPTS" -ge "$MAX_ATTEMPTS" ]; then exit 0; fi

git merge-base --is-ancestor "$OLD" "$NEW" && git -C "$CORE_DIR" merge-base --is-ancestor "$OLD_CORE" "$NEW_CORE" \
  || { result "HOLD: main was rewritten or moved back; deploy by hand"; exit 1; }

if [ "$NEW" != "$OLD" ]; then
  checks=$(curl -fsS -m 20 "https://api.github.com/repos/$GITHUB_REPO/commits/$NEW/check-runs?per_page=100") \
    || { say "could not read CI status, will retry"; exit 0; }
  for name in "${REQUIRED_CHECKS[@]}"; do
    # The newest run counts, so a re-run that passes unblocks the deploy.
    state=$(jq -r --arg n "$name" '[.check_runs[] | select(.name==$n and .app.slug=="github-actions")]
      | sort_by(.started_at) | last | if .==null then "missing" elif .status!="completed" then "pending" else .conclusion end' <<< "$checks")
    case "$state" in
      success) ;;
      missing|pending) say "waiting for CI on ${NEW:0:7}: $name is $state"; exit 0 ;;
      *) result "HOLD: CI failed on ${NEW:0:7}: $name is $state"; exit 0 ;;
    esac
  done
fi

if ! git diff --quiet "$OLD" "$NEW" -- backend/migrations; then
  result "HOLD: ${NEW:0:7} changes the database schema; deploy it by hand"; exit 0
fi
git diff --quiet "$OLD" "$NEW" -- docs/ops/nginx || say "NOTE: the nginx config changed; apply it by hand"
git -C "$CORE_DIR" diff --quiet "$OLD_CORE" "$NEW_CORE" -- content || say "NOTE: curriculum changed; pull and publish it from the admin page"

IMAGES=$FORCE; RESTART=$FORCE
git diff --quiet "$OLD" "$NEW" -- backend frontend docker-compose.yml || { IMAGES=1; RESTART=1; }
git -C "$CORE_DIR" diff --quiet "$OLD_CORE" "$NEW_CORE" -- engine || RESTART=1

checkout() { git reset --quiet --hard "$1" && git -C "$CORE_DIR" reset --quiet --hard "$2"; }
start() { docker compose up -d --no-build --no-deps --force-recreate backend frontend < /dev/null; }
healthy() { # $1 = commit the backend must report, or empty
  local i body
  for ((i = 0; i < HEALTH_TRIES; i++)); do
    body=$(curl -fsS -m 5 http://127.0.0.1:8000/health 2>/dev/null) \
      && { [ -z "$1" ] || [[ "$1" == "$(jq -r .git_commit <<< "$body")"* ]]; } \
      && curl -fsS -m 5 -o /dev/null http://127.0.0.1:8000/health/ready 2>/dev/null \
      && curl -fsS -m 10 -o /dev/null http://127.0.0.1:3000/ 2>/dev/null \
      && return 0
    sleep "$HEALTH_WAIT"
  done
  return 1
}
fail() {
  echo "$KEY $((ATTEMPTS + 1))" > "$STATE_DIR/failed"
  result "FAILED: ${NEW:0:7}: $1"; exit 1
}

if [ "$RESTART" = 0 ]; then
  checkout "$NEW" "$NEW_CORE" || fail "could not update the checkout"
  echo "$KEY" > "$STATE_DIR/deployed"
  result "OK: ${NEW:0:7} (no app changes, nothing restarted)"; exit 0
fi

[ "$(df --output=avail -k "$APP_DIR" | tail -1)" -ge "$MIN_FREE_KB" ] || fail "not enough free disk space"
say "deploying ${NEW:0:7} (was ${OLD:0:7})"

# Before anything changes, so a registry problem costs nothing and is simply tried again.
if [ "$IMAGES" = 1 ]; then
  for app in backend frontend; do
    image="$IMAGE_PREFIX-$app:$NEW"
    docker pull -q "$image" < /dev/null && docker tag "$image" "praxis924-$app:next" \
      || { result "WAITING: could not download $image, will retry (private image? run docker login ghcr.io)"; exit 0; }
    docker rmi "$image" > /dev/null   # drops the extra name only; :next keeps the image
  done
fi

bash scripts/db-backup.sh < /dev/null || fail "database backup failed, nothing was changed"
checkout "$NEW" "$NEW_CORE" || { checkout "$OLD" "$OLD_CORE"; fail "could not update the checkout"; }

if [ "$IMAGES" = 1 ]; then
  for app in backend frontend; do
    docker tag "praxis924-$app:latest" "praxis924-$app:previous" && docker tag "praxis924-$app:next" "praxis924-$app:latest" \
      || { docker tag praxis924-backend:previous praxis924-backend:latest; checkout "$OLD" "$OLD_CORE"; fail "could not tag images"; }
  done
fi

EXPECT=""; [ "$IMAGES" = 1 ] && EXPECT=$NEW
if start && healthy "$EXPECT"; then
  echo "$KEY" > "$STATE_DIR/deployed"; rm -f "$STATE_DIR/failed"
  docker image prune -f > /dev/null; docker builder prune -f --keep-storage 4GB > /dev/null 2>&1
  result "OK: deployed ${NEW:0:7}"; exit 0
fi

say "the new version is not healthy; rolling back to ${OLD:0:7}"
docker compose logs --tail=40 backend < /dev/null
if [ "$IMAGES" = 1 ]; then
  for app in backend frontend; do docker tag "praxis924-$app:previous" "praxis924-$app:latest"; done
fi
checkout "$OLD" "$OLD_CORE"
if start && healthy ""; then fail "unhealthy, rolled back to ${OLD:0:7}"; else fail "unhealthy, and the ROLLBACK IS ALSO UNHEALTHY"; fi
