# Praxis924 — structured logging, request correlation, and the Seq CLEF sink.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The tests that matter here are the ones covering the ways a log sink can hurt
# the app rather than help it: leaking a secret to a server that keeps it for the
# retention window, blocking a request behind a dead Seq, or letting a caller
# forge log lines through the X-Request-ID header. The CLEF-shape tests are the
# cheap part; those three are why the file exists.

import json
import logging
import queue
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.core import logging_config as lc
from app.core.logging_config import (
    SeqHandler,
    record_to_clef,
    sanitize_request_id,
    set_log_user,
    set_request_id,
    reset_request_id,
)
from app.main import app


def _record(msg, args=(), level=logging.INFO, name="test.logger", **extra):
    record = logging.LogRecord(
        name=name, level=level, pathname=__file__, lineno=1,
        msg=msg, args=args, exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


# ── CLEF shape ───────────────────────────────────────────────────────────────
def test_percent_args_become_named_template_properties():
    """`logger.warning("x: %s", exc)` must reach Seq as a TEMPLATE, not a rendered
    string — grouping identical events is the whole reason to run Seq."""
    event = record_to_clef(_record("Admin seeding skipped: %s", ("boom",), logging.WARNING))
    assert event["@mt"] == "Admin seeding skipped: {Arg0}"
    assert event["Arg0"] == "boom"
    assert event["@l"] == "Warning"


def test_information_level_is_omitted_per_clef_spec():
    assert "@l" not in record_to_clef(_record("hello"))


def test_multiple_args_and_literal_percent():
    event = record_to_clef(_record("%s of %s (%d%%)", ("a", "b", 50)))
    assert event["@mt"] == "{Arg0} of {Arg1} ({Arg2}%)"
    assert (event["Arg0"], event["Arg1"], event["Arg2"]) == ("a", "b", 50)


def test_literal_braces_are_escaped_not_parsed_as_properties():
    """An unescaped '{' in a message would be read by Seq as a property token."""
    event = record_to_clef(_record("payload {not_a_property} sent"))
    assert event["@mt"] == "payload {{not_a_property}} sent"


def test_dict_style_args_fall_back_to_rendered_message():
    """%(name)s has no positional mapping — a correct message beats a broken template."""
    # Wrapped in a tuple exactly as `logger.info(msg, {...})` delivers it:
    # LogRecord unwraps a single Mapping argument itself.
    event = record_to_clef(_record("hi %(who)s", ({"who": "sam"},)))
    assert event["@mt"] == "hi sam"


def test_non_serializable_arg_is_coerced():
    class Thing:
        def __str__(self):
            return "a-thing"

    event = record_to_clef(_record("got %s", (Thing(),)))
    json.dumps(event)  # must not raise
    assert event["Arg0"] == "a-thing"


def test_exception_goes_to_the_at_x_field():
    try:
        raise ValueError("kaboom")
    except ValueError:
        import sys
        record = logging.LogRecord(
            name="t", level=logging.ERROR, pathname=__file__, lineno=1,
            msg="failed", args=(), exc_info=sys.exc_info(),
        )
    event = record_to_clef(record)
    assert "ValueError: kaboom" in event["@x"]
    assert event["@l"] == "Error"


def test_extra_fields_become_properties():
    event = record_to_clef(_record("req done", StatusCode=500, RequestPath="/x"))
    assert event["StatusCode"] == 500
    assert event["RequestPath"] == "/x"


# ── Secrets ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "field", ["api_key", "API_KEY", "GROQ_api_key", "password", "auth_token", "authorization"]
)
def test_credential_shaped_fields_are_redacted(field):
    """Logs outlive the request and sit on a server for the retention window —
    a stray secret in `extra=` must not be one of the things that persists."""
    event = record_to_clef(_record("call", **{field: "sk-live-abcdef"}))
    assert event[field] == "***redacted***"
    assert "sk-live-abcdef" not in json.dumps(event)


