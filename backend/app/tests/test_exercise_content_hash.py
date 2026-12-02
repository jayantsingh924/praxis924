# Praxis924 — the exercise content-hash contract (Stage 3, Commit 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Stage 3 creates a revision only when a slot's content hash changes. So the hash
# IS the correctness boundary: anything it fails to notice becomes a stale revision
# that attempts point at, and the symptom appears months later as a learner reading
# a question they never answered.
#
# The dangerous failure here is silent. A hash that ignores a field still returns a
# plausible hex string, still dedupes, still passes any test that only checks
# "same content → same hash". These tests exist to make the ignoring loud.

import hashlib
import json

import pytest

from app.domains.curriculum.models.content import Exercise, ExerciseType
from app.domains.curriculum.services.exercise_content_hash import CONTENT_HASH_VERSION, HASHED_FIELDS, canonical_payload, content_hash

HASH_MSG = (
    "Exercise content-hash contract changed. Revisions are deduplicated by this "
    "hash — a change here re-keys every existing revision, or silently reuses a "
    "stale one. Bump CONTENT_HASH_VERSION rather than editing the scheme in place."
)


def _item(**overrides):
    base = {
        "question": "What does len() return?",
        "options": json.dumps(["length", "type", "id", "size"]),
        "answer": "length",
        "solution": "len() returns the number of items.",
        "objective": "Understand built-in functions",
        "exercise_type": ExerciseType.mcq,
    }
    base.update(overrides)
    return base


# ── 3.9: the guard — a new content field must change the hash ───────────────

def test_every_content_bearing_column_on_exercise_is_hashed():
    """The real guard for task 3.9, and the reason it is written this way.

    Testing "adding a field changes the hash" by passing an extra dict key would
    prove nothing: the hash only reads HASHED_FIELDS, so an unknown key is ignored
    by design. The actual failure mode is someone adding a column to the Exercise
    MODEL and never touching this module — the exercise changes, the hash does not,
    and the revision is silently reused.

    So this asserts against the model's real columns. If you add a content-bearing
    column to Exercise, add it to HASHED_FIELDS (and bump CONTENT_HASH_VERSION).
    If the new column is not content — identity, presentation, bookkeeping — add it
    to NON_CONTENT below with a reason.
    """
    NON_CONTENT = {
        "id",            # relational identity, not content
        "lesson_id",     # relational
        "slot_key",      # business identity — a revision is content, not identity
        "order_index",   # presentation; reordering must not mint a revision
        "created_at",    # bookkeeping
        "skill_id",      # classification link (skill graph), not learner-facing content —
                         # re-tagging a skill must not mint a revision or re-key attempts
    }
    columns = {c.name for c in Exercise.__table__.columns}
    unclassified = columns - NON_CONTENT - set(HASHED_FIELDS)
    assert not unclassified, (
        f"Exercise has column(s) {sorted(unclassified)} that are neither hashed nor "
        f"explicitly declared non-content. A content column missing from HASHED_FIELDS "
        f"means regeneration can change the exercise without creating a revision, and "
        f"attempts will point at a stale snapshot. {HASH_MSG}"
    )


@pytest.mark.parametrize("field", HASHED_FIELDS)
def test_changing_any_hashed_field_changes_the_hash(field):
    """Each hashed field is load-bearing individually — a field that is listed but
    accidentally dropped from the payload would otherwise pass every other test."""
    before = content_hash(_item())
    changed = _item(**{field: ExerciseType.fill_blank if field == "exercise_type" else "something else"})
    assert content_hash(changed) != before, (
        f"changing '{field}' did not change the hash — it is listed in HASHED_FIELDS "
        f"but is not reaching the payload. {HASH_MSG}"
    )


# ── determinism and stability ───────────────────────────────────────────────

def test_identical_content_hashes_identically():
    assert content_hash(_item()) == content_hash(_item())


def test_key_order_does_not_affect_the_hash():
    """Callers build these dicts in whatever order is convenient; the hash must not
    care. `sort_keys` is what guarantees it — this pins that it stays on."""
    forward = _item()
    reversed_order = {k: forward[k] for k in reversed(list(forward))}
    assert content_hash(reversed_order) == content_hash(forward)


def test_hash_is_sha256_over_a_sorted_separator_pinned_blob():
    """A digest that varies per process (PYTHONHASHSEED, dict iteration order, repr
    drift) would mint a fresh revision on every regeneration — the exact churn task
    3.7 exists to prevent. Asserted structurally rather than against a literal
    digest, so a legitimate CONTENT_HASH_VERSION bump doesn't require regenerating a
    magic constant; what is pinned is that the digest derives from a canonical blob
    with sorting and separators fixed, which is what makes it process-independent."""
    payload = canonical_payload(_item())
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    assert content_hash(_item()) == hashlib.sha256(blob.encode("utf-8")).hexdigest()
    assert len(content_hash(_item())) == 64


# ── the collision traps ─────────────────────────────────────────────────────

def test_missing_field_and_explicit_null_hash_identically():
    """A partially-populated dict must not collide with a fully-populated one by
    accident, and must not differ from an explicit null by accident either. Both
    directions are covered: absent normalizes to None."""
    absent = {k: v for k, v in _item().items() if k != "solution"}
    explicit_null = _item(solution=None)
    assert content_hash(absent) == content_hash(explicit_null)
    assert content_hash(absent) != content_hash(_item())


def test_metadata_version_is_inside_the_payload():
    """Bumping the scheme must re-key every hash. If the version lived outside the
    hashed blob, a scheme change would collide with rows written under the old one
    — the failure would be invisible and permanent."""
    assert canonical_payload(_item())["metadata_version"] == CONTENT_HASH_VERSION


def test_swapping_content_between_fields_changes_the_hash():
    """Concatenation-style hashing ("q"+"a") collides when content moves between
    fields. Structured JSON does not — pinned because a "simplification" back to
    string concatenation would pass every test above this one."""
    a = content_hash(_item(question="AB", answer="C"))
    b = content_hash(_item(question="A", answer="BC"))
    assert a != b


def test_an_orm_object_and_an_equivalent_dict_hash_identically():
    """Persistence hashes an Exercise; tests and callers hash dicts. If those two
    paths disagreed, every regeneration would look like a content change."""
    row = Exercise(
        lesson_id=None, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        order_index=7, **{k: v for k, v in _item().items() if k != "exercise_type"},
    )
    assert content_hash(row) == content_hash(_item())


def test_identity_and_presentation_do_not_affect_the_hash():
    """A revision captures what the learner read. Moving an exercise or re-keying it
    is not a content change, and minting revisions for it would defeat dedup."""
    row = Exercise(
        lesson_id=None, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        order_index=0, **{k: v for k, v in _item().items() if k != "exercise_type"},
    )
    moved = Exercise(
        lesson_id=None, exercise_type=ExerciseType.mcq, slot_key="mcq.std.09",
        order_index=99, **{k: v for k, v in _item().items() if k != "exercise_type"},
    )
    assert content_hash(row) == content_hash(moved)


def test_non_ascii_content_hashes_by_characters_not_escapes():
    """`ensure_ascii=False` + an explicit UTF-8 encode. With the default escaping,
    two different Unicode strings can normalize into the same escape sequence text
    in edge cases, and the digest stops reflecting what was actually stored."""
    a = content_hash(_item(question="¿Qué devuelve len()?"))
    b = content_hash(_item(question="Que devuelve len()?"))
    assert a != b
    assert content_hash(_item(question="¿Qué devuelve len()?")) == a
