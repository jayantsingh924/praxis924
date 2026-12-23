#!/usr/bin/env bash
# Free local dev ports by killing whatever LOCAL process is listening on them.
# Docker's port proxy (com.docker.backend / wslrelay / vpnkit) is skipped on purpose:
# killing it takes Docker Desktop down. To free ports held by containers, use `make down`.
#
# Usage: scripts/kill-ports.sh [port ...]   (default: 3000 8000)
set -uo pipefail

PORTS=("$@")
[ ${#PORTS[@]} -eq 0 ] && PORTS=(3000 8000)
SKIP_RE='docker|wslrelay|vpnkit|com\.docker'

kill_windows() {
  local port=$1 pids pid name
  pids=$(netstat -ano | awk -v p=":$port" '$2 ~ p"$" && $4 == "LISTENING" {print $5}' | sort -u)
  [ -z "$pids" ] && { echo "  :$port free"; return; }
  for pid in $pids; do
    [ "$pid" = "0" ] && continue
    name=$(tasklist //FI "PID eq $pid" //FO CSV //NH 2>/dev/null | head -1 | cut -d, -f1 | tr -d '"')
    if echo "$name" | grep -qiE "$SKIP_RE"; then
      echo "  :$port held by $name (pid $pid) — skipped; run 'make down' to stop containers"
      continue
    fi
    taskkill //PID "$pid" //T //F >/dev/null 2>&1 && echo "  :$port killed $name (pid $pid)"
  done
}

kill_unix() {
  local port=$1 pids pid name
  pids=$(lsof -ti tcp:"$port" -sTCP:LISTEN 2>/dev/null | sort -u)
  [ -z "$pids" ] && { echo "  :$port free"; return; }
  for pid in $pids; do
    name=$(ps -p "$pid" -o comm= 2>/dev/null)
    if echo "$name" | grep -qiE "$SKIP_RE"; then
      echo "  :$port held by $name (pid $pid) — skipped; run 'make down' to stop containers"
      continue
    fi
    kill -9 "$pid" 2>/dev/null && echo "  :$port killed $name (pid $pid)"
  done
}

for port in "${PORTS[@]}"; do
  if command -v lsof >/dev/null 2>&1; then kill_unix "$port"; else kill_windows "$port"; fi
done
