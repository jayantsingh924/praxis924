# Praxis924 — "Explain differently": splitting a lesson, and refusing without Redis.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
# The lock and the allowance need a real Redis: test_explain_redis_integration.py.
import pytest

from app.core.config import settings
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Framework, LessonSection, SectionType, Technology,
)
from app.domains.curriculum.services.explain_blocks import split_blocks
from app.domains.mentor.services import explanation_service, lucy_service, lucy_usage

BODY = "This is a long enough body to be worth explaining to somebody who did not follow it the first time. " * 3 + "End."


def headings(content):
    return [b.heading for b in split_blocks(content)]


def test_each_heading_with_its_text_is_one_block():
    text = f"> TL;DR: short\n\n### One\n{BODY}\n\n### Two ###\n{BODY}\n\n\n"
    one, two = split_blocks(text)
    assert (one.heading, two.heading) == ("One", "Two")
    assert text.split("\n")[one.end_line - 1] == BODY   # not the blank line after it
    assert "TL;DR" not in one.text and "Two" not in one.text


def test_a_hash_inside_code_is_not_a_heading():
    assert headings(f"### A\n{BODY}\n```python\n# comment\n```\n~~~~\n~~~\n# still code\n~~~~\n### B\n{BODY}") == ["A", "B"]


def test_a_short_step_or_mostly_code_gets_no_block():
    code = "```json\n" + "one two three four five\n" * 30 + "```"
    assert headings(f"### Run it\nOpen your terminal and start the app.\n### Output\nYou should see:\n{code}\n### Why\n{BODY}\n{code}") == ["Why"]


def test_only_the_two_wordiest_parts_of_a_section_get_a_block():
    text = f"### A\n{BODY} More words.\n### B\n{BODY}\n### C\n{BODY} Even more words here."
    assert headings(text) == ["A", "C"]


def test_a_heading_with_only_a_subheading_under_it_gets_no_block():
    assert headings(f"## Parent\n\n### Child\n{BODY}") == ["Child"]


def test_a_closing_recap_gets_no_block():
    text = "\n".join(f"### {h}\n{BODY}" for h in ("One", "Summary", "**Conclusion:**", "सारांश", "Summary of HTTP methods"))
    assert headings(text) == ["One", "Summary of HTTP methods"]


def test_hindi_and_special_characters():
    assert headings(f"### डेकोरेटर क्या है? `@app.get` & <T>\r\n{BODY}\r\n### C#\n{BODY}") == [
        "डेकोरेटर क्या है? `@app.get` & <T>", "C#"]


def test_the_id_follows_the_text_not_the_position():
    a, b = f"### Same\n{BODY}", f"### Same\n{BODY} More."
    first, second = split_blocks(f"{a}\n\n{b}")
    assert first.id != second.id   # one name, two texts
    assert [x.id for x in split_blocks(f"{b}\n\n{a}")] == [second.id, first.id]
    assert split_blocks(a + " Edited.")[0].id != first.id


@pytest.mark.parametrize("text, problem", [
    ("", "empty"), ("A route maps a URL to a", "cut mid-sentence"), ("See:\n```python\nx = 1", "cut inside a code block"),
    ("word " * 230 + ".", "too long"), ("```mermaid\ngraph TD\n```", "diagram"),
    ("A route maps a URL to a function.", None), ("Like this:\n```python\nx = 1\n```", None),
])
def test_unusable_answers_are_refused(text, problem):
    assert explanation_service.problem_with(text.strip(), True) == problem


def test_only_another_example_of_a_part_with_code_may_show_code():
    plain, code = split_blocks(f"### A\n{BODY}\n### B\n{BODY}\n```python\nx = 1\n```")
    allowed = explanation_service._code_allowed
    assert allowed(code, "example")
    assert not allowed(plain, "example") and not allowed(code, "analogy")
    assert explanation_service.problem_with("Like this:\n```python\nx = 1\n```", False)


def test_only_the_reviewed_model_may_answer(monkeypatch):
    """If it fails there is no answer: another provider's was never reviewed."""
    from app.integrations.ai.llm_service import llm_service
    asked = []
    monkeypatch.setattr(llm_service, "provider", "groq")
    monkeypatch.setattr(llm_service, "_paid_ok", True)
    monkeypatch.setattr(llm_service, "_query_groq", lambda *a, **k: asked.append("groq") or "Unreviewed.")
    monkeypatch.setattr(llm_service, "_query_openai", lambda *a, **k: asked.append(k["model"]))
    block = split_blocks(f"### A\n{BODY}")[0]
    with pytest.raises(explanation_service.ExplanationUnavailable):
        explanation_service._generate("T", block.text, block, "simpler", "en")
    assert asked == ["gpt-4o"]


# ── Over HTTP ─────────────────────────────────────────────────────────────────