def test_ordinary_fields_are_not_redacted():
    event = record_to_clef(_record("call", lesson_id="abc-123"))
    assert event["lesson_id"] == "abc-123"


# ── Correlation ──────────────────────────────────────────────────────────────
def test_request_and_user_ids_are_attached():
    token = set_request_id("req-abc")
    set_log_user("user-42")
    try:
        event = record_to_clef(_record("hi"))
    finally:
        reset_request_id(token)
        set_log_user(None)
    assert event["RequestId"] == "req-abc"
    assert event["UserId"] == "user-42"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("abc-123", "abc-123"),
        ("bad\nvalue", "badvalue"),          # newline injection into the console sink
        ("<script>x</script>", "scriptxscript"),
        ("x" * 200, "x" * 64),               # unbounded header
        ("", None),
        ("!!!", None),                       # nothing safe survives -> generate our own
        (None, None),
    ],
)
def test_inbound_request_id_is_sanitized(raw, expected):
    """X-Request-ID is attacker-controlled and gets echoed back and logged."""
    assert sanitize_request_id(raw) == expected


# ── The sink must not be able to hurt the app ────────────────────────────────
def test_emit_does_not_block_on_a_dead_seq(monkeypatch):
    """A hung Seq must cost the request nothing: emit() only enqueues."""
    handler = SeqHandler("http://127.0.0.1:9", flush_interval=0.05)
    monkeypatch.setattr(handler, "_post", lambda batch: time.sleep(5))
    try:
        started = time.perf_counter()
        for _ in range(100):
            handler.emit(_record("hello %s", ("world",)))
        assert time.perf_counter() - started < 0.5
    finally:
        handler._stop.set()


def test_full_queue_drops_instead_of_blocking():
    """Bounded queue: dropping log lines is survivable, an OOM is not."""
    handler = SeqHandler("http://127.0.0.1:9", max_queue=5, flush_interval=10)
    handler._stop.set()          # keep the worker from draining
    handler._queue = queue.Queue(maxsize=5)
    try:
        for _ in range(50):
            handler.emit(_record("spam"))
        assert handler.dropped >= 40
    finally:
        handler._stop.set()


def test_unreachable_seq_never_raises():
    """Port 9 (discard) refuses; the handler must swallow it."""
    handler = SeqHandler("http://127.0.0.1:9", flush_interval=0.05, timeout=0.2)
    try:
        handler.emit(_record("hello"))
        time.sleep(0.4)  # let the worker try and fail
    finally:
        handler._stop.set()
        handler.close()


def test_batch_is_posted_as_newline_delimited_clef():
    posted = []
    done = threading.Event()

    handler = SeqHandler("http://seq.invalid:5341", api_key="k", flush_interval=0.05)
    real_post = handler._post

    def capture(batch):
        posted.append(batch)
        done.set()

    handler._post = capture
    try:
        handler.emit(_record("one %s", ("a",)))
        handler.emit(_record("two %s", ("b",)))
        assert done.wait(2.0), "worker never drained the queue"
        events = [e for batch in posted for e in batch]
        assert {e["@mt"] for e in events} == {"one {Arg0}", "two {Arg0}"}
        # The wire format is newline-delimited JSON, one event per line.
        body = "\n".join(json.dumps(e) for e in events)
        assert len(body.splitlines()) == len(events)
    finally:
        handler._post = real_post
        handler._stop.set()


def test_configure_logging_is_idempotent():
    """A second call must not stack handlers — that would double every line."""
    lc.shutdown_logging()
    try:
        lc.configure_logging(level="INFO")
        count = len(logging.getLogger().handlers)
        lc.configure_logging(level="INFO")
        assert len(logging.getLogger().handlers) == count
    finally:
        lc.shutdown_logging()


def test_no_seq_url_means_no_seq_handler():
    """The default path: console only, no sink, no behaviour change."""
    lc.shutdown_logging()
    try:
        assert lc.configure_logging(level="INFO", seq_url="") is None
        assert not any(isinstance(h, SeqHandler) for h in logging.getLogger().handlers)
    finally:
        lc.shutdown_logging()


