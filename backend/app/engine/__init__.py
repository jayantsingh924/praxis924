# Praxis924 - pluggable tutoring engine (prompts, Lucy, roadmap planning, learner model).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The engine seam.

Code outside the engine gets each engine part from `get_engine()` instead of
importing the implementation module directly. That way a different implementation
can be installed without changing that code. `contracts.py` says what each part must
provide, and `loader.py` says how the implementation is chosen.
"""
from app.engine.loader import get_engine, reset_engine

__all__ = ["get_engine", "reset_engine"]
