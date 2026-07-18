## Why

A social/community layer (follow system, public profiles, achievements, activity/session
tracking, email verification, extended profile fields) has already been built and is sitting
as uncommitted working-tree changes. It was implemented without an OpenSpec proposal, so there
is no spec-of-record for its behavior. This change backfills that documentation so the
capability contracts exist before the code is committed, and so future changes to this area
go through the normal propose → apply → archive flow.

## What Changes

- Add a directional follow system: follow/unfollow, follower/following lists, follow counts,
  user search — all exposed as public-ish data (no privacy toggle) once a user is authenticated.
- Add public learner profile views: another user's achievements and progress summary
  (overall + per-framework) are visible to any authenticated user via `/social/{user_id}/*`.
- Add a fixed, non-configurable achievement catalog (9 achievements) evaluated synchronously
  against progress/follow state and persisted as one-way unlocks (never revoked).
- Wire achievement re-sync into existing flows: follow, lesson-completion toggle, and exercise
  attempt recording each trigger a re-check for the acted-on user.
- Add session/time-tracking: a `UserSession` row created on login (IP + user agent captured),
  a heartbeat endpoint that accumulates elapsed time (capped per tick) into per-lesson
  `LessonTimeSpent`, and an explicit session-end endpoint.
- Add email verification: JWT-based verification token (24h expiry, self-invalidating on email
  change), request/confirm endpoints, and an `email_verified` flag on the user. Email delivery
  falls back to logging when SMTP is not configured (same dev-fallback pattern as the LLM
  providers).
- Extend the user profile with `phone`, `avatar_url`, `email_verified` (migration
  `0003_profile_fields`) and an avatar upload endpoint (local disk storage, image-only, 2MB cap).
- Add frontend surfaces: `/people` (search + follow toggle), `/people/[userId]` (public profile),
  `/profile` (self-service profile/avatar/verification), `/verify-email` (confirm flow),
  `FollowListModal`, `AchievementGrid`/`achievement-badge`.
- Add an admin-facing per-learner activity report: `GET /admin/users/{id}/activity` (login
  sessions with duration/IP, per-lesson time spent, a merged chronological timeline of
  logins/logouts/completions/exercise attempts, and rollup totals), surfaced on the admin user
  detail page with a client-side PDF export (`jspdf`).

## Capabilities

### New Capabilities
- `social`: directional follow/unfollow, follower/following lists and counts, user search, and
  public read access to another user's achievements and progress summary.
- `achievements`: fixed achievement catalog, threshold evaluation, one-way unlock persistence,
  and the sync triggers that re-check it.
- `activity-tracking`: login-created sessions, heartbeat-based elapsed-time accumulation per
  lesson, and explicit session end.

### Modified Capabilities
- `auth`: login now creates a `UserSession` row and returns `session_id` in the token response;
  adds `phone`, `avatar_url`, `email_verified` user fields, an avatar upload endpoint, and
  email-verification token issuance/request/confirm endpoints.
- `progress`: lesson-completion and exercise-attempt recording now trigger achievement
  re-evaluation for the learner; adds a `GET /progress/achievements` endpoint.

## Impact

- Backend: new `api/v1/social.py`, `api/v1/activity.py`; new models `follow.py`, `achievement.py`,
  `activity.py`; new repositories/services for follow and achievements; new `email_service.py`;
  modifications to `auth.py`, `users.py`, `progress.py`, `security.py`, `api/v1/__init__.py`,
  `models/user.py`, `schemas/user.py`; adds a `GET /admin/users/{id}/activity` endpoint to
  `admin_users.py` (reads the new `UserSession`/`LessonTimeSpent` models — no new persistence
  of its own).
  `config.py` also gains this change's SMTP (`SMTP_*`, `FRONTEND_URL`) and upload
  (`UPLOAD_DIR`, `MAX_AVATAR_BYTES`) settings, interleaved in the same diff hunks as the
  unrelated `NVIDIA_API_KEY`/`NVIDIA_MODEL` addition — see `design.md` Non-Goals; that hunk
  belongs to a separate `llm-providers` change, not this one.
- Database: new tables `user_follows`, `user_achievements`, `user_sessions`,
  `lesson_time_spent`; migration `0003_profile_fields` adds `phone`, `avatar_url`,
  `email_verified` to `users`; migration `0004_session_active_seconds` adds
  `active_seconds` to `user_sessions`.
- Frontend: new routes `people/`, `people/[userId]`, `profile/`, `verify-email/`; new
  components `follow-list-modal.tsx`, `achievement-badge.tsx`; new services
  `social-service.ts`, `activity-service.ts`; extends `admin-users-service.ts` and
  `admin/users/[userId]/page.tsx` with the activity report UI, plus `frontend/src/utils/
  user-activity-report.ts` (client-side PDF export via the new `jspdf` dependency).
- Infra: `docker-compose.yml` adds an `uploads` named volume (avatar persistence) and SMTP env
  passthrough for the backend service; `backend/Dockerfile` creates `/app/uploads`; `next.config.js`
  rewrites `/uploads/:path*` to the backend's `StaticFiles` mount; `.env.example` documents the new
  `SMTP_*`/`FRONTEND_URL` vars. (`docker-compose.yml` and `.env.example` also carry the unrelated
  NVIDIA hunks noted above.)
- No breaking changes to existing published APIs; all additions are new endpoints/fields or
  additive hooks into existing flows.
