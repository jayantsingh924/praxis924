# Praxis924 - the basic tutoring policy for the open-source engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A deliberately simple Lucy: one friendly persona, no adaptive styles, no tools,
and a single LLM call per turn. It is enough to run the app and develop against.
The production tutoring policy is in the private engine package."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.prompt_safety import fence_untrusted
from app.engine.basic.prompts import (
    ERROR_CORRECTION_CORRECT,
    ERROR_CORRECTION_WRONG,
    LEARNER_ROLE,
    PERSONA,
)

def build_error_correction_instruction(context: str, is_correct: bool) -> str:
    """The basic engine's error-correction instruction. The production engine has its
    own teaching method; whichever is used, the attempt must stay inside the fence."""
    return (ERROR_CORRECTION_CORRECT if is_correct else ERROR_CORRECTION_WRONG) + fence_untrusted(context)


STYLES = {"tech_grad", "default", "topper_socratic", "motivator"}


class BasicTutor:
    name = "basic"

    def choose_style(self, db: Session, *, user, session, content: str) -> str:
        hint = getattr(session, "style_hint", None)
        return hint if hint in STYLES else "default"

    def persona_prompt(self, *, session, style: str) -> str:
        role = getattr(session, "role", None)
        return PERSONA + (LEARNER_ROLE.format(role=role) if role else "")

    def error_correction_instruction(self, context: str, is_correct: bool) -> str:
        return build_error_correction_instruction(context, is_correct)

    def build_tools(self, db: Session, user) -> list:
        return []

    def add_tool_instruction(self, messages: list, tools: list) -> list:
        return messages

    def run_turn(self, tools: list, messages: list) -> tuple:
        from app.integrations.ai.llm_runnable import llm_runnable

        # `feature` names the Langfuse generation; same name as the private engine's.
        return llm_runnable.invoke(messages, feature="generate-lucy-reply").content, []

    def stream_turn(self, tools: list, messages: list):
        from app.integrations.ai.llm_service import llm_service

        return llm_service.stream_chat(messages, feature="generate-lucy-reply")
