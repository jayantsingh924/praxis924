# Lucy Usage Limits Specification

## Purpose
The system enforces a configurable per-learner daily limit on Lucy turns. A learner who reaches the limit is refused further turns until the window resets, and the refusal never consumes an LLM call. Counting is per learner — one learner's exhaustion never blocks another — and enforcement fails open: the counter is treated as a cache, so a counter-store outage degrades quota accuracy rather than taking Lucy down. A limit refusal reaches the client as a machine-readable, actionable state distinct from a provider failure, and the limit is enforced on every entry point that produces a Lucy turn, including non-REST callers.

## Requirements

### Requirement: Each learner has a daily Lucy usage limit
The system SHALL enforce a configurable per-learner daily limit on Lucy turns. A learner who has
reached the limit SHALL be refused further turns until the limit window resets, and the refusal
MUST NOT consume an LLM call.

#### Scenario: A learner under the limit is served
- **WHEN** a learner with usage below the daily limit sends a message
- **THEN** the turn proceeds normally
- **AND** their usage count for the day increases by one

#### Scenario: A learner at the limit is refused before any LLM call
- **WHEN** a learner who has reached the daily limit sends a message
- **THEN** the request is refused with a rate-limit response
- **AND** no LLM provider call is made for that turn

#### Scenario: The window resets
- **WHEN** the daily window rolls over for a learner who was previously at the limit
- **THEN** that learner can send messages again

### Requirement: The limit is per learner, not global
Usage counting SHALL be scoped to the individual learner. One learner reaching their limit MUST NOT
affect any other learner's ability to use Lucy.

#### Scenario: One learner's exhaustion does not block another
- **WHEN** learner A has reached the daily limit and learner B has not
- **THEN** learner B's messages are still served normally

### Requirement: Limit enforcement fails open
The usage counter SHALL be treated as a cache, not a system of record. If the counter store is
unavailable, requests SHALL be allowed rather than refused, so that a counter outage degrades
quota accuracy rather than taking Lucy down.

#### Scenario: Counter store is down
- **WHEN** the usage counter store is unreachable and a learner sends a message
- **THEN** the turn proceeds normally rather than being refused

### Requirement: A limit refusal is a distinct, actionable client state
A usage-limit refusal SHALL reach the client as a machine-readable state distinguishable from a
provider failure or a crash, and the client SHALL render it as a limit-specific message. Collapsing
it into a generic failure message SHALL NOT be acceptable.

#### Scenario: The learner is told they hit their limit
- **WHEN** a learner is refused because they reached their daily limit
- **THEN** the client displays a message identifying the daily limit as the cause
- **AND** that message differs from the message shown when a provider fails

### Requirement: Limits apply on every Lucy entry point
The daily limit SHALL be enforced on every path that produces a Lucy turn, including non-REST
callers. No entry point may bypass usage limits.

#### Scenario: An external agentic caller is limited too
- **WHEN** a Lucy turn is requested for a learner through a non-REST entry point and that learner
  has reached their daily limit
- **THEN** the turn is refused exactly as it would be over REST
