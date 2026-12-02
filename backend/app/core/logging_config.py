# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
# Proprietary and confidential. See the LICENSE file for terms.

"""Structured logging + the Seq sink.

Two things live here, and they are deliberately independent:

1. **Structured logs with correlation ids.** Every record carries a `RequestId`
   (and `UserId` once authenticated) so one learner-reported failure can be
   traced across the ~40 modules that log. This is worth having on its own and
   works with no Seq at all — the console sink is always installed.
2. **The Seq sink.** When ``SEQ_URL`` is set, records are ALSO shipped to Seq as
   CLEF (newline-delimited JSON, ``POST /ingest/clef``). Unset = the sink never
   loads and behaviour is exactly as it was before.

Why not Serilog: it is a .NET library. Seq is language-agnostic (it ingests
CLEF over HTTP), so the Serilog->Seq pairing becomes stdlib-logging->Seq here.

⚠️ **The sink must never be able to take the app down.** Logging is diagnostic
plumbing, not a system of record, so every failure mode degrades to "we lost
some log lines" and never to a stalled request:
  - ``emit()`` only builds a dict and does a non-blocking queue put. The HTTP
    POST happens on a daemon thread, so a slow/hung Seq cannot add latency to a
    request — the pattern the LLM providers taught us to avoid inline.
  - The queue is BOUNDED and drops the newest record when full. An unbounded
    queue turns a Seq outage into an OOM, which is a far worse outcome than a
    gap in the logs.
  - Nothing in the worker calls ``logging`` (that would recurse into this
    handler); failures go to stderr, rate-limited.

⚠️ **Disk is the real operational risk, not CPU.** Prod is one EC2 whose 50 GiB
root volume also holds the Postgres data (CLAUDE.md). Seq stores events on disk,
so a retention policy is mandatory, not optional — see
docs/ops/seq-structured-logging.md. The `seq` compose service is behind an
`observability` profile so it never starts by accident.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

# ── Correlation context ──────────────────────────────────────────────────────
# ContextVars, not thread-locals: the app is async, so many requests share one
# thread and a thread-local would leak one learner's id onto another's logs.
_request_id_var: ContextVar[Optional[str]] = ContextVar("praxis924_request_id", default=None)
_user_id_var: ContextVar[Optional[str]] = ContextVar("praxis924_user_id", default=None)

# A request id is echoed back to the client and stored, so an unbounded or
# control-character-laden inbound header would let a caller forge log lines.
_MAX_REQUEST_ID_LEN = 64
_REQUEST_ID_SAFE = re.compile(r"[^A-Za-z0-9._:\-]")


def sanitize_request_id(raw: Optional[str]) -> Optional[str]:
    """Make a caller-supplied X-Request-ID safe to log and echo, or None.

    Inbound header, therefore attacker-controlled. Newlines in particular would
    let a caller inject fabricated entries into the console sink.
    """
    if not raw:
        return None
    cleaned = _REQUEST_ID_SAFE.sub("", raw.strip())[:_MAX_REQUEST_ID_LEN]
    return cleaned or None


def get_request_id() -> Optional[str]:
    return _request_id_var.get()


def set_request_id(request_id: Optional[str]):
    """Bind a request id to this context. Returns a token for ``reset``."""
    return _request_id_var.set(request_id)


def reset_request_id(token) -> None:
    _request_id_var.reset(token)


def set_log_user(user_id: Optional[str]) -> None:
    """Attach the authenticated learner to every subsequent log line in this request.

    Called from the auth dependency rather than the middleware because auth
    resolves in a dependency, well after the middleware has run.
    """
    _user_id_var.set(str(user_id) if user_id else None)


def get_log_user() -> Optional[str]:
    return _user_id_var.get()


# ── CLEF ─────────────────────────────────────────────────────────────────────
# https://clef-json.org — @t timestamp, @mt message template, @l level,
# @x exception, everything else is a property.
_CLEF_LEVELS = {
    logging.DEBUG: "Debug",
    logging.INFO: "Information",
    logging.WARNING: "Warning",
    logging.ERROR: "Error",
    logging.CRITICAL: "Fatal",
}

# Standard LogRecord attributes. Anything NOT here came from `extra=` and is
# emitted as a Seq property, so `logger.info("...", extra={"lesson_id": x})`
# just works.
_STD_RECORD_ATTRS = frozenset(
    """args asctime created exc_info exc_text filename funcName levelname levelno
    lineno message module msecs msg name pathname process processName
    relativeCreated stack_info taskName thread threadName""".split()
)

# %-style placeholders (this codebase logs `logger.warning("x: %s", exc)`), which
# we rewrite into Seq's {Name} templates so Seq can GROUP by event type. That
# grouping — "how many times has 'Admin seeding skipped' fired today" — is the
# entire reason to run Seq instead of grepping stdout, so it is worth the regex.
_PCT_SPEC = re.compile(
    r"%(?:\((?P<key>[^)]*)\))?[-+ #0]*[\d*]*(?:\.[\d*]+)?[hlL]?(?P<conv>[diouxXeEfFgGcrsa%])"
)

_SECRET_KEY_HINT = re.compile(
    r"(api[_-]?key|secret|password|token|authorization|credential)", re.IGNORECASE
)
_REDACTED = "***redacted***"


def _json_safe(value: Any) -> Any:
    """Coerce a property value into something json.dumps can handle."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    return str(value)


