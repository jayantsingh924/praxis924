## ADDED Requirements

### Requirement: Messaging is the social hub — discover, follow, and profile
The system SHALL let a user discover and search other users, follow/unfollow them, view a person's lite social profile (identity, follow state, and follower/following lists with follow-from-there), and start a conversation — all from within the messaging surface, without a separate People section. The follow graph's behavior is unchanged; messaging is the place it is surfaced.

#### Scenario: Discover and search people from messaging
- **GIVEN** a user in the messaging surface
- **WHEN** they browse (no query) or type a search
- **THEN** matching/available people are listed, each with their follow state and an action to follow or message

#### Scenario: View a person's profile in a panel
- **GIVEN** a person shown anywhere in messaging (search, discover, a conversation, or a followers/following list)
- **WHEN** the user opens that person
- **THEN** a profile panel shows their identity, a Follow/Unfollow control, their follower/following counts (openable to lists), and a Message action — without navigating away from messaging

#### Scenario: Follow, then message once mutual
- **GIVEN** a person the user does not yet mutually follow
- **WHEN** the user follows them and the other has (or later) followed back
- **THEN** the Message action becomes enabled and starts (or opens) the 1-on-1 conversation; until mutual, Message is not available and the reason is indicated

#### Scenario: Follow from a followers/following list
- **GIVEN** a person's followers or following list opened from their profile
- **WHEN** the user follows someone in that list
- **THEN** the follow is applied and reflected in that row, consistent with following from anywhere else

### Requirement: The standalone People section is retired without breaking links
The system SHALL remove the standalone People navigation entry and SHALL redirect the former People routes into the messaging surface so existing links/bookmarks continue to work rather than 404.

#### Scenario: People nav entry is gone
- **GIVEN** the app navigation
- **WHEN** a user views it
- **THEN** there is no separate "People" entry; discovery/following/profiles are reached through messaging

#### Scenario: Old People links still resolve
- **GIVEN** a bookmarked or shared `/people` or `/people/{id}` link
- **WHEN** it is opened
- **THEN** the user is redirected into the messaging surface (not shown a 404)
