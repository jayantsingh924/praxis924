# Praxis924 — LangChain-powered lesson tutor chain.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Replaces the manual llm_service.stream_chat / build_chat_messages calls in the
# tutor endpoints with a clean LCEL chain:
#   system_prompt | history | user_query  →  LLM  →  StrOutputParser  →  str chunks

import json
import logging
from typing import AsyncGenerator

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser

from app.core.lc_setup import get_lc_llm

logger = logging.getLogger("Praxis924.TutorChain")

# Reuse the same char cap as the rest of the app.
_TUTOR_MAX_CONTEXT_CHARS = 3000


def _lesson_context(item) -> str:
    """Concatenate section content (capped) for grounding — same logic as content.py."""
    parts = [s.content.strip() for s in sorted(item.sections, key=lambda s: s.order_index) if s.content]
    return "\n\n".join(parts)[:_TUTOR_MAX_CONTEXT_CHARS]


def _build_chain():
    """Build and return the LCEL tutor chain (called once, reused across requests)."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "{system_prompt}"),
        MessagesPlaceholder(variable_name="history"),  # prior turns
        ("human", "{query}"),
    ])
    return prompt | get_lc_llm() | StrOutputParser()


# Module-level chain — built on first request, shared across all requests.
_chain = None


def _get_chain():
    global _chain
    if _chain is None:
        _chain = _build_chain()
    return _chain


def _convert_history(history) -> list:
    """Convert TutorMessage list → LangChain Human/AIMessage objects."""
    messages = []
    for m in history:
        if m.role == "user":
            messages.append(HumanMessage(content=m.content))
        else:
            messages.append(AIMessage(content=m.content))
    return messages


def _build_system_prompt(item) -> str:
    context = _lesson_context(item)
    return (
        f'You are an AI tutor helping a learner understand the lesson "{item.title}"'
        f'{f" ({item.topic})" if item.topic else ""}. '
        "Answer using the lesson material below. If the question is outside its scope, say so "
        "briefly and guide the learner back to the lesson. Be concise and clear, and use Markdown "
        "with fenced code blocks where helpful.\n\n"
        f"--- LESSON MATERIAL ---\n{context or '(no lesson content available)'}\n--- END ---"
    )


async def stream_tutor_sse(item, query: str, history) -> AsyncGenerator[str, None]:
    """
    Async SSE generator for the tutor stream endpoint.

    Yields Server-Sent Event strings:  data: {"t": "<chunk>"}\n\n
    Ends with:                          data: [DONE]\n\n

    Usage in FastAPI:
        return StreamingResponse(stream_tutor_sse(item, payload.query, payload.history),
                                 media_type="text/event-stream")
    """
    chain = _get_chain()
    inputs = {
        "system_prompt": _build_system_prompt(item),
        "history": _convert_history(history),
        "query": query,
    }
    try:
        async for chunk in chain.astream(inputs):
            if chunk:
                yield f"data: {json.dumps({'t': chunk})}\n\n"
    except Exception as exc:
        logger.error("TutorChain stream error: %s", exc)
        yield f"data: {json.dumps({'t': '[Error: could not reach AI — please try again]'})}\n\n"
    finally:
        yield "data: [DONE]\n\n"


async def call_tutor(item, query: str, history) -> str:
    """
    Non-streaming tutor call — returns the full answer as a string.

    Used by the sync POST /tutor endpoint (non-stream variant).
    """
    chain = _get_chain()
    inputs = {
        "system_prompt": _build_system_prompt(item),
        "history": _convert_history(history),
        "query": query,
    }
    return await chain.ainvoke(inputs)
