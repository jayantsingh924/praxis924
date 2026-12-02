#!/usr/bin/env bash
# Praxis924 — Compose volume-identity guard.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# Prevents the 2026-07-08 incident from recurring: docker-compose.yml pins
# named volumes (praxis924_pgdata, praxis924_redisdata, praxis924_uploads). If
# none of those exist yet AND a differently-named volume ending in the same
# suffix already exists (e.g. praxis924-main_pgdata, left over from a prior
# Compose project identity), `docker compose up` would silently create a
# fresh, EMPTY volume under the expected name — orphaning the real data with
# no warning at all. This guard catches that before `docker compose up` runs.
#
# Usage: scripts/check_volume_identity.sh [--non-interactive]
# Exit 0: safe to proceed (either the expected volumes already exist, or no
#         suffix-matching volume was found at all — a genuine first-time setup).
# Exit 1: a likely prior-instance volume was found and not confirmed.
set -euo pipefail

EXPECTED_VOLUMES=(praxis924_pgdata praxis924_redisdata praxis924_uploads)
SUFFIXES=(_pgdata _redisdata _uploads)

NON_INTERACTIVE=false
if [ "${1:-}" = "--non-interactive" ] || [ "${CI:-}" = "true" ]; then
  NON_INTERACTIVE=true
fi

ALL_VOLUMES="$(docker volume ls --format '{{.Name}}')"

any_expected_missing=false
for v in "${EXPECTED_VOLUMES[@]}"; do
  if ! grep -qx "$v" <<<"$ALL_VOLUMES"; then
    any_expected_missing=true
    break
  fi
done

if [ "$any_expected_missing" = false ]; then
  echo "Volume-identity guard: expected volumes already present, proceeding."
  exit 0
fi

candidates=()
for suffix in "${SUFFIXES[@]}"; do
  while IFS= read -r vol; do
    [ -z "$vol" ] && continue
    is_expected=false
    for expected in "${EXPECTED_VOLUMES[@]}"; do
      [ "$vol" = "$expected" ] && is_expected=true && break
    done
    [ "$is_expected" = true ] && continue
    candidates+=("$vol")
  done < <(grep -- "${suffix}\$" <<<"$ALL_VOLUMES" || true)
done

if [ "${#candidates[@]}" -eq 0 ]; then
  echo "Volume-identity guard: no candidate prior-instance volumes found, proceeding (first-time setup)."
  exit 0
fi

echo "Volume-identity guard: expected volume(s) missing, but found volume(s) that look like a"
echo "prior instance of this project under a different Compose project identity:"
for c in "${candidates[@]}"; do
  echo "  - $c"
done
echo
echo "Proceeding would make 'docker compose up' create a FRESH, EMPTY volume under the"
echo "expected name instead of using this data — this is exactly how the 2026-07-08"
echo "incident happened. See docs/ops/sre-troubleshooting-playbook.md, Play 6 for how to"
echo "migrate the data across, or confirm you really want a fresh volume."

if [ "$NON_INTERACTIVE" = true ]; then
  echo "Non-interactive context: aborting."
  exit 1
fi

read -r -p "Continue anyway and let Compose create a fresh empty volume? [y/N] " reply
case "$reply" in
  [yY]|[yY][eE][sS]) echo "Proceeding at operator's confirmation."; exit 0 ;;
  *) echo "Aborted."; exit 1 ;;
esac
