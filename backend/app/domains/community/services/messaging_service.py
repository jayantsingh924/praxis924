# Praxis924 — direct messaging business logic (permission, conversations, sending).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.domains.community.models.messaging import Conversation, Message
from app.domains.identity.models.user import User
from app.domains.community.repositories.follow_repository import follow_repository
from app.domains.community.repositories.messaging_repository import messaging_repository
from app.domains.community.services import messaging_events

MAX_MESSAGE_CHARS = 4000


class MessagingService:
    # --- Conversations ---

    def start_direct(self, db: Session, *, actor: User, other_user_id: UUID) -> Conversation:
        """Start (or return the existing) 1-on-1 conversation. Gated on mutual follow."""
        if other_user_id == actor.id:
            raise ValidationError("You can't start a conversation with yourself.")
        if not follow_repository.mutually_follow(db, actor.id, other_user_id):
            raise AuthorizationError("You can only message people you and they both follow.")
        existing = messaging_repository.find_direct_conversation(db, actor.id, other_user_id)
        if existing:
            return existing
        return messaging_repository.create_conversation(
            db, is_group=False, title=None, created_by=actor.id,
            participants=[(actor.id, "member"), (other_user_id, "member")],
        )

    def create_group(self, db: Session, *, actor: User, title: str, member_ids: list[UUID]) -> Conversation:
        """Create a group. Creator is admin; each initial member must mutually follow the creator."""
        title = (title or "").strip()
        if not title:
            raise ValidationError("A group needs a title.")
        # De-dupe, drop the creator if included.
        members = [m for m in dict.fromkeys(member_ids) if m != actor.id]
        if not members:
            raise ValidationError("Add at least one other member to the group.")
        for m in members:
            if not follow_repository.mutually_follow(db, actor.id, m):
                raise AuthorizationError("You can only add people you and they both follow.")
        participants = [(actor.id, "admin")] + [(m, "member") for m in members]
        return messaging_repository.create_conversation(
            db, is_group=True, title=title, created_by=actor.id, participants=participants,
        )

    def add_member(self, db: Session, *, actor: User, conversation_id: UUID, user_id: UUID) -> None:
        conversation = messaging_repository.get_conversation(db, conversation_id)
        if not conversation or not conversation.is_group:
            raise ResourceNotFoundError("Group conversation not found.")
        if not messaging_repository.is_participant(db, conversation_id, actor.id):
            raise AuthorizationError("You're not a member of this conversation.")
        if not follow_repository.mutually_follow(db, actor.id, user_id):
            raise AuthorizationError("You can only add people you and they both follow.")
        messaging_repository.add_participant(db, conversation_id=conversation_id, user_id=user_id)

    def _require_participant(self, db: Session, conversation_id: UUID, user_id: UUID) -> None:
        if not messaging_repository.is_participant(db, conversation_id, user_id):
            raise AuthorizationError("You're not a participant of this conversation.")

    # --- Messaging ---

    def send_message(self, db: Session, *, actor: User, conversation_id: UUID, content: str) -> Message:
        self._require_participant(db, conversation_id, actor.id)
        content = (content or "").strip()
        if not content:
            raise ValidationError("Message can't be empty.")
        if len(content) > MAX_MESSAGE_CHARS:
            raise ValidationError(f"Message is too long (max {MAX_MESSAGE_CHARS} characters).")

        message = messaging_repository.add_message(
            db, conversation_id=conversation_id, sender_id=actor.id, content=content,
        )

        participant_ids = messaging_repository.participant_user_ids(db, conversation_id)

        # Live-deliver to every participant's connected sockets (whether or not they're
        # viewing the thread) so both the open thread and conversation-list unread update.
        # NOTE: direct messages deliberately do NOT create a general-notification-center
        # entry — an unread message is surfaced by the messaging surface itself (the
        # conversation/aggregate unread count + this live toast). See the
        # `separate-notifications-and-messages` change.
        messaging_events.publish_event({
            "type": "message",
            "conversation_id": str(conversation_id),
            "recipient_ids": [str(uid) for uid in participant_ids],
            "message": {
                "id": str(message.id),
                "conversation_id": str(conversation_id),
                "sender_id": str(actor.id),
                "sender_name": actor.full_name,
                "content": message.content,
                "created_at": message.created_at.isoformat() if message.created_at else None,
            },
        })
        return message

    def mark_read(self, db: Session, *, actor: User, conversation_id: UUID) -> None:
        self._require_participant(db, conversation_id, actor.id)
        messaging_repository.mark_read(db, conversation_id=conversation_id, user_id=actor.id)
        # Tell the other participants we've read up to now ("Seen").
        others = [uid for uid in messaging_repository.participant_user_ids(db, conversation_id) if uid != actor.id]
        messaging_events.publish_event({
            "type": "read",
            "conversation_id": str(conversation_id),
            "user_id": str(actor.id),
            "recipient_ids": [str(uid) for uid in others],
        })


messaging_service = MessagingService()
