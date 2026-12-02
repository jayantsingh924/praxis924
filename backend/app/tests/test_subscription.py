# Praxis924 — subscription lifecycle, entitlement, gate, and webhook tests.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.core.exceptions import PaymentRequiredError
from app.domains.identity.models.user import User, UserRole
from app.domains.administration.models.subscription import STATUS_TRIALING, STATUS_ACTIVE, STATUS_PAST_DUE, STATUS_CANCELLED
from app.domains.administration.models.subscription_payment import SubscriptionPayment
from app.domains.administration.repositories.subscription_repository import subscription_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.administration.services import subscription_service
from app.api.deps import require_entitlement


def _make_user(db, email, role=UserRole.user) -> User:
    u = user_repository.create_user(db, user_in={
        "email": email, "password": "strongPassword123!", "full_name": "T",
        "experience_level": "fresher", "target_role": "Developer",
    })
    if role != UserRole.user:
        u.role = role
        db.commit()
        db.refresh(u)
    return u


def _now():
    return datetime.now(timezone.utc)


# ── 8.1 entitlement ──────────────────────────────────────────────────────────

def test_active_subscriber_is_entitled(db_session):
    u = _make_user(db_session, "sub-active@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"status": STATUS_ACTIVE})
    assert subscription_service.is_entitled(db_session, u) is True


def test_trialing_future_is_entitled(db_session):
    u = _make_user(db_session, "sub-trial@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() + timedelta(days=3))
    assert subscription_service.is_entitled(db_session, u) is True


def test_expired_trial_is_not_entitled(db_session):
    u = _make_user(db_session, "sub-expired@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() - timedelta(days=1))
    assert subscription_service.is_entitled(db_session, u) is False


def test_admin_always_entitled(db_session):
    u = _make_user(db_session, "sub-admin@t.com", role=UserRole.admin)
    # No subscription row at all, yet entitled because admin.
    assert subscription_service.is_entitled(db_session, u) is True


def test_no_row_is_grandfathered_entitled(db_session):
    u = _make_user(db_session, "sub-grandfather@t.com")
    # A pre-existing account has no row → treated as entitled (also fail-open).
    assert subscription_repository.get_by_user(db_session, u.id) is None
    assert subscription_service.is_entitled(db_session, u) is True


# ── 8.1a cancellation keeps paid-for time ────────────────────────────────────

def test_cancelled_within_period_is_entitled(db_session):
    """Cancel-at-cycle-end: the learner keeps access until current_period_end."""
    u = _make_user(db_session, "sub-cancel-live@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {
        "status": STATUS_CANCELLED, "current_period_end": _now() + timedelta(days=10),
    })
    assert subscription_service.is_entitled(db_session, u) is True


def test_cancelled_after_period_not_entitled(db_session):
    u = _make_user(db_session, "sub-cancel-past@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {
        "status": STATUS_CANCELLED, "current_period_end": _now() - timedelta(days=1),
    })
    assert subscription_service.is_entitled(db_session, u) is False


def test_cancel_subscription_calls_gateway_and_marks_cancelled(db_session, monkeypatch):
    u = _make_user(db_session, "sub-cancel-call@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_ACTIVE, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_C", "status": STATUS_ACTIVE})
    called = {}
    from app.integrations.payments import payments_razorpay
    monkeypatch.setattr(payments_razorpay, "cancel_subscription",
                        lambda sid, **kw: called.update(sid=sid, kw=kw) or {"status": "cancelled"})
    subscription_service.cancel_subscription(db_session, u)
    db_session.refresh(row)
    assert called["sid"] == "sub_C"
    assert called["kw"].get("at_cycle_end") is True
    assert row.status == STATUS_CANCELLED