def _redact(key: str, value: Any) -> Any:
    """Drop values whose KEY looks like a credential.

    Logs get shipped to a server and sit on disk for the retention window, so a
    stray `extra={"api_key": ...}` would outlive the request that made it. Keyed
    on the name only — scanning every value for secret-shaped strings is both
    slow and unreliable.
    """
    if isinstance(value, str) and _SECRET_KEY_HINT.search(key):
        return _REDACTED
    return value


def _template_and_properties(record: logging.LogRecord) -> tuple[str, dict[str, Any]]:
    """Convert a %-style record into a Seq message template + its properties.

    ``("Admin seeding skipped: %s", exc)`` becomes
    ``"Admin seeding skipped: {Arg0}"`` with ``Arg0`` as a property — which Seq
    renders identically to the console but can also filter and group on.
    """
    raw = record.msg
    if not isinstance(raw, str):
        return _json_safe(raw), {}

    # Escape braces BEFORE inserting our own — a literal "{" in a message would
    # otherwise be parsed by Seq as the start of a property token.
    template = raw.replace("{", "{{").replace("}", "}}")

    args = record.args
    if not args:
        return template, {}
    # %(name)s style: there is no positional mapping to build, so fall back to
    # the fully rendered message rather than emitting a broken template.
    if isinstance(args, dict):
        rendered = record.getMessage().replace("{", "{{").replace("}", "}}")
        return rendered, {}
    if not isinstance(args, tuple):
        args = (args,)

    names: list[str] = []

    def _replace(match: re.Match) -> str:
        if match.group("conv") == "%":
            return "%"  # literal %% consumes no argument
        name = f"Arg{len(names)}"
        names.append(name)
        return "{" + name + "}"

    new_template = _PCT_SPEC.sub(_replace, template)
    # A mismatch means our regex misread the format string. Rendering is always
    # correct, so prefer a correct message over a clever-but-wrong template.
    if len(names) != len(args):
        rendered = record.getMessage().replace("{", "{{").replace("}", "}}")
        return rendered, {}

    return new_template, {name: _json_safe(arg) for name, arg in zip(names, args)}


