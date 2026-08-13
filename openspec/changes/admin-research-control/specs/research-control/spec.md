## ADDED Requirements

### Requirement: Environment kill switch can only force research OFF

`RESEARCH_ENABLED` SHALL act solely as an operator break-glass switch and MUST only ever narrow
availability. When false, research-augmented generation is unconditionally inactive and no database
setting, admin action, per-framework pack state, or API call may re-enable it. When true, the
decision passes to the admin-controlled platform setting. This mirrors the existing rule that
`RESEARCH_ALLOWED_LICENSES` may narrow but never widen the registry's permitted licence set.

#### Scenario: Kill switch overrides an enabled platform setting
- **WHEN** `RESEARCH_ENABLED` is false and the database platform setting `research_enabled` is true
- **THEN** the resolver reports research inactive with reason `kill_switch`
- **AND** lesson generation uses the existing seed-or-dataset grounding path
- **AND** no admin endpoint is able to make research active without changing the environment

#### Scenario: Kill switch on delegates to the platform setting
- **WHEN** `RESEARCH_ENABLED` is true
- **THEN** the resolved state is determined by the database platform setting, not by the environment

#### Scenario: Production default permits admin control
- **WHEN** the application starts in production with no explicit `RESEARCH_ENABLED` value
- **THEN** `RESEARCH_ENABLED` defaults to true so the admin toggle is not inert
- **AND** the database platform setting defaults to false, so research is still inactive until an
  admin enables it and observable behaviour on deploy is unchanged

### Requirement: Admin-controlled platform research setting

The platform SHALL persist a research on/off setting in the database, readable and writable by an
admin through the API and UI, and it MUST take effect for subsequent generation runs without a
backend restart or any file edit. The setting MUST record who last changed it and when.

#### Scenario: Admin enables research from the UI
- **WHEN** an admin sets the platform research setting to enabled while `RESEARCH_ENABLED` is true
- **THEN** the setting is persisted with the acting admin and a timestamp
- **AND** a lesson generated afterwards in a framework with a `ready`, non-disabled pack is
  research-grounded, with no restart

#### Scenario: Admin disables research from the UI
- **WHEN** an admin sets the platform research setting to disabled
- **THEN** subsequent generation runs use the existing seed-or-dataset path
- **AND** the resolver reports reason `platform_disabled`, distinct from `kill_switch`

#### Scenario: Setting is absent
- **WHEN** no platform research setting row exists
- **THEN** the resolver treats research as disabled and does not raise

#### Scenario: Non-admin cannot change it
- **WHEN** a non-admin calls the setting's write endpoint
- **THEN** the request is rejected and the stored setting is unchanged

### Requirement: A single resolver owns the research decision

Exactly one resolver SHALL answer whether research is active, and every consumer — lesson
generation, research pack creation, and lesson provenance — MUST obtain the answer from it rather
than reading `settings.RESEARCH_ENABLED` or the database setting directly. A module outside the
resolver reading `settings.RESEARCH_ENABLED` MUST fail the test suite.

#### Scenario: All three consumers agree
- **WHEN** the resolved research state changes for any reason
- **THEN** generation, pack creation, and provenance all reflect the same state with no
  per-call-site re-derivation

#### Scenario: Direct environment reads are rejected by CI
- **WHEN** a module other than the resolver reads `settings.RESEARCH_ENABLED`
- **THEN** the guard test fails, naming the offending module

#### Scenario: Resolver reports a machine-readable reason
- **WHEN** research is inactive
- **THEN** the resolver returns a reason distinguishing at minimum `kill_switch`,
  `platform_disabled`, `no_pack`, and `pack_disabled`

### Requirement: The resolver must never fail generation

The resolver SHALL NOT raise. Any error reading the persisted setting MUST resolve to research being
inactive and be logged, because a control-plane failure must never break generation for Learning
Paths that use no research at all. Research remains an enhancement and never a dependency.

