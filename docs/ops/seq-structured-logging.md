# Structured logging + Seq

**Status:** implemented, dev-verified · **Added:** 2026-07-29 · **Prod:** not enabled (see §5)

Closes the first half of the §5.12 gap in [`docs/project-plan.md`](../project-plan.md) — *"no
structured logging, no request IDs"*. Error tracking (Sentry/APM) and metrics remain open.

---

## 1. What this is (and what Serilog has to do with it)

**Serilog is a .NET library and is not used here** — the backend is Python/FastAPI. **Seq** is the
other half of that pairing and *is* language-agnostic: it ingests **CLEF** (newline-delimited JSON)
over HTTP. So the usual `Serilog → Seq` becomes `stdlib logging → Seq` in this repo. No new Python
dependency was added; the sink posts with `urllib`, matching the house pattern in `llm_service`,
`embeddings` and `code_runner`.

Two independent pieces:

| Piece | Where | On by default? |
|---|---|---|
| Structured logs + request-id correlation | `core/logging_config.py`, `core/middleware.py` | **Yes, always** |
| The Seq sink | `core/logging_config.py` (`SeqHandler`) | **No** — only when `SEQ_URL` is set |

With `SEQ_URL` unset the behaviour is console-only, exactly as before Seq existed. Same dev-fallback
pattern as SMTP / VAPID / the LLM providers.

## 2. What each log line now carries

Every record gets `RequestId`; once authenticated it also gets `UserId` (bound in
`api/deps.py::get_current_user`). Each HTTP request produces one access line:

```
[Warning] GET /api/v1/nonexistent -> 404 in 0.6ms
   RequestId=fixed-trace-77  ClientIp=172.18.0.1  Environment=development
```

- **Request ids round-trip.** An inbound `X-Request-ID` is sanitized and reused; otherwise one is
  generated. Either way it comes back on the response, so a learner-reported failure can be traced
  to the exact request.
- **Levels carry meaning:** 5xx → `Error`, 4xx or slower than 3s → `Warning`, else `Information`.
- **`%s` args become Seq properties.** `logger.warning("Admin seeding skipped: %s", exc)` arrives as
  the template `Admin seeding skipped: {Arg0}` with `Arg0` as a property — so Seq can *group* by
  event type ("how many times did this fire today"), which is the main reason to run Seq instead of
  grepping stdout.

**Deliberately not logged:** the query string (the messaging WebSocket authenticates via `?token=`),
`/health` + `/health/ready` (compose probes them every 15s ≈ 5.7k events/day of noise), and any
`extra=` field whose *name* looks like a credential (`api_key`, `password`, `token`, …) — those are
replaced with `***redacted***`.

## 3. Run it locally

```bash
docker compose --profile observability up -d seq    # start the log server
```

Seq is behind a **profile**, so a plain `docker compose up -d` never starts it. Then point the
backend at it — add to `.env`:

```bash
SEQ_URL=http://seq:80        # native dev instead: http://localhost:5341
```

and restart the backend (`docker compose up -d backend`). UI: <http://localhost:5341>.

## 3a. Authentication (set this up before you put anything real in Seq)

Seq has **two independent switches**, and having only the first is a common mistake:

| Switch | Env var | Protects |
|---|---|---|
| Admin password | `SEQ_ADMIN_PASSWORD_HASH` | **Reading** logs (UI + query API) |
| Ingestion auth | `SEQ_REQUIRE_INGESTION_AUTH` (default `True`) | **Writing** logs |

With a password but ingestion auth off — which is Seq's own default — anyone who reaches the port
can still forge or flood events, and a flood fills the same disk Postgres is on.

**Step 1 — generate a password hash.**

```bash
echo 'your-strong-password' | docker run --rm -i datalust/seq:2024.3 config hash
```