def record_to_clef(record: logging.LogRecord, *, environment: str = "", application: str = "Praxis924") -> dict:
    """Build the CLEF event for one log record. Pure — no I/O, safe on the request thread."""
    template, properties = _template_and_properties(record)

    event: dict[str, Any] = {
        "@t": datetime.fromtimestamp(record.created, tz=timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z"),
        "@mt": template,
    }
    # CLEF treats a missing @l as Information, so only non-default levels need it.
    level = _CLEF_LEVELS.get(record.levelno, record.levelname.title())
    if level != "Information":
        event["@l"] = level

    if record.exc_info:
        event["@x"] = "".join(logging.Formatter().formatException(record.exc_info))
    elif record.exc_text:
        event["@x"] = record.exc_text

    event.update(properties)

    # Serilog's conventional name for the originating logger — Seq users expect it.
    event["SourceContext"] = record.name
    event["Application"] = application
    if environment:
        event["Environment"] = environment
    if record.thread:
        event["ThreadId"] = record.thread

    request_id = _request_id_var.get()
    if request_id:
        event["RequestId"] = request_id
    user_id = _user_id_var.get()
    if user_id:
        event["UserId"] = user_id

    for key, value in record.__dict__.items():
        if key in _STD_RECORD_ATTRS or key.startswith("_") or key in event:
            continue
        event[key] = _json_safe(_redact(key, value))

    return event


# ── The Seq sink ─────────────────────────────────────────────────────────────
class SeqHandler(logging.Handler):
    """Ships records to Seq as CLEF, off the request thread.

    Uses ``urllib`` rather than httpx/requests to match the house pattern for
    outbound HTTP (llm_service, embeddings, code_runner all do) and to add no
    dependency for a diagnostic feature.
    """

    def __init__(
        self,
        url: str,
        api_key: str = "",
        *,
        batch_size: int = 50,
        flush_interval: float = 2.0,
        max_queue: int = 10_000,
        timeout: float = 5.0,
        environment: str = "",
    ) -> None:
        super().__init__()
        self.endpoint = url.rstrip("/") + "/ingest/clef"
        self.api_key = api_key
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.timeout = timeout
        self.environment = environment

        self._queue: "queue.Queue[dict]" = queue.Queue(maxsize=max_queue)
        self._stop = threading.Event()
        self.dropped = 0          # queue-full drops, surfaced on shutdown
        self._last_error_at = 0.0
        self._worker = threading.Thread(
            target=self._run, name="seq-log-shipper", daemon=True
        )
        self._worker.start()

    # -- producer side (runs on the request thread) --
    def emit(self, record: logging.LogRecord) -> None:
        try:
            event = record_to_clef(record, environment=self.environment)
            try:
                self._queue.put_nowait(event)
            except queue.Full:
                # Drop rather than block. A stalled request is a worse outcome
                # than a missing log line, and an unbounded queue would OOM.
                self.dropped += 1
        except Exception:  # pragma: no cover - logging must never raise
            self.handleError(record)

    # -- consumer side (daemon thread) --
    def _run(self) -> None:
        while not self._stop.is_set():
            batch = self._drain(block=True)
            if batch:
                self._post(batch)
        # Final drain so a clean shutdown doesn't discard the last events.
        while True:
            batch = self._drain(block=False)
            if not batch:
                break
            self._post(batch)

    def _drain(self, *, block: bool) -> list[dict]:
        batch: list[dict] = []
        if block:
            try:
                batch.append(self._queue.get(timeout=self.flush_interval))
            except queue.Empty:
                return batch
        while len(batch) < self.batch_size:
            try:
                batch.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return batch

    def _post(self, batch: list[dict]) -> None:
        try:
            body = "\n".join(json.dumps(event, default=str) for event in batch).encode("utf-8")
            headers = {"Content-Type": "application/vnd.serilog.clef"}
            if self.api_key:
                headers["X-Seq-ApiKey"] = self.api_key
            request = urllib.request.Request(
                self.endpoint, data=body, headers=headers, method="POST"
            )
            with urllib.request.urlopen(request, timeout=self.timeout):
                pass
        except Exception as exc:  # noqa: BLE001 - a dead sink must stay silent-ish
            self._report(exc)

    def _report(self, exc: Exception) -> None:
        """Complain to stderr at most once a minute.

        Deliberately NOT ``logger.error`` — that would re-enter this handler and
        recurse. Rate-limited because a Seq outage otherwise produces one stderr
        line per batch, which is its own log flood.
        """
        now = time.monotonic()
        if now - self._last_error_at < 60:
            return
        self._last_error_at = now
        print(f"[seq] log shipping failed ({type(exc).__name__}: {exc})", file=sys.stderr)

    def close(self) -> None:
        self._stop.set()
        self._worker.join(timeout=self.flush_interval + self.timeout)
        if self.dropped:
            print(f"[seq] dropped {self.dropped} events (queue full)", file=sys.stderr)
        super().close()


class ContextFormatter(logging.Formatter):
    """Console formatter that appends the request id, when there is one.

    Keeps container stdout readable — `docker compose logs -f backend` stays the
    first debugging tool whether or not Seq is running.
    """

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        request_id = _request_id_var.get()
        return f"{base} [req={request_id}]" if request_id else base


class JsonFormatter(logging.Formatter):
    """CLEF to stdout — for when a platform log collector reads the container."""

    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(record_to_clef(record), default=str)


_CONSOLE_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_configured = False
_seq_handler: Optional[SeqHandler] = None


def configure_logging(
    *,
    level: str = "INFO",
    log_format: str = "console",
    seq_url: str = "",
    seq_api_key: str = "",
    seq_level: str = "INFO",
    environment: str = "",
    quiet_loggers: Iterable[str] = ("uvicorn.access",),
) -> Optional[SeqHandler]:
    """Install the console sink, and the Seq sink when ``seq_url`` is set.

    Idempotent: a second call is a no-op, so importing this from a test or a
    script can't stack duplicate handlers (which would double every line).
    Returns the Seq handler, or None when Seq is not configured.
    """
    global _configured, _seq_handler
    if _configured:
        return _seq_handler

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    for existing in list(root.handlers):
        root.removeHandler(existing)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(
        JsonFormatter() if log_format.lower() == "json" else ContextFormatter(_CONSOLE_FORMAT)
    )
    root.addHandler(console)

    if seq_url:
        _seq_handler = SeqHandler(
            seq_url, seq_api_key, environment=environment or os.getenv("ENV", "")
        )
        _seq_handler.setLevel(getattr(logging, seq_level.upper(), logging.INFO))
        root.addHandler(_seq_handler)

    # Our middleware already logs one line per request with status + duration.
    # Leaving uvicorn.access on would double every request — and on a disk-capped
    # Seq, duplicate access logs are what actually fills the volume.
    for name in quiet_loggers:
        logging.getLogger(name).setLevel(logging.WARNING)

    _configured = True
    return _seq_handler


def shutdown_logging() -> None:
    """Flush and stop the Seq worker. Safe to call when Seq was never configured."""
    global _seq_handler, _configured
    if _seq_handler is not None:
        logging.getLogger().removeHandler(_seq_handler)
        _seq_handler.close()
        _seq_handler = None
    _configured = False
