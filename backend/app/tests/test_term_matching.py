# Praxis924 — the shared term matcher (the substring bug, twice burned).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Two subsystems made the same mistake, so the rules live in one place and are pinned here.

Real incidents:
  * `"rag"` matched inside `"storage"` -> an admin tagged *Storage and persistence* to RAG
    Evaluation, which then reached every learner needing that skill.
  * `".net"` normalised to `"net"` and matched inside `"Kubernetes"`, and `"c#"` normalised to
    `"c"` and matched almost anything, so an AWS/Applied-AI job description reported `.NET` and
    `C#` as required skills — under a heading that says "What Praxis understood".
"""
from app.domains.curriculum.services.term_matching import any_term_matches, matching_terms, term_matches

AWS_JD = """Applied AI Full Stack Engineer II (AWS)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required. Experience with Kubernetes and Terraform is a plus.
"""
DOTNET_JD = """Backend Engineer (.NET)

You will build services in C# on .NET 8, and some legacy C++ interop.
"""


def test_punctuated_names_are_not_dissolved_into_letters():
    """The incident: normalising `.NET` to `net` and `C#` to `c`. Punctuation is identity."""
    assert term_matches(".net", AWS_JD) is False        # not the "net" inside "Kubernetes"
    assert term_matches("c#", AWS_JD) is False          # a bare "c" must not match prose
    assert term_matches(".net", DOTNET_JD) is True
    assert term_matches("c#", DOTNET_JD) is True
    assert term_matches("c++", DOTNET_JD) is True


def test_plain_terms_match_only_on_boundaries():
    assert term_matches("rag", "Storage and persistence") is False
    assert term_matches("rag", "Fragment basics") is False
    assert term_matches("rag", "Evaluating RAG pipelines") is True


def test_legitimate_literal_matches_still_work():
    """The fix must not buy safety by matching nothing."""
    assert term_matches("error handling", AWS_JD) is True
    assert term_matches("http api design", AWS_JD) is True
    assert set(matching_terms(["error handling", "http api design", ".net"], AWS_JD)) == {
        "error handling", "http api design"}


def test_any_term_matches_is_the_or_of_the_terms():
    assert any_term_matches(["kubernetes", "zzz"], AWS_JD) is True
    assert any_term_matches(["zzz", "qqq"], AWS_JD) is False
    assert any_term_matches([], AWS_JD) is False