def test_cancel_without_razorpay_id_is_local_only(db_session, monkeypatch):
    """A still-trialing learner (no Razorpay object yet) cancels locally, no gateway call."""
    u = _make_user(db_session, "sub-cancel-trial@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() + timedelta(days=3))
    from app.integrations.payments import payments_razorpay
    monkeypatch.setattr(payments_razorpay, "cancel_subscription",
                        lambda *a, **k: pytest.fail("gateway must not be called without a razorpay id"))
    updated = subscription_service.cancel_subscription(db_session, u)
    assert updated.status == STATUS_CANCELLED


# ── 8.1b trial lifecycle ─────────────────────────────────────────────────────

def test_start_trial_is_idempotent(db_session):
    u = _make_user(db_session, "sub-trialstart@t.com")
    first = subscription_service.start_trial(db_session, u)
    second = subscription_service.start_trial(db_session, u)
    assert first.id == second.id
    assert first.status == STATUS_TRIALING


# ── 8.2 webhook ──────────────────────────────────────────────────────────────

def _sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_verify_webhook_signature(monkeypatch):
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "whsec_test")
    from app.integrations.payments import payments_razorpay
    body = b'{"event":"subscription.activated"}'
    good = _sign("whsec_test", body)
    assert payments_razorpay.verify_webhook_signature(body, good) is True
    assert payments_razorpay.verify_webhook_signature(body, good + "00") is False
    assert payments_razorpay.verify_webhook_signature(body, "") is False


def _event(kind, sub_id, current_end=None):
    entity = {"id": sub_id}
    if current_end:
        entity["current_end"] = current_end
    return {"event": kind, "payload": {"subscription": {"entity": entity}}}


def test_apply_webhook_activation(db_session):
    u = _make_user(db_session, "wh-activate@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_A"})
    end = int((_now() + timedelta(days=30)).timestamp())
    subscription_service.apply_webhook_event(db_session, _event("subscription.activated", "sub_A", end))
    db_session.refresh(row)
    assert row.status == STATUS_ACTIVE
    assert row.current_period_end is not None


def test_apply_webhook_halted_sets_past_due(db_session):
    u = _make_user(db_session, "wh-halt@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_ACTIVE, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_H", "status": STATUS_ACTIVE})
    subscription_service.apply_webhook_event(db_session, _event("subscription.halted", "sub_H"))
    db_session.refresh(row)
    assert row.status == STATUS_PAST_DUE


def test_apply_webhook_is_idempotent(db_session):
    u = _make_user(db_session, "wh-dupe@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_D"})
    end = int((_now() + timedelta(days=30)).timestamp())
    ev = _event("subscription.charged", "sub_D", end)
    subscription_service.apply_webhook_event(db_session, ev)
    db_session.refresh(row)
    first_end = row.current_period_end
    subscription_service.apply_webhook_event(db_session, ev)   # redelivery
    db_session.refresh(row)
    assert row.status == STATUS_ACTIVE
    assert row.current_period_end == first_end   # absolute set, not compounded


def test_webhook_unknown_subscription_is_ignored(db_session):
    # No row for this id — must not raise.
    subscription_service.apply_webhook_event(db_session, _event("subscription.activated", "sub_MISSING"))


def _charged_event(sub_id, payment_id, amount, current_end=None):
    ev = _event("subscription.charged", sub_id, current_end)
    ev["payload"]["payment"] = {"entity": {
        "id": payment_id, "amount": amount, "currency": "INR", "status": "captured",
    }}
    return ev


def test_charged_webhook_records_payment_idempotently(db_session):
    u = _make_user(db_session, "wh-pay@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_P", "plan": "monthly"})
    end = int((_now() + timedelta(days=30)).timestamp())
    ev = _charged_event("sub_P", "pay_1", 49900, end)
    subscription_service.apply_webhook_event(db_session, ev)
    subscription_service.apply_webhook_event(db_session, ev)   # redelivery must not double-count
    rows = subscription_repository.list_payments_for_user(db_session, u.id)
    assert len(rows) == 1
    assert rows[0].amount == 49900
    assert rows[0].status == "captured"
    assert subscription_repository.total_revenue_paise(db_session) >= 49900


