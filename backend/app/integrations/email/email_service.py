# Praxis924 — outbound email (verification links, password resets).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import html
import logging
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger("Praxis924.Email")


def _e(value) -> str:
    """HTML-escape a value bound for `_render_html`, which interpolates its inputs
    raw. Every user- or content-derived string (names, titles, feedback, errors)
    must pass through this before it reaches HTML: a learner can set their
    `full_name` to arbitrary markup, and without escaping that markup would be
    delivered as a live link/phishing block from our own domain. Plaintext bodies
    are not affected and keep the raw values."""
    return html.escape(str(value or ""))

# Sent inside each email, so it shows even when the app's own address isn't public (localhost).
# Same picture as frontend/public/icon-192.png: replace both when the brand mark changes.
_LOGO = (Path(__file__).parent / "logo.png").read_bytes()
_LOGO_CID = "praxis924-logo"

_PRIMARY = "#10e0a0"
_ON_PRIMARY = "#04261b"
_TEXT = "#1a1a1a"
_MUTED = "#6b7280"
_BORDER = "#e5e7eb"


def _render_html(*, preheader: str, heading: str, paragraphs: list[str], cta_label: str, cta_url: str, footnote: str) -> str:
    """A single, table-based transactional email layout shared by every email
    this app sends — inline CSS only (email clients strip <style> tags and
    don't run JS), light background (dark-mode HTML email support is patchy
    across clients, unlike the app's own dark UI)."""
    body_html = "".join(f'<p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:{_TEXT};">{p}</p>' for p in paragraphs)
    # Clients that block images show the styled alt "P" on the same mint tile.
    return f"""\
<!doctype html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;">{preheader}</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:32px 16px;">
    <tr><td align="center">
      <table role="presentation" width="480" cellpadding="0" cellspacing="0" style="max-width:480px;width:100%;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid {_BORDER};">
        <tr>
          <td style="padding:28px 32px 20px;border-bottom:1px solid {_BORDER};">
            <table role="presentation" cellpadding="0" cellspacing="0"><tr>
              <td style="width:32px;height:32px;background:{_PRIMARY};border-radius:8px;text-align:center;vertical-align:middle;">
                <img src="cid:{_LOGO_CID}" width="32" height="32" alt="P" style="display:block;border:0;border-radius:8px;font-size:16px;line-height:32px;color:{_ON_PRIMARY};font-weight:700;">
              </td>
              <td style="padding-left:10px;font-size:18px;font-weight:700;color:{_TEXT};">
                Praxis<span style="color:{_PRIMARY};">924</span>
              </td>
            </tr></table>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            <h1 style="margin:0 0 16px;font-size:20px;font-weight:700;color:{_TEXT};">{heading}</h1>
            {body_html}
            <table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 24px;">
              <tr><td style="border-radius:10px;background:{_PRIMARY};">
                <a href="{cta_url}" style="display:inline-block;padding:12px 28px;font-size:15px;font-weight:700;color:{_ON_PRIMARY};text-decoration:none;">{cta_label}</a>
              </td></tr>
            </table>
            <p style="margin:0 0 4px;font-size:12px;line-height:1.6;color:{_MUTED};">Or paste this link into your browser:</p>
            <p style="margin:0 0 20px;font-size:12px;line-height:1.6;color:{_MUTED};word-break:break-all;">{cta_url}</p>
            <p style="margin:0;font-size:13px;line-height:1.6;color:{_MUTED};">{footnote}</p>
          </td>
        </tr>
        <tr>
          <td style="padding:20px 32px;background:#fafafa;border-top:1px solid {_BORDER};">
            <p style="margin:0;font-size:12px;color:{_MUTED};">Praxis924 &middot; you're receiving this because this address is on a Praxis924 account.</p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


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
    text_body = (
        "Confirm your email address to finish securing your Praxis924 account.\n\n"
        f"{link}\n\n"
        "This link expires in 24 hours. If you didn't request this, ignore this email."
    )
    html_body = _render_html(
        preheader="Confirm your email address to finish securing your Praxis924 account.",
        heading="Verify your email address",
        paragraphs=["Confirm your email address to finish securing your Praxis924 account."],
        cta_label="Verify email",
        cta_url=link,
        footnote="This link expires in 24 hours. If you didn't request this, you can safely ignore this email.",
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
    text_body = (
        f"{greeting}\n\n"
        "Someone just tried to create a Praxis924 account using this email address, "
        "but you already have one.\n\n"
        "If that was you, you can simply sign in. If you've forgotten your password, "
        f"you can reset it here:\n\n{link}\n\n"
        "If it wasn't you, no action is needed — no account was created and nothing "
        "about your account has changed."
    )
    html_body = _render_html(
        preheader="Someone tried to sign up with your email address — you already have an account.",
        heading="You already have an account",
        paragraphs=[
            _e(greeting),
            "Someone just tried to create a Praxis924 account using this email address, but you already have one.",
            "If that was you, simply sign in. If you've forgotten your password, you can reset it below.",
            "If it wasn't you, no action is needed — no account was created and nothing about your account has changed.",
        ],
        cta_label="Reset your password",
        cta_url=link,
        footnote="You're receiving this because someone entered this address on the Praxis924 sign-up form.",
    )
    send_email(to=to, subject="You already have a Praxis924 account", text_body=text_body, html_body=html_body)


def send_reengagement_email(to: str, full_name: str) -> None:
    """Admin-triggered "come back" nudge — no token, just a link to the app."""
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"
    first_name = (full_name or "").split(" ")[0] or "there"
    text_body = (
        f"Hi {first_name},\n\n"
        "We've missed you at Praxis924! There's new lessons, exercises, and features "
        "waiting for you to pick up right where you left off.\n\n"
        f"{link}\n\n"
        "Jump back in whenever you're ready."
    )
    html_body = _render_html(
        preheader="We've missed you — new lessons and features are waiting.",
        heading=f"We've missed you, {_e(first_name)}!",
        paragraphs=[
            "It's been a while since your last visit to Praxis924. We've added new lessons, "
            "exercises, and features since then — your progress is saved and waiting for you.",
            "Come back and keep building on what you've already learned.",
        ],
        cta_label="Return to Praxis924",
        cta_url=link,
        footnote="You're receiving this because an admin invited you back to your Praxis924 account.",
    )
    send_email(to=to, subject="We've missed you at Praxis924", text_body=text_body, html_body=html_body)


def send_contribution_reviewed_email(
    to: str, full_name: str, *, title: str, approved: bool, feedback: str | None,
) -> None:
    """Tell a learner their submitted lesson contribution was approved or rejected."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/contribute"
    if approved:
        heading = "Your contribution was approved!"
        opening = f'Great news — your lesson submission "{title}" was approved and is being turned into a lesson.'
    else:
        heading = "Your contribution wasn't accepted this time"
        opening = f'Your lesson submission "{title}" wasn\'t accepted this time.'
    paragraphs = [f"Hi {first_name},", opening]
    if feedback:
        paragraphs.append(f"Reviewer feedback: “{feedback}”")
    text_body = "\n\n".join(paragraphs) + f"\n\n{link}"
    html_body = _render_html(
        preheader=_e(opening),
        heading=heading,
        paragraphs=[_e(p) for p in paragraphs],
        cta_label="View your contributions",
        cta_url=link,
        footnote="You're receiving this because you submitted a lesson contribution to Praxis924.",
    )
    subject = f'Your contribution "{title}" was {"approved" if approved else "reviewed"}'
    send_email(to=to, subject=subject, text_body=text_body, html_body=html_body)


