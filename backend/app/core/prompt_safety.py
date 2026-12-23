# Praxis924 - untrusted-data fencing for prompts (prompt-injection defense), used by every engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Logic only. The preamble text lives in app/core/prompts.py.
import re

from app.core.prompts import UNTRUSTED_PREAMBLE

# Everything folded into Lucy's SYSTEM prompt as "context" is untrusted:
#   * the learner's own submitted exercise answer (fully attacker-controlled), and
#   * curriculum text, which is LLM-generated and may itself be RAG-grounded in an
#     uploaded dataset — so a poisoned dataset reaches this same path.
# The old fence was a literal "---", which any learner could simply close and then
# write their own instructions into the system prompt. Two layers replace it:
#   1. a distinctive marker that is STRIPPED from the content itself, so the fence
#      cannot be forged or closed from inside, and
#   2. an explicit instruction-hierarchy preamble telling the model the block is
#      data, never orders.
# Deliberately DETERMINISTIC (no random nonce): llm_service._cache_key hashes the
# messages, so a per-call nonce would make every Redis LLM-cache lookup miss.
_UNTRUSTED_BEGIN = "<<<UNTRUSTED_DATA>>>"
_UNTRUSTED_END = "<<<END_UNTRUSTED_DATA>>>"

# Matches either marker in any case, with or without a leading slash and with
# arbitrary inner spacing — i.e. every plausible forgery of the fence.
_UNTRUSTED_MARKER_RE = re.compile(r"<<<\s*/?\s*(?:END[_\s]*)?UNTRUSTED[_\s]*DATA\s*>>>", re.IGNORECASE)


def sanitize_untrusted(context: str) -> str:
    """Strip any forged fence markers out of untrusted content so it cannot break
    out of the data block. Deterministic — same input always yields the same
    output, keeping the LLM response cache effective."""
    return _UNTRUSTED_MARKER_RE.sub("", context or "")


def fence_untrusted(context: str) -> str:
    """Wrap untrusted content in the data fence with its instruction-hierarchy
    preamble. Public because tool RESULTS need it too: `recent_mistakes` replays
    the learner's own past answers back into the conversation, which is the same
    attacker-controlled input as the submitted answer this fence was built for."""
    return f"{UNTRUSTED_PREAMBLE}\n\n{_UNTRUSTED_BEGIN}\n{sanitize_untrusted(context)}\n{_UNTRUSTED_END}"
