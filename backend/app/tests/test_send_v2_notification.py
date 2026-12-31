# Praxis924 — the V2 notification sender's safety contract.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The two failure modes worth testing are opposites: mailing someone twice, and
# mailing someone not at all. The second is worse — an unwarned tester loses
# their progress with no notice — which is why a failed send continues rather
# than aborting.

import json

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, GenerationStatus, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.scripts import send_v2_notification as sender


@pytest.fixture
def send_db(monkeypatch, tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(sender, "SessionLocal", factory)
    monkeypatch.setattr(sender.settings, "UPLOAD_DIR", str(tmp_path), raising=False)
    monkeypatch.setattr(sender.settings, "SMTP_HOST", "smtp.example.com", raising=False)
    monkeypatch.setattr(sender.settings, "EMAIL_ENABLED", True, raising=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _user(db, email, *, completed=0, name="Test Person"):
    u = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name=name, experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.user, is_active=True,
    )
    db.add(u)
    db.commit()
    if completed:
        tech = Technology(name="P", slug=f"p-{uuid.uuid4().hex[:8]}")
        db.add(tech)
        db.commit()
        fw = Framework(domain_id=core_domain(db, tech).id, name="B", slug=f"b-{uuid.uuid4().hex[:8]}")
        db.add(fw)
        db.commit()
        for i in range(completed):
            lesson = ContentItem(
                framework_id=fw.id, title=f"L{i}", slug=f"l-{uuid.uuid4().hex[:8]}",
                status=ContentStatus.published, generation_status=GenerationStatus.generated,
            )
            db.add(lesson)
            db.commit()
            db.add(LessonProgress(user_id=u.id, lesson_id=lesson.id, completed=True))
            db.commit()
    return u


@pytest.fixture
def spy(monkeypatch):
    """Capture sends instead of performing them."""
    calls = []
    monkeypatch.setattr(
        sender, "send_v2_reset_notification",
        lambda to, full_name, founding_tester=False: calls.append((to, founding_tester)),
    )
    return calls


# ── variants ────────────────────────────────────────────────────────────────

def test_everyone_gets_a_and_founding_testers_get_b(send_db, spy):
    _user(send_db, "quiet@domain.com", completed=0)
    _user(send_db, "tester@domain.com", completed=5)

    sender.run(execute=True)

    assert sorted(spy) == [("quiet@domain.com", False), ("tester@domain.com", True)]


def test_variant_b_comes_from_the_same_snapshot_the_reset_uses(send_db, spy):
    """Not a second hardcoded list. If the badge recipients and the people told
    'a badge is waiting' were derived separately, they could drift — and someone
    would be promised a badge they never receive."""
    _user(send_db, "jayantsingh924@gmail.com", completed=9)  # maintainer, excluded there
    _user(send_db, "real@domain.com", completed=4)

    sender.run(execute=True)

    variants = dict(spy)
    assert variants["real@domain.com"] is True
    assert variants["jayantsingh924@gmail.com"] is False, (
        "the maintainer is excluded from the badge, so must not be told one is waiting"
    )


def test_nobody_registered_is_left_out(send_db, spy):
    for i in range(5):
        _user(send_db, f"u{i}@domain.com", completed=0)
    sender.run(execute=True)
    assert len(spy) == 5, "every account must be warned, not only the active testers"


# ── dry run ─────────────────────────────────────────────────────────────────

def test_dry_run_sends_nothing(send_db, spy, capsys):
    _user(send_db, "someone@domain.com", completed=4)
    sender.run(execute=False)

    assert spy == [], "DRY RUN SENT EMAIL"
    out = capsys.readouterr().out
    assert "actually sent       : 0 (dry-run)" in out
    assert "someone@domain.com" in out


def test_dry_run_writes_no_ledger(send_db, spy, tmp_path):
    _user(send_db, "someone@domain.com")
    sender.run(execute=False)
    assert not (tmp_path / sender.LEDGER_NAME).exists()


def test_default_invocation_is_a_dry_run(send_db, monkeypatch):
    monkeypatch.setattr("sys.argv", ["send_v2_notification"])
    seen = {}
    monkeypatch.setattr(sender, "run", lambda **kw: seen.update(kw) or 0)
    sender.main()
    assert seen["execute"] is False


def test_execute_requires_the_confirmation_token(send_db, monkeypatch):
    monkeypatch.setattr("sys.argv", ["send_v2_notification", "--execute"])
    called = False

    def _spy(**kw):
        nonlocal called
        called = True
        return 0

    monkeypatch.setattr(sender, "run", _spy)
    assert sender.main() == 2
    assert not called


# ── idempotency ─────────────────────────────────────────────────────────────

def test_a_second_run_sends_nothing_more(send_db, spy):
    _user(send_db, "a@domain.com")
    _user(send_db, "b@domain.com")

    sender.run(execute=True)
    assert len(spy) == 2

    spy.clear()
    sender.run(execute=True)
    assert spy == [], "re-running re-sent emails — recipients would be mailed twice"


def test_an_interrupted_run_resumes_rather_than_restarting(send_db, spy, monkeypatch):
    """The ledger is written per-send, so a crash halfway leaves the delivered
    mails recorded and only the remainder pending."""
    _user(send_db, "a@domain.com")
    _user(send_db, "b@domain.com")
    _user(send_db, "c@domain.com")

    real = sender.send_v2_reset_notification

    def _die_on_third(to, full_name, founding_tester=False):
        if to == "c@domain.com":
            raise RuntimeError("connection dropped")
        return real(to, full_name, founding_tester=founding_tester)

    monkeypatch.setattr(sender, "send_v2_reset_notification", _die_on_third)
    sender.run(execute=True)
    assert sorted(x[0] for x in spy) == ["a@domain.com", "b@domain.com"]

    # recovered: only the one that failed is retried
    spy.clear()
    monkeypatch.setattr(sender, "send_v2_reset_notification",
                        lambda to, full_name, founding_tester=False: spy.append((to, founding_tester)))
    sender.run(execute=True)
    assert [x[0] for x in spy] == ["c@domain.com"]


def test_an_unreadable_ledger_refuses_rather_than_starting_over(send_db, tmp_path):
    """A corrupt ledger looks exactly like 'nobody has been emailed'. Guessing
    wrong means mailing the whole list a second time, so refuse instead."""
    _user(send_db, "a@domain.com")
    (tmp_path / sender.LEDGER_NAME).write_text("{ not json", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        sender.run(execute=True)
    assert "Refusing" in str(exc.value)


# ── failure handling ────────────────────────────────────────────────────────

def test_one_failure_does_not_stop_the_rest(send_db, monkeypatch, capsys):
    """Aborting on the first bad address would leave everyone after it with no
    warning before their data is deleted — worse than the failure itself."""
    for name in ("a", "bad", "c"):
        _user(send_db, f"{name}@domain.com")

    sent = []

    def _fail_middle(to, full_name, founding_tester=False):
        if to == "bad@domain.com":
            raise RuntimeError("550 mailbox unavailable")
        sent.append(to)

    monkeypatch.setattr(sender, "send_v2_reset_notification", _fail_middle)
    rc = sender.run(execute=True)

    assert sorted(sent) == ["a@domain.com", "c@domain.com"]
    out = capsys.readouterr().out
    assert "failed               : 1" in out
    assert "bad@domain.com" in out
    assert "have NOT been warned" in out
    assert rc == 1, "a run with failures must not report success"


def test_a_failed_send_is_not_recorded_as_sent(send_db, monkeypatch, tmp_path):
    _user(send_db, "bad@domain.com")
    monkeypatch.setattr(
        sender, "send_v2_reset_notification",
        lambda to, full_name, founding_tester=False: (_ for _ in ()).throw(RuntimeError("nope")),
    )
    sender.run(execute=True)

    ledger = json.loads((tmp_path / sender.LEDGER_NAME).read_text()) if (tmp_path / sender.LEDGER_NAME).exists() else {"sent": {}}
    assert "bad@domain.com" not in ledger["sent"], (
        "a failed send was recorded as successful — the retry would be skipped forever"
    )


def test_refuses_to_send_when_smtp_is_unconfigured(send_db, spy, monkeypatch, capsys):
    """send_email() logs and returns successfully when SMTP_HOST is unset. Without
    this guard the script would mark everyone as sent, deliver nothing, and then
    let idempotency block the retry — silent total failure."""
    monkeypatch.setattr(sender.settings, "SMTP_HOST", "", raising=False)

    rc = sender.run(execute=True)

    assert rc == 2
    assert spy == []
    assert "REFUSING TO SEND" in capsys.readouterr().err


# ── system and test accounts are skipped, not mailed ────────────────────────

def test_system_and_reserved_domain_accounts_are_skipped(send_db, spy):
    """Bouncing a notice off a test fixture is noise; mailing a seeded admin
    mailbox nobody reads is pointless. Neither is a person."""
    _user(send_db, "real@domain.com", completed=0)
    _user(send_db, "admin@practiceai.com", completed=0, name="Platform Admin")
    _user(send_db, "ws-e2e-a-123@example.com", completed=0, name="WS Test A")

    sender.run(execute=True)

    assert [x[0] for x in spy] == ["real@domain.com"]


def test_test_accounts_are_matched_by_domain_not_by_name(send_db, spy):
    """The WebSocket fixtures embed a timestamp in the local part, so naming
    them would mean editing the exclusion list every time a test seeds a new
    one. Matching the reserved domain covers all of them, forever."""
    _user(send_db, "ws-e2e-a-1784130505@example.com")
    _user(send_db, "ws-e2e-b-9999999999@example.com")
    _user(send_db, "some-future-fixture@example.com")
    _user(send_db, "another@example.net")
    _user(send_db, "third@my-app.test")
    _user(send_db, "real@domain.com")

    sender.run(execute=True)

    assert [x[0] for x in spy] == ["real@domain.com"]


def test_skipped_accounts_are_reported_with_a_reason_in_both_modes(send_db, spy, capsys):
    """Listed, not silently dropped: '22 accounts, 19 emails' invites the
    question 'who were the other three?' and the answer should be on screen."""
    _user(send_db, "real@domain.com")
    _user(send_db, "admin@practiceai.com")
    _user(send_db, "ws-e2e-a-1@example.com")

    for mode in (False, True):
        sender.run(execute=mode)
        out = capsys.readouterr().out
        assert "SKIPPED" in out
        assert "admin@practiceai.com" in out and "system account" in out
        assert "ws-e2e-a-1@example.com" in out and "reserved test domain" in out


def test_summary_reports_every_required_field(send_db, spy, capsys):
    _user(send_db, "a@domain.com")
    _user(send_db, "founder@domain.com", completed=4)
    _user(send_db, "admin@practiceai.com")

    sender.run(execute=True)
    out = capsys.readouterr().out

    assert "total accounts       : 3" in out
    assert "human recipients     : 2" in out
    assert "skipped system/test  : 1" in out
    assert "variant A            : 1" in out
    assert "variant B            : 1" in out
    assert "successful           : 2" in out
    assert "failed               : 0" in out


def test_a_skipped_account_is_never_written_to_the_ledger(send_db, spy, tmp_path):
    """If a system account were recorded as sent, a later decision to include it
    would be silently blocked by idempotency."""
    _user(send_db, "real@domain.com")
    _user(send_db, "admin@practiceai.com")

    sender.run(execute=True)

    ledger = json.loads((tmp_path / sender.LEDGER_NAME).read_text())
    assert list(ledger["sent"]) == ["real@domain.com"]


# ── the production test send ────────────────────────────────────────────────

def test_test_send_uses_the_production_path_not_a_simplified_template(send_db, spy, monkeypatch):
    """A "test template" would verify something that never ships. The test send
    calls the same function the bulk run calls."""
    monkeypatch.setattr("sys.argv",
                        ["send_v2_notification", "--test-to", "me@domain.com", "--test-variant", "B"])
    assert sender.main() == 0
    assert spy == [("me@domain.com", True)]


def test_test_send_does_not_touch_the_ledger(send_db, spy, monkeypatch, tmp_path):
    """The tester is usually also a real recipient — recording the test would
    silently drop them from the actual notice."""
    monkeypatch.setattr("sys.argv", ["send_v2_notification", "--test-to", "me@domain.com"])
    sender.main()
    assert not (tmp_path / sender.LEDGER_NAME).exists()


def test_test_send_and_execute_are_mutually_exclusive(send_db, spy, monkeypatch):
    monkeypatch.setattr("sys.argv",
                        ["send_v2_notification", "--test-to", "me@domain.com", "--execute"])
    assert sender.main() == 2
    assert spy == []


def test_the_v2_email_sets_a_reply_to_and_a_sender_name(monkeypatch):
    """SMTP_FROM_EMAIL is a no-reply address and the copy invites a reply. Without
    Reply-To the email makes a promise the mailbox cannot keep."""
    from app.integrations.email import email_service as es

    captured = {}
    monkeypatch.setattr(es, "send_email", lambda **kw: captured.update(kw))
    es.send_v2_reset_notification("someone@domain.com", "Someone")

    assert captured["reply_to"] == es.V2_REPLY_TO
    assert "no-reply" not in es.V2_REPLY_TO, "Reply-To must not point back at the no-reply address"
    assert captured["from_name"] == "Praxis924"


def test_send_email_sets_the_headers_it_is_given(monkeypatch):
    from app.integrations.email import email_service as es

    sent = {}

    class _FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): pass
        def login(self, *a): pass
        def send_message(self, msg): sent["msg"] = msg

    monkeypatch.setattr(es.settings, "SMTP_HOST", "smtp.test", raising=False)
    monkeypatch.setattr(es.settings, "EMAIL_ENABLED", True, raising=False)
    monkeypatch.setattr(es.settings, "SMTP_USER", "", raising=False)
    monkeypatch.setattr(es.smtplib, "SMTP", _FakeSMTP)

    es.send_email(to="a@domain.com", subject="s", text_body="t",
                  from_name="Praxis924", reply_to="reply@domain.com")

    msg = sent["msg"]
    assert msg["Reply-To"] == "reply@domain.com"
    assert msg["From"].startswith("Praxis924 <")