> ⚠️ **On Windows, do NOT pipe from PowerShell.** `"pw" | docker run -i … config hash` re-encodes
> the string, producing a hash that will never match your password — and because hashes are salted
> you cannot tell by looking; it fails later as "Invalid username or password". This cost a
> debugging cycle here. Use Git Bash, or keep it inside the container:
> ```powershell
> docker run --rm --entrypoint sh datalust/seq:2024.3 -c "printf '%s' 'your-strong-password' | /bin/seqentry config hash"
> ```
> (`seq` inside the container is GNU coreutils' `seq`; the real binary is `/bin/seqentry`.)

**Step 2 — put the hash in `.env`** (never the plaintext) and start Seq:

```bash
SEQ_ADMIN_USERNAME=admin
SEQ_ADMIN_PASSWORD_HASH=QDBQeS12l05o/…
SEQ_REQUIRE_INGESTION_AUTH=True
```

> ⚠️ **These are FIRSTRUN settings.** Seq applies them only when initialising an **empty** `/data`
> volume and silently ignores them afterwards. Adding a password to an already-running Seq must be
> done in its UI (*Settings → Users*), or by discarding the volume:
> `docker compose --profile observability down -v` — **which deletes stored logs.**

**Step 3 — create an ingestion API key.** In the UI: *Settings → API Keys → Add API Key*, title it
`praxis924-backend`, and grant **only `Ingest`**. Put the token in `.env` as `SEQ_API_KEY` and
restart the backend. Least privilege is real here — an ingest-only key gets **403** if it tries to
read events, so a key leaked from the backend's env cannot be used to read your logs.

**If the key is wrong or missing**, the backend keeps serving and prints one rate-limited line:

```
[seq] log shipping failed (HTTPError: HTTP Error 401: Unauthorized)
```

Logs are dropped, the app is unaffected — the sink always fails open. Check that line first if Seq
looks empty.

Useful Seq filters (sign in first once auth is on):

```
RequestId = 'fixed-trace-77'          -- one request end to end
SourceContext = 'Praxis924.access'    -- just the access log
StatusCode >= 500                     -- server errors
DurationMs > 3000                     -- slow requests
@Level = 'Error'
```

Turn it off again: remove `SEQ_URL`, restart the backend, `docker compose --profile observability
down` (add `-v` only if you want to discard the log volume).

## 4. Design decisions worth not re-litigating

- **The sink can never stall a request.** `emit()` only builds a dict and does a non-blocking put on
  a **bounded** queue; a daemon thread does the HTTP POST. A hung Seq costs the request nothing, and
  a queue-full condition **drops** events rather than growing without limit — losing log lines is
  survivable, an OOM is not. Verified by test (`test_emit_does_not_block_on_a_dead_seq`).
- **The middleware is raw ASGI, not `BaseHTTPMiddleware`.** `BaseHTTPMiddleware` buffers streaming
  responses and does not handle `websocket` scopes. This app has both — Lucy streams AG-UI over SSE
  and messaging runs a WebSocket — so using it would break Lucy's token-by-token streaming. Don't
  "simplify" it back.
- **The access line is emitted *inside* the request context.** It was briefly emitted after the
  `finally` that resets the context var, which stripped `RequestId` from the single most useful
  record. Every unit test still passed; only reading events back out of a live Seq caught it. There
  is now a regression test (`test_access_log_carries_the_request_id`) that samples correlation at
  emit time, the way the real handler does.
- **`uvicorn.access` is silenced.** Our middleware already logs one line per request; leaving both
  on doubles every request, and duplicate access logs are what actually fill a disk-capped Seq.

## 5. ⚠️ Before enabling this in production

**Not enabled in prod, and it should not be until these are done.** Per
[`CLAUDE.md`](../../CLAUDE.md) and [`ec2-server-inventory.md`](ec2-server-inventory.md) §4, prod is a
single EC2 whose **50 GiB root volume also holds the Postgres data**, and there are **no scheduled
backups**. Seq writes events to disk, so an unbounded Seq competes for space with the crown jewels
and would be discovered during an incident, not before one.

1. **Set a retention policy first.** Seq's default keeps events far longer than this box can afford.
   Via the UI (*Settings → Retention*), or the API:
   ```bash
   curl -X POST http://localhost:5341/api/retentionpolicies \
     -H 'Content-Type: application/json' -H 'X-Seq-ApiKey: <key>' \
     -d '{"RetentionTime":"7.00:00:00","RemovedSignalExpression":null}'
   ```
2. **Set up authentication before the container ever holds real data** — see §3a. Both switches:
   an admin password hash *and* `SEQ_REQUIRE_INGESTION_AUTH=True` with an ingest-only API key. They
   are FIRSTRUN-only, so getting this wrong means destroying the volume to fix it. The compose port
   binding is loopback-only (`127.0.0.1:5341`), so reaching it needs an SSH tunnel; do not expose it
   through Nginx even with auth on, unless you have a reason to.
3. **Consider `SEQ_LOG_LEVEL=WARNING`** in prod so INFO stays in container stdout only.
4. **Decide where it runs.** Putting Seq on the *same* box is the simplest option and the one this
   compose file supports, but it shares the at-risk disk. A separate small instance (or Seq's hosted
   tier) removes that coupling and is the better answer if this becomes load-bearing.
5. **CD note:** `deploy.yml` runs `docker compose up -d --build` without `--profile observability`,
   so the Seq container is *not* started by a deploy. Enabling it on the server is a deliberate,
   manual act.

## 6. Not included

- **Frontend error shipping.** Browser/Next.js errors do not reach Seq. That needs a thin API route
  to proxy them (the ingestion key must never reach the client) and pairs with the missing React
  error boundaries in project-plan §5.1.
- **Error tracking / alerting.** Seq stores and queries logs; it does not page anyone. Seq can send
  alerts on a signal, but nothing is configured. §5.12's "backend error tracking" and §4's
  "monitoring/alerting live so a beta-time failure is *seen*" both remain open.
- **Metrics / tracing.** No Prometheus, no OpenTelemetry spans.

## 7. Files

| File | Role |
|---|---|
| `backend/app/core/logging_config.py` | contextvars, CLEF conversion, `SeqHandler`, `configure_logging()` |
| `backend/app/core/middleware.py` | `RequestContextMiddleware` (raw ASGI) |
| `backend/app/core/config.py` | `LOG_LEVEL`, `LOG_FORMAT`, `SEQ_URL`, `SEQ_API_KEY`, `SEQ_LOG_LEVEL` |
| `backend/app/main.py` | calls `configure_logging()` first, adds the middleware, flushes on shutdown |
| `backend/app/api/deps.py` | binds `UserId` after authentication |
| `backend/app/tests/test_structured_logging.py` | 36 tests |
| `docker-compose.yml` | `seq` service (profile `observability`) + `seqdata` volume |
