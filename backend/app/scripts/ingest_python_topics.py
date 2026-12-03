# Praxis924 — seed the curated Python topics corpus as a RAG DataSource.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Imports the hand-written Python curriculum (originally from the DevPedia `topics/`
# corpus, pre-converted to an alpaca-style JSON dataset in app/seed_data/python_topics.json)
# into a "Python" technology / "Python Core" framework, then chunks + embeds it so it
# grounds lesson generation and the lesson-anchored AI tutor.
#
# Idempotent: re-running reuses the existing technology/framework and skips ingestion
# if the data source is already present. Run inside the backend container:
#     docker compose exec backend python -m app.scripts.ingest_python_topics

import os
import logging

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import DataSource, DataSourceStatus
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.curriculum.services.datasource_service import index_data_source

logger = logging.getLogger("Praxis924.Seed")
logging.basicConfig(level=logging.INFO)

TECH_NAME = "Python"
FRAMEWORK_NAME = "Python Core"
DATASOURCE_NAME = "Python topics corpus"
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "seed_data", "python_topics.json")


def _ensure_technology(db):
    tech = content_repository.get_technology_by_slug(db, "python")
    if tech:
        return tech
    return content_repository.create_technology(
        db,
        data={
            "name": TECH_NAME,
            "description": "Python from fundamentals to advanced metaprogramming, concurrency, and design patterns.",
            "is_active": True,
        },
    )


def _ensure_framework(db, tech):
    for fw in content_repository.list_frameworks(db, tech.id):
        if fw.name == FRAMEWORK_NAME:
            return fw
    return content_repository.create_framework(
        db,
        technology_id=tech.id,
        data={
            "name": FRAMEWORK_NAME,
            "description": "Core Python curriculum: variables, OOP, decorators, generators, async, and more.",
            "is_active": True,
        },
    )


def main():
    path = os.path.abspath(DATA_PATH)
    with open(path, "rb") as f:
        raw_bytes = f.read()

    db = SessionLocal()
    try:
        tech = _ensure_technology(db)
        fw = _ensure_framework(db, tech)
        logger.info("Technology=%s (%s)  Framework=%s (%s)", tech.name, tech.id, fw.name, fw.id)

        existing = (
            db.query(DataSource)
            .filter(DataSource.framework_id == fw.id, DataSource.name == DATASOURCE_NAME)
            .first()
        )
        if existing and existing.status == DataSourceStatus.ready:
            logger.info("DataSource already ingested (%s chunks, embedded=%s); skipping.",
                        existing.chunk_count, existing.embedded)
            return

        ds = existing or DataSource(
            framework_id=fw.id,
            name=DATASOURCE_NAME,
            status=DataSourceStatus.pending,
        )
        if not existing:
            db.add(ds)
            db.commit()
            db.refresh(ds)

        ds_id = ds.id
    finally:
        db.close()

    # Synchronous indexing (chunk + store + embed). Falls back to keyword-only if
    # embeddings are unavailable — RAG still works.
    index_data_source(ds_id, raw_bytes)

    db = SessionLocal()
    try:
        ds = db.query(DataSource).filter(DataSource.id == ds_id).first()
        logger.info("Done: status=%s chunks=%s embedded=%s error=%s",
                    ds.status, ds.chunk_count, ds.embedded, ds.error)
    finally:
        db.close()


if __name__ == "__main__":
    main()
