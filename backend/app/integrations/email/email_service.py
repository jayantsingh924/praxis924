# Praxis924 — outbound email (verification links, password resets, notifications).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# All email markup and copy live in ./templates/ (shared shell: templates/base.html).
# This module handles only template rendering, HTML escaping, and SMTP delivery.

import html
import logging
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from functools import lru_cache
from pathlib import Path
from string import Template

from app.core.config import settings

logger = logging.getLogger("Praxis924.Email")

_TEMPLATES_DIR = Path(__file__).parent / "templates"

# Sent inside each email, so it shows even when the app's own address isn't public (localhost).
# Same picture as frontend/public/icon-192.png: replace both when the brand mark changes.
_LOGO = (Path(__file__).parent / "logo.png").read_bytes()
_LOGO_CID = "praxis924-logo"


def _e(value) -> str:
    """HTML-escape any value bound for HTML templates. Every user- or content-derived
    string must pass through this: a learner can set their `full_name` (or contact form
    fields) to arbitrary markup, and without escaping it would be delivered as live HTML
    from our own domain. Plaintext templates keep the raw values."""
    return html.escape(str(value or ""))


@lru_cache(maxsize=None)
def _load_template(filename: str) -> Template:
    return Template((_TEMPLATES_DIR / filename).read_text(encoding="utf-8"))


def _render_text(template_name: str, /, **context) -> str:
    return _load_template(f"{template_name}.txt").substitute(
        {k: str(v or "") for k, v in context.items()}
    ).rstrip("\n")


def _render_html_fragment(template_name: str, /, *, raw_html: dict[str, str] | None = None, **context) -> str:
    values = {k: _e(v) for k, v in context.items()}
    if raw_html:
        values.update(raw_html)
    return _load_template(f"{template_name}.html").substitute(values).strip()


def _render_email(
    template_name: str,
    /,
    *,
    preheader: str,
    heading: str,
    cta_label: str,
    cta_url: str,
    footnote: str,
    raw_html: dict[str, str] | None = None,
    **context,
) -> tuple[str, str]:
    """Render both the plaintext and branded HTML versions of a template."""
    text_body = _render_text(template_name, **context)
    body_html = _render_html_fragment(template_name, raw_html=raw_html, **context)
    html_body = _load_template("base.html").substitute(
        preheader=_e(preheader),
        logo_cid=_LOGO_CID,
        heading=_e(heading),
        body_html=body_html,
        cta_label=_e(cta_label),
        cta_url=_e(cta_url),
        footnote=_e(footnote),
    )
    return text_body, html_body


