#!/usr/bin/env bash
# Praxis924 checks.
#
#   scripts/verify.sh check   quick: lint, backend unit tests, content gate, build (no Docker)
#   scripts/verify.sh full    everything before a PR: check + migrations + integration + browser
#
# Frontend and backend checks run at the same time. A failing step does not stop the
# others; a summary table is printed at the end and full logs go to .verify-logs/.
# Exit code is non-zero if any step failed.
set -u
cd "$(dirname "$0")/.."

MODE="${1:-check}"
LOGS=.verify-logs
rm -rf "$LOGS" && mkdir -p "$LOGS"
STEPS=()   # step names, in display order

# step "Name" command...   — runs one check, logs it, records the result
step() {
  local name=$1; shift
  local slug; slug=$(echo "$name" | tr 'A-Z ' 'a-z-')
  local start=$SECONDS
  echo "  ...  $name"
  if ( "$@" ) >"$LOGS/$slug.log" 2>&1; then   # subshell: a step's `cd` can't leak into the next
    echo "OK|$name|$((SECONDS - start))|" >"$LOGS/$slug.result"
    echo "  OK   $name ($((SECONDS - start))s)"
  else
    echo "FAIL|$name|$((SECONDS - start))|$LOGS/$slug.log" >"$LOGS/$slug.result"
    echo "  FAIL $name ($((SECONDS - start))s)"
  fi
}

# ---- the checks --------------------------------------------------------------
frontend_lint()   { cd frontend && npm run lint; }
frontend_build()  { cd frontend && NEXT_TELEMETRY_DISABLED=1 npm run build; }
backend_tests()   { cd backend && uv run python -m pytest -q -n auto -m "not integration"; }
content_gate()    { cd backend && DATABASE_URL=sqlite:///./ci_gate.db uv run python -m app.scripts.ci_content_gate ../content_pool_sample; local s=$?; rm -f ci_gate.db; return $s; }
migrations()      { bash scripts/check-migrations.sh; }
# The browser tests sign up many fresh learners, so the per-network sign-up limit is
# switched off for this run (`make up` later restores the normal limit).
start_app()       { REGISTER_MAX_PER_IP=0 docker compose up -d --build --wait; }
integration()     { cd backend && uv run python -m pytest -q -m integration; }
browser_tests()   { cd frontend && npx playwright test; }

# What the browser tests need: the commit the app was built from (they check the running
# build is this code) and where the API is.
export GIT_COMMIT EXPECTED_GIT_COMMIT
GIT_COMMIT=$(git rev-parse --short HEAD)
EXPECTED_GIT_COMMIT=$GIT_COMMIT
export PLAYWRIGHT_API_URL="${PLAYWRIGHT_API_URL:-http://localhost:8000/api/v1}"

install_deps() {
  (cd backend && uv sync --dev -q) || return 1
  (cd frontend && { [ -d node_modules ] || npm install; }) || return 1
  if [ "$MODE" = full ]; then (cd frontend && npx playwright install chromium) || return 1; fi
}

# ---- run ---------------------------------------------------------------------
TOTAL_START=$SECONDS
echo "Running '$MODE' checks (logs: $LOGS/)"

echo "Installing missing dependencies..."
install_deps >"$LOGS/deps.log" 2>&1 || { echo "Dependency install failed, see $LOGS/deps.log"; exit 1; }

if [ "$MODE" = full ]; then
  if [ -z "${ADMIN_EMAIL:-}" ] || [ -z "${ADMIN_PASSWORD:-}" ]; then
    echo "Note: ADMIN_EMAIL / ADMIN_PASSWORD are not set in .env, so admin browser tests will fail"
    echo "      and integration tests will be skipped."
  fi
  STEPS+=("Start app")
  step "Start app" start_app
fi

# Lanes run at the same time: frontend, backend, and (full only) tests against the live app.
STEPS+=("Frontend lint" "Frontend build" "Backend tests" "Content gate")
[ "$MODE" = full ] && STEPS+=("Migrations" "Integration" "Browser tests")

( step "Frontend lint" frontend_lint; step "Frontend build" frontend_build ) &
(
  step "Backend tests" backend_tests
  step "Content gate" content_gate
  [ "$MODE" = full ] && step "Migrations" migrations
) &
if [ "$MODE" = full ]; then
  ( step "Integration" integration; step "Browser tests" browser_tests ) &
fi
wait

# ---- summary -----------------------------------------------------------------
echo
echo "Result"
echo "------"
FAILED=0
for name in "${STEPS[@]}"; do
  slug=$(echo "$name" | tr 'A-Z ' 'a-z-')
  IFS='|' read -r status _ secs log <"$LOGS/$slug.result"
  printf "  %-5s %-16s %4ss  %s\n" "$status" "$name" "$secs" "${log:+-> $log}"
  [ "$status" = OK ] || FAILED=1
done
echo
if [ $FAILED = 0 ]; then
  echo "All checks passed in $((SECONDS - TOTAL_START))s."
else
  echo "Some checks failed ($((SECONDS - TOTAL_START))s). Open the log next to each FAIL."
fi
exit $FAILED
