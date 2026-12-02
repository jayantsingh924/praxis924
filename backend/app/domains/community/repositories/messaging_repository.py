# Praxis924 — DB access for direct messaging (conversations, participants, messages).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.domains.community.models.messaging import Conversation, ConversationParticipant, Message


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MessagingRepository:
    # --- Conversations ---

    def get_conversation(self, db: Session, conversation_id: UUID) -> Conversation | None:
        return db.query(Conversation).filter(Conversation.id == conversation_id).first()

    def find_direct_conversation(self, db: Session, user_a: UUID, user_b: UUID) -> Conversation | None:
        """Return the existing 1-on-1 conversation between exactly these two users,
        or None. Used to dedupe — starting a DM you already have returns the old one."""
        in_a = db.query(ConversationParticipant.conversation_id).filter(ConversationParticipant.user_id == user_a)
        in_b = db.query(ConversationParticipant.conversation_id).filter(ConversationParticipant.user_id == user_b)
        candidates = (
            db.query(Conversation)
            .filter(
                Conversation.is_group.is_(False),
                Conversation.id.in_(in_a),
                Conversation.id.in_(in_b),
            )
            .all()
        )
        for c in candidates:
            if len(c.participants) == 2:
                return c
        return None

    def create_conversation(
        self, db: Session, *, is_group: bool, title: str | None, created_by: UUID,
        participants: list[tuple[UUID, str]], commit: bool = True,
    ) -> Conversation:
        """participants: list of (user_id, role). Creates the conversation + rows."""
        conversation = Conversation(is_group=is_group, title=title, created_by=created_by)
        db.add(conversation)
        db.flush()  # assign conversation.id
        for user_id, role in participants:
            db.add(ConversationParticipant(conversation_id=conversation.id, user_id=user_id, role=role))
        if commit:
            db.commit()
            db.refresh(conversation)
        return conversation

    def add_participant(self, db: Session, *, conversation_id: UUID, user_id: UUID, role: str = "member") -> None:
        if self.get_participant(db, conversation_id, user_id):
            return
        db.add(ConversationParticipant(conversation_id=conversation_id, user_id=user_id, role=role))
        db.commit()

    def list_conversations_for_user(self, db: Session, user_id: UUID) -> list[Conversation]:
        """Conversations the user participates in, most-recently-active first."""
        return (
            db.query(Conversation)
            .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
            .filter(ConversationParticipant.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .all()
        )

    # --- Participants ---

    def get_participant(self, db: Session, conversation_id: UUID, user_id: UUID) -> ConversationParticipant | None:
        return (
            db.query(ConversationParticipant)
            .filter(
                ConversationParticipant.conversation_id == conversation_id,
                ConversationParticipant.user_id == user_id,
            )
            .first()
        )

    def is_participant(self, db: Session, conversation_id: UUID, user_id: UUID) -> bool:
        return self.get_participant(db, conversation_id, user_id) is not None

    def participant_user_ids(self, db: Session, conversation_id: UUID) -> list[UUID]:
        rows = (
            db.query(ConversationParticipant.user_id)
            .filter(ConversationParticipant.conversation_id == conversation_id)
            .all()
        )
        return [r[0] for r in rows]

    # --- Messages ---

    def add_message(self, db: Session, *, conversation_id: UUID, sender_id: UUID, content: str) -> Message:
        message = Message(conversation_id=conversation_id, sender_id=sender_id, content=content)
        db.add(message)
        # Bump the conversation's activity time so it sorts to the top of the list.
        conversation = self.get_conversation(db, conversation_id)
        if conversation is not None:
            conversation.updated_at = _utcnow()
        db.commit()
        db.refresh(message)
        return message

    def list_messages(
        self, db: Session, conversation_id: UUID, *, before: datetime | None = None, limit: int = 50,
    ) -> list[Message]:
        """Return up to `limit` messages oldest→newest. `before` is a cursor —
        pass the oldest message's created_at to load the previous page."""
        q = db.query(Message).filter(Message.conversation_id == conversation_id)
        if before is not None:
            q = q.filter(Message.created_at < before)
        rows = q.order_by(Message.created_at.desc()).limit(max(1, min(limit, 100))).all()
        return list(reversed(rows))

    def last_message(self, db: Session, conversation_id: UUID) -> Message | None:
        return (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .first()
        )

    # --- Read state / unread ---

    def mark_read(self, db: Session, *, conversation_id: UUID, user_id: UUID, at: datetime | None = None) -> None:
        participant = self.get_participant(db, conversation_id, user_id)
        if participant is None:
            return
        participant.last_read_at = at or _utcnow()
        db.commit()

    def unread_count(self, db: Session, conversation_id: UUID, user_id: UUID) -> int:
        """Messages from OTHERS in this conversation newer than the user's last-read
        marker (all such messages if they've never read it)."""
        participant = self.get_participant(db, conversation_id, user_id)
        if participant is None:
            return 0
        q = db.query(func.count(Message.id)).filter(
            Message.conversation_id == conversation_id,
            # `!=` drops NULL-sender rows in SQL; a deleted sender is still "not me".
            or_(Message.sender_id != user_id, Message.sender_id.is_(None)),
        )
        if participant.last_read_at is not None:
            q = q.filter(Message.created_at > participant.last_read_at)
        return q.scalar() or 0

    def aggregate_unread(self, db: Session, user_id: UUID) -> int:
        """Total unread across all the user's conversations — powers the nav badge.
        Single query (no per-conversation N+1): count messages from others, in
        conversations the user participates in, newer than their last-read marker."""
        return (
            db.query(func.count(Message.id))
            .join(ConversationParticipant, ConversationParticipant.conversation_id == Message.conversation_id)
            .filter(
                ConversationParticipant.user_id == user_id,
                or_(Message.sender_id != user_id, Message.sender_id.is_(None)),
                or_(
                    ConversationParticipant.last_read_at.is_(None),
                    Message.created_at > ConversationParticipant.last_read_at,
                ),
            )
            .scalar() or 0
        )


messaging_repository = MessagingRepository()
