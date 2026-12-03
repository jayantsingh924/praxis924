# Praxis924 — data-access layer for the AI Teacher chat ("Lucy").
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session, selectinload
from app.domains.mentor.models.chat import ChatSession, ChatMessage


class ChatRepository:
    def create_session(
        self, db: Session, *, user_id: UUID, role: str,
        technology_id: Optional[UUID] = None, framework_id: Optional[UUID] = None,
        lesson_id: Optional[UUID] = None, style_hint: Optional[str] = None,
    ) -> ChatSession:
        session = ChatSession(
            user_id=user_id, role=role,
            technology_id=technology_id, framework_id=framework_id, lesson_id=lesson_id,
            style_hint=style_hint,
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def list_sessions_for_user(self, db: Session, user_id: UUID) -> List[ChatSession]:
        # selectinload: serializing ChatSessionOut.messages would otherwise lazy-load
        # each session's history one query at a time (N+1).
        return (
            db.query(ChatSession)
            .options(selectinload(ChatSession.messages))
            .filter(ChatSession.user_id == user_id)
            .all()
        )

    def get_session_for_user(self, db: Session, session_id: UUID, user_id: UUID) -> Optional[ChatSession]:
        return (
            db.query(ChatSession)
            .filter(ChatSession.id == session_id, ChatSession.user_id == user_id)
            .first()
        )

    def delete_session(self, db: Session, session: ChatSession) -> None:
        db.query(ChatMessage).filter(ChatMessage.session_id == session.id).delete(synchronize_session=False)
        db.delete(session)
        db.commit()

    def add_message(
        self, db: Session, *, session_id: UUID, sender: str, content: str, commit: bool = True,
        style_used: Optional[str] = None, grounding_source: Optional[str] = None,
        exercise_attempt_id: Optional[UUID] = None, references: Optional[list] = None,
    ) -> ChatMessage:
        message = ChatMessage(
            session_id=session_id, sender=sender, content=content,
            style_used=style_used, grounding_source=grounding_source,
            exercise_attempt_id=exercise_attempt_id,
            references=references or None,   # keep NULL rather than [] for "no citations"
        )
        db.add(message)
        if commit:
            db.commit()
            db.refresh(message)
        else:
            db.flush()
        return message

    def list_messages(
        self, db: Session, session_id: UUID, *, exclude_message_id: Optional[UUID] = None
    ) -> List[ChatMessage]:
        q = db.query(ChatMessage).filter(ChatMessage.session_id == session_id)
        if exclude_message_id is not None:
            q = q.filter(ChatMessage.id != exclude_message_id)
        return q.order_by(ChatMessage.created_at).all()

    def export_for_user(self, db: Session, user_id: UUID) -> dict:
        """Plain-dict dump of every ChatSession + ChatMessage owned by user_id,
        for the GDPR self-service data export."""
        sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
        session_ids = [s.id for s in sessions]
        messages = (
            db.query(ChatMessage).filter(ChatMessage.session_id.in_(session_ids)).order_by(ChatMessage.created_at).all()
            if session_ids else []
        )
        return {
            "chat_sessions": [_session_to_dict(s) for s in sessions],
            "chat_messages": [_message_to_dict(m) for m in messages],
        }

    def delete_for_user(self, db: Session, user_id: UUID) -> None:
        """Permanently delete every ChatSession (+ its ChatMessage rows) owned
        by user_id. Messages are bulk-deleted explicitly first — matching
        delete_session()'s existing pattern — rather than relying on the DB's
        ON DELETE CASCADE, since bulk .delete() doesn't trigger ORM cascades."""
        session_ids = [row[0] for row in db.query(ChatSession.id).filter(ChatSession.user_id == user_id).all()]
        if session_ids:
            db.query(ChatMessage).filter(ChatMessage.session_id.in_(session_ids)).delete(synchronize_session=False)
            db.query(ChatSession).filter(ChatSession.user_id == user_id).delete(synchronize_session=False)
        db.commit()


def _session_to_dict(s: ChatSession) -> dict:
    return {
        "id": str(s.id),
        "role": s.role,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "technology_id": str(s.technology_id) if s.technology_id else None,
        "framework_id": str(s.framework_id) if s.framework_id else None,
        "lesson_id": str(s.lesson_id) if s.lesson_id else None,
        "style_hint": s.style_hint,
    }


def _message_to_dict(m: ChatMessage) -> dict:
    return {
        "id": str(m.id),
        "session_id": str(m.session_id),
        "sender": m.sender,
        "content": m.content,
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "style_used": m.style_used,
        "grounding_source": m.grounding_source,
        "exercise_attempt_id": str(m.exercise_attempt_id) if m.exercise_attempt_id else None,
    }


chat_repository = ChatRepository()
