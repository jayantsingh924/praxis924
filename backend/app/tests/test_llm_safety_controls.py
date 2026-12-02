# Praxis924 — unit tests for the LLM safety controls (paid-provider lock, kill switch).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The paid-provider lock is a blast-radius guard: in production, an accidental OpenAI/
# OpenRouter key must NEVER be used unless explicitly allowed. These pin exactly that.

import importlib

import pytest

from app.core.config import settings
from app.integrations.ai.llm_service import LLMService


def _svc(monkeypatch, *, env, allow_paid, disable=False, **keys):
    """Build a fresh LLMService with a controlled settings snapshot."""
    monkeypatch.setattr(settings, "ENV", env, raising=False)
    monkeypatch.setattr(settings, "ALLOW_PAID_PROVIDERS", allow_paid, raising=False)
    monkeypatch.setattr(settings, "DISABLE_LLM", disable, raising=False)
    for k, v in {
        "OPENAI_API_KEY": "", "OR_API_KEY": "", "GROQ_API_KEY": "",
        "NVIDIA_API_KEY": "", "GEMINI_API_KEY": "", "HF_TOKEN": "",
    }.items():
        monkeypatch.setattr(settings, k, keys.get(k, v), raising=False)
    return LLMService()


def test_paid_provider_blocked_in_production(monkeypatch):
    # Production + OpenAI key present + not allowed -> OpenAI must NOT be primary.
    svc = _svc(monkeypatch, env="production", allow_paid=False,
               OPENAI_API_KEY="sk-should-be-ignored", GROQ_API_KEY="gsk_real")
    assert svc._paid_ok is False
    assert svc.provider == "groq"  # fell through to the first allowed (free) provider


def test_paid_provider_allowed_when_flag_set(monkeypatch):
    svc = _svc(monkeypatch, env="production", allow_paid=True,
               OPENAI_API_KEY="sk-allowed", GROQ_API_KEY="gsk_real")
    assert svc._paid_ok is True
    assert svc.provider == "openai"


def test_paid_provider_works_in_development(monkeypatch):
    # Dev is unaffected by the lock — local bulk generation via OpenAI keeps working.
    svc = _svc(monkeypatch, env="development", allow_paid=False,
               OPENAI_API_KEY="sk-dev", GROQ_API_KEY="gsk_real")
    assert svc._paid_ok is True
    assert svc.provider == "openai"


def test_paid_only_prod_setup_is_unavailable(monkeypatch):
    # Only a paid key, in prod, blocked -> the service reports unavailable (no silent spend).
    svc = _svc(monkeypatch, env="production", allow_paid=False, OPENAI_API_KEY="sk-only")
    assert svc.available is False


def test_free_provider_unaffected_by_lock(monkeypatch):
    svc = _svc(monkeypatch, env="production", allow_paid=False, GROQ_API_KEY="gsk_real")
    assert svc.available is True and svc.provider == "groq"


def test_kill_switch_makes_service_unavailable(monkeypatch):
    svc = _svc(monkeypatch, env="production", allow_paid=True, DISABLE_LLM=True,
               GROQ_API_KEY="gsk_real")
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    assert svc.available is False
