# Praxis924 — DB access for research packs and research runs.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Repository layer, following the house split: thin routers -> services (logic) ->
# repositories (DB access). Kept separate from `content_repository` because a research pack
# has its own lifecycle and its own invariants — most importantly that "usable" is a
# narrower question than "exists".

from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import DataSource, DataSourceStatus, ResearchRun


class ResearchRepository:
    # ── Packs ────────────────────────────────────────────────────────────────
    @staticmethod
    def list_packs(db: Session, framework_id: UUID) -> list[DataSource]:
        """Every research pack for a framework, freshest first. Includes disabled and
        stale ones: an admin needs to SEE a disabled pack in order to re-enable it."""
        return (
            db.query(DataSource)
            .filter(
                DataSource.framework_id == framework_id,
                DataSource.kind == "research",
            )
            .order_by(DataSource.created_at.desc())
            .all()
        )

    @staticmethod
    def get_pack(db: Session, pack_id: UUID) -> DataSource | None:
        """A pack by id. Filtered to `kind == "research"` on purpose — without it this
        would happily disable an admin's uploaded DATASET through a research endpoint,
        which is a different object with different consequences."""
        return (
            db.query(DataSource)
            .filter(DataSource.id == pack_id, DataSource.kind == "research")
            .first()
        )

    @staticmethod
    def active_pack(db: Session, framework_id: UUID) -> DataSource | None:
        """The pack generation would actually use: ready, not disabled, freshest first.

        Deliberately mirrors `generation_workflow._usable_research_pack`. If these two ever
        disagree, the admin UI reports one pack while grounding uses another — so the
        ordering here (`is_stale` ascending, then most recently retrieved) is part of the
        contract, not a display preference.
        """
        return (
            db.query(DataSource)
            .filter(
                DataSource.framework_id == framework_id,
                DataSource.kind == "research",
                DataSource.status == DataSourceStatus.ready,
                DataSource.is_disabled.is_(False),
            )
            .order_by(DataSource.is_stale.asc(), DataSource.retrieved_at.desc().nullslast())
            .first()
        )

    @staticmethod
    def set_disabled(db: Session, pack: DataSource, disabled: bool) -> DataSource:
        """Flip the kill switch. Never deletes a chunk — that is the whole point: this is
        the zero-deploy rollback for the research feature, and it must be reversible."""
        pack.is_disabled = disabled
        db.add(pack)
        db.commit()
        db.refresh(pack)
        return pack

    # ── Runs ─────────────────────────────────────────────────────────────────
    @staticmethod
    def latest_run(db: Session, framework_id: UUID) -> ResearchRun | None:
        return (
            db.query(ResearchRun)
            .filter(ResearchRun.framework_id == framework_id)
            .order_by(ResearchRun.created_at.desc())
            .first()
        )

    @staticmethod
    def get_run(db: Session, run_id: UUID) -> ResearchRun | None:
        return db.query(ResearchRun).filter(ResearchRun.id == run_id).first()

    @staticmethod
    def list_runs(db: Session, framework_id: UUID, limit: int = 20) -> list[ResearchRun]:
        return (
            db.query(ResearchRun)
            .filter(ResearchRun.framework_id == framework_id)
            .order_by(ResearchRun.created_at.desc())
            .limit(limit)
            .all()
        )


research_repository = ResearchRepository()
