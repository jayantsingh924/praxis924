## ADDED Requirements

### Requirement: Free trial on registration
The system SHALL grant every newly registered learner a free trial of `SUBSCRIPTION_TRIAL_DAYS`
(default 7) days, with no payment method required. Registration SHALL create a subscription record
with status `trialing` and `trial_end = now + trial days`. Accounts that existed before this change
SHALL be treated as entitled (grandfathered) so enabling the feature never locks out an existing learner.

#### Scenario: New learner receives a trial
- **WHEN** a learner completes registration
- **THEN** a subscription row is created with status `trialing` and `trial_end` set 7 days ahead
- **AND** the learner can access all subscriber-only content until `trial_end`

#### Scenario: Trial requires no card
- **WHEN** registration creates the trial
- **THEN** no Razorpay subscription is created and no payment method is collected

#### Scenario: Grandfathered account stays entitled
- **WHEN** the feature is enabled and a learner who registered before this change signs in
- **THEN** they are treated as entitled and are not blocked by the access gate

### Requirement: Subscription plans
The system SHALL offer exactly two plans, `monthly` and `yearly`, each mapped to a Razorpay Plan id
supplied via configuration (`RAZORPAY_PLAN_ID_MONTHLY`, `RAZORPAY_PLAN_ID_YEARLY`). The system SHALL
NOT hardcode prices in source — price is defined on the Razorpay Plan.

#### Scenario: Plan choices are exposed
- **WHEN** a learner opens the billing page
- **THEN** the monthly and yearly plans are shown with their price read from Razorpay/config, not hardcoded

#### Scenario: Unknown plan is rejected
- **WHEN** a create-subscription request names a plan other than `monthly` or `yearly`
- **THEN** the request is rejected with a validation error and no Razorpay call is made

### Requirement: Create a paid subscription
The system SHALL create a Razorpay Subscription (Subscriptions API, not one-time Orders) for the
authenticated learner against the chosen plan, and return the fields the browser needs to complete
checkout. `KEY_SECRET` SHALL be used only server-side and never returned.

#### Scenario: Learner subscribes
- **WHEN** an authenticated, enabled learner requests a subscription for the `monthly` plan
- **THEN** the server creates a Razorpay subscription and returns its id plus the publishable key
- **AND** the local subscription row records the `razorpay_subscription_id`

#### Scenario: Secret never leaves the server
- **WHEN** any subscription or checkout response is returned
- **THEN** it contains the publishable key id but never the key secret or webhook secret

### Requirement: Webhook is the source of truth for status
The system SHALL expose `POST /api/v1/payments/webhook`, verify Razorpay's webhook signature (HMAC
using `RAZORPAY_WEBHOOK_SECRET`) before trusting any event, and update subscription `status` /
`current_period_end` from lifecycle events (`subscription.activated`, `subscription.charged`,
`subscription.halted`, `subscription.cancelled`, `subscription.completed`). Browser-reported outcomes
SHALL NOT be trusted to activate a subscription. Webhook processing SHALL be idempotent — a redelivered
event MUST NOT double-apply.

#### Scenario: Valid activation event
- **WHEN** a `subscription.activated` event arrives with a valid signature
- **THEN** the matching subscription row is set to `active` with the new `current_period_end`

#### Scenario: Forged webhook rejected
- **WHEN** a webhook arrives whose signature does not match `RAZORPAY_WEBHOOK_SECRET`
- **THEN** the request is rejected with 400 and no subscription state changes

#### Scenario: Payment failure lapses the subscription
- **WHEN** a `subscription.halted` event arrives with a valid signature
- **THEN** the subscription status becomes `past_due` and the learner loses content access

#### Scenario: Duplicate delivery is idempotent
- **WHEN** the same webhook event id is delivered twice
- **THEN** the second delivery makes no additional state change

### Requirement: Entitlement model
The system SHALL define a learner as **entitled** when they have a subscription with status `trialing`
(and `trial_end` in the future) or `active`. Admins SHALL always be entitled. `past_due`, `cancelled`,
`expired`, and an elapsed trial SHALL NOT be entitled.

#### Scenario: Active subscriber is entitled
- **WHEN** a learner has an `active` subscription
- **THEN** entitlement checks pass

#### Scenario: Expired trial is not entitled
- **WHEN** a learner's status is `trialing` but `trial_end` is in the past
- **THEN** entitlement checks fail

#### Scenario: Admin is always entitled
- **WHEN** an admin user is checked for entitlement
- **THEN** the check passes regardless of any subscription row

### Requirement: Subscription status endpoint
The system SHALL expose a read endpoint returning the current learner's plan, status, `trial_end`, and
`current_period_end`, so the UI can render a trial countdown, an active badge, or a paywall.

#### Scenario: Learner reads their status
- **WHEN** an authenticated learner requests their subscription status
- **THEN** the response includes plan, status, trial_end and current_period_end for that learner only

### Requirement: Enablement guardrails
The paid flow and the access gate SHALL be governed by `SUBSCRIPTION_ENFORCED`, defaulting to **off**.
When off, entitlement is not enforced (no learner is blocked) and the platform behaves as it does today.
Razorpay keys SHALL be test-mode; the payment surface SHALL remain inert in production until the
security/hardening gate is closed.

#### Scenario: Enforcement off leaves access open
- **WHEN** `SUBSCRIPTION_ENFORCED` is false
- **THEN** all learners can access content regardless of subscription status

#### Scenario: Inert without configuration
- **WHEN** the Razorpay plan ids or webhook secret are unset
- **THEN** subscribe and webhook endpoints return 503 rather than partially operating
