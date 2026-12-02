# Praxis924 — DBOS Transact singleton (self-hosted durable workflow engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Constructing DBOS(config=...) here, at import time, creates the global singleton
# that the @DBOS.workflow() / @DBOS.step() decorators register against. Construction
# does NOT touch the database — DBOS only connects when DBOS.launch() is called
# (from the FastAPI lifespan in main.py), which runs system-DB migrations, starts
# the queue workers, and recovers any workflows interrupted by a crash/restart.

import logging

from dbos import DBOS, DBOSConfig

from app.core.config import settings

logger = logging.getLogger("Praxis924.DBOS")

# App name constraint (DBOS): 3-30 chars, lowercase letters/numbers/dashes/underscores.
_config: DBOSConfig = {
    "name": "practice_ai",
    "system_database_url": settings.DBOS_SYSTEM_DATABASE_URL,
}
# The Conductor key is optional and compatible with self-hosting: it connects the
# local app to the DBOS Conductor dashboard for observability + remote management.
# Execution still runs entirely in this container. Omit the key to run fully offline.
if settings.DBOS_CONDUCTOR_KEY:
    _config["conductor_key"] = settings.DBOS_CONDUCTOR_KEY

dbos = DBOS(config=_config)
