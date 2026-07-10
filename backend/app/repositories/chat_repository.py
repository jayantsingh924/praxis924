# Praxis924 — data-access layer for the AI Teacher chat ("Lucy").
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session, selectinload
from app.models.chat import ChatSession, ChatMessage


class ChatRepository:
    def create_session(
        self, db: Session, *, user_id: UUID, role: str,
        technology_id: Optional[UUID] = None, framework_id: Optional[UUID] = None,
        lesson_id: Optional[UUID] = None,
    ) -> ChatSession:
        session = ChatSession(
            user_id=user_id, role=role,
            technology_id=technology_id, framework_id=framework_id, lesson_id=lesson_id,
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
        exercise_attempt_id: Optional[UUID] = None,
    ) -> ChatMessage:
        message = ChatMessage(
            session_id=session_id, sender=sender, content=content,
            style_used=style_used, grounding_source=grounding_source,
            exercise_attempt_id=exercise_attempt_id,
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


chat_repository = ChatRepository()
