Note: the implementation already exists in the working tree (uncommitted). These tasks are
verification/commit steps, not net-new build work — see `design.md` Non-Goals.

## 1. Verify backend against specs

- [x] 1.1 Confirm `social.py` endpoints match `specs/social/spec.md` (self-follow rejection,
      404s on missing/inactive users, `is_following` computed relative to the caller) — matches
- [x] 1.2 Confirm `achievement_service.sync_achievements`/`achievement_catalog.py` match
      `specs/achievements/spec.md` (9 thresholds, one-way unlock, race-safety via
      `unlock_many`) — spec corrected: `unlock_many` narrows but doesn't fully close the race
      window; a genuine race raises an integrity error rather than silently no-oping
- [x] 1.3 Confirm `activity.py` heartbeat/session-end logic matches
      `specs/activity-tracking/spec.md` (120s elapsed cap, ownership + ended-session checks) — matches
- [x] 1.4 Confirm `auth.py` login creates a `user_sessions` row and returns `session_id`
      per the `auth` delta spec — matches
- [x] 1.5 Confirm `users.py` avatar upload and email-verification endpoints match the `auth`
      delta spec (content-type/size checks, token `sub`/`email`/`type` validation) — matches
- [x] 1.6 Confirm `progress.py` triggers `sync_achievements` on lesson completion and
      exercise attempts, and that `GET /progress/achievements` re-syncs before responding — spec
      corrected: sync fires unconditionally on `set_complete` (both true and false), not only on true
- [x] 1.7 Confirm `admin_users.py`'s `GET /{user_id}/activity` matches the `activity-tracking`
      delta spec — matches; was missing from the original proposal's Impact list (added), along
      with its frontend (`admin-users-service.ts`, `admin/users/[userId]/page.tsx`,
      `user-activity-report.ts`, `jspdf` dep) and infra (`uploads` volume, SMTP env, `/uploads`
      rewrite) — see updated `proposal.md`

## 2. Verify database state

- [x] 2.1 Confirm `user_follows`, `user_achievements`, `user_sessions`, `lesson_time_spent`
      are created via `create_all` (models imported in `main.py`) — confirmed all 4 model
      classes imported at `backend/app/main.py:35-37`
- [x] 2.2 Run `alembic upgrade head` and confirm `0003_profile_fields` and
      `0004_session_active_seconds` apply cleanly — verified against the running stack
      (`alembic current` reported head at `0004_session_active_seconds`); `0004` (also
      untracked, not previously covered by this change) adds `active_seconds` to
      `user_sessions` — spec updated to document it

## 3. Verify frontend against specs

- [x] 3.1 Exercise `/people` search + follow/unfollow flow — verified at the API layer the
      page calls (`/social/search`, follow/unfollow) against the live backend with two
      throwaway test accounts; not driven through an actual browser session
- [x] 3.2 Exercise `/people/[userId]` public profile (achievements, progress, follower
      removal) — verified underlying `/social/{user_id}/achievements` and `/counts` calls
      (self-follow rejected, `first_follower` unlocked correctly); not driven in-browser
- [x] 3.3 Exercise `/profile` (avatar upload, phone update, email verification request) —
      verified via the live API: PNG upload succeeds and sets `avatar_url`, non-image content
      type is rejected (422), verification email is sent and logged (SMTP unset)
- [x] 3.4 Exercise `/verify-email?token=` confirm flow — verified the confirm endpoint sets
      `email_verified=true` and a second request short-circuits with "Email already
      verified."; the logged-out-user UI case (`/verify-email` requires a stored auth token)
      was not driven in-browser
      NOTE: none of 3.1-3.4 were driven through an actual browser session (no browser tool
      available this pass) — the underlying API contracts each page calls were exercised
      directly instead, which covers the spec's behavioral claims but not frontend rendering.

## 4. Flag open risks to the user

- [x] 4.1 No-privacy-controls decision flagged to the user (see chat) — progress/achievements
      are visible to any authenticated user with no opt-out; needs an explicit product
      decision before wider rollout
- [x] 4.2 Confirmed `SMTP_HOST` is currently unset — verification emails fall back to being
      logged, not actually delivered; flagged to the user as needing real SMTP config before
      email verification works for real users

## 5. Commit and sync specs

- [ ] 5.1 Commit the reviewed working-tree changes (backend + frontend + migration). BLOCKED:
      `config.py`, `docker-compose.yml`, `.env.example` each interleave this change's SMTP/upload
      hunks with an unrelated NVIDIA-provider hunk in the same diff — user chose to hold off on
      committing until that's resolved (split via `git add -p`, or accept a mixed commit with the
      NVIDIA addition called out) rather than deciding unilaterally. The undocumented admin
      challenge-management diff (`admin.py` challenge routes, `challenge_repository.py`,
      `challenge_service.py`, `ChallengesSection.tsx`) is a separate feature entirely and is
      excluded from this change's commit regardless.
- [ ] 5.2 Run `/opsx:sync` (or `/opsx:archive`) to merge these delta specs into
      `openspec/specs/` and file this change into `openspec/changes/archive/`
