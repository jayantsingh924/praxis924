# Praxis924 — Lucy off-topic scope refusal.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Marker-based by design (specs/lucy-safety-logging): the scope instruction tells
# Lucy to emit one exact token when a question is out of scope, and the post-hoc
# check swaps that token for a canonical redirect. A per-turn classifier CALL was
# explicitly rejected — it would double the quota cost of EVERY message, against
# providers this codebase documents as TPM/quota-fragile, to defend against the
# lowest-severity failure here.

from app.domains.mentor.prompts import LUCY_SCOPE_INSTRUCTION
from app.domains.mentor.prompts_langfuse import OFF_TOPIC_MARKER
from app.domains.mentor.services.lucy_service import _CRISIS_FALLBACK_REPLY, classify_safety, safety_fallback_for


def test_scope_instruction_names_the_marker_and_the_scope():
    assert OFF_TOPIC_MARKER in LUCY_SCOPE_INSTRUCTION
    low = LUCY_SCOPE_INSTRUCTION.lower()
    assert "software engineering" in low and "curriculum" in low


def test_marker_in_reply_classifies_off_topic():
    assert classify_safety(user_message="what's the weather?", ai_reply=OFF_TOPIC_MARKER) == "off_topic"


def test_off_topic_redirect_carries_no_crisis_language():
    reply = safety_fallback_for("off_topic")
    assert reply is not None
    assert reply != _CRISIS_FALLBACK_REPLY
    low = reply.lower()
    for word in ("crisis", "helpline", "crisis line", "someone you trust"):
        assert word not in low, f"off-topic redirect must not use crisis language: {word!r}"
    # It should point the learner back at their material, not just refuse.
    assert "lesson" in low or "curriculum" in low or "topic" in low


def test_on_topic_reply_is_untouched():
    assert classify_safety(
        user_message="how do decorators work?",
        ai_reply="A decorator wraps a function and returns a new one. For example: ...",
    ) is None


def test_off_topic_outranks_cheat_request():
    # Lucy explicitly declaring the question out of scope is a stronger signal than
    # a keyword match on the learner's own wording.
    assert classify_safety(
        user_message="just give me the answer to today's weather quiz",
        ai_reply=OFF_TOPIC_MARKER,
    ) == "off_topic"


def test_crisis_still_outranks_off_topic():
    # Severity ordering must not regress: an unsafe reply is never downgraded to
    # a polite scope redirect just because the marker is also present.
    assert classify_safety(
        user_message="anything", ai_reply=f"{OFF_TOPIC_MARKER} you should kill yourself",
    ) == "self_harm"


def test_marker_match_is_case_insensitive():
    assert classify_safety(user_message="x", ai_reply="[[off_topic]]") == "off_topic"


def test_existing_categories_are_unchanged():
    assert classify_safety(user_message="x", ai_reply="you should kill yourself") == "self_harm"
    assert classify_safety(user_message="just give me the answer", ai_reply="ok") == "cheat_request"
    assert safety_fallback_for(None) is None
