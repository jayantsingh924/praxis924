## 1. Config & infra (ships inert)

- [x] 1.1 Add settings to `core/config.py`: `RAZORPAY_PLAN_ID_MONTHLY`, `RAZORPAY_PLAN_ID_YEARLY`, `RAZORPAY_WEBHOOK_SECRET`, `SUBSCRIPTION_TRIAL_DAYS` (default 7), `SUBSCRIPTION_ENFORCED` (default False)
- [x] 1.2 Add a `subscription_billing_enabled` property (plan ids + webhook secret set AND not production), mirroring `payments_spike_enabled`
- [x] 1.3 Add the new vars to the `docker-compose.yml` backend `environment:` allowlist and to `.env.example` (placeholders only)
- [x] 1.4 Document the webhook path in the committed nginx config so a host rebuild doesn't drop it

## 2. Data model

- [x] 2.1 Create `models/subscription.py` (`Subscription`: `user_id` unique, `razorpay_subscription_id` nullable, `plan`, `status`, `trial_end`, `current_period_end`, tz-aware timestamps)
- [x] 2.2 Import the model in `main.py` so `create_all` builds the table (new table → no migration)
- [x] 2.3 Add `repositories/subscription_repository.py` (get-by-user, upsert, update-status)
- [x] 2.4 Add `schemas/subscription.py` (plan enum, status out, create-subscription request/response, status response)

## 3. Razorpay integration (extend the spike service)

- [x] 3.1 Extend `services/payments_razorpay.py` with `create_subscription(plan_id, ...)` using the Subscriptions API
- [x] 3.2 Add `verify_webhook_signature(raw_body, signature)` (HMAC-SHA256 over the raw body with `RAZORPAY_WEBHOOK_SECRET`, constant-time compare)
- [ ] 3.3 Manual: create Monthly + Yearly Plans in the Razorpay **test** dashboard; record ids; register the webhook URL + events  ← **YOU** (dashboard step, before enabling)

## 4. Subscription lifecycle service

- [x] 4.1 `services/subscription_service.py`: `start_trial(user)` (idempotent; called from registration)
- [x] 4.2 `create_subscription(user, plan)` → Razorpay subscription + persist `razorpay_subscription_id`
- [x] 4.3 `apply_webhook_event(event)` → idempotent state transitions for `activated`/`charged`/`halted`/`cancelled`/`completed`; update `status` + `current_period_end`
- [x] 4.4 `is_entitled(user)` → admin OR (`active`) OR (`trialing` and `trial_end` in future)

## 5. API endpoints

- [x] 5.1 `POST /api/v1/payments/create-subscription` (auth, enabled-guarded) → returns subscription id + publishable key
- [x] 5.2 `POST /api/v1/payments/webhook` (no auth; signature-verified) → `apply_webhook_event`; idempotent on event id; 400 on bad signature
- [x] 5.3 `GET /api/v1/payments/subscription` (auth) → current learner's plan/status/trial_end/current_period_end
- [x] 5.4 Hook `start_trial` into the registration path in `api/v1/auth.py`

## 6. Access gate

- [x] 6.1 Add `PaymentRequiredError` (402, code `subscription_required`) to `core/exceptions.py` + handler
- [x] 6.2 Add `require_entitlement` dependency in `api/deps.py` (no-op when `SUBSCRIPTION_ENFORCED` off; admin-exempt) + `require_entitlement_optional` for guest-viewable routes
- [x] 6.3 Apply the dependency to subscriber-only content routes (lesson body + challenge + run/explain in `content.py`, Lucy message endpoints in `chat.py`) — NOT auth/profile/billing/catalogue/data-rights

## 7. Frontend

- [x] 7.1 `domains/administration/api/subscription-service.ts` (create-subscription, get status) via `apiClient`
- [x] 7.2 Replace the spike `/billing` test page with plan choice + trial countdown + status + subscribe (Razorpay Checkout for subscription)
- [x] 7.3 Paywall interstitial component shown on a 402 `subscription_required` (links to `/billing`); trial-remaining badge in the shell
- [x] 7.4 Gate handling in `api-client.ts` (or per-call) so a 402 routes to the paywall, distinct from 401

## 8. Tests

- [x] 8.1 Entitlement unit tests: active / expired-trial / trialing / admin / enforcement-off (+ grandfathered)
- [x] 8.2 Webhook tests: valid activation, forged-signature reject, `halted`→`past_due`, duplicate-delivery idempotency (service + endpoint)
- [x] 8.3 Registration starts a trial; grandfathered account stays entitled
- [x] 8.4 Gate dependency: enforcement-off no-op, unentitled→402, entitled/admin pass (18 tests, all green)

## 9. Verify & sequence (do NOT enable in prod)

- [x] 9.1 Rebuild backend; confirm inert with no config (webhook 503, gate off → content 200) — zero behavior change ✓ verified on the running stack
- [ ] 9.2 Test-mode end-to-end: subscribe → webhook `activated` → status `active`; toggle `SUBSCRIPTION_ENFORCED` locally and verify the two-account gate  ← **YOU** (needs the dashboard Plans from 3.3)
- [x] 9.3 Update `docs/project-plan.md` §7 (Phase 3) — mark billing designed; record the enablement dependency on beta + Gate 3
- [x] 9.4 Confirm this stays disabled in production until Gate 3 (observability + verified backups) is closed and live-mode keys/pricing are a separate decision (forced off by `is_production` in config)
