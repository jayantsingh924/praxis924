# Praxis924 — checks that stop a misconfigured deployment at boot, not at the first learner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import logging

logger = logging.getLogger(__name__)


class StartupConfigError(RuntimeError):
    """Raised from the lifespan; the process exits instead of serving a broken product."""


def check_smtp(settings) -> None:
    """fix-first-learner-onboarding D12 (audit F12). Outside production this does nothing:
    dev and tests log mail instead of sending it, by design."""
    if not settings.is_production or settings.SMTP_HOST.strip():
        return
    if settings.REQUIRE_SMTP_IN_PRODUCTION:
        raise StartupConfigError(
            "SMTP_HOST is not set and ENV=production. Verification and password-reset mail "
            "would never be sent. Set SMTP_HOST, or set REQUIRE_SMTP_IN_PRODUCTION=false to "
            "run without mail on purpose."
        )
    logger.warning(
        "SMTP_HOST is not set in production (REQUIRE_SMTP_IN_PRODUCTION=false): "
        "verification and password-reset mail will not be sent."
    )