def send_new_follower_email(to: str, full_name: str, *, follower_name: str) -> None:
    """Tell a learner someone new started following them."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/people"
    text_body = (
        f"Hi {first_name},\n\n"
        f"{follower_name} just started following you on Praxis924.\n\n"
        f"{link}"
    )
    html_body = _render_html(
        preheader=f"{_e(follower_name)} started following you on Praxis924.",
        heading="You have a new follower",
        paragraphs=[f"Hi {_e(first_name)},", f"<strong>{_e(follower_name)}</strong> just started following you on Praxis924."],
        cta_label="View your profile",
        cta_url=link,
        footnote="You're receiving this because someone followed you on Praxis924.",
    )
    send_email(to=to, subject=f"{follower_name} started following you", text_body=text_body, html_body=html_body)


def send_issue_report_admin_email(
    admin_emails: list[str], *, lesson_id: str, lesson_title: str, reporter_name: str, reason: str, note: str | None,
) -> None:
    """Alert admins that a learner flagged a content issue on a published lesson."""
    if not admin_emails:
        return
    link = f"{settings.FRONTEND_URL.rstrip('/')}/admin/content/{lesson_id}"
    paragraphs = [
        f'{reporter_name} reported an issue on "{lesson_title}".',
        f"Reason: {reason}",
    ]
    if note:
        paragraphs.append(f"Note: “{note}”")
    text_body = "\n\n".join(paragraphs) + f"\n\n{link}"
    html_body = _render_html(
        preheader=_e(f'{reporter_name} reported an issue on "{lesson_title}".'),
        heading="New content issue report",
        paragraphs=[_e(p) for p in paragraphs],
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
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
    paragraphs = [
        f'{reporter_name} reported a comment by {comment_author_name} on "{lesson_title}".',
        f"Reason: {reason}",
        f"Comment: “{snippet}”",
    ]
    text_body = "\n\n".join(paragraphs) + f"\n\n{link}"
    html_body = _render_html(
        preheader=_e(f'{reporter_name} reported a comment on "{lesson_title}".'),
        heading="New comment report",
        paragraphs=[_e(p) for p in paragraphs],
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
    )
    for email in admin_emails:
        send_email(to=email, subject=f'Comment reported on "{lesson_title}"', text_body=text_body, html_body=html_body)


def send_achievement_unlocked_email(to: str, full_name: str, *, label: str, description: str) -> None:
    """Tell a learner they just unlocked a new achievement."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/progress"
    text_body = (
        f"Hi {first_name},\n\n"
        f'You just unlocked "{label}" — {description}.\n\n'
        f"{link}"
    )
    html_body = _render_html(
        preheader=_e(f'You unlocked "{label}"!'),
        heading="Achievement unlocked!",
        paragraphs=[f"Hi {_e(first_name)},", f'You just unlocked <strong>"{_e(label)}"</strong> — {_e(description)}.'],
        cta_label="View your achievements",
        cta_url=link,
        footnote="You're receiving this because you unlocked a new achievement on Praxis924.",
    )
    send_email(to=to, subject=f'Achievement unlocked: "{label}"', text_body=text_body, html_body=html_body)


