"""Langfuse tracing: inert without keys, redacts learner content, and builds the
trace tree we rely on (one generation per provider attempt, streaming nested
correctly even when every step runs in a fresh context, as under Starlette).

Spans go to an in-memory OpenTelemetry exporter — nothing leaves the process."""
import contextvars
import json
from types import SimpleNamespace

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app.core.config import settings
from app.integrations.ai import llm_service as llm_module
from app.integrations.ai.llm_service import llm_service
from app.integrations.observability import tracing

TYPE = "langfuse.observation.type"
INPUT = "langfuse.observation.input"
OUTPUT = "langfuse.observation.output"
LEVEL = "langfuse.observation.level"
MODEL = "langfuse.observation.model.name"
USAGE = "langfuse.observation.usage_details"


@pytest.fixture(scope="module")
def langfuse_capture():
    from langfuse import Langfuse

    exporter = InMemorySpanExporter()
    client = Langfuse(
        public_key="pk-lf-test-praxis", secret_key="sk-lf-test-praxis", base_url="http://127.0.0.1:9",
        tracer_provider=TracerProvider(), span_exporter=exporter, environment="test",
    )
    return client, exporter


@pytest.fixture
def spans(langfuse_capture, monkeypatch):
    client, exporter = langfuse_capture
    exporter.clear()
    monkeypatch.setattr(tracing, "_client", client)
    monkeypatch.setattr(tracing, "_client_ready", True)

    def finished():
        client.flush()
        return {s.name: s for s in exporter.get_finished_spans()}, list(exporter.get_finished_spans())

    return finished


@pytest.fixture
def two_providers(monkeypatch):
    """Groq produces nothing, NVIDIA answers with usage — a real failover."""
    monkeypatch.setattr(settings, "DISABLE_LLM", False)
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_in_cooldown", lambda name: False)
    for name in ("openai", "openrouter", "groq", "gemini", "huggingface"):
        monkeypatch.setattr(llm_service, f"_query_{name}", lambda *a, **k: None)

    def nvidia(*a, **k):
        llm_module._note_usage({"prompt_tokens": 12, "completion_tokens": 3})
        return "the answer"

    monkeypatch.setattr(llm_service, "_query_nvidia", nvidia)


def test_disabled_tracing_is_a_no_op(monkeypatch):
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_client_ready", True)
    with tracing.trace("lucy-chat-turn", content=tracing.LEARNER, input="hi") as t:
        t.update(output="x")
        assert t.trace_id is None
    assert list(tracing.iterate_within(tracing.start_child("x"), iter([1, 2]))) == [1, 2]


def test_no_keys_means_no_client(monkeypatch):
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_client_ready", False)
    monkeypatch.setattr(settings, "LANGFUSE_PUBLIC_KEY", "")
    assert tracing.get_client() is None


def test_redact_keeps_shape_drops_text():
    msgs = [{"role": "user", "content": "my secret"}]
    assert tracing.redact(msgs) == [{"role": "user", "content": "[redacted: 9 chars]"}]
    assert tracing.redact({"n": 3, "q": "abc"}) == {"n": 3, "q": "[redacted: 3 chars]"}


def test_capture_learner_content_is_forced_off_in_production(monkeypatch):
    monkeypatch.setattr(settings, "LANGFUSE_CAPTURE_LEARNER_CONTENT", True)
    monkeypatch.setattr(settings, "ENV", "production")
    assert settings.langfuse_capture_learner_content is False


