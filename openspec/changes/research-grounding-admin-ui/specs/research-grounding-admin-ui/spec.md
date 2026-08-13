## ADDED Requirements

### Requirement: Learning Path research pack status is visible in the admin console

The admin Learning Path "Setup & sources" surface SHALL present a Research & Grounding section
that reports the path's research state from `GET /admin/frameworks/{fw_id}/research`: whether
research is globally enabled, whether a usable pack exists, the pack's status, its pinned version,
and the provenance counters from the latest `ResearchRun` (sources discovered, sources admitted,
chunks stored).

The section SHALL distinguish the two independent reasons a path is ungrounded — no pack exists,
versus a pack exists but cannot ground (disabled, not yet `ready`, or a failed build) — because a
single "no research" message makes an over-filtering licence rule and a genuinely thin corpus look
identical, which is exactly the ambiguity the run counters exist to resolve.

#### Scenario: Path with a ready pack

- **WHEN** an admin opens Setup & sources for a Learning Path whose pack is `ready` and not disabled
- **THEN** the section reports the pack as ready, shows its pinned version, its evidence chunk
  count, and the latest run's sources-discovered and sources-admitted counts

#### Scenario: Path with no pack

- **WHEN** an admin opens Setup & sources for a Learning Path that has no research pack
- **THEN** the section states that no research pack exists and offers the build action
- **AND** it SHALL NOT present the path as failed or misconfigured

#### Scenario: Research disabled globally

- **WHEN** `RESEARCH_ENABLED` is false
- **THEN** the section SHALL state that research is disabled platform-wide and SHALL NOT offer the
  build action, because no pack can ground a lesson in that state

#### Scenario: Failed build surfaces its reason

- **WHEN** the latest `ResearchRun` for the path has status `failed`
- **THEN** the section reports the failure with the run's recorded error and the rejection counters
  (pre-gate rejected, fetch failed, licence rejected) that explain how far the build got

#### Scenario: Stale pack is usable, not broken

- **WHEN** the path's pack is `ready` but flagged stale
- **THEN** the section SHALL mark it stale and still report it as the pack that will ground
  generation, because outdated evidence ranks above an unresearched seed

### Requirement: An admin can build and refresh a research pack from the Learning Path

The Research & Grounding section SHALL offer a build action that calls
`POST /admin/frameworks/{fw_id}/research` with an optional pinned version, and SHALL treat the
build as asynchronous: the response is an accepted run, not a finished pack.

While a run is in progress the UI SHALL poll the path's research state and reflect the run status,
and SHALL NOT present the pack as usable until its status is `ready`.

#### Scenario: Build is triggered

- **WHEN** an admin submits the build action with a pinned version
- **THEN** the pinned version is sent to `POST /admin/frameworks/{fw_id}/research`
- **AND** the UI enters a building state and begins polling

#### Scenario: Build completes

- **WHEN** a polled run reaches a terminal status
- **THEN** the UI stops polling and re-renders the pack status, counters, and evidence chunk count
  from the refreshed research state

#### Scenario: Refresh replaces guidance, not history

- **WHEN** an admin refreshes research on a path that already has a pack
- **THEN** a new run is started and the previous runs remain listable, so an admin can compare how
  two builds of the same path differed

#### Scenario: Build is rejected while research is disabled

- **WHEN** the build endpoint rejects the request because research is disabled or misconfigured
- **THEN** the UI surfaces the rejection as an explanation and leaves the path's existing grounding
  untouched

### Requirement: The path-level trusted-sources toggle is the pack kill switch

The Research & Grounding section SHALL expose a path-level "use external trusted sources" control
implemented as the existing pack enable/disable endpoints
(`POST /admin/research/packs/{pack_id}/disable` and `.../enable`). It SHALL NOT introduce a second,
parallel notion of "research on for this path", because two switches over one behaviour drift and
then disagree about which one generation actually reads.

Disabling SHALL remove the pack from retrieval without deleting evidence, so re-enabling restores
grounding without a rebuild.

#### Scenario: Admin disables trusted sources for a path

- **WHEN** an admin turns the control off for a path with a ready pack
- **THEN** the pack is disabled via the disable endpoint
- **AND** the section reports that generation for this path will now use standard grounding
- **AND** the pack's chunk count is unchanged

#### Scenario: Admin re-enables trusted sources

- **WHEN** an admin turns the control back on
- **THEN** the pack is enabled and reported as the pack that will ground generation, with no
  rebuild required

### Requirement: Research is built once per Learning Path and never fetched per lesson

No admin action on a lesson — create, generate, regenerate, fill-gaps, or revise — SHALL trigger a
research discovery or fetch. Every such action SHALL read the Learning Path's existing pack.

This is a hard constraint rather than an optimisation: research fetching is network-bound and
provider-quota-bound, and a per-lesson fetch would multiply it by every lesson and every retry on
a path.

#### Scenario: Generating a lesson uses the existing pack

- **WHEN** an admin generates a lesson on a path with a ready pack
- **THEN** the lesson is grounded from that pack's stored chunks
- **AND** no research run is created for the lesson

#### Scenario: Regeneration does not rebuild research

- **WHEN** an admin regenerates a research-grounded lesson
- **THEN** no new research run is created and the pack's `retrieved_at` is unchanged

### Requirement: Lesson creation presents the grounding choice and its fallback

The create-lesson flow SHALL present the grounding that will be used: research-backed, defaulting
to selected when the path has a usable pack, or standard. When no usable pack exists the flow SHALL
explain which unavailable-research state applies and SHALL proceed with standard grounding.

Unavailable research SHALL NEVER block lesson creation or generation. Research is an enhancement,
never a dependency — the same fail-open rule the generation pipeline already follows.

#### Scenario: Usable pack defaults to research-backed

- **WHEN** an admin opens the create-lesson flow on a path whose pack is `ready` and enabled
- **THEN** research-backed grounding is preselected

#### Scenario: No usable pack falls through to standard

- **WHEN** an admin opens the create-lesson flow on a path with no usable pack
- **THEN** the flow reports that research is unavailable, states why, and offers creation with
  standard grounding
- **AND** the create and generate actions remain enabled

#### Scenario: Admin chooses standard on a researched path

- **WHEN** an admin explicitly selects standard grounding on a path with a ready pack
- **THEN** the lesson is created with the research opt-out recorded, and generation grounds it
  without the pack

### Requirement: Lesson grounding provenance remains accurate across every generation action

After Generate, Regenerate, Improve Missing Parts, or Revise, the lesson detail surface SHALL report
grounding provenance derived from stored citation rows via `GET /admin/content/{id}/provenance` —
never inferred from the generated prose.

Provenance SHALL be decided by the lesson's own citations rather than by whether its path happens to
own a pack, because a pack can be ready and still not have grounded a given lesson.

#### Scenario: Research-grounded lesson after generation

- **WHEN** a lesson has been generated against a usable pack
- **THEN** the lesson detail surface reports research grounding with the pinned version, the
  contributing packs, and the distinct evidence chunk count

#### Scenario: Provenance survives regeneration

- **WHEN** a research-grounded lesson is regenerated on a path whose pack is still usable
- **THEN** the lesson still reports research grounding after the run completes

#### Scenario: Standard lesson is not claimed as researched

- **WHEN** a lesson has no research citations
- **THEN** the surface reports standard grounding, even if its path owns a ready pack

#### Scenario: Grounded lesson whose pack later degrades

- **WHEN** a lesson carries research citations but its pack is now disabled or stale
- **THEN** the surface still reports the lesson as research-grounded and additionally flags the
  pack's degraded state, because the lesson's content genuinely came from that evidence
