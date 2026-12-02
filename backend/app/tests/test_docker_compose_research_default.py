# Praxis924 — P1 7.7: docker-compose.yml's RESEARCH_ENABLED default is the kill switch's
# fail-safe direction, not a silent override of it.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# `RESEARCH_ENABLED` is the operator KILL SWITCH (can only force OFF, never turns research
# on by itself — the DB platform setting decides that). Compose MUST use `${RESEARCH_ENABLED:-true}`:
# a `:-false` fallback here would silently override the app default and make the admin's
# platform toggle permanently inert inside the container, with no error anywhere to surface it.

import os

COMPOSE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "docker-compose.yml",
)


def test_docker_compose_research_enabled_defaults_to_true():
    with open(COMPOSE_PATH, encoding="utf-8") as f:
        text = f.read()
    assert "RESEARCH_ENABLED=${RESEARCH_ENABLED:-true}" in text, (
        "docker-compose.yml must default RESEARCH_ENABLED to true — it is the kill switch "
        "(can only force OFF), not the on-switch, so a `:-false` default here would silently "
        "make the DB-backed admin platform toggle permanently inert inside the container"
    )
