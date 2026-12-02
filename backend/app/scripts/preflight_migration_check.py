# Praxis924 — CD deploy pre-flight migration check.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
#     docker compose exec -T backend python -m app.scripts.preflight_migration_check
#
# Runs immediately before `alembic upgrade head` in the deploy workflow. Classifies
# the target database's Alembic state and aborts ONLY when it's unstamped (no
# alembic_version row) — the dangerous case where the schema might already match
# head (via create_all(), same failure mode as the 2026-07-08 incident) and running
# migrations blind would crash mid-deploy with e.g. DuplicateColumn. A normal
# behind-head or already-current database proceeds unattended, same as today.

import sys

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

from app.core.config import settings

RUNBOOK_POINTER = (
    "See docs/ops/sre-troubleshooting-playbook.md, Play 5 for how to resolve this: "
    "confirm whether the actual schema already matches head (then `alembic stamp "
    "head`) or is genuinely behind (then run `alembic upgrade head` directly, "
    "outside this blocked deploy)."
)


def main() -> int:
    engine = create_engine(settings.DATABASE_URL)
    cfg = Config("alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    head = script.get_current_head()

    with engine.connect() as conn:
        context = MigrationContext.configure(conn)
        current = context.get_current_revision()

    if current is None:
        print(
            "[ABORT] Target database has no alembic_version row (unstamped). "
            "Refusing to run `alembic upgrade head` blind — its actual schema "
            "state is unknown and migrations could crash mid-deploy or silently "
            "re-apply DDL that already ran via create_all()."
        )
        print(RUNBOOK_POINTER)
        return 1

    if current == head:
        print(f"Database already at head ({head}); proceeding (no-op upgrade).")
    else:
        print(f"Database at {current}, head is {head}; proceeding with upgrade.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
