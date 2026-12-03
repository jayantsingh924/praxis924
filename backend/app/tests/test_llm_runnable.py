# Praxis924 — the LLMService Runnable adapter and the guard that keeps it the
# only LangChain -> LLM path.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The failover test here is the point of the whole file. core/lc_setup.py (deleted
# in phase 0) bound ONE provider at build time and silently lost LLMService's
# per-call failover — the regression that made the LangChain tutor a liability.
# It was never caught because nothing tested for it. Now it is caught by test,
# not by review.

import ast
import pathlib

import pytest
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage

from app.integrations.ai import llm_runnable as mod
from app.integrations.ai.llm_runnable import LLMServiceRunnable, LLMUnavailable, to_provider_messages
from app.integrations.ai.llm_service import llm_service

BACKEND = pathlib.Path(__file__).resolve().parents[2]

# The classes that bind one provider at build time. Importing any of these
# outside llm_service.py reintroduces the tutor_chain regression.
BANNED = {"ChatGroq", "ChatGoogleGenerativeAI", "HuggingFaceEndpoint", "ChatHuggingFace"}
BANNED_MODULES = {"langchain_groq", "langchain_google_genai", "langchain_huggingface"}


# ---------------------------- the import guard ----------------------------
def _imports_of(path: pathlib.Path) -> set:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module)
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
    return names


def test_no_module_imports_a_native_langchain_provider_class():
    """Graph/chain code must reach the LLM ONLY via LLMServiceRunnable, so that
    failover, the response cache, provider cooldowns, Groq's User-Agent and the
    no-key placeholder all keep applying. Native provider classes bypass every
    one of them."""
    offenders = []
    for path in (BACKEND / "app").rglob("*.py"):
        if path.name == "llm_service.py":
            continue  # the one module allowed to talk to providers directly
        if path.name == pathlib.Path(__file__).name:
            continue  # this file names them as strings, deliberately
        found = _imports_of(path)
        hits = (found & BANNED) | (found & BANNED_MODULES)
        if hits:
            offenders.append(f"{path.relative_to(BACKEND)}: {sorted(hits)}")
    assert not offenders, (
        "Native LangChain provider classes bind ONE provider at build time and lose "
        "LLMService's per-call failover — the exact regression that killed "
        "services/tutor_chain.py. Use app.integrations.ai.llm_runnable instead.\n  "
        + "\n  ".join(offenders)
    )


def test_google_genai_sdk_is_confined_to_the_shared_llm_service():
    """Direct provider SDK access must stay behind the shared LLMService."""
    offenders = []
    approved = BACKEND / "app" / "integrations" / "ai" / "llm_service.py"
    for path in (BACKEND / "app").rglob("*.py"):
        if path == approved:
            continue
        imported = _imports_of(path)
        if any(name == "google.genai" or name.startswith("google.genai.") for name in imported):
            offenders.append(str(path.relative_to(BACKEND)))
    assert not offenders, (
        "Google GenAI SDK imports must stay inside app.integrations.ai.llm_service.\n  "
        + "\n  ".join(offenders)
    )


def test_the_guard_would_actually_catch_an_offender(tmp_path):
    """A guard nobody has seen fail is not a guard."""
    bad = tmp_path / "bad.py"
    bad.write_text("from langchain_groq import ChatGroq\n", encoding="utf-8")
    found = _imports_of(bad)
    assert (found & BANNED) or (found & BANNED_MODULES)


# ---------------------------- FAILOVER ----------------------------
def test_adapter_fails_over_when_the_primary_provider_returns_nothing(monkeypatch):
    """THE test. Primary yields nothing; a later provider answers; the caller
    never sees an error. lc_setup._build_llm() could not do this by construction."""
    calls = []
    monkeypatch.setattr(llm_service, "groq_key", "x")
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_get_cached", lambda k: None)
    monkeypatch.setattr(llm_service, "_set_cached", lambda k, v: None)
    monkeypatch.setattr(llm_service, "_in_cooldown", lambda name: False)

    def _groq(messages, **kw):
        calls.append("groq")
        return None                      # primary is quota-exhausted

    def _nvidia(messages, **kw):
        calls.append("nvidia")
        return "answered by the next provider"

    monkeypatch.setattr(llm_service, "_query_groq", _groq)
    monkeypatch.setattr(llm_service, "_query_nvidia", _nvidia)
    monkeypatch.setattr(llm_service, "_query_gemini", lambda m, **kw: None)
    monkeypatch.setattr(llm_service, "_query_huggingface", lambda m, **kw: None)

    reply = LLMServiceRunnable().invoke([HumanMessage(content="hi")])
    assert reply.content == "answered by the next provider"
    assert calls == ["groq", "nvidia"]   # it really did walk the chain


