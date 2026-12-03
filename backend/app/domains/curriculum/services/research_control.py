# Praxis924 — the ONE place that decides whether research-augmented generation is active.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Why this module exists at all: `RESEARCH_ENABLED` used to be read independently at five call
# sites (generation grounding, pack build, framework state, lesson provenance, and — easiest to
# miss because it lives in retrieval — `datasource_service._excluded_source_ids`). Each site
# re-derived the answer, and that is exactly how the kill switch failed once already: Phase 1
# shipped with `RESEARCH_ENABLED=false` while base retrieval still read ready packs, so the
# switch did not switch. Adding a second source of truth (a DB row) on top of that pattern
# would have multiplied the failure mode rather than fixed it.
#
# PRECEDENCE — the env flag can only ever NARROW, never widen:
#
#   RESEARCH_ENABLED=false  -> OFF, unconditionally. No DB row, admin action or pack re-enables it.
#   RESEARCH_ENABLED=true   -> the DB setting decides.
#       setting off         -> OFF (a product decision, distinguishable from the kill switch).
#       setting on          -> per framework: a `ready`, non-disabled pack must exist.
#
# That is the same rule `RESEARCH_ALLOWED_LICENSES` already follows (config may narrow the
# registry's permitted set, never widen it), so an operator learns one idiom for both switches
# rather than two.

import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.domains.administration.models.platform_setting import PlatformSetting, RESEARCH_ENABLED_KEY

logger = logging.getLogger("Praxis924.ResearchControl")

# Reason codes. Callers branch on these, and the admin UI renders a different next action for
# each, so they are a contract: `kill_switch` is not offerable to an admin, `platform_disabled`
# is. Collapsing them into one refusal is what made a product action read as a bug.
REASON_ACTIVE = "active"
REASON_KILL_SWITCH = "kill_switch"
REASON_PLATFORM_DISABLED = "platform_disabled"
REASON_NO_PACK = "no_pack"
REASON_PACK_DISABLED = "pack_disabled"
REASON_PACK_NOT_READY = "pack_not_ready"


class ResearchState:
    """The resolved answer, plus WHY. A bare boolean is not enough: without a reason the admin
    UI shows a toggle that looks broken when the env kill switch is the real cause, and a
    pack-build refusal cannot say whether an admin can fix it. Same lesson as Lucy's coded
    errors — a caller that cannot tell "quota exhausted" from "crashed" renders both
    identically and misleads."""

    __slots__ = ("active", "reason", "pack", "platform_setting", "kill_switch_engaged")

    def __init__(self, active: bool, reason: str, pack=None, *,
                 platform_setting: bool = False, kill_switch_engaged: bool = False):
        self.active = active
        self.reason = reason
        self.pack = pack
        # The stored value, reported separately from `active` so the UI can show an admin their
        # own setting even while the kill switch overrides it.
        self.platform_setting = platform_setting
        self.kill_switch_engaged = kill_switch_engaged

    @property
    def offerable_to_admin(self) -> bool:
        """True when an admin could plausibly fix this from the UI. False for the kill switch —
        offering "enable research" there would be a button that cannot work."""
        return not self.kill_switch_engaged

    def __repr__(self) -> str:  # pragma: no cover - diagnostics only
        return "ResearchState(active=%r, reason=%r, pack=%s)" % (
            self.active, self.reason, getattr(self.pack, "id", None),
        )


def _kill_switch_on() -> bool:
    """The ONLY read of `settings.RESEARCH_ENABLED` in the codebase. A guard test fails the
    build if any other module reads it — see `test_research_control_single_reader.py`."""
    return bool(settings.RESEARCH_ENABLED)


def platform_setting_value(db: Session) -> bool:
    """The stored admin switch. Absent row => False (research off until an admin enables it),
    so a fresh database is inactive and a deploy changes nothing observable.

    Never raises: a control-plane read failure must not be able to fail generation for the 24
    of 25 Learning Paths that use no research at all.
    """
    try:
        row = (
            db.query(PlatformSetting)
            .filter(PlatformSetting.key == RESEARCH_ENABLED_KEY)
            .first()
        )
        return bool(row.bool_value) if row else False
    except Exception:
        logger.warning(
            "Could not read the %s platform setting; treating research as disabled",
            RESEARCH_ENABLED_KEY, exc_info=True,
        )
        return False


