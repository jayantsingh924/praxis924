## MODIFIED Requirements

### Requirement: Login and token issuance
The system SHALL expose `POST /api/v1/auth/token` that verifies email + password and returns an access token, refresh token, `token_type` "bearer", `expires_in` (`ACCESS_TOKEN_EXPIRE_MINUTES * 60`), and a `session_id`, rejecting bad credentials or deactivated accounts with `401`. On a successful login, the system SHALL create a `user_sessions` row (`login_at`, `last_seen_at` = now, captured `ip_address` and `user_agent`) and return its id as `session_id`.

#### Scenario: Valid credentials return a token pair
- **GIVEN** an active user whose bcrypt password hash matches the submitted password
- **WHEN** the client `POST`s `{email, password}` to `/api/v1/auth/token`
- **THEN** the system returns `access_token`, `refresh_token`, `token_type: "bearer"`, `expires_in` in seconds, and `session_id`

#### Scenario: Wrong credentials or inactive account
- **GIVEN** the email is unknown, the password fails `verify_password`, or `user.is_active` is false
- **WHEN** the client `POST`s to `/api/v1/auth/token`
- **THEN** the system raises `AuthenticationError` producing HTTP `401` with an `{error: {code: "UNAUTHORIZED", message}}` body ("Incorrect email or password" or "This account has been deactivated")

#### Scenario: Successful login creates a session
- **GIVEN** valid login credentials for an active user
- **WHEN** `/api/v1/auth/token` succeeds
- **THEN** a `user_sessions` row is created capturing `login_at`, `last_seen_at`, `ip_address` (preferring `x-real-ip`/`x-forwarded-for`, else the request's client host), and `user_agent` (truncated to 512 characters), and its id is returned as `session_id`

## ADDED Requirements

### Requirement: Extended profile fields
The system SHALL store `phone` (optional, validated `^[0-9+\-\s()]{6,20}$`), `avatar_url`
(optional), and `email_verified` (boolean, default false) on the `users` table, added via the
Alembic migration `0003_profile_fields`, and SHALL allow a user to update their own `full_name`
and `phone` via the existing profile-update endpoint.

#### Scenario: Updating phone with an invalid format is rejected
- **GIVEN** an authenticated user submitting a profile update
- **WHEN** the `phone` value does not match `^[0-9+\-\s()]{6,20}$` or exceeds 20 characters
- **THEN** the update is rejected with a validation error and no change is persisted

### Requirement: Avatar upload
The system SHALL expose `POST /api/v1/users/me/avatar` (multipart `file`, authenticated)
accepting only `image/png`, `image/jpeg`, or `image/webp` content types and rejecting larger
than `MAX_AVATAR_BYTES` (default 2MB), storing the file at
`{UPLOAD_DIR}/avatars/{user_id}-{8charhex}{ext}` on local disk, and setting
`avatar_url = "/uploads/avatars/{filename}"` on the user.

#### Scenario: Valid image upload updates the avatar
- **GIVEN** an authenticated user uploading a PNG under the size cap
- **WHEN** they `POST /api/v1/users/me/avatar`
- **THEN** the file is saved under `{UPLOAD_DIR}/avatars/` and the user's `avatar_url` is
  updated to the new file's public path, returned in the response `UserOut`

#### Scenario: Disallowed content type or oversized file is rejected
- **GIVEN** an authenticated user uploading a file whose content type is not one of
  `image/png`, `image/jpeg`, `image/webp`, or whose size exceeds `MAX_AVATAR_BYTES`
- **WHEN** they `POST /api/v1/users/me/avatar`
- **THEN** the system raises a validation error and `avatar_url` is left unchanged

### Requirement: Email verification token issuance and confirmation
The system SHALL expose `POST /api/v1/users/me/email/verify/request` (authenticated) that
issues a JWT verification token (`sub` = user id, `email` = current email, `type` =
"email_verify", 24h expiry) and emails a confirmation link built from `FRONTEND_URL`, unless
the caller's email is already verified (in which case no email is sent). It SHALL expose
`POST /api/v1/users/me/email/verify/confirm` accepting `{token}` that validates the token's
signature, expiry, `type`, `sub` (must match the caller), and `email` (must match the caller's
current email), setting `email_verified = true` on success and raising a validation error
otherwise.

#### Scenario: Requesting verification when already verified is a no-op
- **GIVEN** an authenticated caller whose `email_verified` is already true
- **WHEN** they call `/users/me/email/verify/request`
- **THEN** the system returns a message indicating the email is already verified and sends no
  email

#### Scenario: Confirming a valid token verifies the email
- **GIVEN** a verification token issued for the caller's current email, not yet expired
- **WHEN** the caller `POST`s `{token}` to `/users/me/email/verify/confirm`
- **THEN** `email_verified` is set to true on the caller's user row and the updated `UserOut`
  is returned

#### Scenario: Token invalidated by an email change is rejected
- **GIVEN** a verification token issued for the user's previous email address
- **WHEN** the user has since changed their email and then submits that token to
  `/users/me/email/verify/confirm`
- **THEN** the system raises a validation error ("Verification link is invalid or has
  expired.") because the token's bound `email` no longer matches

### Requirement: Email delivery with dev fallback
The system SHALL send verification emails via SMTP when `SMTP_HOST` is configured, and SHALL
otherwise log the email content instead of sending it, so verification flows work without
external configuration in local development.

#### Scenario: SMTP not configured falls back to logging
- **GIVEN** `SMTP_HOST` is empty/unset
- **WHEN** `send_email` is called to deliver a verification email
- **THEN** the email is logged rather than sent over SMTP, and the calling request still
  succeeds
