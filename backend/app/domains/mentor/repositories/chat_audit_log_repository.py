# Praxis924 — DB access for the Lucy chat audit log. Append-only by convention:
# no update method exists here — only `create` (and deletion via the GDPR
# data-rights flow, added in a later step).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from sqlalchemy.orm import Session

from app.domains.mentor.models.chat_audit_log import ChatAuditLog


class ChatAuditLogRepository:
    def create(
        self, db: Session, *, user_id: UUID, session_id: UUID, type: str, payload: dict | None = None,
    ) -> ChatAuditLog:
        entry = ChatAuditLog(user_id=user_id, session_id=session_id, type=type, payload=payload or {})
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    def export_for_user(self, db: Session, user_id: UUID) -> list:
        entries = db.query(ChatAuditLog).filter(ChatAuditLog.user_id == user_id).order_by(ChatAuditLog.created_at).all()
        return [
            {
                "id": str(e.id), "session_id": str(e.session_id), "type": e.type,
                "payload": e.payload, "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in entries
        ]

    def delete_for_user(self, db: Session, user_id: UUID) -> None:
        db.query(ChatAuditLog).filter(ChatAuditLog.user_id == user_id).delete(synchronize_session=False)
        db.commit()


chat_audit_log_repository = ChatAuditLogRepository()
