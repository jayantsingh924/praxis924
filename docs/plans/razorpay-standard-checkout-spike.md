# Razorpay Standard Checkout — spike (test-mode)

**Status:** ✅ proven end-to-end in test mode (2026-07-24). **Not a product feature yet.**
**Scope owner decision pending:** subscription-at-registration (see §4).

> This is an isolated proof-of-concept for the Razorpay **order + signature-verify**
> plumbing — the two server-side halves of Standard Checkout. It grants **no
> entitlement**, gates **no content**, and writes **no payment row**. It exists so the
> real feature (subscriptions) is built on a checkout+verify path we've already run.

Billing is a **Phase 3 (SaaS)** item in [`project-plan.md` §7](../project-plan.md) — deliberately
post-beta. This spike is allowed ahead of that only because it is inert and prod-off (§3).

## 1. What it does
- `POST /api/v1/payments/create-order` — creates a Razorpay order (amount in paise, ≥100), login-gated.
- Browser opens hosted Checkout (`checkout.js`) with the returned `order_id` + publishable `key_id`.
- `POST /api/v1/payments/verify-payment` — verifies the `order_id|payment_id` HMAC-SHA256 signature
  (constant-time) against `KEY_SECRET`. 200 only on a real match; mismatch → 422, never "paid".

## 2. Files
- Backend: `core/config.py` (`RAZORPAY_KEY_ID/SECRET`, `payments_spike_enabled`),
  `schemas/payment.py`, `services/payments_razorpay.py`, `api/v1/payments.py`, router in `api/v1/__init__.py`,
  `razorpay` in `pyproject.toml`.
- Frontend: `domains/administration/api/payment-service.ts`, `app/(dashboard)/billing/page.tsx` (test page).
- Infra: `docker-compose.yml` backend env allowlist (`RAZORPAY_*` — required or the key never reaches
  the container), `.env.example` placeholders.

## 3. Guardrails (why it's safe to carry pre-beta)
- **Inert unless configured:** both keys must be set (dev-fallback pattern, like SMTP/LLM/VAPID).
- **Forced OFF in production:** `settings.payments_spike_enabled` = keys present **AND** `not is_production`.
  So a stray key in a prod `.env` can never expose a live pay button before Gate 3 (observability +
  backups) is closed. Endpoints 503 when disabled.
- **KEY_SECRET is server-side only** — never a `NEXT_PUBLIC_*`, never returned to a caller.
- **Test keys only** (`rzp_test_...`).

## 4. Next: subscription-at-registration (the actual goal — NOT built)
The template that seeded this spike was Razorpay's generic **Orders API (one-time)** quickstart. The
product goal is a **recurring subscription taken during registration**, which is a *different* Razorpay
product and a bigger build:

| | This spike (one-time) | Target (subscription) |
| --- | --- | --- |
| Razorpay object | `order` | `plan` → `subscription` |
| Activation | signature verify | **webhook** (`subscription.charged` / `activated`) |
| App state | none | `plans` + `subscriptions` tables; user access gated on status |

**Open product decisions (must be answered before building — review-first):**
1. Hard paywall at signup, or free trial / freemium with paywall later?
2. Plan shape — monthly/yearly, tiers, price? (create Plans in the Razorpay dashboard, test mode)
3. How much content is free vs subscriber-only?

**Recommended path:** an OpenSpec change (`plans`/`subscriptions` model + webhook endpoint +
registration/gating UX), reviewed against the 10 lenses, then implemented — sequenced with the
beta/security gates, not ahead of them.
