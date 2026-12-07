## Why

Praxis924 has no way to charge learners — the whole platform is free, so there is no revenue and
no gating. We want a **subscription business**: a learner signs up, gets a short **free trial**, and
must hold an **active paid subscription** to keep using the curriculum. The Razorpay Standard
Checkout **spike is already proven** (order-create + HMAC signature verify, end-to-end in test mode;
see [`docs/plans/razorpay-standard-checkout-spike.md`](../../../docs/plans/razorpay-standard-checkout-spike.md)),
so the payment plumbing exists — what's missing is the *recurring* product: Plans, Subscriptions,
webhook-driven lifecycle, a trial, and an access gate.

This is a **Phase 3 (SaaS) feature** per [`project-plan.md` §7](../../../docs/project-plan.md). It is
proposed now so the design is agreed, but it **must be sequenced behind the beta and Gate 3
(security & hardening) gates** — money changing hands on an app with no observability and no verified
backups is a liability, not a milestone. The proposal ships; the *enablement* waits.

## What Changes

- **New `subscriptions` table** (one active row per learner): `user_id`, `razorpay_subscription_id`,
  `plan` (`monthly` | `yearly`), `status` (`trialing` | `active` | `past_due` | `cancelled` | `expired`),
  `trial_end`, `current_period_end`, timestamps. New table → `create_all` (no migration); indexed model.
- **Trial at registration** — a new learner's account starts a **7-day trial** (`SUBSCRIPTION_TRIAL_DAYS`,
  configurable) with no card required. Registration creates a `trialing` entitlement, not a Razorpay
  subscription. Existing (grandfathered) accounts are treated as entitled so nobody is locked out.
- **Razorpay Subscriptions API** — server-side create-subscription against two **Plans** (Monthly,
  Yearly) created in the Razorpay dashboard and referenced by id in config. This is the *recurring*
  API, distinct from the spike's one-time Orders.
- **Webhook endpoint** `POST /api/v1/payments/webhook` — verifies Razorpay's webhook signature and
  drives the subscription lifecycle from events (`subscription.activated`, `.charged`, `.halted`,
  `.cancelled`, `.completed`). The webhook is the **source of truth** for `status`, not the browser.
- **BREAKING (behind a flag): access gate** — all curriculum content becomes **subscriber-only**. A
  reusable dependency admits only `trialing` or `active` learners; everyone else gets a 402-style
  "subscription required" response. Admins bypass. Gated content = lesson bodies, practice, challenge,
  Lucy — not auth, profile, billing, or public marketing pages.
- **Subscribe / manage UX** — a `/billing` page (replacing the spike's test page) showing plan choice,
  trial countdown, current status, and a subscribe button; a paywall interstitial when a gate blocks.
- **Enablement guardrails carry over** — `SUBSCRIPTION_ENFORCED` defaults **off**; the gate and paid
  flow stay inert in production until Gate 3 is closed. `KEY_SECRET` / webhook secret are server-side
  only, test-mode keys only.

## Capabilities

### New Capabilities
- `subscription-billing`: plans, the subscription lifecycle (trial → active → renew/lapse/cancel),
  Razorpay Subscriptions integration, webhook-driven state, the entitlement model (what "entitled"
  means), and subscribe/manage endpoints + UX.

### Modified Capabilities
- `learning`: content access gains an **entitlement precondition** — browsing/opening lesson content,
  practice, and challenge now require an active-or-trialing subscription (admins exempt). This is an
  ADDED requirement layered on existing learner behavior, gated by `SUBSCRIPTION_ENFORCED`.

## Impact

- **New code:** `models/subscription.py`, `schemas/subscription.py`, `services/subscription_service.py`
  (lifecycle + entitlement), extend `services/payments_razorpay.py` (plans/subscriptions + webhook-sig
  verify), `api/v1/payments.py` (create-subscription, webhook, status), an entitlement dependency in
  `api/deps.py`, and `main.py` model import.
- **Touchpoints:** `auth` registration calls subscription-service to start a trial; content routers
  (`content.py`, challenge, Lucy entry) adopt the entitlement dependency.
- **Config / infra:** `RAZORPAY_PLAN_ID_MONTHLY/YEARLY`, `RAZORPAY_WEBHOOK_SECRET`,
  `SUBSCRIPTION_TRIAL_DAYS`, `SUBSCRIPTION_ENFORCED`; all added to the `docker-compose.yml` backend env
  allowlist (a value in `.env` never reaches the container otherwise); nginx must pass the webhook path.
- **Frontend:** new `domains/administration/api/subscription-service.ts`, a real `/billing` page, paywall UI, trial badge.
- **Dependencies:** none new (the `razorpay` SDK is already installed for the spike).
- **Sequencing:** Phase 3; enablement gated behind beta + Gate 3. Ships disabled.
