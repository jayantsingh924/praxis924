# Praxis924 — regression test for the 2026-08-15 root-cause fix: generate_exercises must
# tell the model not to invent a URL/website/documentation reference UNCONDITIONALLY, not
# only on evidence-grounded (research) runs. Copyright (c) 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
#
# Measured on the Python Basics pilot: seed-grounded lessons (no research pack — the large
# majority of Learning Paths) got NO "never cite a source" instruction at all, and the model
# reliably invented a plausible-looking "official documentation" URL (`docs.python`,
# `www.python`) for 2 of 3 pilot lessons, roughly half their slots once the deterministic
# reference-defect gate started catching it. The fix must reach BOTH generation modes.

from app.integrations.ai.llm_service import llm_service


def test_reference_instruction_present_regardless_of_evidence_grounding(monkeypatch):
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    for evidence_grounded in (False, True):
        captured.clear()
        llm_service.generate_exercises(
            kind="mcq", kind_label="multiple-choice (MCQ)", title="Getting Started with Python",
            topic="installation", source="", count=1, lesson_content="body",
            evidence_grounded=evidence_grounded,
        )
        assert "REFERENCES" in captured["user"], (
            f"missing unconditional reference instruction (evidence_grounded={evidence_grounded})"
        )
        assert "do not invent" in captured["user"].lower()


def test_reference_instruction_wording_forbids_the_measured_defect():
    block = llm_service._no_invented_reference_block()
    assert "url" in block.lower()
    assert "website" in block.lower() or "documentation" in block.lower()
    assert "invent" in block.lower()


def test_reference_instruction_never_hands_back_a_literal_forbidden_example():
    """VERBATIM root-cause regression, 2026-08-16: v1 of this block named 'docs.python' and
    'www.python' as EXAMPLES of what not to invent — and a Strings lesson's exercise
    generator, needing SOME string literal for its "create a string" questions, lifted those
    exact tokens straight out of its own prompt and used them AS example content
    (`my_string = "index.html"`, `website = "Visit www.python"`) instead of as citations.
    Naming a concrete forbidden example handed the model vocabulary to reuse; the block must
    never contain a literal candidate string like this again."""
    block = llm_service._no_invented_reference_block()
    assert "docs.python" not in block
    assert "www.python" not in block


def test_reference_instruction_covers_string_literal_filler_content_too():
    """The root-cause fix isn't just 'don't cite a source' — it explicitly extends to EVERY
    string literal the model writes, since the observed failure was never a citation, it was
    a URL/filename-SHAPED value picked as generic filler text for a string-creation exercise."""
    block = llm_service._no_invented_reference_block().lower()
    assert "string literal" in block
    assert "filename" in block or "domain" in block
    assert "plain" in block or "ordinary" in block


# --------------------------------------------------------------------------
# Bounded 2-round replacement — structured rejection context (2026-08-16, after
# Round 5 measured the reference validator catching 50+ hallucinations on every
# single unguided retry attempt, with no feedback steering the model away).
# --------------------------------------------------------------------------

def test_rejection_context_absent_produces_no_block():
    assert llm_service._replacement_rejection_block(None) == ""
    assert llm_service._replacement_rejection_block({}) == ""


def test_rejection_context_names_the_forbidden_references_and_defect_categories():
    block = llm_service._replacement_rejection_block({
        "defect_categories": ["ungrounded_reference"],
        "forbidden_references": ["docs.python", "www.python"],
    })
    assert "docs.python" in block
    assert "www.python" in block
    assert "ungrounded_reference" in block
    assert "self-contained" in block.lower()


def test_rejection_context_warns_against_reusing_forbidden_tokens_as_filler_content():
    """Same self-sabotage risk as `_no_invented_reference_block`: naming a forbidden token
    (even one the model itself produced and had rejected) without warning against reusing it
    as ordinary string-literal filler risks the model doing exactly that on the replacement
    attempt too."""
    block = llm_service._replacement_rejection_block({
        "defect_categories": ["ungrounded_reference"],
        "forbidden_references": ["www.python"],
    }).lower()
    assert "filler" in block
    assert "plain" in block or "ordinary" in block


def test_rejection_context_never_hands_back_the_original_rejected_question():
    """Deliberately structured, not the raw rejected item — handing the model its own
    rejected question/answer invites a light reword of the SAME defect rather than an
    actually different question. The block is built ONLY from `defect_categories` /
    `forbidden_references` — it must never surface a "question"/"answer" key even if one
    is present in the context dict, since nothing in it ever reads those keys."""
    block = llm_service._replacement_rejection_block({
        "defect_categories": ["ungrounded_reference"],
        "forbidden_references": ["docs.python"],
        "question": "Which website should you visit?",  # must be ignored
        "answer": "docs.python",
    })
    assert "Which website should you visit?" not in block


def test_reference_instruction_and_rejection_block_both_present_when_context_given(monkeypatch):
    """A replacement attempt must still get the unconditional 'never invent a reference'
    instruction ON TOP OF the structured rejection context — the two are independent."""
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    llm_service.generate_exercises(
        kind="mcq", kind_label="multiple-choice (MCQ)", title="Getting Started with Python",
        topic="installation", source="", count=1, lesson_content="body",
        rejection_context={"defect_categories": ["ungrounded_reference"], "forbidden_references": ["docs.python"]},
    )
    assert "REFERENCES" in captured["user"]
    assert "PREVIOUS ATTEMPT" in captured["user"]
    assert "docs.python" in captured["user"]


