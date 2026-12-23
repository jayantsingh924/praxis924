# Praxis924 — LangChain Runnable adapter over LLMService.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THE ONLY sanctioned way for LangChain/LangGraph code to reach an LLM in this
# codebase. Graph nodes bind to this; they must never import ChatGroq,
# ChatGoogleGenerativeAI or HuggingFaceEndpoint — `test_llm_runnable.py` fails
# the build (AST check) if they do.
#
# Why this exists at all:
#   The previous LangChain integration (core/lc_setup.py, deleted in phase 0)
#   picked ONE provider at build time —
#       if settings.GROQ_API_KEY: return ChatGroq(...)
#   — which silently threw away everything LLMService does per CALL:
#     * failover down the Groq -> NVIDIA -> Gemini -> HF chain when a provider
#       returns nothing (a quota-exhausted primary no longer takes chat down),
#     * the provider cooldown list (skip a provider that just hit a daily quota),
#     * the Redis response cache (keyed on sha256 of the messages),
#     * Groq's mandatory User-Agent header (Cloudflare 403s without it),
#     * the deterministic no-key placeholder used in dev and CI.
#   That regression is why the LangChain tutor became a liability and was
#   eventually deleted. Wrapping — rather than re-implementing with
#   `with_fallbacks()` over native models — keeps ONE source of truth for all of
#   it, inside LLMService.

from typing import Any, Iterator, List, Optional

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.runnables import Runnable, RunnableConfig

from app.integrations.ai.llm_service import llm_service


class LLMUnavailable(RuntimeError):
    """Every provider in the chain produced nothing. Distinct from "no provider
    configured", which yields the deterministic placeholder instead."""


# LangChain role name -> the {"role": ...} value LLMService's providers expect.
_ROLE_BY_TYPE = {"system": "system", "human": "user", "ai": "assistant"}


def to_provider_messages(value: Any) -> List[dict]:
    """Normalise whatever LangChain hands a model (a string, a PromptValue, one
    message, or a list of messages) into LLMService's OpenAI-style dict list.

    Kept public and pure so the conversion is testable on its own — it is the
    only place the two message vocabularies meet.
    """
    if isinstance(value, str):
        return [{"role": "user", "content": value}]
    if isinstance(value, BaseMessage):
        value = [value]
    if hasattr(value, "to_messages"):  # a PromptValue
        value = value.to_messages()

    out: List[dict] = []
    for m in value:
        if isinstance(m, BaseMessage):
            role = _ROLE_BY_TYPE.get(m.type, "user")
            out.append({"role": role, "content": m.content})
        elif isinstance(m, dict):
            # Already provider-shaped, or a LangChain-style {"role"/"type", ...}.
            role = m.get("role") or _ROLE_BY_TYPE.get(m.get("type", ""), "user")
            out.append({"role": role, "content": m.get("content", "")})
        else:
            out.append({"role": "user", "content": str(m)})
    return out


class LLMServiceRunnable(Runnable[Any, BaseMessage]):
    """A Runnable that delegates to LLMService, preserving its failover, cache,
    cooldown and transport behaviour. Returns an AIMessage so it drops into
    LangChain/LangGraph wherever a chat model would go.
    """

    def __init__(self, *, temperature: float = 0.7, max_tokens: int = 2048, feature: str = "chat"):
        self.temperature = temperature
        self.max_tokens = max_tokens
        # The Langfuse generation name for calls made through this runnable.
        self.feature = feature

    def bind(self, **kwargs: Any) -> "LLMServiceRunnable":
        """Return a copy with overridden call settings (LangChain's convention)."""
        return LLMServiceRunnable(
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            feature=kwargs.get("feature", self.feature),
        )

    def invoke(
        self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any
    ) -> BaseMessage:
        messages = to_provider_messages(input)
        # Placeholder path: with no provider configured at all, LLMService's
        # contract is deterministic dev/CI content, not an error.
        if not llm_service.available:
            last_user = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
            )
            return AIMessage(content=f"Simulated AI response. You said: '{last_user}'")

        out = llm_service._chat(
            messages,
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            feature=kwargs.get("feature", self.feature),
        )
        if not out:
            # Providers ARE configured but the whole chain produced nothing —
            # surface it rather than passing an empty reply down the graph.
            raise LLMUnavailable("Every configured LLM provider returned nothing.")
        return AIMessage(content=out)

    def stream(
        self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any
    ) -> Iterator[BaseMessage]:
        messages = to_provider_messages(input)
        for chunk in llm_service.stream_chat(
            messages,
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            feature=kwargs.get("feature", self.feature),
        ):
            if chunk:
                yield AIMessageChunk(content=chunk)


# Module-level default, mirroring the llm_service singleton it wraps.
llm_runnable = LLMServiceRunnable()
