# Praxis924 — Langfuse LLM tracing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THE ONLY module that imports the Langfuse SDK. Everything else goes through the
# small surface below, so tracing stays optional, swappable, and safe:
#
#   * Inert without keys. With LANGFUSE_PUBLIC_KEY/SECRET_KEY unset (dev default,
#     CI, tests) every helper returns a no-op handle and the SDK is never built.
#   * Never breaks a request. Every SDK call is wrapped; a Langfuse outage costs
#     traces, not turns.
#   * Learner content is redacted by default. Each trace declares what it carries:
#     AUTHORING (admin lesson/curriculum generation — captured) or LEARNER (Lucy,
#     a learner's code — redacted to "[redacted: N chars]" unless
#     settings.langfuse_capture_learner_content). Calls outside any trace are
#     redacted too: safe by default. The flag lives in the OpenTelemetry context,
#     so it follows the call tree into llm_service without being passed around.
#
# Why handles with .activate() instead of plain `with` blocks everywhere:
#   Starlette runs a sync StreamingResponse generator one next() at a time, each
#   in a fresh copy of the context. A span made "current" in one step is gone in
#   the next, and detaching it from another context logs errors. So a handle keeps
#   the OTel context it was created in, and streaming code re-attaches it around
#   each step (`activate()` / `iterate_within()`), never across a `yield`.

import functools
import logging
import re
import threading
from contextlib import contextmanager
from typing import Any, Callable, Iterable, Iterator, Optional

from opentelemetry import context as otel_context
from opentelemetry import trace as otel_trace

from app.core.config import settings

logger = logging.getLogger("Praxis924.Tracing")

AUTHORING = "authoring"
LEARNER = "learner"

_CAPTURE_KEY = otel_context.create_key("praxis924.capture_content")

_client = None
_client_ready = False
_client_lock = threading.Lock()


def _environment() -> str:
    # Langfuse: lowercase [a-z0-9_-], <=40 chars, must not start with "langfuse".
    env = re.sub(r"[^a-z0-9_-]", "-", (settings.ENV or "development").lower())[:40]
    return env if env and not env.startswith("langfuse") else "development"


def environment() -> str:
    """The Langfuse environment this app's traces carry (from settings.ENV)."""
    return _environment()


def project_url() -> Optional[str]:
    """`<host>/project/<id>` of the Langfuse project the keys belong to, or None.
    The first call asks Langfuse for the project id; the SDK caches it."""
    client = get_client()
    if client is None:
        return None
    try:
        url = client.get_trace_url(trace_id="0" * 32)
        return url.rsplit("/traces/", 1)[0] if url else None
    except Exception:
        logger.debug("Langfuse project URL unavailable", exc_info=True)
        return None


def get_client():
    """The Langfuse client, or None when tracing is not configured / failed to start."""
    global _client, _client_ready
    if _client_ready:
        return _client
    with _client_lock:
        if _client_ready:
            return _client
        if settings.langfuse_enabled:
            try:
                from langfuse import Langfuse

                _client = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    base_url=settings.LANGFUSE_BASE_URL,
                    environment=_environment(),
                    release=settings.GIT_COMMIT if settings.GIT_COMMIT != "unknown" else settings.APP_VERSION,
                    sample_rate=settings.LANGFUSE_SAMPLE_RATE,
                )
                logger.info("Langfuse tracing enabled (%s, env=%s)", settings.LANGFUSE_BASE_URL, _environment())
            except Exception:
                logger.warning("Langfuse tracing could not start; continuing without it.", exc_info=True)
                _client = None
        _client_ready = True
        return _client


def shutdown() -> None:
    """Flush buffered spans. Called from the app lifespan; safe when disabled."""
    if _client is not None:
        try:
            _client.shutdown()
        except Exception:
            logger.warning("Langfuse shutdown failed", exc_info=True)


# ── Redaction ─────────────────────────────────────────────────────────────────

