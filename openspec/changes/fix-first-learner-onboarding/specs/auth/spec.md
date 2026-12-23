## MODIFIED Requirements

### Requirement: User registration
The system SHALL expose `POST /api/v1/auth/register`. It creates a new `users` row from an email, a password of 10–72 characters, and a full name, and SHALL never return the password hash. To avoid account enumeration, the response SHALL be byte-identical whether or not the email is already registered. When it is already registered, the address owner SHALL be notified by email instead. Registration SHALL be rate-limited per IP (`REGISTER_MAX_PER_IP` per `REGISTER_WINDOW_MINUTES`).

The register page SHALL auto-login after registering and route to `/onboarding`. If that auto-login is refused because the email is unverified (`REQUIRE_VERIFIED_EMAIL_FOR_LOGIN=true`), the page SHALL show a "check your inbox to verify your email" screen with a resend option. It SHALL NOT show the "already have an account" message. The ambiguous "already have an account? log in" message SHALL be shown only for a credential failure.

#### Scenario: New account is created
- **WHEN** a client posts a valid `UserCreate` payload for an unregistered email
- **THEN** a `User` with `role = user` is created, a trial is started, a verification email is sent, and the response is `201` with the uniform sign-up acknowledgement

#### Scenario: Duplicate email gets the identical response
- **WHEN** the same email is posted again
- **THEN** the response status and body are identical to a new sign-up, no second user is created, and the existing owner is emailed

#### Scenario: Unverified auto-login shows verify screen
- **WHEN** `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN=true` and a learner registers a new email
- **THEN** the register page shows the check-your-inbox screen, not "We couldn't sign you in. If you already have an account…"

### Requirement: Email delivery with dev fallback
The system SHALL send email via SMTP when `SMTP_HOST` is configured. Otherwise it SHALL log the email content instead of sending it, so verification flows work without external configuration in local development. In production (`ENV=production`), when `REQUIRE_SMTP_IN_PRODUCTION` is true (the default), the backend SHALL refuse to start if `SMTP_HOST` is unset. When it is false, the backend SHALL log a prominent warning at startup and on every suppressed send.

#### Scenario: SMTP not configured falls back to logging
- **WHEN** `ENV` is not production, `SMTP_HOST` is empty, and a verification email is sent
- **THEN** the email is logged rather than sent, and the calling request still succeeds

#### Scenario: Production without SMTP fails fast
- **WHEN** `ENV=production`, `REQUIRE_SMTP_IN_PRODUCTION=true`, and `SMTP_HOST` is empty
- **THEN** backend startup aborts with an error naming `SMTP_HOST`

## ADDED Requirements

### Requirement: Verification link works from any browser state
Opening an email-verification link while signed out SHALL either verify the email directly, because the token itself identifies and binds the user and email, or send the learner to login and return them to the same link after login so it completes. Opening it while signed in as a different user SHALL show an explicit "this link is for another account" message. After success, the page SHALL offer to continue to the learner's journey (or onboarding if not finished), not only to Profile.

#### Scenario: Signed-out learner opens the link
- **WHEN** a learner who is not signed in opens a valid verification link
- **THEN** their email ends up verified without them having to find and reopen the link

#### Scenario: Different account
- **WHEN** a signed-in user opens a verification link issued for another user
- **THEN** the page says the link belongs to another account and nothing is verified