def test_failover_records_one_generation_per_attempt(spans, two_providers):
    with tracing.trace("generate-lesson", content=tracing.AUTHORING, input={"content_id": "c1"}):
        out = llm_service._chat([{"role": "user", "content": "teach me"}], use_cache=False,
                                feature="generate_section", prompt_version="3")
    assert out == "the answer"

    _, all_spans = spans()
    gens = [s for s in all_spans if s.attributes.get(TYPE) == "generation"]
    # Every attempt is its own generation under the stable feature name; the
    # providers that produced nothing are WARNINGs, the last one answered.
    assert len(gens) >= 2 and {s.name for s in gens} == {"generate_section"}
    *failed, answered = gens
    assert all(f.attributes[LEVEL] == "WARNING" for f in failed)
    assert LEVEL not in answered.attributes or answered.attributes[LEVEL] == "DEFAULT"
    assert answered.attributes[MODEL] == llm_service.nvidia_model
    assert json.loads(answered.attributes[USAGE]) == {"input": 12, "output": 3}
    # AUTHORING content is captured verbatim.
    assert "teach me" in answered.attributes[INPUT]
    assert answered.attributes[OUTPUT] == "the answer"
    root = next(s for s in all_spans if s.name == "generate-lesson")
    assert all(g.parent.span_id == root.context.span_id for g in gens)


def test_generation_names_its_prompt_and_links_the_langfuse_version(spans, two_providers, monkeypatch):
    from types import SimpleNamespace

    from app.core import prompt_registry as store
    from app.engine.basic.prompts_langfuse import REVIEW_LESSON

    messages = REVIEW_LESSON.messages(title="Loops", topic="for", level="beginner", lesson_content="for i in x")
    with tracing.trace("generate-lesson", content=tracing.AUTHORING):
        llm_service._chat(messages, use_cache=False, feature="review_lesson")
    answered = [s for s in spans()[1] if s.attributes.get(TYPE) == "generation"][-1]
    # The code text was used: the prompt is named in metadata, with no Langfuse link.
    meta = "langfuse.observation.metadata."
    assert json.loads(answered.attributes[meta + "prompt_name"]) == "app/review_lesson"
    assert json.loads(answered.attributes[meta + "prompt_version"]) == REVIEW_LESSON.code.version
    assert "langfuse.observation.prompt.name" not in answered.attributes

    # Served from Langfuse: the generation links to that prompt version.
    lf_prompt = SimpleNamespace(name="app/review_lesson", version=9, is_fallback=False)
    monkeypatch.setattr(store, "find_prompt",
                        lambda msgs: store.PromptLink("app/review_lesson", "1.0+lf9", lf_prompt))
    with tracing.trace("generate-lesson", content=tracing.AUTHORING):
        llm_service._chat(messages, use_cache=False, feature="review_lesson")
    answered = [s for s in spans()[1] if s.attributes.get(TYPE) == "generation"][-1]
    assert answered.attributes["langfuse.observation.prompt.name"] == "app/review_lesson"
    assert answered.attributes["langfuse.observation.prompt.version"] == 9


def test_learner_trace_redacts_and_carries_user_and_session(spans, two_providers):
    with tracing.trace("lucy-chat-turn", content=tracing.LEARNER, input="my private question",
                       user_id="u-1", session_id="s-1"):
        llm_service._chat([{"role": "user", "content": "my private question"}], use_cache=False)

    _, all_spans = spans()
    raw = json.dumps([dict(s.attributes) for s in all_spans])
    assert "my private question" not in raw
    assert "the answer" not in raw
    answered = [s for s in all_spans if s.attributes.get(TYPE) == "generation"][-1]
    assert answered.attributes["user.id"] == "u-1"
    assert answered.attributes["session.id"] == "s-1"


def test_untraced_calls_are_redacted_by_default(spans, two_providers):
    llm_service._chat([{"role": "user", "content": "no root here"}], use_cache=False)
    _, all_spans = spans()
    assert "no root here" not in json.dumps([dict(s.attributes) for s in all_spans])


def test_cache_hit_is_a_span_not_a_generation(spans, monkeypatch):
    monkeypatch.setattr(settings, "DISABLE_LLM", False)
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_get_cached", lambda key: "cached reply")
    with tracing.trace("generate-lesson", content=tracing.AUTHORING):
        assert llm_service._chat([{"role": "user", "content": "q"}], feature="generate_section") == "cached reply"
    by_name, _ = spans()
    assert by_name["generate_section"].attributes[TYPE] == "span"