@pytest.fixture
def lesson(db_session, monkeypatch):
    monkeypatch.setattr(settings, "EXPLAIN_DIFFERENTLY_ENABLED", True)
    tech = Technology(name="Py", slug="py-explain")
    db_session.add(tech)
    db_session.flush()
    domain = Domain(technology_id=tech.id, name="Web", slug="web-explain")
    db_session.add(domain)
    db_session.flush()
    fw = Framework(name="Fw", slug="fw-explain", domain_id=domain.id)
    db_session.add(fw)
    db_session.flush()
    item = ContentItem(framework_id=fw.id, title="Routes", slug="routes-explain", status=ContentStatus.published)
    db_session.add(item)
    db_session.flush()
    for i, (kind, text) in enumerate([
        (SectionType.main_explanation, f"### Long start\n{'Filler text. ' * 300}"),
        (SectionType.practical_explanation, f"### The example\n{BODY}"),
        (SectionType.summary, f"### Recap\n{BODY}"),
    ]):
        db_session.add(LessonSection(lesson_id=item.id, section_type=kind, content=text, order_index=i))
    db_session.commit()
    db_session.refresh(item)
    return item


def login(client, email):
    body = {"email": email, "password": "strongPassword123!", "full_name": "E",
            "experience_level": "fresher", "target_role": "Python Developer"}
    client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/token", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def blocks_from(client, lesson):
    sections = client.get(f"/api/v1/content/items/{lesson.id}").json()["sections"]
    return {s["section_type"]: s["explain_blocks"] for s in sections}


def test_only_the_two_explaining_sections_offer_it(client, lesson):
    blocks = blocks_from(client, lesson)
    assert len(blocks["main_explanation"]) == len(blocks["practical_explanation"]) == 1
    assert blocks["summary"] == []


def test_switched_off_there_is_no_button_and_no_answer(client, lesson, monkeypatch):
    block_id = blocks_from(client, lesson)["practical_explanation"][0]["id"]
    monkeypatch.setattr(settings, "EXPLAIN_DIFFERENTLY_ENABLED", False)
    assert not any(blocks_from(client, lesson).values())
    r = client.post(f"/api/v1/content/items/{lesson.id}/explain", headers=login(client, "ex0@x.com"),
                    json={"block_id": block_id, "style": "simpler"})
    assert r.status_code == 503


def test_without_redis_nothing_is_generated(client, lesson, monkeypatch):
    monkeypatch.setattr(lucy_usage, "redis_client", lambda: None)
    called = []
    monkeypatch.setattr(explanation_service, "_generate", lambda *a: called.append(a))
    block_id = blocks_from(client, lesson)["practical_explanation"][0]["id"]
    headers, url = login(client, "ex1@x.com"), f"/api/v1/content/items/{lesson.id}/explain"
    body = {"block_id": block_id, "style": "simpler"}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers=headers).status_code == 503
    assert client.post("/api/v1/content/explain-code", json={"code": "x = 1"}, headers=headers).status_code == 503
    assert called == []


def test_a_block_that_was_edited_away_asks_for_a_refresh(client, lesson):
    r = client.post(f"/api/v1/content/items/{lesson.id}/explain", headers=login(client, "ex2@x.com"),
                    json={"block_id": "0" * 20, "style": "simpler"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "LESSON_CHANGED"


def test_a_style_that_did_not_pass_the_review_is_closed(client, lesson, monkeypatch):
    monkeypatch.setattr(explanation_service, "saved_answer", lambda *a: {"text": "Never shown."})
    block_id = blocks_from(client, lesson)["practical_explanation"][0]["id"]
    r = client.post(f"/api/v1/content/items/{lesson.id}/explain", headers=login(client, "ex4@x.com"),
                    json={"block_id": block_id, "style": "analogy"})
    assert r.status_code == 503


def test_a_learner_cannot_remove_an_answer(client, lesson):
    r = client.delete(f"/api/v1/content/items/{lesson.id}/explain", headers=login(client, "ex3@x.com"),
                      params={"block_id": "0" * 20, "style": "simpler"})
    assert r.status_code == 403


def test_lucy_is_told_the_block_first(client, db_session, lesson, monkeypatch):
    """The example starts after character 3,000, so Lucy never used to see it."""
    from app.domains.mentor.schemas.chat import ExplainRef
    monkeypatch.setattr(explanation_service, "saved_answer", lambda *a: {"text": "Said simply."})
    block_id = blocks_from(client, lesson)["practical_explanation"][0]["id"]
    scope = {"lesson_id": lesson.id}
    plain, _ = lucy_service.build_grounding_context(db_session, None, override=scope)
    assert BODY not in plain
    text, _ = lucy_service.build_grounding_context(
        db_session, None, override={**scope, "explain": ExplainRef(block_id=block_id, style="simpler")})
    assert len(text) <= 3000
    assert text.index("The example") < text.index(BODY) < text.index("Said simply.") < text.index("Filler text.")