# --------------------------------------------------------------------------
# Round 8 (2026-08-16): generic exercise-generation policy, unconditional. Rescanning the
# remaining 6 Python Basics lessons found the SAME external-reference hallucination Round 7
# fixed for Strings recurring across Lists, Dictionaries, Basic I/O, and Type Conversion —
# 40+ instances, every one correctly rejected, but a curriculum-wide tendency rather than a
# one-lesson quirk. Basic Input and Output also surfaced generic recall-shape questions
# ("...as demonstrated in the lesson?") that the existing anchoring gate silently skipped for
# every seed-grounded lesson (see the parallel fix in `exercise_validators.py`). This block
# states the policy explicitly rather than adding another one-off patch.
# --------------------------------------------------------------------------

def test_self_contained_policy_present_regardless_of_evidence_grounding(monkeypatch):
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    for evidence_grounded in (False, True):
        captured.clear()
        llm_service.generate_exercises(
            kind="mcq", kind_label="multiple-choice (MCQ)", title="Basic Input and Output",
            topic="reading user input", source="", count=1, lesson_content="body",
            evidence_grounded=evidence_grounded,
        )
        assert "EXERCISE POLICY" in captured["user"], (
            f"missing unconditional exercise policy (evidence_grounded={evidence_grounded})"
        )


def test_self_contained_policy_names_all_five_rules():
    block = llm_service._self_contained_exercise_policy_block()
    assert "self-contained" in block.lower()
    assert "lesson-grounded" in block.lower()
    assert "external reference" in block.lower()
    assert "recall" in block.lower()
    assert "documentation lookup" in block.lower()


def test_self_contained_policy_gives_a_concrete_recall_shape_example():
    """The policy must be concrete enough to act on — naming the exact observed defect
    ('...as demonstrated in the lesson?') and a corrected alternative, not just an abstract
    principle the model has no template to follow."""
    block = llm_service._self_contained_exercise_policy_block()
    assert "as demonstrated in the lesson" in block
    assert "input()" in block  # the corrected example must show a concrete, answerable form


# --------------------------------------------------------------------------
# Phase B (2026-08-18): zero-option MCQ contract. Root-cause diagnostic (read-only,
# monkeypatched `_run_llm` capturing raw text) found the model itself emitting
# syntactically valid JSON with "options": [] — `_safe_json_list` and
# `_coerce_exercise_items` were checked and pass `options` through untouched, so this is
# a generation-prompt fix, not a parsing fix. UNCONDITIONAL for every MCQ (not gated by
# cognitive_angle): "2-4 non-empty options" is true regardless of angle, and this
# tightens nothing that was previously looser for non-code-grounded angles.
# --------------------------------------------------------------------------

def test_options_contract_present_for_mcq_regardless_of_angle(monkeypatch):
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    for angle in ("predict_output", "trace_execution", "spot_the_bug", "reasoning_why", ""):
        captured.clear()
        llm_service.generate_exercises(
            kind="mcq", kind_label="multiple-choice (MCQ)", title="Loop Control",
            topic="break, continue, and loop else clauses", source="", count=1,
            lesson_content="body", cognitive_angle=angle,
        )
        assert "OPTIONS CONTRACT" in captured["user"], f"missing for angle={angle!r}"


def test_options_contract_absent_for_non_mcq_kinds(monkeypatch):
    """Legacy kinds (fill_blank/calculation) legitimately have empty options — the
    contract must not leak into their prompt and contradict the existing rule for them."""
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    llm_service.generate_exercises(
        kind="fill_blank", kind_label="fill-in-the-blank", title="Loop Control",
        topic="loops", source="", count=1, lesson_content="body",
    )
    assert "OPTIONS CONTRACT" not in captured["user"]
    assert "non-empty ONLY for multiple-choice, else []" in captured["user"]


def test_mcq_return_format_forbids_empty_options_explicitly(monkeypatch):
    """The literal JSON-shape instruction at the end of the prompt used to say 'non-empty
    ONLY for multiple-choice, else []' for EVERY kind — for kind='mcq' that reads as
    permission for options to sometimes legitimately be [], which is exactly the
    ambiguity the diagnostic's observed defect is consistent with. MCQ's own return-format
    line must say "never empty" outright, not describe a conditional that doesn't apply."""
    monkeypatch.setattr(llm_service, "hf_token", "test-token")
    monkeypatch.setattr(llm_service, "provider", "huggingface")

    captured = {}

    def _fake_run_llm(system, user, **kw):
        captured["user"] = user
        return "[]"

    monkeypatch.setattr(llm_service, "_run_llm", _fake_run_llm)

    llm_service.generate_exercises(
        kind="mcq", kind_label="multiple-choice (MCQ)", title="Loop Control",
        topic="loops", source="", count=1, lesson_content="body",
    )
    assert "never empty" in captured["user"]
    assert "non-empty ONLY for multiple-choice, else []" not in captured["user"]


def test_options_contract_wording_names_the_measured_defect_and_the_fix():
    block = llm_service._mcq_options_contract_block()
    assert "options" in block.lower()
    assert "2" in block and "4" in block
    assert '"options": []' in block or "never" in block.lower()
    assert "answer" in block.lower()
    # The generate-options-before-finalizing-the-question ordering hint, specifically
    # for code-tracing questions (the angle family where the defect was observed).
    assert "before" in block.lower()
