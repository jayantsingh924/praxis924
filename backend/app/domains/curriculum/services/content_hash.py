# Praxis924 — canonical content hashing for the CCSS Diff Engine (ADR 0016).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# ONE hash function, called on BOTH sides of a sync (pool JSON and DB rows) so equality is
# meaningful. The hash is DERIVED, never persisted (ADR 0016): the Diff Engine computes it on
# demand at diff time and compares — cheap at this scale, and computed-fresh can never go stale.
# Persisting it is a deferred, measure-first optimization; if ever added it stays strictly
# derived (auto-regenerated on every write, never authoritative).

import hashlib
import json

# The FAITHFUL fields the canonical pool stores (ADR 0015). The hash must cover exactly these,
# so a pool<->DB round-trip that preserves content produces an identical hash.
_LESSON_FIELDS = ("slug", "title", "topic", "level", "objective", "exclusions", "order_index")
_SECTION_FIELDS = ("section_type", "order_index", "content", "score", "rounds")
_EXERCISE_FIELDS = ("slot_key", "exercise_type", "order_index", "question", "options", "answer", "solution")


def canonical_lesson_hash(lesson: dict, sections: list, exercises: list) -> str:
    """Deterministic SHA-256 of a lesson's faithful content (its fields + all sections +
    all exercises). Order-normalised — sections by (order_index, section_type), exercises by
    (order_index, slot_key) — so ordering noise never registers as a change. Equal iff the
    content is equal, on either side of a sync. `options` is normalised to a list by the caller
    (the exporter's `_parse_options`) before hashing so JSON-vs-Python-repr never diverges."""
    payload = {
        "lesson": {k: lesson.get(k) for k in _LESSON_FIELDS},
        "sections": sorted(
            ({k: s.get(k) for k in _SECTION_FIELDS} for s in sections),
            key=lambda s: (s.get("order_index") or 0, s.get("section_type") or ""),
        ),
        "exercises": sorted(
            ({k: e.get(k) for k in _EXERCISE_FIELDS} for e in exercises),
            key=lambda e: (e.get("order_index") or 0, e.get("slot_key") or ""),
        ),
    }
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
