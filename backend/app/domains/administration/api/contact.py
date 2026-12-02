# Praxis924 — public contact form API (+ admin triage of what it collects).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.api.deps import get_optional_user, require_admin
from app.domains.identity.models.user import User, UserRole
from app.domains.administration.models.contact import ContactStatus
from app.domains.administration.repositories.contact_repository import contact_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.administration.schemas.contact import ContactCreate, ContactAccepted, ContactMessageOut, ContactStatusUpdate
from app.integrations.email.email_service import send_contact_admin_email, send_contact_ack_email

logger = logging.getLogger("Praxis924.Contact")

router = APIRouter()

# Rate limits for the public form. Deliberately generous — a real person filing
# two bug reports back to back must not get blocked — but low enough that a bot
# can't turn the admin inbox into a firehose.
_RATE_WINDOW_MINUTES = 60
_MAX_PER_IP_PER_WINDOW = 5
_MAX_PER_EMAIL_PER_WINDOW = 3


def _client_ip(request: Request) -> Optional[str]:
    """The caller's IP as seen through the production proxy. Prod runs behind
    host-level nginx (docs/ops/nginx/praxis924.conf), where request.client.host is
    always 127.0.0.1 — the forwarded headers carry the real address."""
    return (
        request.headers.get("x-real-ip")
        or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (request.client.host if request.client else None)
    )


@router.post("", response_model=ContactAccepted)
def submit_contact_message(
    payload: ContactCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    """Accept a message from the public contact form.

    Every rejection path returns the same success body. The form is unauthenticated,
    so a distinguishable error is a free oracle: it tells a bot whether the honeypot
    fired, or which rate limit to pace itself under. Only genuine input errors
    (caught by the schema) surface as 422s to real users."""
    # Honeypot tripped — a human never sees this field, let alone fills it.
    if payload.website:
        logger.info("Contact form honeypot tripped from ip=%s", _client_ip(request))
        return ContactAccepted()

    ip = _client_ip(request)
    since = datetime.now(timezone.utc) - timedelta(minutes=_RATE_WINDOW_MINUTES)

    if ip and contact_repository.count_since(db, since=since, ip_address=ip) >= _MAX_PER_IP_PER_WINDOW:
        logger.warning("Contact form rate limit hit for ip=%s", ip)
        return ContactAccepted()
    if contact_repository.count_since(db, since=since, email=payload.email) >= _MAX_PER_EMAIL_PER_WINDOW:
        logger.warning("Contact form rate limit hit for email=%s", payload.email)
        return ContactAccepted()

    # A double-click (or a client retry) must not page an admin twice.
    if contact_repository.is_duplicate(db, email=payload.email, message=payload.message):
        return ContactAccepted()

    row = contact_repository.create(
        db,
        name=payload.name,
        email=payload.email,
        topic=payload.topic,
        message=payload.message,
        user_id=user.id if user else None,
        ip_address=ip,
        user_agent=(request.headers.get("user-agent") or "")[:512] or None,
    )

    # The row above is the durable record; mail is best-effort on top of it. SMTP
    # being down or unconfigured must not turn a submitted message into a 500 and
    # push the sender into retrying something we already stored.
    try:
        admins, _ = user_repository.list_users(db, role=UserRole.admin, is_active=True, limit=200)
        send_contact_admin_email(
            [a.email for a in admins],
            name=row.name,
            email=row.email,
            topic=row.topic.value,
            message=row.message,
            is_registered_user=user is not None,
        )
    except Exception as exc:  # pragma: no cover - depends on live SMTP
        logger.error("Contact admin notification failed (message %s is stored): %s", row.id, exc)
    try:
        send_contact_ack_email(row.email, row.name)
    except Exception as exc:  # pragma: no cover - depends on live SMTP
        logger.warning("Contact acknowledgement email failed for %s: %s", row.email, exc)

    return ContactAccepted()


# ── Admin triage ─────────────────────────────────────────────────────────────
# No admin UI ships for these yet — they exist so stored messages are reachable
# (via /docs) without opening a psql shell on the box.

@router.get("/admin/messages", response_model=list[ContactMessageOut])
def list_contact_messages(
    status: Optional[ContactStatus] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    if limit < 1 or limit > 200:
        raise ValidationError("limit must be between 1 and 200")
    rows, _total = contact_repository.list_messages(db, status=status, limit=limit, offset=offset)
    return rows


@router.patch("/admin/messages/{message_id}", response_model=ContactMessageOut)
def update_contact_message_status(
    message_id: UUID,
    payload: ContactStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    row = contact_repository.get(db, message_id)
    if not row:
        raise ResourceNotFoundError("Contact message not found")
    return contact_repository.set_status(db, row, payload.status)
