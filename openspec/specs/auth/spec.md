# Authentication Specification

## Purpose
This domain governs account creation, credential verification, session management, and role-based authorization for Praxis924. It issues and validates JWTs so the FastAPI backend can authenticate learners and admins, hashes passwords with bcrypt, seeds a bootstrap admin from environment variables, and drives the Next.js frontend's token storage, injection, and automatic refresh.
## Requirements
### Requirement: User registration
The system SHALL expose `POST /api/v1/auth/register` that creates a new `users` row from an email, password (8-72 chars), and full name, rejecting duplicate emails, and SHALL never return the password hash.

#### Scenario: New account is created
- **GIVEN** no `users` row exists with the submitted email
- **WHEN** a client `POST`s a `UserCreate` payload (`email`, `password` 8-72 chars, `full_name`) to `/api/v1/auth/register`
- **THEN** the repository hashes the password via bcrypt, inserts a `User` with `role = user` and `is_active = true`, and responds `201` with a `UserOut` body (no `password_hash`)

#### Scenario: Duplicate email is rejected
- **GIVEN** a `users` row already exists with the submitted email
- **WHEN** the same email is `POST`ed to `/api/v1/auth/register`
- **THEN** the endpoint raises `HTTPException` `400` with detail "The user with this email already exists."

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

### Requirement: JWT creation and validation
The system SHALL sign JWTs with `settings.SECRET_KEY` using HS256, stamping access tokens with `type: "access"` (expiring after `ACCESS_TOKEN_EXPIRE_MINUTES`) and refresh tokens with `type: "refresh"` (expiring after `REFRESH_TOKEN_EXPIRE_DAYS`), and SHALL resolve the current user from a Bearer access token via `get_current_user`.

#### Scenario: Access token authenticates a request
- **GIVEN** a request carries `Authorization: Bearer <token>` where the token decodes with `SECRET_KEY`/HS256, has `type == "access"`, and a `sub` that is a valid UUID of an active user
- **WHEN** `get_current_user` runs as a dependency
- **THEN** it returns the matching `User`

#### Scenario: Invalid, wrong-type, or inactive-user token is rejected
- **GIVEN** the token fails to decode, has `type != "access"`, has a non-UUID/missing `sub`, references a nonexistent user, or references a user with `is_active == false`
- **WHEN** `get_current_user` runs
- **THEN** it raises `AuthenticationError` (`401`, code `UNAUTHORIZED`)

### Requirement: Refresh token exchange
The system SHALL expose `POST /api/v1/auth/refresh` that validates a refresh token (`type == "refresh"`, valid `sub` UUID, active existing user) and returns a fresh access/refresh pair, rejecting anything else with `401`.

#### Scenario: Valid refresh token yields a new pair
- **GIVEN** a refresh token that decodes with `SECRET_KEY`, has `type == "refresh"` and a `sub` UUID for an active user
- **WHEN** the client `POST`s `{refresh_token}` to `/api/v1/auth/refresh`
- **THEN** the system returns a new `access_token` and `refresh_token` with `token_type: "bearer"` and `expires_in`

#### Scenario: Invalid or non-refresh token
- **GIVEN** the token fails to decode, has `type != "refresh"`, lacks `sub`, or points to a missing/inactive user
- **WHEN** the client `POST`s to `/api/v1/auth/refresh`
- **THEN** the system raises `AuthenticationError` (`401`) ("Invalid refresh token" or "User is inactive or no longer exists")

### Requirement: Password hashing
The system SHALL hash passwords with bcrypt (`get_password_hash` via `bcrypt.hashpw`/`gensalt`) and never store plaintext, and SHALL verify credentials with `bcrypt.checkpw`, returning `false` on any comparison error rather than raising.

#### Scenario: Password is hashed on user creation
- **GIVEN** a plaintext password in the user-creation payload
- **WHEN** `user_repository.create_user` (or `update_user` with a `password`) persists the user
- **THEN** only the bcrypt-derived `password_hash` is written to the `users.password_hash` column

#### Scenario: Verification tolerates malformed hashes
- **GIVEN** a stored hash that is malformed or a mismatched password
- **WHEN** `verify_password` is called
- **THEN** it returns `false` (catching exceptions) instead of raising

### Requirement: Role model and admin authorization guard
The system SHALL persist a `role` enum (`user` | `admin`, default `user`) on the `users` table and SHALL restrict admin-only endpoints via the `require_admin` dependency, which returns `403` for non-admin users.

#### Scenario: Non-admin blocked from admin routes
- **GIVEN** an authenticated user whose `role != UserRole.admin`
- **WHEN** a route depending on `require_admin` is invoked
- **THEN** the system raises `AuthorizationError` producing HTTP `403` (code `FORBIDDEN`, "Admin privileges are required for this operation")

#### Scenario: Admin passes the guard
- **GIVEN** an authenticated user with `role == UserRole.admin`
- **WHEN** a route depending on `require_admin` is invoked
- **THEN** the dependency returns the admin `User` and the route proceeds

### Requirement: Admin auto-seed on startup
The system SHALL, when both `ADMIN_EMAIL` and `ADMIN_PASSWORD` are set, seed an admin user on startup via `seed_admin`: creating one with `role = admin` if the email is absent, or promoting an existing same-email user to `admin` if present, and SHALL do nothing when either variable is empty.

#### Scenario: Admin created from environment
- **GIVEN** `ADMIN_EMAIL` and `ADMIN_PASSWORD` are set and no user has that email
- **WHEN** `seed_admin` runs at startup
- **THEN** it creates a `User` with that email, `role = admin`, `experience_level = senior`, and `full_name` from `ADMIN_FULL_NAME` (default "Platform Admin")

#### Scenario: Existing user promoted to admin
- **GIVEN** a user already exists with `ADMIN_EMAIL` but `role != admin`
- **WHEN** `seed_admin` runs
- **THEN** it sets that user's `role = admin` and commits; if `ADMIN_EMAIL` or `ADMIN_PASSWORD` is empty, `seed_admin` returns without changes

### Requirement: Frontend token storage, injection, and refresh
The frontend SHALL persist the access token, refresh token, and user profile in `localStorage` (via the Zustand `useAuthStore`), inject `Authorization: Bearer <token>` on outgoing `apiClient` requests, and on a `401` attempt one silent refresh against `/auth/refresh`, clearing auth and redirecting to `/login` only if refresh fails for a previously logged-in user.

#### Scenario: Token injected and role-based redirect after login
- **GIVEN** a successful login returning an access/refresh pair and a `/users/me` profile
- **WHEN** `setAuth` stores the tokens and profile
- **THEN** `apiClient`'s request interceptor adds `Authorization: Bearer <token>` to subsequent calls, and the login page routes admins to `/admin`, un-onboarded learners to `/onboarding`, and others to `/dashboard`

#### Scenario: Automatic refresh on 401
- **GIVEN** an API call returns `401` and a `refreshToken` is present in the store
- **WHEN** the response interceptor runs (once, guarded by `_retry`)
- **THEN** it POSTs the refresh token to `/auth/refresh`, saves the new tokens, and retries the original request; if the refresh fails it calls `clearAuth` and redirects to `/login`, while a guest with no refresh token is not redirected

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

