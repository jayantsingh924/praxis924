"""Admin AI-usage panel: built from four Langfuse Metrics API queries, cached, and never
raising when Langfuse is off or down. A fake client stands in for Langfuse."""
import json
from types import SimpleNamespace

import pytest

from app.core import prompt_registry
from app.core.config import settings
from app.integrations.observability import tracing, usage


class FakeClient:
    def __init__(self, fail=False):
        self.queries = []
        self.fail = fail
        self.api = SimpleNamespace(metrics=SimpleNamespace(metrics=self._metrics))

    def _metrics(self, *, query, request_options=None):
        if self.fail:
            raise RuntimeError("langfuse down")
        q = json.loads(query)
        self.queries.append(q)
        dims = [d["field"] for d in q.get("dimensions", [])]
        if q["view"] == "scores-numeric":
            data = [{"name": "lesson_review_overall", "avg_value": 7.84, "count_count": 3}]
        elif dims == ["traceName"]:
            data = [{"traceName": "generate-lesson", "sum_totalCost": 0.02, "count_count": 40, "sum_totalTokens": 9000},
                    {"traceName": "lucy-chat-turn", "sum_totalCost": 0.004, "count_count": 8, "sum_totalTokens": 2000}]
        elif dims == ["name"]:
            data = [{"name": "generate-lesson", "count_count": 4, "avg_latency": 60500.0},
                    {"name": "lucy-chat-turn", "count_count": 8, "avg_latency": 2100.0}]
        else:
            data = [{"promptName": "core/generate_exercises", "promptVersion": 2,
                     "sum_totalCost": 0.01, "count_count": 20, "avg_latency": 3600.0}]
        return SimpleNamespace(data=data)

    def get_trace_url(self, *, trace_id):
        return f"https://lf.example/project/p1/traces/{trace_id}"


@pytest.fixture(autouse=True)
def _fresh_cache(monkeypatch):
    monkeypatch.setattr(settings, "ENV", "development")
    monkeypatch.setattr(settings, "LANGFUSE_PROMPTS_ENABLED", False)
    usage.clear_cache()
    yield
    usage.clear_cache()


def _use(monkeypatch, client):
    monkeypatch.setattr(tracing, "_client", client)
    monkeypatch.setattr(tracing, "_client_ready", True)


def test_disabled_without_tracing(monkeypatch):
    _use(monkeypatch, None)
    assert usage.ai_usage(7) == {"enabled": False, "error": None, "days": 7}


def test_builds_totals_features_lessons_and_prompts(monkeypatch):
    _use(monkeypatch, FakeClient())
    data = usage.ai_usage(7)
    assert data["enabled"] and data["error"] is None
    assert data["totals"] == {"cost": 0.024, "calls": 48, "tokens": 11000, "runs": 12}
    assert data["lessons"] == {"runs": 4, "avg_cost": 0.005, "avg_seconds": 60.5,
                               "avg_review_score": 7.8, "reviewed": 3}
    assert [f["name"] for f in data["features"]] == ["generate-lesson", "lucy-chat-turn"]
    assert data["prompts"][0] == {"name": "core/generate_exercises", "version": 2,
                                  "cost": 0.01, "calls": 20, "avg_seconds": 3.6}
    assert data["trace_url_base"] == "https://lf.example/project/p1/traces/"
    assert data["environment"] == "development"
    assert data["prompt_drift"] == []


def test_only_aggregates_are_requested(monkeypatch):
    """The panel must never read prompt or learner text: no input/output fields."""
    client = FakeClient()
    _use(monkeypatch, client)
    usage.ai_usage(30)
    assert len(client.queries) == 4
    for q in client.queries:
        assert q["view"] in {"observations", "scores-numeric"}
        assert all(m["measure"] in {"totalCost", "count", "totalTokens", "latency", "value"} for m in q["metrics"])


def test_cached_between_calls(monkeypatch):
    client = FakeClient()
    _use(monkeypatch, client)
    usage.ai_usage(7)
    usage.ai_usage(7)
    assert len(client.queries) == 4


def test_langfuse_failure_is_an_error_payload_not_an_exception(monkeypatch):
    _use(monkeypatch, FakeClient(fail=True))
    data = usage.ai_usage(7)
    assert data["enabled"] is True and data["error"]


def test_every_query_is_limited_to_this_environment(monkeypatch):
    """Dev and production may share one Langfuse project; each dashboard counts its own."""
    monkeypatch.setattr(settings, "ENV", "production")
    client = FakeClient()
    _use(monkeypatch, client)
    assert usage.ai_usage(7)["environment"] == "production"
    for q in client.queries:
        assert {"column": "environment", "operator": "=", "value": "production",
                "type": "string"} in q["filters"]


def test_score_query_failure_only_blanks_the_review_score(monkeypatch):
    client = FakeClient()
    original = client._metrics

    def metrics(*, query, request_options=None):
        if json.loads(query)["view"] == "scores-numeric":
            raise RuntimeError("scores view down")
        return original(query=query, request_options=request_options)

    client.api.metrics.metrics = metrics
    _use(monkeypatch, client)
    data = usage.ai_usage(7)
    assert data["error"] is None
    assert data["lessons"]["avg_review_score"] is None and data["lessons"]["reviewed"] == 0
    assert data["totals"]["calls"] == 48


def test_prompt_drift_is_reported(monkeypatch):
    _use(monkeypatch, FakeClient())
    monkeypatch.setattr(prompt_registry, "drift", lambda: ["core/generate_exercises"])
    assert usage.ai_usage(7)["prompt_drift"] == ["core/generate_exercises"]
