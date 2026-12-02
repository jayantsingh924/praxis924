# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
# Proprietary and confidential. See the LICENSE file for terms.

"""Request-correlation middleware.

Binds a request id to every HTTP request and WebSocket connection, echoes it
back as ``X-Request-ID``, and emits one structured access log per request.

⚠️ **This is raw ASGI, NOT Starlette's ``BaseHTTPMiddleware``, and that is
load-bearing.** ``BaseHTTPMiddleware`` wraps the response in an anyio task pair
that buffers streaming bodies and does not handle ``websocket`` scopes at all.
This app has both: Lucy streams AG-UI over SSE, and direct messaging runs a
WebSocket at ``/api/v1/messaging/ws``. Using ``BaseHTTPMiddleware`` here would
break Lucy's token-by-token streaming — the single most visible feature in the
product — in exchange for slightly shorter code. Don't "simplify" it back.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Callable, Iterable

from app.core.logging_config import (
    reset_request_id,
    sanitize_request_id,
    set_log_user,
    set_request_id,
)

logger = logging.getLogger("Praxis924.access")

# Health probes run every 15s per container (compose healthchecks), i.e. ~5.7k
# events/day of pure noise. On a disk-capped Seq that is what fills the volume,
# so they are correlated but never access-logged.
DEFAULT_SILENT_PATHS = frozenset({"/health", "/health/ready"})

_REQUEST_ID_HEADER = b"x-request-id"


class RequestContextMiddleware:
    """Pure-ASGI request id + access logging."""

    def __init__(
        self,
        app: Callable,
        *,
        silent_paths: Iterable[str] = DEFAULT_SILENT_PATHS,
        slow_request_ms: float = 3000.0,
    ) -> None:
        self.app = app
        self.silent_paths = frozenset(silent_paths)
        self.slow_request_ms = slow_request_ms

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        incoming = None
        for key, value in scope.get("headers", []):
            if key.lower() == _REQUEST_ID_HEADER:
                incoming = value.decode("latin-1", "replace")
                break

        request_id = sanitize_request_id(incoming) or uuid.uuid4().hex
        token = set_request_id(request_id)
        # A worker thread is reused across requests, so a user id left over from
        # the previous request on this context would mislabel this one.
        set_log_user(None)

        if scope["type"] == "websocket":
            try:
                await self.app(scope, receive, send)
            finally:
                reset_request_id(token)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")
        started = time.perf_counter()
        status_code = 500  # if the app raises before responding, that's what happened

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = message.setdefault("headers", [])
                headers.append((_REQUEST_ID_HEADER, request_id.encode("latin-1")))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            duration_ms = (time.perf_counter() - started) * 1000
            # exc_info so the traceback reaches Seq's @x field. The exception is
            # re-raised untouched — this middleware observes, it never handles.
            logger.exception(
                "%s %s failed after %.1fms",
                method,
                path,
                duration_ms,
                extra=_access_properties(scope, method, path, 500, duration_ms),
            )
            raise
        else:
            # ⚠️ This MUST stay inside the try/finally, above the reset. Emitting
            # the access line after `reset_request_id` strips RequestId from the
            # one record that most needs it — the log line naming the endpoint and
            # status. That regression shipped once and was invisible in unit tests
            # (the id is attached at CLEF-conversion time, not on the record); only
            # reading it back out of a live Seq caught it. See the
            # `access_log_carries_the_request_id` test.
            if path not in self.silent_paths:
                duration_ms = (time.perf_counter() - started) * 1000
                if status_code >= 500:
                    level = logging.ERROR
                elif status_code >= 400 or duration_ms >= self.slow_request_ms:
                    level = logging.WARNING
                else:
                    level = logging.INFO

                logger.log(
                    level,
                    "%s %s -> %s in %.1fms",
                    method,
                    path,
                    status_code,
                    duration_ms,
                    extra=_access_properties(scope, method, path, status_code, duration_ms),
                )
        finally:
            reset_request_id(token)


def _access_properties(scope, method: str, path: str, status_code: int, duration_ms: float) -> dict:
    """Structured fields for one request.

    The query string is deliberately omitted: tokens ride in it (the messaging
    WebSocket authenticates via ``?token=``), and logs persist for the whole
    retention window.
    """
    client = scope.get("client")
    return {
        "HttpMethod": method,
        "RequestPath": path,
        "StatusCode": status_code,
        "DurationMs": round(duration_ms, 1),
        "ClientIp": client[0] if client else None,
    }
