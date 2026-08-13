## ADDED Requirements

### Requirement: Per-lesson research opt-out

Lesson generation SHALL accept an optional per-lesson research opt-out. When the opt-out is set,
the workflow SHALL skip research pack resolution for that lesson and ground it through the existing
dataset-or-`raw_content` path.

The flag SHALL be **optional and absent by default**, and absent SHALL mean exactly today's
behaviour — resolve and use a usable pack when research is enabled. This is required because the
flag is added to a shared generation path used by every lesson on every path, the large majority of
which have no pack at all; a default that changed unflagged behaviour would silently alter
generation platform-wide.

The opt-out SHALL only guard pack *selection*. Ranking, licence policy, per-consumer retrieval, the
`MAX_SOURCE_CHARS` cap, and the fail-open fallback rule SHALL be unchanged.

#### Scenario: Opt-out skips research

- **WHEN** a lesson is generated with the research opt-out set on a path with a usable pack
- **THEN** no pack is resolved for the run
- **AND** the lesson is grounded from its dataset or seed content
- **AND** the lesson records no research citations

#### Scenario: Flag absent preserves existing behaviour

- **WHEN** a lesson is generated with no opt-out supplied on a path with a usable pack
- **THEN** the pack is resolved and used exactly as before this change

#### Scenario: Opt-out on a path with no pack changes nothing

- **WHEN** a lesson is generated with the opt-out set on a path that has no usable pack
- **THEN** generation proceeds identically to the same run without the flag

### Requirement: The research opt-out is persisted and honoured by later runs

The opt-out SHALL be stored on the lesson, not treated as a property of a single run. Regeneration,
fill-gaps, and revision of that lesson SHALL honour the stored choice unless an admin explicitly
changes it.

**Known limitation, stated rather than implied:** only full generation consults a research pack at
all. `fill-gaps` and `revise` ground through the dataset-or-`raw_content` path
(`_build_source()`) and have never read research evidence, so they honour the opt-out *vacuously* —
there is nothing for them to opt out of. A research-grounded lesson topped up by fill-gaps therefore
receives seed-grounded sections alongside its pack-grounded ones, and its provenance still reads as
research-grounded because the original citations remain. Closing that is tracked as separate work;
this requirement does not assert consistency the code does not have.

Persisting it is what makes the choice meaningful: a run-scoped flag would let Regenerate silently
re-acquire research on a lesson an admin had deliberately created without it, which is
indistinguishable from a bug from the admin's side.

#### Scenario: Regeneration honours a stored opt-out

- **WHEN** a lesson created with the opt-out is regenerated with no flag supplied
- **THEN** the stored opt-out still applies and no pack is resolved

#### Scenario: Fill-gaps produces no research evidence either way

- **WHEN** fill-gaps runs on a lesson, with or without a stored opt-out
- **THEN** the generated sections and exercises are produced without research evidence, because
  fill-gaps grounds only through `_build_source()`
- **AND** the stored choice is left untouched for later full generations

#### Scenario: Admin can change the stored choice

- **WHEN** an admin regenerates the lesson and explicitly requests research-backed grounding
- **THEN** the stored choice is updated and the run resolves a usable pack

#### Scenario: Research-backed lessons keep research across regeneration

- **WHEN** a lesson with no opt-out is regenerated on a path whose pack is still usable
- **THEN** the pack is resolved again and the lesson's research provenance is preserved
