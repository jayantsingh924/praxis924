## ADDED Requirements

### Requirement: Notification on new follower
The system SHALL create a notification for a learner when another learner follows them,
reusing the existing follow action — no separate trigger or duplicate follow record is
introduced.

#### Scenario: Learner A follows Learner B
- **WHEN** Learner A calls the existing follow endpoint for Learner B
- **THEN** a notification of type `follow` is created for Learner B referencing Learner A
  as the actor, in addition to the existing follow relationship and achievement sync

#### Scenario: Unfollow does not notify
- **WHEN** Learner A unfollows Learner B
- **THEN** no notification is created

### Requirement: List and mark notifications read
A learner SHALL be able to retrieve their own notifications (most recent first) and mark
them as read, individually or all at once.

#### Scenario: Learner views notifications
- **WHEN** a learner requests their notification list
- **THEN** the response contains their notifications ordered newest-first, each indicating
  whether it has been read

#### Scenario: Learner marks all notifications read
- **WHEN** a learner marks all notifications as read
- **THEN** all of that learner's previously-unread notifications are marked read and
  subsequent list requests reflect the updated state

### Requirement: Followed-users activity feed
A learner SHALL be able to fetch a feed of recent activity (lesson completions and passed
challenges) belonging to the users they follow, reusing existing progress data rather than
a separate activity log.

#### Scenario: Learner follows active peers
- **WHEN** a learner requests their feed and one or more followed users have recent
  completed lessons or passed challenges
- **THEN** the feed returns those events ordered most-recent-first, capped to a bounded
  page size, each identifying the peer and the activity

#### Scenario: Learner follows no one, or followed peers have no activity
- **WHEN** a learner requests their feed and either follows nobody or their followed
  peers have no qualifying activity
- **THEN** the feed returns an empty list, not an error