def test_charged_webhook_without_payment_entity_is_safe(db_session):
    """A charged event lacking a payment entity must not raise (status still updates)."""
    u = _make_user(db_session, "wh-nopay@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_NP"})
    subscription_service.apply_webhook_event(db_session, _event("subscription.charged", "sub_NP"))
    db_session.refresh(row)
    assert row.status == STATUS_ACTIVE
    assert subscription_repository.list_payments_for_user(db_session, u.id) == []


# ── 8.4 gate dependency ──────────────────────────────────────────────────────

def test_gate_is_noop_when_enforcement_off(db_session, monkeypatch):
    monkeypatch.setattr(settings, "SUBSCRIPTION_ENFORCED", False)
    u = _make_user(db_session, "gate-off@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() - timedelta(days=1))
    # Expired trial, but enforcement off → gate lets them through unchanged.
    assert require_entitlement(current_user=u, db=db_session) is u


def test_gate_blocks_unentitled_when_enforced(db_session, monkeypatch):
    monkeypatch.setattr(settings, "SUBSCRIPTION_ENFORCED", True)
    u = _make_user(db_session, "gate-block@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() - timedelta(days=1))
    with pytest.raises(PaymentRequiredError):
        require_entitlement(current_user=u, db=db_session)


def test_gate_allows_entitled_when_enforced(db_session, monkeypatch):
    monkeypatch.setattr(settings, "SUBSCRIPTION_ENFORCED", True)
    u = _make_user(db_session, "gate-allow@t.com")
    subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=_now() + timedelta(days=3))
    assert require_entitlement(current_user=u, db=db_session) is u


def test_gate_allows_admin_when_enforced(db_session, monkeypatch):
    monkeypatch.setattr(settings, "SUBSCRIPTION_ENFORCED", True)
    u = _make_user(db_session, "gate-admin@t.com", role=UserRole.admin)
    assert require_entitlement(current_user=u, db=db_session) is u


# ── 8.3 registration integration ─────────────────────────────────────────────

def test_registration_starts_a_trial(client, db_session):
    resp = client.post("/api/v1/auth/register", json={
        "email": "reg-trial@t.com", "password": "strongPassword123!",
        "full_name": "Reg", "experience_level": "fresher", "target_role": "Developer",
    })
    assert resp.status_code == 201
    user = user_repository.get_by_email(db_session, "reg-trial@t.com")
    row = subscription_repository.get_by_user(db_session, user.id)
    assert row is not None
    assert row.status == STATUS_TRIALING
    assert row.trial_end is not None


# ── webhook endpoint (signature enforced at the edge) ────────────────────────

def _enable_subscriptions(monkeypatch):
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_x")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "secret_x")
    monkeypatch.setattr(settings, "RAZORPAY_PLAN_ID_MONTHLY", "plan_m")
    monkeypatch.setattr(settings, "RAZORPAY_PLAN_ID_YEARLY", "plan_y")
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "whsec_test")


def test_webhook_endpoint_rejects_forged_signature(client, monkeypatch):
    _enable_subscriptions(monkeypatch)
    body = json.dumps(_event("subscription.activated", "sub_X")).encode()
    resp = client.post(
        "/api/v1/payments/webhook", content=body,
        headers={"X-Razorpay-Signature": "deadbeef", "Content-Type": "application/json"},
    )
    assert resp.status_code == 400


def test_webhook_endpoint_accepts_valid_signature(client, db_session, monkeypatch):
    _enable_subscriptions(monkeypatch)
    u = _make_user(db_session, "wh-endpoint@t.com")
    row = subscription_repository.create_trial(db_session, user_id=u.id, status=STATUS_TRIALING, trial_end=None)
    subscription_repository.update(db_session, row, {"razorpay_subscription_id": "sub_EP"})
    body = json.dumps(_event("subscription.activated", "sub_EP", int((_now() + timedelta(days=30)).timestamp()))).encode()
    sig = _sign("whsec_test", body)
    resp = client.post(
        "/api/v1/payments/webhook", content=body,
        headers={"X-Razorpay-Signature": sig, "Content-Type": "application/json"},
    )
    assert resp.status_code == 200, resp.text
    db_session.refresh(row)
    assert row.status == STATUS_ACTIVE
