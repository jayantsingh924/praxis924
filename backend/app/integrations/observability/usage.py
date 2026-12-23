# Praxis924 — AI usage read back from Langfuse, for the admin dashboard.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Three Langfuse Metrics API (v2) queries: cost by trace name, run count and duration by
# trace name, and cost by prompt version. Aggregates only: no prompt or learner text is
# read. Results are cached briefly so a dashboard refresh does not re-query, and every
# failure becomes {"enabled": True, "error": ...} so the dashboard still renders.
# Uses the client from tracing.py, which stays the only module importing the SDK.

import json
import logging
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.integrations.observability import tracing

logger = logging.getLogger("Praxis924.AIUsage")

CACHE_SECONDS = 300
REQUEST_TIMEOUT_SECONDS = 10
TOP_PROMPTS = 8

# The trace whose runs count as "a lesson" for the per-lesson averages.
LESSON_TRACE = "generate-lesson"
# The score the generation workflow sends after its automatic lesson review (0-10).
LESSON_REVIEW_SCORE = "lesson_review_overall"

_cache: dict[int, tuple[float, dict]] = {}
_cache_lock = threading.Lock()


def _query(client, days: int, *, filters: list, view: str = "observations", **body: Any) -> list[dict]:
    """One query, limited to this app's environment: a dev laptop and production may
    send to the same Langfuse project, and each dashboard must count only its own."""
    now = datetime.now(timezone.utc)
    query = {
        "view": view,
        "fromTimestamp": (now - timedelta(days=days)).isoformat(),
        "toTimestamp": now.isoformat(),
        "filters": [
            {"column": "environment", "operator": "=", "value": tracing.environment(), "type": "string"},
            *filters,
        ],
        **body,
    }
    result = client.api.metrics.metrics(
        query=json.dumps(query), request_options={"timeout_in_seconds": REQUEST_TIMEOUT_SECONDS},
    )
    return [dict(row) for row in (result.data or [])]


def _num(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _trace_url_base() -> Optional[str]:
    """`<host>/project/<id>/traces/`; the dashboard appends a run's trace id."""
    project = tracing.project_url()
    return f"{project}/traces/" if project else None


def _review_score(client, days: int) -> dict:
    """Average automatic review score of the lessons generated in the window. A failure
    here only blanks this one number, never the rest of the dashboard."""
    try:
        rows = _query(
            client, days, view="scores-numeric",
            dimensions=[{"field": "name"}],
            metrics=[{"measure": "value", "aggregation": "avg"},
                     {"measure": "count", "aggregation": "count"}],
            filters=[{"column": "name", "operator": "=", "value": LESSON_REVIEW_SCORE, "type": "string"}],
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Langfuse score query failed: %s", exc)
        return {"avg": None, "count": 0}
    row = next((r for r in rows if r.get("name") == LESSON_REVIEW_SCORE), None)
    if not row or not _num(row.get("count_count")):
        return {"avg": None, "count": 0}
    return {"avg": round(_num(row.get("avg_value")), 1), "count": int(_num(row.get("count_count")))}


def _prompt_drift() -> list[str]:
    """Prompts whose Langfuse version differs from the code (empty when management is off)."""
    try:
        from app.core.prompt_registry import drift
        return drift()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Prompt drift check failed: %s", exc)
        return []


def build_usage(client, days: int) -> dict:
    """The dashboard payload for the last `days` days (uncached)."""
    generations = _query(
        client, days,
        dimensions=[{"field": "traceName"}],
        metrics=[{"measure": "totalCost", "aggregation": "sum"},
                 {"measure": "count", "aggregation": "count"},
                 {"measure": "totalTokens", "aggregation": "sum"}],
        filters=[{"column": "type", "operator": "=", "value": "GENERATION", "type": "string"}],
    )
    roots = _query(
        client, days,
        dimensions=[{"field": "name"}],
        metrics=[{"measure": "count", "aggregation": "count"},
                 {"measure": "latency", "aggregation": "avg"}],
        filters=[{"column": "isRootObservation", "operator": "=", "value": True, "type": "boolean"}],
    )
    prompts = _query(
        client, days,
        dimensions=[{"field": "promptName"}, {"field": "promptVersion"}],
        metrics=[{"measure": "totalCost", "aggregation": "sum"},
                 {"measure": "count", "aggregation": "count"},
                 {"measure": "latency", "aggregation": "avg"}],
        filters=[{"column": "promptName", "operator": "is not null", "value": "", "type": "null"}],
        orderBy=[{"field": "sum_totalCost", "direction": "desc"}],
        config={"row_limit": TOP_PROMPTS},
    )

    features: dict[str, dict] = {}
    review = _review_score(client, days)
    for row in generations:
        name = row.get("traceName") or "(no trace)"
        features[name] = {
            "name": name,
            "cost": _num(row.get("sum_totalCost")),
            "calls": int(_num(row.get("count_count"))),
            "tokens": int(_num(row.get("sum_totalTokens"))),
            "runs": 0,
            "avg_seconds": None,
        }
    for row in roots:
        name = row.get("name") or "(no trace)"
        feature = features.setdefault(name, {
            "name": name, "cost": 0.0, "calls": 0, "tokens": 0, "runs": 0, "avg_seconds": None,
        })
        feature["runs"] = int(_num(row.get("count_count")))
        latency = row.get("avg_latency")
        feature["avg_seconds"] = round(_num(latency) / 1000, 1) if latency is not None else None

    by_feature = sorted(features.values(), key=lambda f: (-f["cost"], -f["runs"]))
    lesson = features.get(LESSON_TRACE)
    lesson_runs = lesson["runs"] if lesson else 0
    return {
        "enabled": True,
        "error": None,
        "days": days,
        "totals": {
            "cost": round(sum(f["cost"] for f in by_feature), 6),
            "calls": sum(f["calls"] for f in by_feature),
            "tokens": sum(f["tokens"] for f in by_feature),
            "runs": sum(f["runs"] for f in by_feature),
        },
        "lessons": {
            "runs": lesson_runs,
            "avg_cost": round(lesson["cost"] / lesson_runs, 6) if lesson_runs else None,
            "avg_seconds": lesson["avg_seconds"] if lesson else None,
            "avg_review_score": review["avg"],
            "reviewed": review["count"],
        },
        "features": by_feature,
        "prompts": [
            {
                "name": row.get("promptName"),
                "version": row.get("promptVersion"),
                "cost": _num(row.get("sum_totalCost")),
                "calls": int(_num(row.get("count_count"))),
                "avg_seconds": round(_num(row.get("avg_latency")) / 1000, 1),
            }
            for row in prompts
        ],
        "prompt_drift": _prompt_drift(),
        "environment": tracing.environment(),
        "trace_url_base": _trace_url_base(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def ai_usage(days: int) -> dict:
    """Cached `build_usage`, or a disabled/error payload. Never raises."""
    client = tracing.get_client()
    if client is None:
        return {"enabled": False, "error": None, "days": days}
    now = time.monotonic()
    with _cache_lock:
        hit = _cache.get(days)
        if hit and now - hit[0] < CACHE_SECONDS:
            return hit[1]
    try:
        payload = build_usage(client, days)
    except Exception as exc:
        logger.warning("Langfuse usage query failed: %s", exc)
        return {"enabled": True, "error": "Langfuse did not answer. Try again in a minute.", "days": days}
    with _cache_lock:
        _cache[days] = (now, payload)
    return payload


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()