def send_framework_completed_email(to: str, full_name: str, *, framework_name: str, technology_name: str) -> None:
    """Congratulate a learner on finishing every published lesson in a course."""
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/roadmap"
    text_body = (
        f"Hi {first_name},\n\n"
        f'Congratulations — you completed every lesson in "{framework_name}" ({technology_name})!\n\n'
        f"{link}"
    )
    html_body = _render_html(
        preheader=_e(f'You completed "{framework_name}"!'),
        heading="Course completed!",
        paragraphs=[
            f"Hi {_e(first_name)},",
            f'Congratulations — you completed every lesson in <strong>"{_e(framework_name)}"</strong> ({_e(technology_name)})!',
            "Check your roadmap for what to learn next.",
        ],
        cta_label="View your roadmap",
        cta_url=link,
        footnote="You're receiving this because you completed a Praxis924 course.",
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
    paragraphs = [
        f'Generation failed for "{lesson_title}".',
        f"Error: {snippet}",
    ]
    text_body = "\n\n".join(paragraphs) + f"\n\n{link}"
    html_body = _render_html(
        preheader=_e(f'Generation failed for "{lesson_title}".'),
        heading="Lesson generation failed",
        paragraphs=[_e(p) for p in paragraphs],
        cta_label="Review lesson",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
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
        heading = "Dataset indexed"
        paragraphs = [f'"{name}" finished indexing — {chunk_count} chunks embedded and ready for grounding.']
    else:
        heading = "Dataset indexing failed"
        snippet = (error or "Unknown error")
        snippet = snippet if len(snippet) <= 300 else snippet[:297] + "..."
        paragraphs = [f'"{name}" failed to index.', f"Error: {snippet}"]
    text_body = "\n\n".join(paragraphs) + f"\n\n{link}"
    html_body = _render_html(
        preheader=_e(paragraphs[0]),
        heading=heading,
        paragraphs=[_e(p) for p in paragraphs],
        cta_label="View framework",
        cta_url=link,
        footnote="You're receiving this because you're a Praxis924 admin.",
    )
    for email in admin_emails:
        send_email(to=email, subject=f'{heading}: "{name}"', text_body=text_body, html_body=html_body)


def send_contact_admin_email(
    admin_emails: list[str], *, name: str, email: str, topic: str, message: str,
    is_registered_user: bool,
) -> None:
    """Forward a public contact-form submission to the admins.

    Every interpolated value here is attacker-controlled — this is the one email
    built from a fully public, unauthenticated form — so each is HTML-escaped
    before it reaches `_render_html`, which interpolates its inputs raw."""
    if not admin_emails:
        return
    safe_name, safe_email = html.escape(name), html.escape(email)
    safe_topic, safe_message = html.escape(topic), html.escape(message)
    origin = "registered user" if is_registered_user else "anonymous visitor"
    paragraphs = [
        f"<strong>{safe_name}</strong> &lt;{safe_email}&gt; ({origin}) sent a message via the contact form.",
        f"Topic: {safe_topic}",
        f"Message: “{safe_message}”",
    ]
    text_body = (
        f"{name} <{email}> ({origin}) sent a message via the contact form.\n\n"
        f"Topic: {topic}\n\nMessage:\n{message}\n\n"
        f"Reply to: {email}"
    )
    html_body = _render_html(
        preheader=f"{safe_name} sent a message via the contact form.",
        heading="New contact form message",
        paragraphs=paragraphs,
        cta_label=f"Reply to {safe_name}",
        # Replying goes straight to the sender — there's no admin inbox UI, and a
        # mailto: keeps the whole loop inside the admin's own mail client.
        cta_url=f"mailto:{safe_email}",
        footnote="You're receiving this because you're a Praxis924 admin.",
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
    first_name = html.escape((name or "").split(" ")[0] or "there")
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"
    text_body = (
        f"Hi {first_name},\n\n"
        "Thanks for reaching out to Praxis924 — your message landed and a real person "
        "will read it. We usually reply within a couple of days.\n\n"
        "In the meantime, the curriculum is free and open to browse:\n"
        f"{link}\n\n"
        "If you didn't contact us, someone entered your address by mistake — you can ignore this."
    )
    html_body = _render_html(
        preheader="Thanks for reaching out — your message landed.",
        heading="We got your message",
        paragraphs=[
            f"Hi {first_name},",
            "Thanks for reaching out to Praxis924 — your message landed and a real person will "
            "read it. We usually reply within a couple of days.",
            "In the meantime, the curriculum is free and open to browse.",
        ],
        cta_label="Browse the curriculum",
        cta_url=link,
        footnote=(
            "You're receiving this because this address was used on the Praxis924 contact form. "
            "If that wasn't you, you can safely ignore this email."
        ),
    )
    send_email(to=to, subject="We got your message — Praxis924", text_body=text_body, html_body=html_body)


def send_password_reset_email(to: str, token: str) -> None:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    text_body = (
        "We received a request to reset the password for your Praxis924 account.\n\n"
        f"{link}\n\n"
        "This link expires in 1 hour. If you didn't request this, ignore this email."
    )
    html_body = _render_html(
        preheader="Reset the password for your Praxis924 account.",
        heading="Reset your password",
        paragraphs=["We received a request to reset the password for your Praxis924 account."],
        cta_label="Reset password",
        cta_url=link,
        footnote="This link expires in 1 hour. If you didn't request this, you can safely ignore this email — your password won't change.",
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
    text_body = (
        f"The email address on your Praxis924 account was just changed to {new_email}.\n\n"
        "If you made this change, no action is needed.\n\n"
        "If you did NOT make this change, someone may have access to your account. "
        f"Contact us right away so we can restore it:\n\n{link}"
    )
    html_body = _render_html(
        preheader="The email address on your Praxis924 account was changed.",
        heading="Your account email was changed",
        paragraphs=[
            f"The email address on your Praxis924 account was just changed to <strong>{_e(new_email)}</strong>.",
            "If you made this change, no action is needed.",
            "If you did <strong>not</strong> make this change, someone may have access to your account — "
            "contact us right away so we can restore it.",
        ],
        cta_label="Contact support",
        cta_url=link,
        footnote="You're receiving this because this address was previously on a Praxis924 account.",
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

_V2_BADGE_PARAGRAPH = (
    "One more thing: you are one of the people who actually used this thing while it was "
    "half-built, and that is worth marking. A &ldquo;Founding Tester&rdquo; badge is waiting on "
    "your account &mdash; it will be there when you next log in, and unlike everything else, it "
    "does not depend on the progress being reset."
)


def send_v2_reset_notification(to: str, full_name: str, *, founding_tester: bool = False) -> None:
    """Advance notice that the V2 baseline migration will clear learning progress.

    Leads with what is lost rather than burying it under improvements: the
    recipients are testers who put real work in, and softening it reads as
    evasive to exactly the people who would notice.
    """
    first_name = (full_name or "").split(" ")[0] or "there"
    link = f"{settings.FRONTEND_URL.rstrip('/')}/learn"

    text_lines = [
        f"Hi {first_name},",
        "",
        "I'm rebuilding Praxis924's entire curriculum from scratch, and I need to be upfront "
        f"about what that means for you: on {V2_RESET_DATE}, your learning progress will be "
        "permanently deleted.",
        "",
        "What goes:",
        "  - completed lessons and progress",
        "  - exercise attempts and scores",
        "  - review schedules",
        "  - notes, bookmarks and achievements",
        "",
        "What stays:",
        "  - your account, email and password - you will not need to re-register",
        "  - nothing changes about how you log in",
        "",
        "Why: the lessons you have been testing were generated by an earlier version of the "
        "system, and the way exercises are built and tracked has changed underneath them. "
        "Keeping the old content would mean carrying its problems forward. Regenerating it is "
        "cleaner than patching it.",
        "",
        "I know some of you put real work into this. Deleting it is not something I am doing "
        "lightly. We do not expect to perform another full progress reset after this pre-launch "
        "migration - once Praxis924 is public, content gets versioned and migrated rather than "
        "reset.",
    ]
    if founding_tester:
        text_lines += [
            "",
            "One more thing: you are one of the people who actually used this thing while it was "
            'half-built, and that is worth marking. A "Founding Tester" badge is waiting on your '
            "account - it will be there when you next log in, and unlike everything else, it does "
            "not depend on the progress being reset.",
        ]
    text_lines += ["", "If you have any questions, just reply to this email.", "", "Jayant"]

    paragraphs = [
        "I'm rebuilding Praxis924's entire curriculum from scratch, and I need to be upfront "
        f"about what that means for you: <strong>on {V2_RESET_DATE}, your learning progress will "
        "be permanently deleted.</strong>",
        "<strong>What goes:</strong> completed lessons and progress, exercise attempts and scores, "
        "review schedules, notes, bookmarks and achievements.",
        "<strong>What stays:</strong> your account, email and password &mdash; you will not need "
        "to re-register, and nothing changes about how you log in.",
        "Why: the lessons you have been testing were generated by an earlier version of the "
        "system, and the way exercises are built and tracked has changed underneath them. Keeping "
        "the old content would mean carrying its problems forward. Regenerating it is cleaner "
        "than patching it.",
        "I know some of you put real work into this. Deleting it is not something I am doing "
        "lightly. We do not expect to perform another full progress reset after this pre-launch "
        "migration &mdash; once Praxis924 is public, content gets versioned and migrated rather "
        "than reset.",
    ]
    if founding_tester:
        paragraphs.append(_V2_BADGE_PARAGRAPH)

    html_body = _render_html(
        preheader=f"Your learning progress will be reset on {V2_RESET_DATE}.",
        heading=f"Your progress will be reset on {V2_RESET_DATE}",
        paragraphs=paragraphs,
        cta_label="Open Praxis924",
        cta_url=link,
        footnote="You're receiving this because you have a Praxis924 account. Replies go "
                 "straight to Jayant.",
    )
    send_email(
        to=to,
        subject=f"Your Praxis924 progress will be reset on {V2_RESET_DATE}",
        text_body="\n".join(text_lines),
        html_body=html_body,
        from_name=V2_FROM_NAME,
        reply_to=V2_REPLY_TO,
    )
