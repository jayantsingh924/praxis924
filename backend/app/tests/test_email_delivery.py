# Praxis924 — when real mail is sent, and the logo it carries.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import pytest

from app.core.config import Settings
from app.integrations.email import email_service as es


@pytest.fixture
def outbox(monkeypatch):
    sent = []

    class _FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): pass
        def login(self, *a): pass
        def send_message(self, msg): sent.append(msg)

    monkeypatch.setattr(es.smtplib, "SMTP", _FakeSMTP)
    monkeypatch.setattr(es.settings, "SMTP_HOST", "smtp.test")
    return sent


@pytest.mark.parametrize("env, enabled, host, expected", [
    ("development", "", "smtp.test", False),
    ("development", "true", "smtp.test", True),
    ("production", "", "smtp.test", True),
    ("production", "false", "smtp.test", False),
    ("production", "", "", False),
])
def test_who_sends_real_mail(env, enabled, host, expected):
    s = Settings(_env_file=None, ENV=env, EMAIL_ENABLED=enabled, SMTP_HOST=host,
                 SECRET_KEY="k" * 64, REQUIRE_SMTP_IN_PRODUCTION=False)
    assert s.can_send_email is expected


def test_smtp_settings_alone_do_not_send_outside_production(outbox, monkeypatch):
    monkeypatch.setattr(es.settings, "ENV", "development")
    monkeypatch.setattr(es.settings, "EMAIL_ENABLED", None)
    es.send_verification_email("a@domain.com", "tok")
    assert outbox == []


def test_the_logo_travels_inside_the_email(outbox, monkeypatch):
    monkeypatch.setattr(es.settings, "EMAIL_ENABLED", True)
    es.send_verification_email("a@domain.com", "tok")

    parts = list(outbox[0].walk())
    page = next(p for p in parts if p.get_content_type() == "text/html").get_content()
    logo = next(p for p in parts if p.get_content_type() == "image/png")
    assert f'src="cid:{logo["Content-ID"].strip("<>")}"' in page
    assert logo.get_content() == es._LOGO
    assert any(p.get_content_type() == "text/plain" for p in parts)
