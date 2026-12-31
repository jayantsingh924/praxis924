# Praxis924 — the AI allowance at the API edge: a refusal becomes a coded 429 or 503.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from uuid import UUID

from fastapi import HTTPException, status

from app.core.exceptions import ServiceUnavailableError
from app.domains.mentor.services import lucy_usage

_MESSAGES = {
    lucy_usage.RATE_ERROR_CODE: "You're sending messages too quickly. Please wait a moment and try again.",
    lucy_usage.LIMIT_ERROR_CODE: "You've reached your daily Lucy limit. It resets tomorrow.",
}


def reserve_turn(user_id: UUID, *, fail_open: bool) -> lucy_usage.Reservation:
    """Reserve one turn BEFORE any LLM call, so a refusal costs nothing. The caller must
    commit or release what it gets."""
    try:
        return lucy_usage.reserve(user_id, fail_open=fail_open)
    except lucy_usage.LimitReached as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": exc.code, "message": _MESSAGES[exc.code], "limit": exc.limit},
        )
    except lucy_usage.UsageUnavailable:
        raise ServiceUnavailableError("Couldn't explain this right now. Please try again in a moment.")
