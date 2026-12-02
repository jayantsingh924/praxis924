# Praxis924 — mock technical interview (stateless turns; no DB tables).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from fastapi import APIRouter, Depends
from app.api.deps import get_current_user
from app.domains.identity.models.user import User
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.schemas.content import InterviewTurnRequest, InterviewTurnResponse

router = APIRouter()

# Number of questions per interview session.
_TOTAL_QUESTIONS = 3


@router.post("/turn", response_model=InterviewTurnResponse)
def interview_turn(payload: InterviewTurnRequest, _: User = Depends(get_current_user)):
    """Drive a mock interview one turn at a time. The client holds the transcript
    and replays it each call (stateless). After `_TOTAL_QUESTIONS` answers, the
    interview is scored.

    `history` is the prior transcript: assistant = interviewer question,
    user = candidate answer.
    """
    history = [{"role": m.role, "content": m.content} for m in payload.history]
    answered = sum(1 for m in history if m["role"] == "user")

    if answered >= _TOTAL_QUESTIONS:
        result = llm_service.interview_evaluate(
            subject=payload.subject, level=payload.level, history=history,
        )
        return InterviewTurnResponse(
            done=True, qnum=_TOTAL_QUESTIONS, total=_TOTAL_QUESTIONS,
            score=result["score"], feedback=result["feedback"],
        )

    qnum = answered + 1
    question = llm_service.interview_question(
        subject=payload.subject, level=payload.level,
        history=history, qnum=qnum, total=_TOTAL_QUESTIONS,
    )
    return InterviewTurnResponse(done=False, qnum=qnum, total=_TOTAL_QUESTIONS, message=question)
