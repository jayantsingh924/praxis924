## Context

Builds on `add-pwa-support` (service worker foundation) and reuses the existing in-app
notification infrastructure (`Notification` model, `notification_service.py`,
`achievement_service.sync_achievements_and_notify`) that already fires at the two events this
change targets (new follower, achievement unlock), plus the existing DBOS durable-workflow
infrastructure for the new streak-reminder trigger.

## Goals / Non-Goals

**Goals:**
- Add a second delivery channel (OS push) to trigger points that already exist, rather than
  inventing new notification logic.
- Keep the dev/no-keys-configured experience identical to how SMTP and the LLM providers
  already degrade — a missing `VAPID_*` config should silently skip push delivery, not error.

**Non-Goals:**
- Per-notification-type opt-out granularity (e.g. "notify me on follows but not achievements")
  — v1 is a single on/off push-permission toggle; per-type preferences can be a follow-up if
  requested.
- Rich notification actions (reply/snooze buttons) or images — plain title/body/click-to-open
  only.
- iOS push support beyond what Safari's PWA push implementation already provides natively (iOS
  16.4+ supports Web Push for installed PWAs the same way Android does) — no iOS-specific
  workaround needed, but note it requires the app to actually be installed on iOS (unlike
  Android/desktop, where push can work even without installing).

## Decisions

- **VAPID (`pywebpush`), not a third-party push service (FCM/OneSignal).** VAPID is the
  W3C-standard mechanism natively supported by every browser's Push API with no vendor
  dependency or external account — consistent with this app's preference for direct, minimal
  integrations (e.g. LLM providers called directly, not through an abstraction service).
- **Subscriptions stored per-endpoint, not per-user singleton.** A user may have push enabled on
  multiple devices/browsers; `push_subscriptions` is one row per subscription, delivery fans out
  to all of a user's rows. A `410 Gone`/`404` response from the push service on send indicates
  an expired subscription and SHALL trigger deleting that row (standard Web Push cleanup
  pattern).
- **Push delivery piggybacks on existing trigger functions rather than new call sites.**
  `notify_follow` and `sync_achievements_and_notify` already run at the right moments; adding a
  `push_service.send_to_user(...)` call inside them keeps the two channels (in-app + push) from
  drifting out of sync with each other.
- **Streak reminder uses DBOS**, matching the existing durable-workflow pattern for lesson
  generation, rather than a bare cron/APScheduler job — consistent with the rest of the
  backend's approach to scheduled/durable work.
- **New table via `create_all`**, not Alembic — `push_subscriptions` is a brand-new table, so
  per `CLAUDE.md`'s hybrid schema-change rule it's picked up automatically once the model is
  imported in `main.py`.

## Risks / Trade-offs

- [VAPID keys must be generated and kept secret] Losing the private key invalidates all
  existing subscriptions (users must re-subscribe) → Mitigation: generate once, store only in
  `.env` (git-ignored) per existing secrets convention; document the one-time
  `pywebpush`/`py-vapid` key-generation step in `.env.example`.
- [Streak-reminder scheduling needs a "who's about to lose their streak" query at some
  fixed check time] Naive per-user-timezone reminders aren't modeled (this app has no stored
  user timezone) → Mitigation: v1 sends reminders on a fixed UTC schedule (e.g. once daily);
  timezone-aware scheduling is a future refinement, not blocking this change.
- [Browser push subscription silently expires/changes] A stale `push_subscriptions` row causes
  a failed send → Mitigation: delete on `410`/`404` from the push service, as decided above.

## Migration Plan

New table only (`create_all`, no Alembic migration needed). No existing data affected. Safe to
deploy with `VAPID_*` unset (push simply never sends); generating and setting the keys is a
separate, non-blocking follow-up step.

## Open Questions

- Should push preference be a single global toggle in `/profile`, or should the frontend prompt
  for permission contextually (e.g. right after a user's first achievement unlock, when the
  value proposition is obvious)? Leaning toward an explicit `/profile` toggle for v1 — simpler,
  and avoids the poor UX of prompting for notification permission on page load.