def test_stream_nests_under_root_when_each_step_runs_in_a_fresh_context(spans, monkeypatch):
    """Starlette drives a sync StreamingResponse generator with every next() in a
    copied context. The generation must still land under the turn's root."""
    monkeypatch.setattr(settings, "DISABLE_LLM", False)
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "groq_key", "k")
    monkeypatch.setattr(type(llm_service), "available", property(lambda self: True))
    def fake_stream(messages, *, usage=None, **kwargs):
        yield "Hel"
        yield "lo"
        usage.update({"input": 5, "output": 2})   # the provider's final usage chunk

    monkeypatch.setattr(llm_service, "_stream_chat_impl", fake_stream)

    turn = tracing.start_trace("lucy-chat-turn", content=tracing.AUTHORING, user_id="u-2", session_id="s-2")
    it = tracing.iterate_within(turn, llm_service.stream_chat([{"role": "user", "content": "x"}],
                                                              feature="generate-lucy-reply"))
    chunks = []
    while True:
        try:
            chunks.append(contextvars.copy_context().run(next, it))
        except StopIteration:
            break
    turn.end(output="".join(chunks))
    assert chunks == ["Hel", "lo"]

    by_name, _ = spans()
    gen, root = by_name["generate-lucy-reply"], by_name["lucy-chat-turn"]
    assert gen.attributes[TYPE] == "generation"
    assert gen.parent.span_id == root.context.span_id
    assert gen.attributes[OUTPUT] == "Hello"
    assert gen.attributes["session.id"] == "s-2"
    assert json.loads(gen.attributes[USAGE]) == {"input": 5, "output": 2}


def test_traced_output_builder_sets_trace_output(spans):
    """An entry point that returns nothing (a DBOS workflow) still gets a trace output."""
    @tracing.traced("generate-lesson", content=tracing.AUTHORING,
                    input=lambda cid: {"content_id": cid},
                    output=lambda result, cid: {"content_id": cid, "sections": 4})
    def workflow(cid):
        return None

    assert workflow("c-1") is None
    by_name, _ = spans()
    assert json.loads(by_name["generate-lesson"].attributes[OUTPUT]) == {"content_id": "c-1", "sections": 4}


def test_traced_output_builder_failure_never_breaks_the_call(spans):
    def broken(result, *a):
        raise RuntimeError("db down")

    @tracing.traced("revise-lesson", content=tracing.AUTHORING, output=broken)
    def workflow():
        return "done"

    assert workflow() == "done"
    by_name, _ = spans()
    assert OUTPUT not in by_name["revise-lesson"].attributes


def test_trace_seed_fixes_the_trace_id(spans):
    """A run's trace id is derived from its run id, so the dashboard can link to it."""
    @tracing.traced("generate-lesson", content=tracing.AUTHORING, trace_seed=lambda run_id: run_id)
    def workflow(run_id):
        return None

    workflow("run-123")
    by_name, _ = spans()
    expected = tracing.trace_id_for("run-123")
    assert expected and format(by_name["generate-lesson"].context.trace_id, "032x") == expected


def test_trace_id_for_is_none_without_tracing(monkeypatch):
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_client_ready", True)
    assert tracing.trace_id_for("run-123") is None


class _ScoreAndDeleteClient:
    """Fake Langfuse client: records scores, pages observations, records deletions."""

    def __init__(self, pages, fail_delete=False):
        self.scores, self.deleted, self.page_calls, self.pages = [], [], [], pages
        self.fail_delete = fail_delete
        self.api = SimpleNamespace(
            observations=SimpleNamespace(get_many=self._get_many),
            trace=SimpleNamespace(delete_multiple=self._delete),
        )

    def create_trace_id(self, *, seed):
        return f"trace-{seed}"

    def create_score(self, **kwargs):
        self.scores.append(kwargs)

    def flush(self):
        pass

    def _get_many(self, **kwargs):
        self.page_calls.append(kwargs)
        data, cursor = self.pages[len(self.page_calls) - 1]
        return SimpleNamespace(data=[SimpleNamespace(trace_id=t) for t in data],
                               meta=SimpleNamespace(cursor=cursor))

    def _delete(self, *, trace_ids):
        if self.fail_delete:
            raise RuntimeError("langfuse down")
        self.deleted.append(list(trace_ids))


