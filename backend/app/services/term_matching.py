# Praxis924 — one safe way to ask "does this text mention this technology?"
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Substring matching has produced the same defect twice, in two different subsystems:

  * `"rag"` matched inside `"sto-rag-e"`, so an admin was offered *Storage and persistence* as
    reusable content for RAG Evaluation — and tagged it, putting that lesson on every journey
    that needed the skill.
  * `".NET"` normalised to `"net"` and matched inside `"Kuber-net-es"`, and `"C#"` normalised
    to `"c"` and matched almost anything, so an AWS/Applied-AI job description produced `.NET`
    and `C#` as required skills. The learner then read them under "What Praxis understood".

Both were the same mistake, so this lives in one place and both callers use it.

Two rules:

1. **Boundaries, not substrings.** A term matches only when it is not glued to surrounding
   letters or digits.
2. **Punctuation is identity.** `.NET`, `C#`, `C++` are matched in their RAW form against the
   raw text. Normalising them away is what created the bug: it turned two distinctive names
   into `net` and `c`, and a one-character term matches every document ever written. So the
   haystack is never punctuation-stripped here — the boundary rule alone separates
   `".NET Core"` from `"Kubernetes"`.
"""
import re

# The characters that CARRY meaning in a technology's name. A term containing one of these is
# never treated as a plain word.
_IDENTITY_PUNCT = re.compile(r"[.#+]")


def term_matches(term: str, text: str) -> bool:
    """True when `text` mentions `term` as its own token.

    Works for both plain terms (`"error handling"`) and punctuated names (`".net"`, `"c#"`),
    because the boundary is defined by alphanumerics rather than by `\\b` — `\\b` sits *before*
    a leading dot and would let `".net"` match the `net` inside `kubernetes`.
    """
    needle = (term or "").strip().lower()
    haystack = (text or "").lower()
    if not needle or not haystack:
        return False
    pattern = rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])"
    return re.search(pattern, haystack) is not None


def any_term_matches(terms, text: str) -> bool:
    return any(term_matches(t, text) for t in terms or ())


def matching_terms(terms, text: str) -> list:
    """The terms actually found — callers store these as the evidence for a requirement, so a
    wrong match is visible in the data rather than only on screen."""
    return [t for t in terms or () if term_matches(t, text)]


def has_identity_punctuation(term: str) -> bool:
    return bool(_IDENTITY_PUNCT.search(term or ""))