#### Scenario: Database read fails
- **WHEN** reading the platform setting raises an error during a generation run
- **THEN** the resolver returns research inactive with the failure logged
- **AND** the lesson still generates through the existing path and reaches `generated`
- **AND** `generation_status` is never set to `failed` by this layer

#### Scenario: Not on the per-call hot path
- **WHEN** a lesson is generated
- **THEN** the resolver is consulted once for the run, not per section or per exercise slot

### Requirement: Framework-level control remains the pack's disabled flag

Per-framework control SHALL continue to be the existing per-pack `is_disabled` flag, and research is
active for a framework only when the platform is enabled AND that framework has a `ready`,
non-disabled pack. No additional per-framework research setting is introduced.

#### Scenario: Platform enabled but the framework has no pack
- **WHEN** the platform setting is enabled and a framework has no research pack
- **THEN** the resolver reports reason `no_pack`
- **AND** the lesson generates through the existing seed-or-dataset path unchanged

#### Scenario: Platform enabled but the pack is disabled
- **WHEN** the platform setting is enabled and the framework's only pack has `is_disabled` true
- **THEN** the resolver reports reason `pack_disabled` and no research grounding is attempted

#### Scenario: Half-built packs are still excluded
- **WHEN** a pack exists in a status other than `ready`
- **THEN** it does not make research active for that framework

### Requirement: Pack creation is gated on the resolved state with distinguishable refusals

Research pack creation SHALL be gated on the resolved research state rather than directly on the
environment flag, and MUST return refusals an admin surface can tell apart: an environment kill
switch refusal is not offerable to an admin, whereas a platform-disabled refusal is a product
decision the UI may offer to reverse.

#### Scenario: Kill switch blocks pack creation
- **WHEN** an admin triggers a pack build while `RESEARCH_ENABLED` is false
- **THEN** the request is refused with a code identifying the kill switch
- **AND** the UI does not offer to enable research

#### Scenario: Platform-disabled refusal is actionable
- **WHEN** an admin triggers a pack build while the kill switch is on but the platform setting is
  disabled
- **THEN** the request is refused with a code identifying the platform setting
- **AND** the UI may offer to enable research

### Requirement: Admin UI exposes the resolved state and why it is off

The admin UI SHALL show the resolved research state, and when research is inactive it MUST show the
reason. When the environment kill switch is the cause, the UI MUST NOT present the toggle as if
flipping it would take effect.

#### Scenario: Kill switch engaged
- **WHEN** an admin opens the research control while `RESEARCH_ENABLED` is false
- **THEN** the UI shows research as unavailable because of the platform kill switch
- **AND** the toggle is not presented as effective

#### Scenario: Framework pack controls are reachable
- **WHEN** an admin views a Learning Path
- **THEN** the existing pack build, rebuild, enable and disable actions are available from the UI

### Requirement: Provenance reports the resolved state without changing how mode is derived

Lesson provenance SHALL report the resolved platform research state and its reason, while continuing
to derive a lesson's `mode` solely from that lesson's own citations. A flag or setting MUST NOT
influence `mode`.

#### Scenario: Mode still comes from citations
- **WHEN** a lesson has citations with `method = research` and the platform setting is now disabled
- **THEN** provenance still reports `mode = research` for that lesson
- **AND** separately reports that the platform is currently disabled

#### Scenario: A standard lesson explains itself
- **WHEN** a lesson has no research citations
- **THEN** provenance reports `mode = standard` together with the reason research was not used

### Requirement: A lesson offers an explicit research-grounded generation action

When a lesson's framework has a usable research pack, the admin UI SHALL offer research-grounded
generation as a distinct, explicitly labelled action alongside standard generation, and the choice
MUST be carried to the backend rather than inferred. Research generation MUST use the same
generation workflow and the same draft-first rules as standard generation, differing only in
grounding.

#### Scenario: Both actions offered when a pack is usable
- **WHEN** an admin opens a lesson whose framework has a `ready`, non-disabled pack and platform
  research is active
- **THEN** the UI offers both a standard generate action and a research-grounded generate action
- **AND** the research action names the pack version it will ground in

