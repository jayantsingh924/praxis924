# Praxis924 — outbound email (verification links).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import logging
import smtplib
from email.message import EmailMessage
from app.core.config import settings

logger = logging.getLogger("Praxis924.Email")


def send_email(to: str, subject: str, body: str) -> None:
    """Send a plaintext email. Without SMTP_HOST configured, this is a dev
    fallback: the message is logged instead of sent (same pattern as the LLM
    providers degrading to placeholder content when no key is set)."""
    if not settings.SMTP_HOST:
        logger.info("SMTP not configured — dev fallback, logging email instead of sending.\nTo: %s\nSubject: %s\n%s", to, subject, body)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = to
    msg.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


def send_verification_email(to: str, token: str) -> None:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={token}"
    send_email(
        to=to,
        subject="Verify your Praxis924 email",
        body=(
            "Confirm your email address to finish securing your Praxis924 account.\n\n"
            f"{link}\n\n"
            "This link expires in 24 hours. If you didn't request this, ignore this email."
        ),
    )


def send_password_reset_email(to: str, token: str) -> None:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    send_email(
        to=to,
        subject="Reset your Praxis924 password",
        body=(
            "We received a request to reset the password for your Praxis924 account.\n\n"
            f"{link}\n\n"
            "This link expires in 1 hour. If you didn't request this, ignore this email."
        ),
    )