def send_email(to: str, subject: str, text_body: str, html_body: str | None = None,
               *, from_name: str | None = None, reply_to: str | None = None) -> None:
    """Send an email — HTML with a plaintext fallback when `html_body` is given,
    plaintext-only otherwise. With email off (EMAIL_ENABLED, by default
    everywhere but production) or no SMTP_HOST, the message is logged instead of sent
    (same pattern as the LLM providers degrading to placeholder content when no key is set)."""
    if not settings.can_send_email:
        logger.info("Email is off (EMAIL_ENABLED / SMTP_HOST) — logging it instead of sending.\nTo: %s\nSubject: %s\n%s", to, subject, text_body)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    # A display name makes the sender read as "Praxis924" rather than a bare
    # address. Optional so existing emails keep their current behaviour.
    msg["From"] = formataddr((from_name, settings.SMTP_FROM_EMAIL)) if from_name else settings.SMTP_FROM_EMAIL
    msg["To"] = to
    if reply_to:
        # SMTP_FROM_EMAIL is a no-reply address, so any email that invites a
        # reply MUST set this or it is making a promise the mailbox cannot keep.
        msg["Reply-To"] = reply_to
    msg.set_content(text_body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
        if f"cid:{_LOGO_CID}" in html_body:
            msg.get_payload()[-1].add_related(
                _LOGO, maintype="image", subtype="png", cid=f"<{_LOGO_CID}>",
                filename="praxis924.png", disposition="inline",
            )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


def send_verification_email(to: str, token: str) -> None:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={token}"
    text_body, html_body = _render_email(
        "verify_email",
        preheader="Confirm your email address to finish securing your Praxis924 account.",
        heading="Verify your email address",
        cta_label="Verify email",
        cta_url=link,
        footnote="This link expires in 24 hours. If you didn't request this, you can safely ignore this email.",
        link=link,
    )
    send_email(to=to, subject="Verify your Praxis924 email", text_body=text_body, html_body=html_body)


def send_duplicate_signup_email(to: str, full_name: str) -> None:
    """Someone tried to register using an address that already has an account.

    This exists so `/register` can return the SAME response whether or not the
    address is registered — without it, the endpoint is an account-enumeration
    oracle that undoes the uniform response in `/forgot-password`.

    Nothing the submitter typed is echoed here. Anyone can type a stranger's
    address into a public sign-up form, so `full_name` is read from the EXISTING
    account, never from the request body — otherwise this email becomes a way to
    send attacker-authored text to an arbitrary inbox over our domain. Same rule
    as the contact-form acknowledgement.
    """
    link = f"{settings.FRONTEND_URL.rstrip('/')}/forgot-password"
    greeting = f"Hi {full_name}," if full_name else "Hi,"
    text_body, html_body = _render_email(
        "duplicate_signup",
        preheader="Someone tried to sign up with your email address — you already have an account.",
        heading="You already have an account",
        cta_label="Reset your password",
        cta_url=link,
        footnote="You're receiving this because someone entered this address on the Praxis924 sign-up form.",
        greeting=greeting,
        link=link,
    )
    send_email(to=to, subject="You already have a Praxis924 account", text_body=text_body, html_body=html_body)


def send_reengagement_email(to: str, full_name: str) -> None:
    """Admin-triggered "come back" nudge — no token, just a link to the app."""
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"
    first_name = (full_name or "").split(" ")[0] or "there"
    text_body, html_body = _render_email(
        "reengagement",
        preheader="We've missed you — new lessons and features are waiting.",
        heading=f"We've missed you, {first_name}!",
        cta_label="Return to Praxis924",
        cta_url=link,
        footnote="You're receiving this because an admin invited you back to your Praxis924 account.",
        first_name=first_name,
        link=link,
    )
    send_email(to=to, subject="We've missed you at Praxis924", text_body=text_body, html_body=html_body)


def send_contribution_reviewed_email(
    to: str, full_name: str, *, title: str, approved: bool, feedback: str | None,
) -> None:
    """Tell a learner their submitted lesson contribution was approved or rejected."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/contribute"
    template_name = "contribution_approved" if approved else "contribution_rejected"
    if approved:
        heading = "Your contribution was approved!"
        opening = f'Great news — your lesson submission "{title}" was approved and is being turned into a lesson.'
    else:
        heading = "Your contribution wasn't accepted this time"
        opening = f'Your lesson submission "{title}" wasn\'t accepted this time.'
    feedback_html = _render_html_fragment("contribution_feedback", feedback=feedback) if feedback else ""
    feedback_txt = f"\n\nReviewer feedback: “{feedback}”" if feedback else ""
    text_body, html_body = _render_email(
        template_name,
        preheader=opening,
        heading=heading,
        cta_label="View your contributions",
        cta_url=link,
        footnote="You're receiving this because you submitted a lesson contribution to Praxis924.",
        raw_html={"feedback_html": feedback_html},
        first_name=first_name,
        title=title,
        feedback_txt=feedback_txt,
        link=link,
    )
    subject = f'Your contribution "{title}" was {"approved" if approved else "reviewed"}'
    send_email(to=to, subject=subject, text_body=text_body, html_body=html_body)


def send_new_follower_email(to: str, full_name: str, *, follower_name: str) -> None:
    """Tell a learner someone new started following them."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/people"
    text_body, html_body = _render_email(
        "new_follower",
        preheader=f"{follower_name} started following you on Praxis924.",
        heading="You have a new follower",
        cta_label="View your profile",
        cta_url=link,
        footnote="You're receiving this because someone followed you on Praxis924.",
        first_name=first_name,
        follower_name=follower_name,
        link=link,
    )
    send_email(to=to, subject=f"{follower_name} started following you", text_body=text_body, html_body=html_body)


def send_issue_report_admin_email(
    admin_emails: list[str], *, lesson_id: str, lesson_title: str, reporter_name: str, reason: str, note: str | None,
) -> None:
    """Alert admins that a learner flagged a content issue on a published lesson."""
    if not admin_emails:
        return
    link = f"{settings.FRONTEND_URL.rstrip('/')}/admin/content/{lesson_id}"
    note_html = _render_html_fragment("issue_note", note=note) if note else ""
    note_txt = f"\n\nNote: “{note}”" if note else ""
    text_body, html_body = _render_email(
        "issue_report_admin",
        preheader=f'{reporter_name} reported an issue on "{lesson_title}".',
        heading="New content issue report",
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
        raw_html={"note_html": note_html},
        reporter_name=reporter_name,
        lesson_title=lesson_title,
        reason=reason,
        note_txt=note_txt,
        link=link,
    )
    for email in admin_emails:
        send_email(to=email, subject=f'Issue reported: "{lesson_title}"', text_body=text_body, html_body=html_body)


def send_comment_reported_admin_email(
    admin_emails: list[str], *, lesson_id: str, lesson_title: str, reporter_name: str, comment_author_name: str,
    comment_content: str, reason: str,
) -> None:
    """Alert admins that a learner flagged another learner's discussion comment."""
    if not admin_emails:
        return
    link = f"{settings.FRONTEND_URL.rstrip('/')}/admin/content/{lesson_id}"
    snippet = comment_content if len(comment_content) <= 200 else comment_content[:197] + "..."
    text_body, html_body = _render_email(
        "comment_reported_admin",
        preheader=f'{reporter_name} reported a comment on "{lesson_title}".',
        heading="New comment report",
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
        reporter_name=reporter_name,
        comment_author_name=comment_author_name,
        lesson_title=lesson_title,
        reason=reason,
        snippet=snippet,
        link=link,
    )
    for email in admin_emails:
        send_email(to=email, subject=f'Comment reported on "{lesson_title}"', text_body=text_body, html_body=html_body)


def send_achievement_unlocked_email(to: str, full_name: str, *, label: str, description: str) -> None:
    """Tell a learner they just unlocked a new achievement."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/progress"
    text_body, html_body = _render_email(
        "achievement_unlocked",
        preheader=f'You unlocked "{label}"!',
        heading="Achievement unlocked!",
        cta_label="View your achievements",
        cta_url=link,
        footnote="You're receiving this because you unlocked a new achievement on Praxis924.",
        first_name=first_name,
        label=label,
        description=description,
        link=link,
    )
    send_email(to=to, subject=f'Achievement unlocked: "{label}"', text_body=text_body, html_body=html_body)


def send_framework_completed_email(to: str, full_name: str, *, framework_name: str, technology_name: str) -> None:
    """Congratulate a learner on finishing every published lesson in a course."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/roadmap"
    text_body, html_body = _render_email(
        "framework_completed",
        preheader=f'You completed "{framework_name}"!',
        heading="Course completed!",
        cta_label="View your roadmap",
        cta_url=link,
        footnote="You're receiving this because you completed a Praxis924 course.",
        first_name=first_name,
        framework_name=framework_name,
        technology_name=technology_name,
        link=link,
    )
    send_email(to=to, subject=f'You completed "{framework_name}"!', text_body=text_body, html_body=html_body)


def send_generation_failed_admin_email(
    admin_emails: list[str], *, content_id: str, lesson_title: str, error: str,
) -> None:
    """Alert admins that a durable lesson-generation workflow failed (e.g. LLM
    provider down/quota'd) — the lesson is left re-runnable, but someone should
    look before a learner hits a stuck 'generating' lesson."""
    if not admin_emails:
        return
    link = f"{settings.FRONTEND_URL.rstrip('/')}/admin/content/{content_id}"
    snippet = error if len(error) <= 300 else error[:297] + "..."
    text_body, html_body = _render_email(
        "generation_failed_admin",
        preheader=f'Generation failed for "{lesson_title}".',
        heading="Lesson generation failed",
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
        lesson_title=lesson_title,
        snippet=snippet,
        link=link,
    )
    for email in admin_emails:
        send_email(to=email, subject=f'Generation failed: "{lesson_title}"', text_body=text_body, html_body=html_body)


def send_datasource_processed_admin_email(
    admin_emails: list[str], *, framework_id: str, name: str, success: bool, chunk_count: int, error: str | None,
) -> None:
    """Alert admins that an uploaded RAG dataset finished indexing (or failed)."""
    if not admin_emails:
        return
    link = f"{settings.FRONTEND_URL.rstrip('/')}/admin/frameworks/{framework_id}"
    if success:
        template_name = "datasource_indexed"
        heading = "Dataset indexed"
        preheader = f'"{name}" finished indexing — {chunk_count} chunks embedded and ready for grounding.'
        context = {"name": name, "chunk_count": chunk_count, "link": link}
    else:
        template_name = "datasource_failed"
        heading = "Dataset indexing failed"
        snippet = error or "Unknown error"
        snippet = snippet if len(snippet) <= 300 else snippet[:297] + "..."
        preheader = f'"{name}" failed to index.'
        context = {"name": name, "snippet": snippet, "link": link}
    text_body, html_body = _render_email(
        template_name,
        preheader=preheader,
        heading=heading,
        cta_label="View framework",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
        **context,
    )
    for email in admin_emails:
        send_email(to=email, subject=f'{heading}: "{name}"', text_body=text_body, html_body=html_body)


def send_contact_admin_email(
    admin_emails: list[str], *, name: str, email: str, topic: str, message: str,
    is_registered_user: bool,
) -> None:
    """Forward a public contact-form submission to the admins.

    Every interpolated value here is attacker-controlled — this is the one email
    built from a fully public, unauthenticated form — so `_render_email` escapes
    each value before it reaches HTML."""
    if not admin_emails:
        return
    origin = "registered user" if is_registered_user else "anonymous visitor"
    text_body, html_body = _render_email(
        "contact_admin",
        preheader=f"{name} sent a message via the contact form.",
        heading="New contact form message",
        cta_label=f"Reply to {name}",
        # Replying goes straight to the sender — there's no admin inbox UI, and a
        # mailto: keeps the whole loop inside the admin's own mail client.
        cta_url=f"mailto:{email}",
        footnote="You're receiving this because you're a Praxis924 admin.",
        name=name,
        email=email,
        origin=origin,
        topic=topic,
        message=message,
    )
    for admin_email in admin_emails:
        send_email(
            to=admin_email,
            subject=f"[Contact · {topic}] {name}",
            text_body=text_body,
            html_body=html_body,
        )


def send_contact_ack_email(to: str, name: str) -> None:
    """Confirm to the sender that their contact message landed.

    Deliberately does NOT echo the submitted message back. Anyone can type any
    address into a public form, so this email can be aimed at a stranger — quoting
    attacker-supplied text would turn the ack into a delivery vehicle for it. A
    bare confirmation is worthless to abuse and still useful to a real sender."""
    first_name = (name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"
    text_body, html_body = _render_email(
        "contact_ack",
        preheader="Thanks for reaching out — your message landed.",
        heading="We got your message",
        cta_label="Browse the curriculum",
        cta_url=link,
        footnote=(
            "You're receiving this because this address was used on the Praxis924 contact form. "
            "If that wasn't you, you can safely ignore this email."
        ),
        first_name=first_name,
        link=link,
    )
    send_email(to=to, subject="We got your message — Praxis924", text_body=text_body, html_body=html_body)


def send_password_reset_email(to: str, token: str) -> None:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    text_body, html_body = _render_email(
        "password_reset",
        preheader="Reset the password for your Praxis924 account.",
        heading="Reset your password",
        cta_label="Reset password",
        cta_url=link,
        footnote="This link expires in 1 hour. If you didn't request this, you can safely ignore this email — your password won't change.",
        link=link,
    )
    send_email(to=to, subject="Reset your Praxis924 password", text_body=text_body, html_body=html_body)


def send_email_changed_notice(to: str, *, new_email: str) -> None:
    """Tell the PREVIOUS address that the account's email was just changed.

    Sent to the old inbox because that is the one the real owner still reads if the
    change was made from a hijacked session — it is their only chance to notice before
    a password reset is delivered to the new address."""
    # NOT /forgot-password: a reset link now goes to the NEW address, which is exactly
    # the inbox a hijacker controls. The old owner's recovery path is a human.
    link = f"{settings.FRONTEND_URL.rstrip('/')}/contact"
    text_body, html_body = _render_email(
        "email_changed",
        preheader="The email address on your Praxis924 account was changed.",
        heading="Your account email was changed",
        cta_label="Contact support",
        cta_url=link,
        footnote="You're receiving this because this address was previously on a Praxis924 account.",
        new_email=new_email,
        link=link,
    )
    send_email(to=to, subject="Your Praxis924 account email was changed", text_body=text_body, html_body=html_body)


# ─────────────────────────────────────────────────────────────────────────────
# One-time: V2 baseline migration notice.
#
# This exists for a single operational event (openspec/changes/
# content-reset-to-v2-baseline) and is expected to be DELETED afterwards. It is
# not the beginning of a newsletter system — if a second bulk email is ever
# needed, that is a design conversation, not a copy-paste of this.
# ─────────────────────────────────────────────────────────────────────────────

V2_RESET_DATE = "Wednesday 22 July"

# SMTP_FROM_EMAIL is `no-reply@praxis924.com`, and this email explicitly invites
# a reply — so it MUST carry a Reply-To, or the invitation is a promise the
# mailbox cannot keep. Verified end to end by replying to the production test
# send, not just by reading this constant.
V2_REPLY_TO = "jayantsingh@praxis924.com"
V2_FROM_NAME = "Praxis924"


def send_v2_reset_notification(to: str, full_name: str, *, founding_tester: bool = False) -> None:
    """Advance notice that the V2 baseline migration will clear learning progress.

    Leads with what is lost rather than burying it under improvements: the
    recipients are testers who put real work in, and softening it reads as
    evasive to exactly the people who would notice.
    """
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"
    badge_html = _render_html_fragment("v2_reset_notification_badge") if founding_tester else ""
    badge_txt = _render_text("v2_reset_notification_badge") if founding_tester else ""
    text_body, html_body = _render_email(
        "v2_reset_notification",
        preheader=f"Your learning progress will be reset on {V2_RESET_DATE}.",
        heading=f"Your progress will be reset on {V2_RESET_DATE}",
        cta_label="Open Praxis924",
        cta_url=link,
        footnote="You're receiving this because you have a Praxis924 account. Replies go straight to Jayant.",
        raw_html={"badge_html": badge_html},
        first_name=first_name,
        reset_date=V2_RESET_DATE,
        badge_txt=badge_txt,
    )
    send_email(
        to=to,
        subject=f"Your Praxis924 progress will be reset on {V2_RESET_DATE}",
        text_body=text_body,
        html_body=html_body,
        from_name=V2_FROM_NAME,
        reply_to=V2_REPLY_TO,
    )