def test_adapter_uses_the_response_cache(monkeypatch):
    """A cache hit must skip the providers entirely — native LangChain models
    know nothing about this cache."""
    monkeypatch.setattr(llm_service, "groq_key", "x")
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_get_cached", lambda k: "from cache")

    def _boom(*a, **kw):
        raise AssertionError("a cache hit must not call a provider")

    monkeypatch.setattr(llm_service, "_query_groq", _boom)
    assert LLMServiceRunnable().invoke("hi").content == "from cache"


def test_whole_chain_empty_raises_rather_than_returning_an_empty_reply(monkeypatch):
    monkeypatch.setattr(llm_service, "groq_key", "x")
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_get_cached", lambda k: None)
    monkeypatch.setattr(llm_service, "_in_cooldown", lambda name: False)
    for q in ("_query_groq", "_query_nvidia", "_query_gemini", "_query_huggingface"):
        monkeypatch.setattr(llm_service, q, lambda m, **kw: None)
    with pytest.raises(LLMUnavailable):
        LLMServiceRunnable().invoke("hi")


def test_no_provider_configured_yields_the_deterministic_placeholder(monkeypatch):
    """LLMService's contract with no keys is dev/CI placeholder content, not an
    error — the adapter must not turn that into an exception."""
    # Zero EVERY provider key (incl. the paid ones) so the test is independent of whatever
    # is in the local .env — otherwise a real OPENAI_API_KEY makes the service "available"
    # and the placeholder path is never taken.
    for k in ("openai_key", "or_key", "nvidia_key", "groq_key", "gemini_key", "hf_token"):
        monkeypatch.setattr(llm_service, k, "")
    monkeypatch.setattr(llm_service, "provider", None)
    out = LLMServiceRunnable().invoke([HumanMessage(content="explain decorators")])
    assert isinstance(out, AIMessage)
    assert "explain decorators" in out.content


# ---------------------------- message conversion ----------------------------
def test_converts_langchain_messages_to_provider_roles():
    got = to_provider_messages([
        SystemMessage(content="you are Lucy"),
        HumanMessage(content="hi"),
        AIMessage(content="hello"),
    ])
    assert got == [
        {"role": "system", "content": "you are Lucy"},
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},   # "ai" -> "assistant", not "ai"
    ]


def test_converts_a_bare_string():
    assert to_provider_messages("hi") == [{"role": "user", "content": "hi"}]


def test_passes_through_provider_shaped_dicts():
    got = to_provider_messages([{"role": "system", "content": "s"}])
    assert got == [{"role": "system", "content": "s"}]


# ---------------------------- streaming ----------------------------
def test_stream_yields_message_chunks(monkeypatch):
    monkeypatch.setattr(llm_service, "stream_chat", lambda m, **kw: iter(["a", "b", "c"]))
    chunks = list(LLMServiceRunnable().stream([HumanMessage(content="hi")]))
    assert all(isinstance(c, AIMessageChunk) for c in chunks)
    assert "".join(c.content for c in chunks) == "abc"


def test_stream_drops_empty_chunks(monkeypatch):
    monkeypatch.setattr(llm_service, "stream_chat", lambda m, **kw: iter(["a", "", "b"]))
    assert len(list(LLMServiceRunnable().stream("hi"))) == 2


def test_bind_overrides_call_settings():
    r = LLMServiceRunnable().bind(temperature=0.1, max_tokens=64)
    assert (r.temperature, r.max_tokens) == (0.1, 64)