# ── Middleware ───────────────────────────────────────────────────────────────
# Plain TestClient(app), matching conftest: the context-manager form would run
# the real lifespan (pgvector, create_all, DBOS.launch) and need a live Postgres.
# Middleware sits in the ASGI stack and runs either way.
def test_response_carries_a_request_id():
    response = TestClient(app).get("/health")
    assert response.headers.get("x-request-id")


def test_supplied_request_id_is_echoed_after_sanitizing():
    response = TestClient(app).get("/health", headers={"X-Request-ID": "trace-me-42"})
    assert response.headers["x-request-id"] == "trace-me-42"


def test_forged_request_id_header_cannot_inject_log_lines():
    """A newline in the echoed id would let a caller fabricate console entries."""
    response = TestClient(app).get("/health", headers={"X-Request-ID": "a-b"})
    assert "\n" not in response.headers["x-request-id"]


def _access_records(caplog):
    """Only our access logger. TestClient drives httpx, which logs its own line
    containing the full URL — counting those would test httpx, not us."""
    return [r for r in caplog.records if r.name == "Praxis924.access"]


def test_health_checks_are_not_access_logged(caplog):
    """Compose probes /health every 15s — ~5.7k events/day of noise on a
    disk-capped Seq."""
    with caplog.at_level(logging.INFO, logger="Praxis924.access"):
        TestClient(app).get("/health")
    assert not [r for r in _access_records(caplog) if "/health" in r.getMessage()]


def test_requests_are_access_logged_with_structured_fields(caplog):
    with caplog.at_level(logging.INFO, logger="Praxis924.access"):
        TestClient(app).get("/api/v1/does-not-exist")
    matching = [r for r in _access_records(caplog) if getattr(r, "RequestPath", None) == "/api/v1/does-not-exist"]
    assert matching, "no access log emitted"
    record = matching[0]
    assert record.StatusCode == 404
    assert record.HttpMethod == "GET"
    assert isinstance(record.DurationMs, float)
    # 4xx logs at WARNING so a spike is visible without reading every line.
    assert record.levelno == logging.WARNING


class _CapturingHandler(logging.Handler):
    """Converts to CLEF at EMIT time, exactly as SeqHandler does.

    ``caplog`` stores raw records and converting them afterwards reads the
    context var once it has already been reset — which makes the assertion below
    pass or fail for the wrong reason. Correlation has to be sampled where
    production samples it.
    """

    def __init__(self):
        super().__init__()
        self.events = []

    def emit(self, record):
        self.events.append(record_to_clef(record))


def test_access_log_carries_the_request_id():
    """Regression: the access line must be emitted INSIDE the request context.

    An earlier version reset the context var in a `finally` that ran before this
    log call, so the one record naming the endpoint and status — the record you
    actually search Seq for — arrived with no RequestId. Every unit test still
    passed; only reading events back out of a live Seq exposed it.
    """
    handler = _CapturingHandler()
    access_logger = logging.getLogger("Praxis924.access")
    access_logger.addHandler(handler)
    try:
        TestClient(app).get("/api/v1/does-not-exist", headers={"X-Request-ID": "trace-99"})
    finally:
        access_logger.removeHandler(handler)

    assert handler.events, "no access log emitted"
    assert any(e.get("RequestId") == "trace-99" for e in handler.events)
    assert any(e.get("StatusCode") == 404 for e in handler.events)


def test_query_string_is_never_logged(caplog):
    """The messaging WebSocket authenticates via ?token= — logging the query
    string would persist credentials for the whole retention window."""
    with caplog.at_level(logging.INFO, logger="Praxis924.access"):
        TestClient(app).get("/api/v1/nope?token=super-secret-value")
    records = _access_records(caplog)
    assert records, "no access log emitted"
    for record in records:
        assert "super-secret-value" not in record.getMessage()
        assert "super-secret-value" not in json.dumps(record_to_clef(record))
