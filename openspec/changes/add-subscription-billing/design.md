## Context

Praxis924 is free today with no billing. The Razorpay **Standard Checkout spike** is proven in test
mode (order-create + HMAC signature verify, verified end-to-end 2026-07-24 — see
[`docs/plans/razorpay-standard-checkout-spike.md`](../../../docs/plans/razorpay-standard-checkout-spike.md)),
but that is a **one-time** flow. This change adds the **recurring** product: trial → paid subscription,
webhook-driven lifecycle, and an access gate.

Constraints that shape the design:
- **Phase 3 (SaaS)** per [`project-plan.md` §7](../../../docs/project-plan.md); enablement is sequenced
  behind beta + Gate 3 (observability + verified backups). Ships **disabled**.
- Backend conventions: thin routers → `services/` → `repositories/`; custom exceptions; new tables via
  `create_all`, ALTERs via Alembic; the `docker-compose.yml` backend env allowlist is the only bridge
  from `.env` into the container.
- Four LLM providers and no shared secret store — Razorpay secrets live only in `.env`, test-mode only.

## Goals / Non-Goals

**Goals:**
- One subscription per learner, two plans (monthly/yearly), a 7-day no-card trial starting at registration.
- Webhook as the single source of truth for `status`; browser outcomes are never trusted to grant access.
- A reusable entitlement gate that makes all curriculum subscriber-only, admin-exempt, flag-controlled.
- Reuse the spike's signature-verify discipline; add nothing that spends money in production before Gate 3.

**Non-Goals:**
- Proration, plan upgrades/downgrades, coupons, refunds, dunning emails, multiple concurrent
  subscriptions, invoices UI — all deferred (Phase 3+ follow-ups).
- Per-lesson / per-path paywalls or freemium tiers — access is a single binary gate this round.
- Org/team billing, seats, tax handling — out of scope until multi-tenancy.

## Decisions

### D1 — App-side trial, not Razorpay-native trial period
The trial is a local `trialing` row with `trial_end`; **no Razorpay subscription is created at signup**.
A Razorpay subscription is created only when the learner actively subscribes.
- *Why:* the product goal is "try with **no card**". Razorpay's native subscription trial still creates
  a subscription object and typically expects an authorized payment method up front, which contradicts
  "no card". App-side trial keeps signup frictionless and keeps the trial independent of any gateway state.
- *Alternative considered:* Razorpay subscription with `start_at` in the future / trial period — rejected
  because it couples trial to card capture and complicates the webhook state machine for users who never pay.

### D2 — Webhook is the source of truth; browser callback is a hint only
`status` and `current_period_end` are written **only** by the signature-verified webhook handler. The
post-checkout browser return just triggers a status re-fetch.
- *Why:* the browser is attacker-controlled and unreliable (user closes the tab, network drops). Razorpay
  documents webhooks as the reliable channel. This mirrors the spike's rule that a browser-reported result
  never marks something paid.
- *Alternative:* activate on the client callback + verify signature (like the one-time flow) — insufficient
  for recurring, where renewals/failures happen with no browser present at all.

### D3 — Entitlement as a FastAPI dependency, computed, not stored-as-boolean
`require_entitlement` is a dependency composed over `get_current_user`: admin → pass; else look up the
learner's subscription and evaluate (`active`, or `trialing` with `trial_end` in the future). It raises a
distinct `PaymentRequiredError` (402, coded `subscription_required`) so the frontend renders a paywall,
not a generic error. Governed by `SUBSCRIPTION_ENFORCED` (default off → dependency is a no-op).
- *Why:* deriving entitlement at request time avoids a denormalized boolean that drifts from `trial_end`
  and webhook updates ([[derive-dont-cache-derivable-ui-state]] applies server-side too). One dependency,
  applied at the content routers, keeps the gate in one place.
- *Alternative:* a stored `is_entitled` flag refreshed by a job — rejected: it goes stale exactly at trial
  expiry (no event fires when a clock passes a timestamp) and needs a scheduler this codebase lacks.

### D4 — Reuse `services/payments_razorpay.py`, extend it for Subscriptions + webhook-sig
Add `create_subscription(plan)` and `verify_webhook_signature(body, sig)` alongside the existing
`create_order` / `verify_signature`. Lifecycle/state logic lives in a new `services/subscription_service.py`
(and a `subscription_repository`), keeping the Razorpay-SDK surface thin and the domain logic testable
without the gateway.

### D5 — Trial-expiry is evaluated lazily, no scheduler
Because entitlement is computed per request (D3), an elapsed trial simply fails the check the next time the
learner hits gated content — no cron needed to "expire" trials. A follow-up may add a reminder email, but
correctness does not depend on it. (Matches the repo's existing boot-time-only purge posture; a scheduler
is a known gap tracked in the plan.)

### D6 — One active subscription row per learner
`subscriptions.user_id` is unique. Re-subscribing after a lapse updates the same row. Historical payment
records (invoices) are **not** modeled this round; the webhook logs charges but we don't build an invoice
table until it's needed.

## Risks / Trade-offs

- **[Access-gate over-blocks and locks everyone out]** → default `SUBSCRIPTION_ENFORCED=off`; grandfather
  pre-existing accounts; admin exemption; the gate is added to a listed set of content routers, not
  globally, so auth/profile/billing stay open. Ship disabled, enable only after a two-account manual pass.
- **[Missed/duplicated webhooks desync status]** → verify signature, process idempotently on event id, and
  make status transitions monotonic where possible; expose current status so support can reconcile. A
  `past_due` from a `halted` event is recoverable by the next successful `charged`.
- **[Money flows before observability exists]** → hard sequencing behind Gate 3; test-mode keys only;
  `payments_spike_enabled`-style prod-off guard extended to the subscription surface.
- **[Webhook path blocked at the edge]** → nginx must pass `/api/v1/payments/webhook` (same class as the
  WS block / trailing-slash traps in `CLAUDE.md`); documented in tasks and the committed nginx config.
- **[Secret sprawl]** → `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET` are server-side only, in `.env`,
  in the compose allowlist; never `NEXT_PUBLIC_*`, never returned in a response.
- **[Trial abuse: re-register for endless trials]** → acceptable for beta (email-verification + the
  registration rate-limit already raise the cost); a stronger device/email fingerprint is a follow-up.

## Migration Plan

1. Land code with `SUBSCRIPTION_ENFORCED=false` and no plan ids set → everything inert, zero behavior change.
2. Create Monthly + Yearly Plans in the Razorpay **test** dashboard; set plan ids + webhook secret in `.env`
   and the compose allowlist; register the webhook URL in the dashboard.
3. Rebuild backend; verify subscribe → webhook `activated` → status `active` end-to-end in test mode; verify
   forged-signature rejection and idempotent redelivery.
4. Manually verify the gate with two accounts (one entitled, one expired) with enforcement toggled on locally.
5. **Do not enable in production** until Gate 3 (observability + verified backups) is closed and real
   (live-mode) keys + pricing are a separate, deliberate decision. **Rollback** = flip `SUBSCRIPTION_ENFORCED`
   off (instant, no deploy) and, if needed, unset plan ids.

## Open Questions

- Live-mode pricing (the actual ₹ amounts) and whether yearly gets a discount — a business decision, set on
  the Razorpay Plans, not in code.
- Grace period after `past_due` before hard-blocking (0 days this round; a few days is friendlier — revisit
  with real data).
- Whether a lapsed learner keeps read access to *previously completed* lessons (currently: no, gate is all
  content). Revisit if it hurts retention.
