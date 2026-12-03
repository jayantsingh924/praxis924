# Praxis924 — Lucy's turn as a LangGraph graph.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Shape:  call_model ──(tool requested & budget left)──> run_tool ──┐
#              │                                                    │
#              └──(plain answer / budget spent)──> END        <─────┘
#
# The cycle is the whole reason LangGraph is here (design.md Decision 1): call a
# tool, observe the result, decide again. Everything else Lucy does is a straight
# line and gains nothing from a graph.
#
# NO CHECKPOINTER, deliberately (Decision 3). Conversation state stays in
# Postgres, read at turn start. A checkpointer would add a FOURTH store of
# learner conversation content, silently outside export_lucy_data /
# delete_lucy_data — a GDPR regression dressed up as a feature. The graph is
# request-scoped and forgets everything when the turn ends.
#
# All LLM access goes through LLMServiceRunnable so failover, the response cache,
# provider cooldowns and the no-key placeholder keep applying. Native LangChain
# provider classes are banned here (test_llm_runnable.py enforces it).

import json
import logging
import re

from langgraph.graph import END, START, StateGraph
from typing_extensions import Annotated, TypedDict

from app.core.config import settings
from app.prompts.chat_templates import TOOL_MARKER, build_tool_instruction, fence_untrusted
from app.integrations.ai.llm_runnable import LLMServiceRunnable, LLMUnavailable

logger = logging.getLogger("Praxis924.LucyGraph")

# The marker sits at the very start of a tool request, so this is all we ever
# need to buffer before deciding whether a streamed reply is text or a tool call.
_MARKER_PEEK = len(TOOL_MARKER)

_TOOL_RE = re.compile(re.escape(TOOL_MARKER) + r"\s*(\{.*\})", re.DOTALL)


def parse_tool_request(text: str):
    """(name, args) if `text` is a tool request, else None.

    Malformed JSON returns None on purpose: the reply then falls through and is
    shown to the learner as an ordinary answer. Degrading to "no tool used"
    beats erroring a turn because a model mangled a brace.
    """
    if not text or TOOL_MARKER not in text:
        return None
    m = _TOOL_RE.search(text)
    if not m:
        return None
    try:
        payload = json.loads(m.group(1))
        name = str(payload["tool"])
        args = payload.get("args") or {}
        return (name, args if isinstance(args, dict) else {})
    except (ValueError, KeyError, TypeError):
        logger.info("Lucy emitted an unparseable tool request; treating it as prose.")
        return None


def _budget() -> int:
    return max(1, settings.LUCY_MAX_LLM_CALLS_PER_TURN)


def _run_tool(tools, name: str, args: dict) -> str:
    """Execute one tool by name. Never raises: a broken tool must degrade the
    answer, not fail the turn.

    The result is FENCED before it goes back into the conversation. `recent_mistakes`
    replays the learner's own past answers — attacker-controlled text, exactly the
    class the system-prompt fencing already guards. A tool result is the same
    input wearing a different hat.
    """
    tool = next((t for t in tools if t.name == name), None)
    if tool is None:
        return f"(no such tool: {name})"
    try:
        raw = json.dumps(tool.invoke(args), default=str)[:2000]
    except Exception as exc:
        logger.warning("Lucy tool %s failed: %s", name, exc)
        return f"(tool {name} failed)"
    return fence_untrusted(raw)


class TurnState(TypedDict, total=False):
    messages: list          # provider-shaped [{role, content}]
    reply: str
    llm_calls: int
    tools_used: Annotated[list, lambda a, b: (a or []) + (b or [])]
    budget_exhausted: bool


