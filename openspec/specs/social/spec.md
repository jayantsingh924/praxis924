# social Specification

## Purpose
TBD - created by archiving change document-social-achievements-activity. Update Purpose after archive.
## Requirements
### Requirement: Directional follow and unfollow
The system SHALL let an authenticated user follow or unfollow another active user via
`POST /api/v1/social/{user_id}/follow` and `DELETE /api/v1/social/{user_id}/follow`, persisting
a directional `user_follows` row unique on `(follower_id, followee_id)`. Following oneself
SHALL be rejected with a validation error; following a missing or inactive user SHALL return
`404`.

#### Scenario: Following another user creates a follow row
- **GIVEN** an authenticated user who does not already follow `user_id`
- **WHEN** they `POST /api/v1/social/{user_id}/follow`
- **THEN** a `user_follows` row is created (or is a no-op if it already existed) and the
  response returns `FollowCounts` for the followee

#### Scenario: Self-follow is rejected
- **GIVEN** an authenticated user
- **WHEN** they `POST /api/v1/social/{their_own_id}/follow`
- **THEN** the system raises a validation error and no row is created

#### Scenario: Following a missing or inactive user
- **GIVEN** a `user_id` that does not exist or belongs to an inactive user
- **WHEN** it is `POST`ed to `/social/{user_id}/follow`
- **THEN** the system responds `404`

#### Scenario: Unfollowing removes the relationship
- **GIVEN** an authenticated user currently following `user_id`
- **WHEN** they `DELETE /api/v1/social/{user_id}/follow`
- **THEN** the `user_follows` row is deleted and the response returns updated `FollowCounts`
  for the followee

### Requirement: Remove a follower
The system SHALL let an authenticated user remove someone who follows them via
`DELETE /api/v1/social/me/followers/{follower_id}`, deleting the reverse-direction
`user_follows` row and returning the caller's own `FollowCounts`.

#### Scenario: Caller removes one of their followers
- **GIVEN** `follower_id` currently follows the authenticated caller
- **WHEN** the caller calls `DELETE /api/v1/social/me/followers/{follower_id}`
- **THEN** that `user_follows` row is deleted and the response returns the caller's updated
  `FollowCounts`

### Requirement: Follower and following lists and counts
The system SHALL expose follow counts via `GET /api/v1/social/me/counts` and
`GET /api/v1/social/{user_id}/counts`, and follower/following member lists via
`GET /api/v1/social/{user_id}/followers` and `GET /api/v1/social/{user_id}/following`, each
member annotated with `is_following` relative to the calling user.

#### Scenario: Listing followers annotates relationship to the caller
- **GIVEN** an authenticated caller viewing `user_id`'s followers list
- **WHEN** they `GET /api/v1/social/{user_id}/followers`
- **THEN** each returned `PublicUserOut` has `is_following` set to whether the *caller*
  (not `user_id`) follows that listed user

### Requirement: User search
The system SHALL expose `GET /api/v1/social/search?q=` (min 2 characters) that returns active
users whose `full_name` or `email` matches (case-insensitive substring), excluding the caller,
limited to 20 results, each annotated with `is_following`.

#### Scenario: Searching by partial name
- **GIVEN** at least one active user whose `full_name` contains the query substring
- **WHEN** an authenticated user `GET`s `/social/search?q=<substring>` (length >= 2)
- **THEN** matching active users (excluding the caller) are returned as `PublicUserOut`,
  each with `is_following` reflecting the caller's relationship to them

### Requirement: Public profile lookup
The system SHALL expose `GET /api/v1/social/{user_id}` returning a `PublicUserOut` (name,
avatar, target role, `is_following`) for any active user, excluding email/phone, and
returning `404` for a missing or inactive user.

#### Scenario: Viewing another active user's public profile
- **GIVEN** an active `user_id`
- **WHEN** an authenticated caller `GET`s `/social/{user_id}`
- **THEN** the response contains name/avatar/target-role and `is_following`, but never email
  or phone

### Requirement: Public achievements and progress
The system SHALL expose `GET /api/v1/social/{user_id}/achievements` (the target user's full
achievement catalog with unlock state) and `GET /api/v1/social/{user_id}/progress` (their
`PublicUserOut`, overall `ProgressSummaryOut`, and per-framework `FrameworkProgressOut` list)
to any authenticated caller, with no additional privacy restriction, returning `404` for a
missing or inactive target user.

#### Scenario: Viewing another user's achievements and progress
- **GIVEN** an active `user_id` with some unlocked achievements and completed lessons
- **WHEN** an authenticated caller `GET`s `/social/{user_id}/achievements` and
  `/social/{user_id}/progress`
- **THEN** both endpoints return data for `user_id` regardless of any relationship (follow or
  otherwise) between the caller and `user_id`

### Requirement: Followed-users activity feed
The system SHALL expose `GET /api/v1/social/feed` returning recent activity (lesson
completions and passed challenges) belonging to the users the caller follows, derived from
existing progress data rather than a separate activity log, capped at a bounded page size.

#### Scenario: Learner follows active peers
- **WHEN** a learner requests their feed and one or more followed users have recent
  completed lessons or passed challenges
- **THEN** the feed returns those events ordered most-recent-first, capped to a bounded
  page size, each identifying the peer and the activity

#### Scenario: Learner follows no one, or followed peers have no activity
- **WHEN** a learner requests their feed and either follows nobody or their followed
  peers have no qualifying activity
- **THEN** the feed returns an empty list, not an error

### Requirement: Social frontend surfaces live inside messaging
The frontend SHALL surface discovery, search, follow/unfollow, and profile viewing through the
**messaging** surface rather than a standalone People section; the shape of that surface is
specified by the `direct-messaging` capability ("Messaging is the social hub" and "The standalone
People section is retired without breaking links"). This capability specifies only the social
behaviors that surface must preserve, wherever it renders them.

#### Scenario: Searching people is debounced and race-guarded
- **GIVEN** a signed-in learner browsing people
- **WHEN** they type a query
- **THEN** the call to `/social/search` is debounced, is sent unfiltered (roster browse) below 2
  characters and filtered at or above 2, and out-of-order responses for stale queries are
  discarded so a slow earlier request cannot overwrite newer results

#### Scenario: Removing a follower only on one's own list
- **GIVEN** a learner viewing their own followers list via the reusable follow-list modal
- **WHEN** they remove one of the listed followers
- **THEN** `DELETE /social/me/followers/{follower_id}` is called; viewing another user's
  followers list does not offer this removal action