def set_platform_setting(db: Session, enabled: bool, *, updated_by=None) -> PlatformSetting:
    """Upsert the switch. Commits, because callers are request handlers whose whole job is this."""
    row = (
        db.query(PlatformSetting)
        .filter(PlatformSetting.key == RESEARCH_ENABLED_KEY)
        .first()
    )
    if row is None:
        row = PlatformSetting(key=RESEARCH_ENABLED_KEY)
        db.add(row)
    row.bool_value = bool(enabled)
    row.updated_by = updated_by
    db.commit()
    db.refresh(row)
    logger.info("Platform research setting set to %s by %s", bool(enabled), updated_by)
    return row


def research_state(db: Session) -> ResearchState:
    """Platform-level: may research be used at all? No framework involved."""
    # Belt AND braces on the never-raise contract. `platform_setting_value` already swallows
    # its own failures, but the requirement is that THE RESOLVER never raises, not that one of
    # its helpers happens to be careful — anything escaping the helper (a new code path, an
    # exception type it does not expect) would otherwise propagate into `_ground_source_step`
    # and fail a lesson for the 24 of 25 paths that never wanted research.
    try:
        if not _kill_switch_on():
            # Report the stored setting even so — an admin must be able to see that their own
            # switch is on while the operator's kill switch is overriding it.
            return ResearchState(
                False, REASON_KILL_SWITCH,
                platform_setting=platform_setting_value(db), kill_switch_engaged=True,
            )
        enabled = platform_setting_value(db)
    except Exception:
        logger.warning("Research state could not be resolved; treating research as disabled",
                       exc_info=True)
        return ResearchState(False, REASON_PLATFORM_DISABLED, platform_setting=False)
    if not enabled:
        return ResearchState(False, REASON_PLATFORM_DISABLED, platform_setting=False)
    return ResearchState(True, REASON_ACTIVE, platform_setting=True)


def research_state_for_framework(db: Session, framework_id) -> ResearchState:
    """Platform state AND pack resolution for one Learning Path.

    Pack selection is NOT reimplemented here — it delegates to the workflow's own
    `_usable_research_pack`, so the UI can never disagree with the workflow about which pack
    would ground a lesson. Imported lazily because `generation_workflow` constructs the DBOS
    singleton at import time; importing it at module scope would drag DBOS into every consumer
    of this resolver, including request handlers that only want to read a switch.
    """
    base = research_state(db)
    if not base.active:
        return base

    from app.domains.curriculum.workflows.generation_workflow import _usable_research_pack

    try:
        pack = _usable_research_pack(db, framework_id)
    except Exception:
        logger.warning("Pack resolution failed for framework %s; treating research as "
                       "unavailable", framework_id, exc_info=True)
        return ResearchState(False, REASON_NO_PACK, platform_setting=True)

    if pack is not None:
        return ResearchState(True, REASON_ACTIVE, pack, platform_setting=True)

    # No usable pack. Distinguish WHY — each has a different next action for the admin, and
    # collapsing them is the ambiguity the pack-run counters exist to resolve.
    from app.domains.curriculum.models.content import DataSource, DataSourceStatus

    try:
        rows = (
            db.query(DataSource)
            .filter(DataSource.framework_id == framework_id, DataSource.kind == "research")
            .all()
        )
    except Exception:
        logger.warning("Could not inspect research packs for framework %s", framework_id,
                       exc_info=True)
        rows = []

    if any(p.is_disabled for p in rows):
        return ResearchState(False, REASON_PACK_DISABLED, platform_setting=True)
    if any(p.status != DataSourceStatus.ready for p in rows):
        return ResearchState(False, REASON_PACK_NOT_READY, platform_setting=True)
    return ResearchState(False, REASON_NO_PACK, platform_setting=True)
