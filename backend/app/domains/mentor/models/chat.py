import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Column, String, DateTime, ForeignKey, Text, Index, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

# JSONB on Postgres, plain JSON on SQLite (tests) — same helper the content
# models use.
JSONColumn = JSON().with_variant(JSONB(), "postgresql")

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(100), nullable=False) # e.g. "Python Developer", "FastAPI Developer"
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    # Manual style override for this session (bypasses experience_level/topper
    # heuristics, but stress-detected `motivator` still takes priority). Rarely
    # set today; reserved for a future explicit style picker.
    style_hint = Column(String(30), nullable=True)
    # Bounded-history state. Lucy replays the transcript every turn, so an
    # unbounded session eventually blows the provider's tokens-per-minute limit.
    # Turns older than `history_summary_upto` are represented by `history_summary`
    # instead of verbatim. The summary is written ONCE per overflow and then
    # reused verbatim — regenerating it per turn would change the prompt every
    # turn and make every llm_service cache lookup (sha256 of the messages) miss.
    history_summary = Column(Text, nullable=True)
    history_summary_upto = Column(DateTime(timezone=True), nullable=True)

    # Optional curriculum scope — when set, Lucy grounds replies in this
    # technology/framework/lesson's content. SET NULL (not CASCADE): deleting a
    # technology/framework/lesson shouldn't delete a learner's chat history.
    technology_id = Column(UUID(as_uuid=True), ForeignKey("technologies.id", ondelete="SET NULL"), nullable=True)
    framework_id = Column(UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="SET NULL"), nullable=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="SET NULL"), nullable=True)

    # order_by: relies on relationship access (incl. selectinload) always
    # returning creation-time order — the chat spec requires ordered history,
    # and DB row order is otherwise not guaranteed.
    messages = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_session_id_created_at", "session_id", "created_at"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    sender = Column(String(50), nullable=False) # "user" or "ai"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    # AI-reply metadata (nullable — additive, never set on "user" rows).
    style_used = Column(String(30), nullable=True)
    grounding_source = Column(String(255), nullable=True)
    # Navigable citations for this reply: [{id, title, kind, url}]. Persisted for
    # the same reason style_used is — the client reloads a session from the DB
    # after every turn, so anything living only on the event stream vanishes the
    # instant the reply lands, and never survives a page refresh at all.
    # Backend-derived from the resolved grounding scope, never model-authored.
    references = Column(JSONColumn, nullable=True)
    # Set only when this reply was grounded in a specific exercise attempt
    # (explicit reference, never inferred from free text). SET NULL: deleting
    # an attempt shouldn't delete the chat message that discussed it.
    exercise_attempt_id = Column(UUID(as_uuid=True), ForeignKey("exercise_attempts.id", ondelete="SET NULL"), nullable=True)

    session = relationship("ChatSession", back_populates="messages")
