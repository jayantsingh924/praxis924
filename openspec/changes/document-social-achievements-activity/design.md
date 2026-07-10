## Context

This design documents an already-implemented set of features (working-tree changes, not yet
committed): a follow-based social layer, a fixed achievement catalog, session/time tracking,
email verification, and extended profile fields. Because the code already exists, this design
records the decisions as-built rather than proposing new ones — deviations from repo convention
are called out explicitly so they can be revisited if desired.

## Goals / Non-Goals

**Goals:**
- Capture the actual data model, endpoint contracts, and trigger points for social, achievements,
  and activity-tracking so they have a spec-of-record.
- Flag places where the implementation departs from documented conventions (e.g. Alembic vs.
  create_all) so reviewers can decide whether to adjust before commit.

**Non-Goals:**
- Redesigning any of the shipped behavior (e.g. adding privacy controls, async achievement
  evaluation, or a real activity/social feed). Those would be separate future proposals.
- Covering the unrelated `NVIDIA_API_KEY`/`NVIDIA_MODEL` config addition seen in the same diff —
  out of scope for this change; belongs to `llm-providers`.

## Decisions

- **New tables via `create_all`, not Alembic.** `user_follows`, `user_achievements`,
  `user_sessions`, `lesson_time_spent` are brand-new tables, so per `CLAUDE.md` they're picked up
  by `Base.metadata.create_all` on startup — consistent with the hybrid schema-change rule. Only
  the three *new columns on the existing `users` table* (`phone`, `avatar_url`, `email_verified`)
  correctly went through Alembic (`0003_profile_fields`), since `create_all` cannot alter existing
  tables.
- **Achievements are unlocked synchronously, in-request.** `sync_achievements` runs inline inside
  `follow_user`, `set_complete`, and `record_attempt` rather than via a background job/queue.
  Chosen for simplicity (no DBOS workflow, no message broker needed) given the catalog is small
  (9 fixed checks) and cheap to evaluate. Trade-off: adds a progress-summary recomputation to the
  hot path of lesson completion and exercise submission.

  Alternative considered: evaluate achievements lazily only when a user's achievement list is
  requested. Rejected because it would delay "unlock" feedback to the moment of the triggering
  action (e.g. a real-time toast on unlocking), which the frontend expects.
- **Achievement catalog is hardcoded, not DB-configurable.** `achievement_catalog.py` is a static
  list of 9 (key, label, threshold) tuples. Simpler than a DB-driven catalog; the cost is that
  adding/changing achievements requires a code deploy, not an admin action. Acceptable at current
  scale (no admin UI need was expressed for this).
- **Follow/achievements/progress are all public to any authenticated user, no privacy toggle.**
  `PublicUserOut` excludes email/phone but exposes name, avatar, achievements, and full progress
  summary to anyone logged in. This is an intentional MVP simplification, not an oversight — but
  it is a departure from typical PII-cautious defaults and should be flagged to the user/product
  owner before this ships to real users beyond a closed pilot.
- **Session tracking uses heartbeat + cap, not server-side timers.** `POST /activity/heartbeat`
  computes `elapsed = min(now - last_seen_at, 120s)` to avoid crediting time while a tab is
  suspended/backgrounded. Alternative (accurate wall-clock via WebSocket presence) was rejected
  as unnecessary complexity for a "time spent per lesson" metric that only needs to be
  approximately right.
- **Email verification token is stateless (JWT only, no DB row).** `create_email_verify_token`
  encodes `sub` + `email` + `type` + `exp`; there is no server-side allow-list or single-use
  invalidation. A token remains valid until its 24h expiry even after being consumed once (confirm
  is idempotent — re-confirming just re-sets the already-true flag). Binding `email` into the
  token payload makes it self-invalidate if the user changes their email before confirming.
- **Email delivery falls back to logging when `SMTP_HOST` is unset**, mirroring the existing
  LLM-provider dev-fallback pattern in this codebase — no external dependency required for local
  dev/CI.
- **Avatar storage is local disk (`{UPLOAD_DIR}/avatars/...`), not object storage.** Matches the
  single-EC2 deployment model in `docs/plans/aws-ec2-deployment-plan.md`; would need revisiting if
  the app ever moves to multi-instance/ephemeral compute.

## Risks / Trade-offs

- [No privacy controls on progress/achievements] → Mitigation: document clearly (this spec);
  revisit before onboarding non-trusted/public users.
- [Synchronous achievement sync on every lesson-complete/exercise-attempt call] → Mitigation:
  catalog is small and query-cheap today; if it grows, move to an async/queued evaluation.
- [Stateless verification token has no single-use revocation] → Mitigation: 24h expiry bounds
  exposure; low severity since confirming twice is a no-op, not a privilege escalation.
- [Local-disk avatar storage doesn't survive instance replacement] → Mitigation: data EBS volume
  already persists `UPLOAD_DIR` in prod per current infra; revisit if migrating off single-EC2.
- [Achievement catalog changes require a deploy] → Mitigation: acceptable at current scale;
  no user-facing urgency to make it admin-configurable yet.

## Migration Plan

No migration beyond what's already written: `0003_profile_fields` (Alembic) for the `users`
column additions; new tables are created automatically via `create_all` on next backend startup.
No rollback plan is needed beyond the standard `alembic downgrade` for `0003_profile_fields`,
since all other additions are purely additive tables/endpoints.

## Open Questions

- Should progress/achievements be visible to all authenticated users, or should a
  privacy/visibility setting be added before wider rollout?
- Should achievement definitions move to the database (admin-manageable) if the catalog is
  expected to grow or change often?