def build_graph(tools, runnable: LLMServiceRunnable):
    """Compile Lucy's turn graph for one request's tools."""

    def call_model(state: TurnState) -> dict:
        out = runnable.invoke(state["messages"])
        return {"reply": out.content, "llm_calls": state.get("llm_calls", 0) + 1}

    def run_tool(state: TurnState) -> dict:
        parsed = parse_tool_request(state["reply"])
        if not parsed:                       # unreachable via the edge; defensive
            return {}
        name, args = parsed
        result = _run_tool(tools, name, args)
        # Feed the result back as conversation so the next call can use it. The
        # learner never sees these turns.
        return {
            "messages": state["messages"] + [
                {"role": "assistant", "content": state["reply"]},
                {"role": "user", "content": f"Tool result for {name}:\n{result}"},
            ],
            "tools_used": [name],
        }

    def route(state: TurnState) -> str:
        if not parse_tool_request(state.get("reply", "")):
            return END
        if state.get("llm_calls", 0) >= _budget():
            # Hard stop. Without it one tool-happy turn can burn a free tier's
            # whole minute quota and take chat down for everyone, not just this
            # learner.
            logger.warning("Lucy turn hit its LLM call budget (%s); stopping the loop.", _budget())
            return END
        return "run_tool"

    g = StateGraph(TurnState)
    g.add_node("call_model", call_model)
    g.add_node("run_tool", run_tool)
    g.add_edge(START, "call_model")
    g.add_conditional_edges("call_model", route, {"run_tool": "run_tool", END: END})
    g.add_edge("run_tool", "call_model")
    return g.compile()


def run_turn(tools, messages: list, runnable: LLMServiceRunnable = None) -> tuple:
    """Blocking turn. Returns (reply_text, tools_used).

    A reply that is still a tool request when the budget runs out is not shown to
    the learner — that would leak the marker. The best available answer is a
    plain apology-free retry of the last real text, so we ask once more without
    the tool affordance.
    """
    runnable = runnable or LLMServiceRunnable()
    graph = build_graph(tools, runnable)
    state = graph.invoke({"messages": messages, "llm_calls": 0})
    reply = state.get("reply", "")
    if parse_tool_request(reply):
        reply = _forced_answer(runnable, state["messages"])
    return reply, state.get("tools_used", [])


_UNANSWERED_FALLBACK = "I couldn't quite pull that together — could you rephrase the question?"


def _forced_answer(runnable: LLMServiceRunnable, messages: list) -> str:
    """Budget spent while Lucy still wanted a tool: get her to answer with what
    she already has, rather than showing the learner a raw marker."""
    try:
        out = runnable.invoke(messages + [{
            "role": "user",
            "content": "Answer now using what you already know. Do not request any tool.",
        }])
        text = out.content
    except LLMUnavailable:
        return _UNANSWERED_FALLBACK
    # The model can ignore that instruction and ask for a tool AGAIN. This is the
    # last line before the learner: never let the marker through, whatever it says.
    if parse_tool_request(text):
        logger.warning("Lucy still requested a tool after being told not to; returning a fallback.")
        return _UNANSWERED_FALLBACK
    return text


def stream_turn(tools, messages: list, runnable: LLMServiceRunnable = None):
    """Streaming turn: yields reply text chunks.

    Tool calls and streaming conflict — a tool request arrives as text, and we
    must not show it. Since the marker is always at the START, buffering just
    `_MARKER_PEEK` characters is enough to tell a tool request from prose. That
    buffer is a few characters, so real streaming is preserved for the (common)
    no-tool case.
    """
    runnable = runnable or LLMServiceRunnable()
    convo = list(messages)
    calls = 0

    while True:
        calls += 1
        head, decided, is_tool = "", False, False
        collected = []

        for chunk in runnable.stream(convo):
            text = chunk.content
            collected.append(text)
            if not decided:
                head += text
                if len(head) < _MARKER_PEEK:
                    continue          # not enough yet to tell
                decided = True
                is_tool = head.lstrip().startswith(TOOL_MARKER)
                if not is_tool:
                    yield head        # flush the peek — prose after all
                continue
            if not is_tool:
                yield text

        full = "".join(collected)
        if not decided:
            # Reply shorter than the marker: it can't be a tool request.
            if full:
                yield full
            return
        if not is_tool:
            return

        parsed = parse_tool_request(full)
        if not parsed or calls >= _budget():
            if not parsed:
                yield full            # malformed — it's just prose
                return
            logger.warning("Lucy stream hit its LLM call budget (%s); answering now.", _budget())
            yield _forced_answer(runnable, convo)
            return

        name, args = parsed
        result = _run_tool(tools, name, args)
        convo = convo + [
            {"role": "assistant", "content": full},
            {"role": "user", "content": f"Tool result for {name}:\n{result}"},
        ]


def append_tool_instruction(messages: list, tools) -> list:
    """Add the tool affordance to the system prompt (messages[0])."""
    if not messages or not tools:
        return messages
    out = list(messages)
    if out[0].get("role") == "system":
        out[0] = {**out[0], "content": out[0]["content"] + "\n\n" + build_tool_instruction(tools)}
    return out
