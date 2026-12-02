# Praxis924 — canonical content hashing for exercise revisions (Stage 3, Commit 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A revision is created only when a slot's content actually changes, and "changed"
# is decided by this hash. That makes the hash the correctness boundary of Stage 3:
# a hash that misses a field silently reuses a stale revision, and the failure only
# surfaces months later as learners reading a question they never answered.
#
# Two rules, both learned the hard way (design.md task 3.3):
#
# 1. Hash the WHOLE payload, never a fixed tuple of (question, options, answer).
#    A fixed tuple looks correct until someone adds `hint` or `explanation` to the
#    exercise — the content changes, the hash does not, and no test notices.
#    `HASHED_FIELDS` is asserted against the Exercise model itself, so adding a
#    content-bearing column without adding it here fails the build.
#
# 2. `metadata_version` is INSIDE the hashed payload. If the hashing scheme ever
#    changes, bumping it re-keys every hash rather than colliding with rows written
#    under the old scheme.

import hashlib
import json
from typing import Any, Mapping

# The hashing scheme's own version. Bump when the canonical form changes
# (field set, serialization, normalization) so old and new hashes cannot collide.
CONTENT_HASH_VERSION = 1

# Every content-bearing field of an exercise, in no particular order — the
# canonical form sorts them. Identity (`slot_key`), relational columns (`id`,
# `lesson_id`), and presentation (`order_index`) are deliberately EXCLUDED:
# a revision captures what the learner read, not where it sat or what it is
# called. Reordering a lesson must not mint a revision.
HASHED_FIELDS = ("question", "options", "answer", "solution", "objective", "exercise_type")


def canonical_payload(source: Mapping[str, Any] | Any) -> dict:
    """The exact dict that gets hashed — exposed so tests and debugging can see it.

    Accepts a mapping or any object with the fields as attributes (an `Exercise`).
    Missing fields become explicit `None` rather than being omitted, so "field
    absent" and "field null" hash identically and a partially-populated dict can
    never collide with a fully-populated one.
    """
    get = source.get if isinstance(source, Mapping) else lambda k, d=None: getattr(source, k, d)
    payload: dict[str, Any] = {"metadata_version": CONTENT_HASH_VERSION}
    for field in HASHED_FIELDS:
        payload[field] = _normalize(get(field))
    return payload


def _normalize(value: Any) -> Any:
    """Collapse representations that mean the same thing to a learner.

    Enum members become their value (an `ExerciseType` and the string "mcq" are the
    same content). Everything else is passed through unchanged — notably, `options`
    stays the raw JSON string it is stored as, because re-parsing it here would make
    the hash depend on this module's parsing rules rather than on what was persisted.
    """
    if hasattr(value, "value") and not isinstance(value, (str, bytes, int, float)):
        return value.value
    return value


def content_hash(source: Mapping[str, Any] | Any) -> str:
    """Stable SHA-256 of an exercise's content. Same content in, same hash out —
    across processes, across restarts, across Python versions.

    `sort_keys` makes key order irrelevant, the explicit separators stop Python's
    default spacing from leaking into the digest, and `ensure_ascii=False` with an
    explicit UTF-8 encode keeps non-ASCII questions hashing by their characters
    rather than by their escape sequences.
    """
    blob = json.dumps(
        canonical_payload(source),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
