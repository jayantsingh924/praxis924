# Praxis924 - engine loader.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Picks the engine implementation once per process.

`settings.ENGINE_PROVIDER` chooses it:
- a module path, such as "praxis924_engine", whose `Engine` attribute is a class or
  an instance;
- "entrypoint:<name>", for a package registered under the `praxis924.engine`
  entry-point group;
- empty: the bundled open engine, `app.engine.basic`.
"""
from __future__ import annotations

import importlib
import logging
import threading
from importlib.metadata import entry_points

from app.core.config import settings
from app.engine.contracts import PARTS, Engine

logger = logging.getLogger("Praxis924.Engine")

DEFAULT_PROVIDER = "app.engine.basic"
ENTRY_POINT_GROUP = "praxis924.engine"

_engine: Engine | None = None
_lock = threading.Lock()


class EngineLoadError(RuntimeError):
    pass


def _resolve(provider: str):
    if provider.startswith("entrypoint:"):
        name = provider.split(":", 1)[1]
        matches = [ep for ep in entry_points(group=ENTRY_POINT_GROUP) if ep.name == name]
        if not matches:
            raise EngineLoadError(f"No '{ENTRY_POINT_GROUP}' entry point named '{name}' is installed")
        obj = matches[0].load()
    else:
        try:
            module = importlib.import_module(provider)
        except ImportError as exc:
            raise EngineLoadError(f"ENGINE_PROVIDER '{provider}' cannot be imported: {exc}") from exc
        obj = getattr(module, "Engine", None)
        if obj is None:
            raise EngineLoadError(f"ENGINE_PROVIDER '{provider}' has no 'Engine' attribute")
    return obj() if isinstance(obj, type) else obj


def check_engine(engine) -> None:
    """Raise EngineLoadError unless every part satisfies its contract."""
    missing = [part for part, proto in PARTS.items()
               if not isinstance(getattr(engine, part, None), proto)]
    if missing:
        raise EngineLoadError(
            f"Engine '{getattr(engine, 'name', '?')}' does not satisfy the contract for: {', '.join(missing)}"
        )


def get_engine() -> Engine:
    """The engine for this process, loaded and checked against the contracts on first use."""
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                provider = (settings.ENGINE_PROVIDER or DEFAULT_PROVIDER).strip()
                engine = _resolve(provider)
                check_engine(engine)
                logger.info("Engine loaded: %s (%s)", getattr(engine, "name", provider), provider)
                _engine = engine
    return _engine


def reset_engine() -> None:
    """Drop the loaded engine so the next `get_engine()` loads it again. Used by tests."""
    global _engine
    with _lock:
        _engine = None
