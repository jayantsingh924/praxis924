## ADDED Requirements

### Requirement: Content access requires an entitlement
When `SUBSCRIPTION_ENFORCED` is on, the system SHALL require an active-or-trialing subscription
(the entitlement defined by the `subscription-billing` capability) before serving subscriber-only
learner content — lesson bodies, the practice workspace, the coding challenge, and Lucy. Requests
without an entitlement SHALL be refused with a distinct "subscription required" response (HTTP 402 /
coded error) that the frontend renders as a paywall, not a generic error. Admins SHALL be exempt.
Authentication, profile, billing/subscribe, and public marketing/catalogue pages SHALL remain
accessible without an entitlement so a lapsed learner can still sign in and pay.

#### Scenario: Entitled learner reads a lesson
- **WHEN** enforcement is on and a `trialing` or `active` learner opens a published lesson
- **THEN** the lesson content is served normally

#### Scenario: Unentitled learner is paywalled
- **WHEN** enforcement is on and a learner with an expired trial and no active subscription opens a lesson
- **THEN** the request is refused with a "subscription required" (402/coded) response
- **AND** the frontend shows a paywall linking to the billing page

#### Scenario: Lapsed learner can still reach billing
- **WHEN** an unentitled learner navigates to the billing/subscribe page or the login flow
- **THEN** access is allowed so they can pay or authenticate

#### Scenario: Enforcement off is transparent
- **WHEN** `SUBSCRIPTION_ENFORCED` is off
- **THEN** content is served exactly as before, with no entitlement check
