# Praxis924 — public contact message data access.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timedelta, timezone
from uuid import UUID
from typing import Optional

from sqlalchemy.orm import Session

from app.domains.administration.models.contact import ContactMessage, ContactStatus, ContactTopic


class ContactRepository:
    def create(
        self, db: Session, *, name: str, email: str, topic: ContactTopic, message: str,
        user_id: Optional[UUID] = None, ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> ContactMessage:
        row = ContactMessage(
            name=name, email=email, topic=topic, message=message,
            user_id=user_id, ip_address=ip_address, user_agent=user_agent,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def count_since(
        self, db: Session, *, since: datetime, ip_address: Optional[str] = None,
        email: Optional[str] = None,
    ) -> int:
        """Submissions in a recent window, by IP or by email — the inputs to the
        route's rate limit. Counting both matters: one spammer rotating IPs still
        reuses an address, and one NAT'd office still shares an IP."""
        q = db.query(ContactMessage).filter(ContactMessage.created_at >= since)
        if ip_address:
            q = q.filter(ContactMessage.ip_address == ip_address)
        if email:
            q = q.filter(ContactMessage.email == email)
        return q.count()

    def is_duplicate(self, db: Session, *, email: str, message: str, within_minutes: int = 60) -> bool:
        """True when this exact message from this address already landed recently —
        catches the double-submit (impatient click, or a retried request) that would
        otherwise page an admin twice for one message."""
        since = datetime.now(timezone.utc) - timedelta(minutes=within_minutes)
        return (
            db.query(ContactMessage)
            .filter(
                ContactMessage.email == email,
                ContactMessage.message == message,
                ContactMessage.created_at >= since,
            )
            .first()
            is not None
        )

    def list_messages(
        self, db: Session, *, status: Optional[ContactStatus] = None,
        limit: int = 50, offset: int = 0,
    ) -> tuple[list[ContactMessage], int]:
        q = db.query(ContactMessage)
        if status:
            q = q.filter(ContactMessage.status == status)
        total = q.count()
        rows = (
            q.order_by(ContactMessage.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return rows, total

    def get(self, db: Session, message_id: UUID) -> Optional[ContactMessage]:
        return db.query(ContactMessage).filter(ContactMessage.id == message_id).first()

    def set_status(self, db: Session, row: ContactMessage, status: ContactStatus) -> ContactMessage:
        row.status = status
        db.commit()
        db.refresh(row)
        return row


contact_repository = ContactRepository()
