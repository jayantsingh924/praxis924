# Praxis924 — shared utilities.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import re
from typing import Optional

from fastapi import Request


def client_ip(request: Request) -> Optional[str]:
    """The caller's IP as seen through the production proxy.

    Prod runs behind host-level nginx (docs/ops/nginx/praxis924.conf), where
    request.client.host is always 127.0.0.1 — the forwarded headers carry the real
    address. X-Real-IP is preferred because nginx sets it from $remote_addr on
    every request, so a client-supplied value is overwritten; X-Forwarded-For is
    appended to and therefore only trustworthy at its proxy-set end.

    NOTE: this is only sound BEHIND that proxy. Exposing the backend port directly
    would let a caller spoof both headers and evade every per-IP limit built on it.
    """
    return (
        request.headers.get("x-real-ip")
        or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (request.client.host if request.client else None)
    )


def slugify(value: str) -> str:
    """Convert an arbitrary label into a URL-safe slug.

    Example: "Django REST Framework" -> "django-rest-framework".
    """
    value = (value or "").strip().lower()
    # Replace any run of non-alphanumeric characters with a single hyphen.
    value = re.sub(r"[^a-z0-9]+", "-", value)
    # Trim leading/trailing hyphens.
    return value.strip("-")