def capturing_content() -> bool:
    """True only inside an AUTHORING trace, or a LEARNER trace with capture on."""
    return bool(otel_context.get_value(_CAPTURE_KEY))


def redact(value: Any) -> Any:
    """Keep the shape (roles, keys, lengths), drop the text."""
    if value is None:
        return None
    if isinstance(value, str):
        return f"[redacted: {len(value)} chars]"
    if isinstance(value, dict):
        return {k: (v if k == "role" else redact(v)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, (int, float, bool)):
        return value
    return "[redacted]"


def _content(value: Any, capture: bool) -> Any:
    return value if capture else redact(value)


# ── Handles ───────────────────────────────────────────────────────────────────

class Observation:
    """A Langfuse observation plus the OTel context it should run children in.
    Every method is a no-op when tracing is off (obs is None)."""

    __slots__ = ("_obs", "_ctx", "capture", "_ended")

    def __init__(self, obs=None, ctx=None, capture: bool = False):
        self._obs, self._ctx, self.capture, self._ended = obs, ctx, capture, False

    @property
    def trace_id(self) -> Optional[str]:
        return getattr(self._obs, "trace_id", None)

    @contextmanager
    def activate(self) -> Iterator["Observation"]:
        """Make this observation the parent of anything started inside the block.
        Never hold it across a `yield` — see the module header."""
        if self._ctx is None:
            yield self
            return
        token = otel_context.attach(self._ctx)
        try:
            yield self
        finally:
            otel_context.detach(token)

    def update(self, *, output: Any = None, metadata: Optional[dict] = None, **kwargs: Any) -> None:
        if self._obs is None or self._ended:
            return
        try:
            if output is not None:
                kwargs["output"] = _content(output, self.capture)
            if metadata:
                kwargs["metadata"] = metadata
            if kwargs:
                self._obs.update(**kwargs)
        except Exception:
            logger.debug("Langfuse update failed", exc_info=True)

    def end(self, *, output: Any = None, level: Optional[str] = None,
            status_message: Optional[str] = None, **kwargs: Any) -> None:
        if self._obs is None or self._ended:
            return
        if level:
            kwargs["level"] = level
        if status_message:
            kwargs["status_message"] = status_message[:500]
        self.update(output=output, **kwargs)
        try:
            self._obs.end()
        except Exception:
            logger.debug("Langfuse end failed", exc_info=True)
        self._ended = True


_NOOP = Observation()


def _start(name: str, *, as_type: str, capture: bool, input: Any = None,
           metadata: Optional[dict] = None, propagate: Optional[dict] = None, **kwargs: Any) -> Observation:
    client = get_client()
    if client is None:
        return _NOOP
    try:
        token = otel_context.attach(otel_context.set_value(_CAPTURE_KEY, capture))
        try:
            obs = client.start_observation(
                name=name, as_type=as_type, input=_content(input, capture), metadata=metadata, **kwargs,
            )
            span_token = otel_context.attach(otel_trace.set_span_in_context(obs._otel_span))
            try:
                if propagate:
                    from langfuse import propagate_attributes

                    with propagate_attributes(**propagate):
                        ctx = otel_context.get_current()
                else:
                    ctx = otel_context.get_current()
            finally:
                otel_context.detach(span_token)
        finally:
            otel_context.detach(token)
        return Observation(obs, ctx, capture)
    except Exception:
        logger.warning("Langfuse observation %r could not start", name, exc_info=True)
        return _NOOP


def trace_id_for(seed: Any) -> Optional[str]:
    """The trace id a trace started with `trace_seed=seed` gets, or None when tracing is
    off. A pure hash: no network call, so the admin dashboard can link a generation run
    to its trace without asking Langfuse anything."""
    client = get_client()
    if client is None or seed is None:
        return None
    try:
        return client.create_trace_id(seed=str(seed))
    except Exception:
        logger.debug("Langfuse trace id could not be derived", exc_info=True)
        return None


def score_trace(seed: Any, name: str, value: float, *, comment: Optional[str] = None,
                metadata: Optional[dict] = None) -> None:
    """Attach a numeric score to the trace started with `trace_seed=seed`. Sent in the
    background with the spans; never raises."""
    client = get_client()
    trace_id = trace_id_for(seed)
    if client is None or trace_id is None or value is None:
        return
    try:
        client.create_score(name=name, value=float(value), trace_id=trace_id, data_type="NUMERIC",
                            comment=comment, metadata=metadata, environment=_environment())
    except Exception:
        logger.warning("Langfuse score %r could not be sent", name, exc_info=True)


DELETE_PAGE_SIZE = 100
DELETE_BATCH_SIZE = 100
# Guard against a paging bug looping forever; far above any real user's history.
MAX_PAGES = 2_000


def _user_trace_ids(client, user_id: str) -> set[str]:
    """Every trace holding an observation tagged with this user. The root span does not
    carry user_id (it is propagated to children), so the search goes through children."""
    trace_ids: set[str] = set()
    cursor = None
    for _ in range(MAX_PAGES):
        page = client.api.observations.get_many(
            user_id=user_id, fields="core", limit=DELETE_PAGE_SIZE, cursor=cursor,
        )
        trace_ids.update(o.trace_id for o in (page.data or []) if getattr(o, "trace_id", None))
        # A page can be short or even empty while more remain: stop only without a cursor.
        cursor = getattr(getattr(page, "meta", None), "cursor", None)
        if not cursor:
            break
    return trace_ids


def delete_user_traces_now(user_id: Any) -> int:
    """Delete every Langfuse trace of this user; returns how many were asked to be
    deleted. Traces still buffered, or sent seconds ago and not yet ingested, can be
    missed. Never raises."""
    client = get_client()
    if client is None or user_id is None:
        return 0
    try:
        client.flush()
        trace_ids = sorted(_user_trace_ids(client, str(user_id)))
        for start in range(0, len(trace_ids), DELETE_BATCH_SIZE):
            client.api.trace.delete_multiple(trace_ids=trace_ids[start:start + DELETE_BATCH_SIZE])
        logger.info("Deleted %d Langfuse trace(s) of user %s", len(trace_ids), user_id)
        return len(trace_ids)
    except Exception as exc:
        if getattr(exc, "status_code", None) == 403:
            # Only "Full access" project keys may delete traces; the narrower presets
            # (Application, Developer) can send traces and scores but not delete them.
            logger.error(
                "Langfuse traces of user %s were NOT deleted: the API key lacks the "
                "'traces:delete' permission. Use a project key with 'Full access' "
                "(Langfuse > Project Settings > API Keys), then delete them in Langfuse.",
                user_id,
            )
        else:
            logger.warning("Langfuse traces of user %s could not be deleted", user_id, exc_info=True)
        return 0


def delete_user_traces(user_id: Any) -> None:
    """`delete_user_traces_now` in a background thread, so a data-deletion request does
    not wait on Langfuse."""
    if get_client() is None or user_id is None:
        return
    threading.Thread(target=delete_user_traces_now, args=(user_id,),
                     name="langfuse-delete-user-traces", daemon=True).start()


def start_trace(name: str, *, content: str, input: Any = None, user_id: Any = None,
                session_id: Any = None, metadata: Optional[dict] = None,
                tags: Optional[list] = None, trace_seed: Any = None) -> Observation:
    """Start the root of one unit of work (a chat turn, a lesson generation).
    `content` is AUTHORING or LEARNER and decides redaction for the whole tree;
    user_id/session_id are propagated to every child observation. `trace_seed` (a run
    id) fixes the trace id to `trace_id_for(trace_seed)`, so the trace can be linked
    from that id later."""
    capture = content == AUTHORING or (content == LEARNER and settings.langfuse_capture_learner_content)
    propagate = {"trace_name": name}
    if user_id is not None:
        propagate["user_id"] = str(user_id)
    if session_id is not None:
        propagate["session_id"] = str(session_id)
    if tags:
        propagate["tags"] = tags
    extra = {}
    trace_id = trace_id_for(trace_seed)
    if trace_id:
        extra["trace_context"] = {"trace_id": trace_id}
    return _start(name, as_type="span", capture=capture, input=input, metadata=metadata,
                  propagate=propagate, **extra)


def start_child(name: str, *, as_type: str = "span", input: Any = None,
                metadata: Optional[dict] = None, **kwargs: Any) -> Observation:
    """Start an observation under whatever is active now; inherits redaction."""
    return _start(name, as_type=as_type, capture=capturing_content(), input=input, metadata=metadata, **kwargs)


def start_generation(name: str, *, model: str, input: Any, model_parameters: Optional[dict] = None,
                     metadata: Optional[dict] = None, prompt: Any = None) -> Observation:
    """`prompt` is a Langfuse prompt client (see app/core/prompt_registry.find_prompt); it
    links the generation to that prompt version in the Langfuse UI."""
    extra = {"prompt": prompt} if prompt is not None else {}
    return start_child(name, as_type="generation", input=input, model=model,
                       model_parameters=model_parameters, metadata=metadata, **extra)


@contextmanager
def _run(handle: Observation) -> Iterator[Observation]:
    with handle.activate():
        try:
            yield handle
        except BaseException as exc:
            handle.end(level="ERROR", status_message=f"{type(exc).__name__}: {exc}")
            raise
        finally:
            handle.end()


def trace(name: str, **kwargs: Any):
    """`with trace("generate-lesson", content=AUTHORING, ...) as t:` — synchronous code only."""
    return _run(start_trace(name, **kwargs))


def observe(name: str, **kwargs: Any):
    """`with observe("lookup", as_type="tool", input=...) as o:` — synchronous code only."""
    return _run(start_child(name, **kwargs))


def iterate_within(handle: Observation, iterable: Iterable) -> Iterator:
    """Drive `iterable` with `handle` active during each step, but not while the
    consumer holds the yielded item. The safe way to nest a streamed generation."""
    it = iter(iterable)
    while True:
        with handle.activate():
            try:
                item = next(it)
            except StopIteration:
                return
        yield item


def traced(name: str, *, content: str, input: Optional[Callable[..., Any]] = None,
           output: Optional[Callable[..., Any]] = None,
           trace_seed: Optional[Callable[..., Any]] = None):
    """Decorator for a synchronous entry point (DBOS workflow, admin endpoint).
    functools.wraps keeps __name__/__qualname__/signature, so DBOS's workflow
    registry and FastAPI's dependency injection see the original function.
    `input(*args, **kwargs)` picks a small, meaningful trace input.
    `output(result, *args, **kwargs)` builds the trace output after a successful
    return, for entry points that return nothing useful themselves. It runs only
    while tracing is on, and an error in it is logged, never raised.
    `trace_seed(*args, **kwargs)` picks the seed for a fixed trace id (see start_trace)."""

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if get_client() is None:
                return fn(*args, **kwargs)
            try:
                trace_input = input(*args, **kwargs) if input else None
            except Exception:
                trace_input = None
            try:
                seed = trace_seed(*args, **kwargs) if trace_seed else None
            except Exception:
                seed = None
            with trace(name, content=content, input=trace_input, metadata=trace_input
                       if isinstance(trace_input, dict) else None, trace_seed=seed) as t:
                result = fn(*args, **kwargs)
                if output:
                    try:
                        t.update(output=output(result, *args, **kwargs))
                    except Exception:
                        logger.warning("Trace output for %r could not be built", name, exc_info=True)
                return result

        return wrapper

    return deco
