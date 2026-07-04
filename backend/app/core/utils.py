# Praxis924 — shared utilities.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import re

def slugify(value: str) -> str:
    """Convert an arbitrary label into a URL-safe slug.

    Example: "Django REST Framework" -> "django-rest-framework".
    """
    value = (value or "").strip().lower()
    # Replace any run of non-alphanumeric characters with a single hyphen.
    value = re.sub(r"[^a-z0-9]+", "-", value)
    # Trim leading/trailing hyphens.
    return value.strip("-")
