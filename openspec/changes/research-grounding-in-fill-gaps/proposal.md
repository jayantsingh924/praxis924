## Why

Research evidence reaches exactly one generation path. `grep research` over
`services/generation_workflow.py` returns **no hits past line 1063**, where the fill-gaps workflow
begins — and `content_generation.revise_section_content` grounds through `_build_source(db, lesson)`
as well. So:

| Action | Grounding path | Uses a research pack? |
|---|---|---|
| Generate / Regenerate | `_ground_source_step` | yes |
| Improve Missing Parts (fill-gaps) | `_build_source()` | **no** |
| Revise with AI | `_build_source()` | **no** |

The consequence is a lesson grounded to two different standards at once: sections written by the
original generation came from the pack, and sections added later by Improve Missing Parts came from
the ~200-character `raw_content` seed. Nothing surfaces the difference — the provenance badge still
reads "Research grounded" because the *original* citations are still attached, so the mixed lesson
is indistinguishable from a fully-grounded one in the admin console and to a learner.

Found while implementing `research-grounding-admin-ui`, which deliberately scoped it out to stay
reviewable; that change's `content-generation` delta states the limitation instead of asserting
consistency the code does not have.

## What Changes

- **Fill-gaps resolves the framework's usable research pack** and retrieves evidence per missing
  section, the same per-consumer way `_ground_source_step` does — never by injecting the pack as a
  blob, and never re-fetching from the network.
- **Missing exercise slots retrieve evidence per slot objective**, matching full generation, so a
  slot filled later is anchored like a slot filled originally.
- **Citations are appended for fill-gap sections**, so provenance reflects what actually grounded
  each part rather than only the first run.
- **The per-lesson `use_research` opt-out becomes meaningful for fill-gaps** instead of vacuous —
  it currently has nothing to gate there.
- **Revise with AI** is evaluated separately: it is a synchronous service call rather than a DBOS
  workflow, so it cannot reuse `_retrieve_evidence_step` and needs its own decision about whether
  evidence retrieval belongs in an interactive edit path at all.

## Capabilities

### Modified Capabilities
- `content-generation`: fill-gaps grounds in research evidence when the framework has a usable pack,
  and its generated sections/exercises contribute citations. Replaces the limitation documented by
  `research-grounding-admin-ui`.

## Impact

- `services/generation_workflow.py` — `_fill_gaps_plan_step` (resolve pack + return research
  context) and the fill-gaps workflow body (per-section / per-slot retrieval, citation append).
- Possibly `services/content_generation.py` for revise, pending the decision above.
- No change to `research_workflow.py`, `research_service.py`, `research_providers.py`, or
  `source_registry.py` — this reads existing packs, it does not build them.

**Risk:** fill-gaps is the *token-frugal* path and its whole point is doing less work. Adding
retrieval per missing section and per missing slot raises its cost toward full generation, which is
the opposite of its purpose. The design must confirm retrieval only runs when there is genuinely a
gap to fill (0 gaps must stay 0 LLM calls and 0 retrievals) and that `MAX_SOURCE_CHARS` still caps
each consumer independently.
