## MODIFIED Requirements

### Requirement: Admin per-learner activity report
The system SHALL expose `GET /api/v1/admin/users/{user_id}/activity` (admin-only) returning:
up to the 50 most recent `user_sessions` for that user (with `duration_seconds` sourced from
`active_seconds`, and `is_online` true when the session is unended and `last_seen_at` is within
90 seconds of now); up to the 50 lesson entries with the most `lesson_time_spent`; a merged,
reverse-chronological timeline (capped at 100 events) of logins, logouts, lesson completions,
and exercise attempts; and rollup totals (`session_count`, `total_login_seconds` summed over
ALL sessions — not just the capped 50 shown — `avg_session_seconds`, `last_login_at`,
`total_lesson_seconds`).

#### Scenario: Admin views a learner's activity report
- **GIVEN** an admin and a target user with session, lesson-time, completion, and attempt history
- **WHEN** the admin `GET`s `/api/v1/admin/users/{user_id}/activity`
- **THEN** the response includes capped `sessions`/`lesson_time`/`timeline` lists plus totals
  computed over the user's full history, and this response feeds the canonical
  `GET /api/v1/admin/users/{user_id}/report` (`learner-report` capability) rather than being
  independently re-derived into a grade or a merged "last activity" figure by any client —
  the frontend's PDF export renders from that canonical report, not from ad hoc client-side
  computation over these raw totals