def _use_fake(monkeypatch, client):
    monkeypatch.setattr(tracing, "_client", client)
    monkeypatch.setattr(tracing, "_client_ready", True)


def test_score_trace_scores_the_seeded_trace(monkeypatch):
    client = _ScoreAndDeleteClient(pages=[])
    _use_fake(monkeypatch, client)
    tracing.score_trace("run-1", "lesson_review_overall", 7.5, comment="2 finding(s)")
    (score,) = client.scores
    assert score["trace_id"] == "trace-run-1" and score["value"] == 7.5
    assert score["name"] == "lesson_review_overall" and score["data_type"] == "NUMERIC"


def test_score_trace_is_a_no_op_without_tracing(monkeypatch):
    _use_fake(monkeypatch, None)
    tracing.score_trace("run-1", "lesson_review_overall", 7.5)  # must not raise


def test_delete_user_traces_pages_through_empty_pages_and_dedupes(monkeypatch):
    """A page can be empty while a cursor says more remain; children of one trace repeat it."""
    client = _ScoreAndDeleteClient(pages=[(["t1", "t1", "t2"], "c1"), ([], "c2"), (["t3"], None)])
    _use_fake(monkeypatch, client)
    assert tracing.delete_user_traces_now("user-9") == 3
    assert [c["cursor"] for c in client.page_calls] == [None, "c1", "c2"]
    assert all(c["user_id"] == "user-9" for c in client.page_calls)
    assert client.deleted == [["t1", "t2", "t3"]]


def test_delete_user_traces_batches_large_deletes(monkeypatch):
    ids = [f"t{i:03d}" for i in range(tracing.DELETE_BATCH_SIZE + 5)]
    client = _ScoreAndDeleteClient(pages=[(ids, None)])
    _use_fake(monkeypatch, client)
    assert tracing.delete_user_traces_now("u") == len(ids)
    assert [len(b) for b in client.deleted] == [tracing.DELETE_BATCH_SIZE, 5]


def test_delete_user_traces_never_raises(monkeypatch):
    _use_fake(monkeypatch, _ScoreAndDeleteClient(pages=[(["t1"], None)], fail_delete=True))
    assert tracing.delete_user_traces_now("u") == 0
    _use_fake(monkeypatch, None)
    assert tracing.delete_user_traces_now("u") == 0


def test_lesson_review_scores_go_to_the_run_trace(monkeypatch):
    from app.domains.curriculum.workflows import generation_workflow as wf

    sent = []
    monkeypatch.setattr(tracing, "score_trace", lambda seed, name, value, **k: sent.append((seed, name, value, k)))
    wf._send_review_scores("run-7", {"overall_score": 7.9, "accuracy_score": 8, "pedagogy_score": 7,
                                      "completeness_score": 8, "beginner_score": None,
                                      "finding_count": 3, "error_count": 1})
    assert [(s[0], s[1], s[2]) for s in sent] == [
        ("run-7", "lesson_review_overall", 7.9), ("run-7", "lesson_review_accuracy", 8),
        ("run-7", "lesson_review_pedagogy", 7), ("run-7", "lesson_review_completeness", 8)]
    assert sent[0][3]["comment"] == "3 finding(s), 1 error(s)"


def test_delete_without_permission_logs_how_to_fix(monkeypatch, caplog):
    client = _ScoreAndDeleteClient(pages=[(["t1"], None)])

    def denied(*, trace_ids):
        err = RuntimeError("Access denied")
        err.status_code = 403
        raise err

    client.api.trace.delete_multiple = denied
    _use_fake(monkeypatch, client)
    with caplog.at_level("ERROR", logger="Praxis924.Tracing"):
        assert tracing.delete_user_traces_now("u") == 0
    assert "traces:delete" in caplog.text and "Full access" in caplog.text
