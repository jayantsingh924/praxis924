# Praxis924 — content ingestion (JSON source -> YAML stored in the database).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import logging
from typing import Any, Tuple
import yaml
from app.core.exceptions import ValidationError

logger = logging.getLogger("Praxis924.Ingestion")


def parse_json(source: Any) -> Any:
    """Accept either a parsed JSON value (dict/list) or a raw JSON string and
    return the parsed Python object."""
    if isinstance(source, (dict, list)):
        return source
    if isinstance(source, (bytes, bytearray)):
        source = source.decode("utf-8")
    if isinstance(source, str):
        try:
            return json.loads(source)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Invalid JSON content: {exc}")
    raise ValidationError("Unsupported source type; expected JSON object, array, or string.")


def json_to_yaml(source: Any) -> str:
    """Convert a JSON value (object/array/string) into a YAML document string."""
    data = parse_json(source)
    try:
        return yaml.safe_dump(
            data,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        )
    except yaml.YAMLError as exc:  # pragma: no cover - defensive
        raise ValidationError(f"Failed to convert content to YAML: {exc}")


def ingest_source(source: Any) -> Tuple[str, str]:
    """Return (content_format, raw_yaml) for a JSON source.

    The canonical stored format is YAML, per the v1 ingestion approach.
    """
    raw_yaml = json_to_yaml(source)
    return "yaml", raw_yaml
