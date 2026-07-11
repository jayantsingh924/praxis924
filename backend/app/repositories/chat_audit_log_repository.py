# Praxis924 — DB access for the Lucy chat audit log. Append-only by convention:
# no update method exists here — only `create` (and deletion via the GDPR
# data-rights flow, added in a later step).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID
from sqlalchemy.orm import Session

from app.models.chat_audit_log import ChatAuditLog


class ChatAuditLogRepository:
    def create(
        self, db: Session, *, user_id: UUID, session_id: UUID, type: str, payload: dict | None = None,
    ) -> ChatAuditLog:
        entry = ChatAuditLog(user_id=user_id, session_id=session_id, type=type, payload=payload or {})
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry


chat_audit_log_repository = ChatAuditLogRepository()
