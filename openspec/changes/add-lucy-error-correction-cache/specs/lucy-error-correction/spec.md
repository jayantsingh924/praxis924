## ADDED Requirements

### Requirement: Error-correction explanations are cached and reused without a repeat LLM call
The system SHALL persist the explanation generated for an error-correction turn keyed by the exercise, whether the referenced attempt was correct, and the normalized submitted answer, and SHALL reuse a stored explanation for a subsequent matching turn without making an LLM call. The submitted answer SHALL be normalized (at minimum trimmed, lowercased, and internal whitespace collapsed) before it forms part of the key, so trivially different renderings of the same answer share one cache entry, while distinct answers keep distinct explanations. Only a successful, non-empty explanation SHALL be cached; a provider-unavailable fallback or empty reply SHALL NOT be stored.

#### Scenario: Second learner with the same wrong answer is served from cache
- **GIVEN** an error-correction explanation was already generated and cached for a given exercise and a given normalized wrong answer
- **WHEN** another learner references an attempt on the same exercise with the same normalized wrong answer
- **THEN** the stored explanation is returned without any LLM call, and the turn is still persisted and audit-logged as an ordinary Lucy turn

#### Scenario: A different wrong answer is not served from another answer's cache
- **GIVEN** a cached explanation exists for one wrong answer to an exercise
- **WHEN** a learner references an attempt on that exercise with a *different* submitted answer that has no cache entry
- **THEN** the system does not reuse the other answer's explanation and generates (and caches) an explanation for this answer

#### Scenario: Provider-unavailable reply is not cached
- **GIVEN** an error-correction turn whose generation fails or returns the provider-unavailable fallback text
- **WHEN** the turn completes
- **THEN** no cache entry is stored for that key, so a later matching turn will attempt generation again

### Requirement: Cached explanations are invalidated when the exercise changes and remain safe and best-effort
The system SHALL delete an exercise's cached error-correction explanations when that exercise's question, options, correct answer, or solution is edited or regenerated, so a stale explanation is never served after the underlying content changes. The safety guardrail SHALL run on a cache-served explanation before it is returned, exactly as for a freshly generated reply. A failure to read from or write to the cache SHALL degrade to live generation rather than surfacing an error to the learner.

#### Scenario: Editing an exercise invalidates its cached explanations
- **GIVEN** one or more cached explanations exist for an exercise
- **WHEN** that exercise is edited or regenerated such that its question, options, answer, or solution changes
- **THEN** the exercise's cached explanations are removed, and the next error-correction turn for it regenerates from the updated content

#### Scenario: Cache backend failure falls back to live generation
- **GIVEN** the cache store is unavailable or errors on read or write
- **WHEN** an error-correction turn is processed
- **THEN** the system generates the explanation live and returns a normal reply, without exposing the cache failure to the learner

#### Scenario: Safety check still applies to a cached reply
- **GIVEN** a stored explanation would be served for a matching error-correction turn
- **WHEN** the reply is returned
- **THEN** the safety guardrail is applied to the cached text before it reaches the learner