#### Scenario: Research generation produces research provenance
- **WHEN** an admin triggers the research-grounded action
- **THEN** the run retrieves evidence from the pack, persists citations with `method = research`
- **AND** the lesson's provenance reports `mode = research` and the UI shows `RESEARCH GROUNDED`

#### Scenario: Standard action does not use research even when a pack exists
- **WHEN** an admin triggers the standard generate action on a lesson whose framework has a usable pack
- **THEN** no research evidence is retrieved and no `method = research` citations are written

#### Scenario: The choice is explicit, not inferred
- **WHEN** the research or standard action is triggered
- **THEN** the request carries the choice explicitly, and an omitted choice preserves the lesson's
  previously stored preference rather than silently defaulting either way

### Requirement: A lesson without a pack offers an actionable path, never a dead end

When a lesson's framework has no usable research pack, the UI MUST NOT silently omit research or
imply research happened. It SHALL explain the state and offer an action that leads to preparing
research for that framework, from which the admin can return and generate with research.

#### Scenario: No pack yet
- **WHEN** an admin opens a lesson whose framework has no research pack
- **THEN** the UI explains that no pack exists and offers an action leading to research setup for
  that framework
- **AND** standard generation remains available and unblocked

#### Scenario: Pack disabled or still building
- **WHEN** the framework's pack is disabled, not yet `ready`, or its last build failed
- **THEN** the UI states which of those is the case rather than collapsing them into one message

#### Scenario: Platform research off
- **WHEN** platform research is inactive
- **THEN** the lesson UI does not offer a research action that cannot take effect, and explains why

#### Scenario: Research requested but unavailable is refused, not silently downgraded
- **WHEN** research-grounded generation is explicitly requested for a lesson whose framework has no
  usable pack
- **THEN** the request is refused with a reason identifying the cause
- **AND** no run is started that would produce a standard draft while appearing to be research

### Requirement: Multiple lessons can be generated with research from one shared pack

The admin UI SHALL allow selecting multiple lessons and generating them, with and without research.
A batch MUST reuse the framework's existing pack corpus and MUST NOT perform additional external
provider fetches per lesson. Each lesson MUST retrieve its own evidence and persist its own
citations and provenance.

#### Scenario: Batch research generation
- **WHEN** an admin selects several lessons in a framework with a usable pack and chooses
  research-grounded generation for the selection
- **THEN** each selected lesson is enqueued with the research choice recorded
- **AND** each produces its own citations and its own `mode = research` provenance

#### Scenario: Evidence differs per lesson
- **WHEN** two lessons in the same batch cover different topics
- **THEN** their retrieved evidence and persisted citations are not required to be identical, because
  retrieval is per lesson and per consumer

#### Scenario: No duplicate external fetches
- **WHEN** a batch of lessons is generated with research
- **THEN** no external search or fetch provider is called, because retrieval reads the stored pack
  corpus from the database

#### Scenario: Batch is refused when research is requested but unavailable
- **WHEN** research-grounded batch generation is requested and no usable pack exists
- **THEN** the batch is refused with the reason, rather than silently running standard generation

#### Scenario: A failing lesson does not abort the batch
- **WHEN** one lesson in a batch cannot be enqueued
- **THEN** the remaining lessons are still enqueued and the response reports which were skipped

### Requirement: Framework research controls are reachable and show pack state

The Learning Path admin SHALL surface pack build/refresh, enable/disable, and the pack's state,
distinguishing at minimum: no pack, building or not yet `ready`, last build failed, pack disabled,
usable, and platform research off. Provenance and citation visibility for generated lessons MUST
remain available.

#### Scenario: States are distinguishable
- **WHEN** an admin views a Learning Path's research controls
- **THEN** the current state is shown as one of the distinct states, with its own explanation and
  next action, rather than a single generic "no research" message

#### Scenario: Build and toggle available
- **WHEN** platform research is active
- **THEN** build/refresh is available, and an existing pack can be enabled or disabled in place
  without deleting its chunks
