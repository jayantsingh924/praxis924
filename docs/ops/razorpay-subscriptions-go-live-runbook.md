# Runbook — Take Razorpay subscriptions live

**Goal:** turn the (already-built, ships-disabled) subscription billing on in production
safely, so learners get a free trial and then a paywall, with recurring Razorpay charges.

**Model:** "sab paid after trial" — a new learner gets `SUBSCRIPTION_TRIAL_DAYS` of free
access, then gated content returns a 402 paywall until they subscribe. Trials are app-side
(no card); recurring billing is Razorpay Subscriptions against two dashboard Plans.

> ⚠️ Two independent switches, do not confuse them:
> - `SUBSCRIPTION_ALLOW_PRODUCTION` — **availability** of the paid surface in prod (the
>   go-live guard). Default OFF so a stray live key can never start charging.
> - `SUBSCRIPTION_ENFORCED` — the **paywall** itself. Default OFF so nobody is ever blocked.
>
> Turn them on in that order, and flip `SUBSCRIPTION_ENFORCED` back to `false` to instantly
> un-paywall the whole platform without touching Razorpay.

---

## Part A — Razorpay dashboard (only the owner can do this; needs live KYC)

1. **Activate the account** for Live mode (KYC approved). Everything below is done in the
   **Live** dashboard, not Test.
2. **Create two Plans** (Subscriptions → Plans): one **monthly**, one **yearly**, each with the
   price/currency you want. Copy each **Plan ID** (`plan_...`). *The Plan holds the real amount —
   our code only references the id.*
3. **Generate Live API keys** (Settings → API Keys): `Key Id` + `Key Secret`.
4. **Create a webhook** (Settings → Webhooks):
   - URL: `https://<your-domain>/api/v1/payments/webhook`
   - Secret: a strong random string (this becomes `RAZORPAY_WEBHOOK_SECRET`).
   - Active events (must match what the backend maps): `subscription.activated`,
     `subscription.charged`, `subscription.halted`, `subscription.cancelled`,
     `subscription.completed`.

## Part B — Configure the box

On the production server's `.env` (git-ignored, survives deploys):

```
RAZORPAY_KEY_ID=rzp_live_xxx
RAZORPAY_KEY_SECRET=xxx
RAZORPAY_PLAN_ID_MONTHLY=plan_xxx
RAZORPAY_PLAN_ID_YEARLY=plan_yyy
RAZORPAY_WEBHOOK_SECRET=<the webhook secret from A.4>
SUBSCRIPTION_TRIAL_DAYS=7
SUBSCRIPTION_PRICE_MONTHLY_DISPLAY=₹499 / month     # cosmetic only
SUBSCRIPTION_PRICE_YEARLY_DISPLAY=₹4,999 / year      # cosmetic only
SUBSCRIPTION_ALLOW_PRODUCTION=true                   # lift the go-live guard
SUBSCRIPTION_ENFORCED=false                          # keep the paywall OFF for now
```

The `razorpay` Python SDK must be installed in the backend image (a missing SDK makes the
payment routes 503, not a crash). Restart the backend so it picks up the env:
`docker compose up -d backend`.

## Part C — Verify BEFORE enabling the paywall

With `SUBSCRIPTION_ALLOW_PRODUCTION=true` but `SUBSCRIPTION_ENFORCED=false`, the paid surface
is reachable but nobody is blocked — the safe state to test in.

1. **Availability:** `GET /api/v1/payments/subscription` (as a logged-in learner) returns
   `"enforced": false`. Billing page (`/billing`) shows the two plans + prices.
2. **Webhook reachable:** send a test event from the Razorpay dashboard → backend logs show it
   accepted (signature verified). A bad signature must 400.
3. **End-to-end (test learner):** subscribe with a real card (or Razorpay test card in a test
   run first). Confirm: checkout completes → within a few seconds the webhook flips status to
   `active` → **Admin → Subscriptions** lists the learner as *active* and shows the transaction.
4. **Cancel:** cancel from `/billing` → status shows *Cancelled — access until <period end>*;
   the learner keeps access until `current_period_end`.

## Part D — Enable the paywall

Only once C passes:

```
SUBSCRIPTION_ENFORCED=true
```
`docker compose up -d backend`. Now unentitled learners (trial expired, not subscribed) get a
402 paywall on gated content (lessons, practice, challenge, Lucy). Admins always pass.

## Rollback (instant, no Razorpay change)

Set `SUBSCRIPTION_ENFORCED=false` and restart the backend — the paywall disappears platform-wide
immediately; existing subscriptions and Razorpay are untouched. Setting
`SUBSCRIPTION_ALLOW_PRODUCTION=false` additionally makes the paid surface inert again.

---

## What is wired (so you know what "on" means)

- **Gate:** `require_entitlement` on content + chat routes (a NO-OP until `SUBSCRIPTION_ENFORCED`).
- **Trial:** granted at registration (`subscription_service.start_trial`, best-effort).
- **Activation/cancellation/renewal:** driven by the **webhook** (`apply_webhook_event`), never
  the browser. Razorpay is the system of record; our DB mirrors it.
- **Transactions:** each `subscription.charged` is recorded (`subscription_payments`) for the
  admin revenue view; idempotent by payment id.
- **Admin:** **Admin → Subscriptions** — status counts, captured revenue, subscriber table,
  per-learner transaction history. (Read-only; cancellations are learner- or Razorpay-driven.)
</content>
