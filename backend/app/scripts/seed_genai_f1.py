# Praxis924 — seed GenAI Fundamentals F1 "LLM & Prompt Foundations" (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# First path of the GenAI domain (GDDD v1.1.0). Blueprint FROZEN v1.0 2026-08-05 —
# docs/curriculum/blueprints/f1-llm-and-prompt-foundations.md is the source of truth; this
# script encodes it verbatim. Concept-centric foundations path: the LEARNING CONTINUITY
# ARTIFACT is an evolving PROGRAM — the ResearchAssistant CLI that grows every lesson
# (ask() -> +system prompt -> +AssistantConfig -> +few-shot format -> +Conversation ->
# +streaming/cost/errors). AUTHORING-MACHINE DB ONLY until the GDDD Q5 integration gates
# clear (Backup + Skill Tagging -> canonical amendment -> CCSS).
#
# Owner generation caution (binding): generate L1 FIRST, review, repair, audit, owner
# review — only then L2–L6. Never the whole path in one shot.
#
#   python -m app.scripts.seed_genai_f1 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.models.content import (
    ContentItem, Domain, Framework, Technology, LessonSection, Exercise,
    ContentStatus, GenerationStatus, LessonLevel,
)

from app.scripts.seed_fastapi_path2 import _slugify

# Canonical placement (docs/architecture/canonical-product-decisions.md + GDDD §5):
# Python ▸ AI/ML (branch domain) ▸ GenAI Fundamentals (leaf AREA domain — paths attach
# directly, the JavaScript▸Fundamentals precedent) ▸ Framework row = this path.
TECH_SLUG = "python"                            # MUST already exist
AREA_NAME, AREA_SLUG = "AI / ML", "ai-ml"       # branch domain under Python
FUND_NAME, FUND_SLUG = "GenAI Fundamentals", "genai-fundamentals"   # leaf area domain
PATH_NAME = "LLM & Prompt Foundations"
PATH_SLUG = "llm-and-prompt-foundations"

CAPSTONE = (
    "This is the learner's FIRST GenAI path. NORTH STAR: the learner goes from 'I have used "
    "ChatGPT' to 'I can build with an LLM' — they understand what a model does with their text "
    "(tokens, context window, completion), engineer prompts deliberately instead of guessing, "
    "control output behavior (roles, sampling, examples, format), hold a multi-turn conversation "
    "inside a context budget, and finish with a working command-line ResearchAssistant they built "
    "themselves — streaming its answers, aware of its own token cost, and honest when the API "
    "fails. No framework, no magic: one SDK, plain Python, complete understanding of every line.\n"
    "\n"
    "COURSE-TYPE PHILOSOPHY (concept-centric foundations path, NOT a framework path): "
    "INTUITION BEFORE API — every lesson opens with a visual/mental model of what the model does "
    "before any code; the SDK is notation, the mental model is the subject. The LLM is a "
    "PROBABILISTIC COMPONENT the learner's CODE controls — lessons teach reducing uncertainty "
    "(pinning format, bounding context, measuring cost), never 'prompt magic'. NOTHING IS HIDDEN — "
    "no wrapper libraries, no chains, no agents; the learner sees the raw request/response shape.\n"
    "\n"
    "LEARNING CONTINUITY ARTIFACT: one PROGRAM that GROWS across the path — the SAME code evolves, "
    "never a fresh script per lesson:\n"
    "  L1: ask() one-shot call (client, MODEL_ID)\n"
    "  L2: ResearchAssistant class wrapping ask() with a system prompt\n"
    "  L3: + AssistantConfig dataclass (temperature/top_p/max_tokens)\n"
    "  L4: + few-shot examples and a pinned line-based output format\n"
    "  L5: + Conversation memory (Message list, token budget, oldest-first trimming)\n"
    "  L6: + streaming, PRICING-driven cost report, graceful error handling — the finished CLI\n"
    "PINNED CCOs (reuse these EXACT names, never rename or re-invent): ResearchAssistant, "
    "AssistantConfig, Conversation, Message, MODEL_ID, client, ask, PRICING. Once an object "
    "appears it PERSISTS; later lessons extend it, they never replace it with a differently-named "
    "object.\n"
    "\n"
    "CANONICAL CONCEPT TERMS (GDDD Appendix A is binding): token, context window, prompt, "
    "completion, sampling, few-shot. Use this exact terminology consistently.\n"
    "\n"
    "PATH INVARIANTS (local, load-bearing): ONE SDK ONLY — the official `openai` Python SDK "
    "against an OpenAI-compatible endpoint; no LangChain, no LiteLLM, no second provider (that is "
    "a later path). The model id is the single pinned constant MODEL_ID = \"gpt-5-mini\" in every "
    "code sample — the curriculum teaches MODEL-INDEPENDENT concepts and MODEL_ID exists only to "
    "stabilize code examples; no lesson may hinge on a specific model's behavior. EVERY code "
    "sample is runnable as-is with an API key in OPENAI_API_KEY — complete imports, no elided "
    "fragments, no pseudo-code. API errors are caught with a simple try/except and an honest "
    "message from the first call onward (retry/failover is a later path). PLAIN PYTHON ONLY — "
    "standard library + the pinned SDK; no async; ResearchAssistant is introduced in L2 when "
    "state earns it, not before. THE KEY GATE LIVES AT THE END OF L1 ONLY — L1 is structured "
    "theory -> visual intuition -> fully annotated demo transcript (requires nothing to run) -> "
    "guided API-key setup -> first call, so a learner WITHOUT a key completes 70-80% of L1. "
    "COST IS NEVER HARD-CODED — cost calculation uses the configurable PRICING dict (or provider "
    "metadata), never hard-coded per-token prices in prose; prices shown are illustrative and "
    "marked as such. SDK IDIOM IS PINNED (drift observed in L1 generation, 2026-08-05): use the "
    "MODERN openai>=1.0 client idiom ONLY — `from openai import OpenAI; client = OpenAI()` and "
    "`client.chat.completions.create(model=MODEL_ID, messages=[...])`; NEVER the legacy "
    "`openai.ChatCompletion.create` / module-level `openai.api_key` idiom, and NEVER dict-style "
    "response access (`response['choices']`) — responses are objects "
    "(`response.choices[0].message.content`, `response.usage`). NEVER any model id except the "
    "MODEL_ID constant — in particular NEVER gpt-3.5-turbo. The API key lives ONLY in the "
    "OPENAI_API_KEY environment variable, never hard-coded in a script. FACT PIN: exceeding the "
    "context window makes the API REJECT the call with an error — never claim the model silently "
    "truncates or ignores earlier tokens; trimming a conversation is something the APPLICATION "
    "does before sending (taught in L5).\n"
    "\n"
    "AUDIENCE & NARRATIVE (owner ruling, 2026-08-05 L1 review — binding for every lesson): write "
    "for someone who has only ever USED ChatGPT — zero AI vocabulary assumed (they can code "
    "Python; they know nothing about AI). Every lesson is CURIOSITY-FIRST: open with a concrete "
    "mystery or hook drawn from the learner's own experience (e.g. 'you ask ChatGPT a question "
    "and an answer appears in two seconds — where did it come from? It did not Google it, it did "
    "not look it up in a database...'), build a plain-words mental model BEFORE naming any "
    "technical term — say 'a very intelligent next-word prediction machine' before ever saying "
    "'probability engine'; use the friend-who-only-remembers-the-last-20-messages analogy before "
    "saying 'context window'. Technical terms are introduced AFTER their intuition exists, as "
    "names for something already understood. SDK/API mechanics (keys, client, MODEL_ID) live "
    "ONLY in the final ~20% of a lesson, never the opening. TL;DRs promise an outcome in plain "
    "words ('By the end of this lesson you will understand what actually happens when ChatGPT "
    "answers your question') — a TL;DR must never be a list of jargon.\n"
    "\n"
    "VISUAL STANDARD (owner ruling, 2026-08-05 second L1 review — binding for every lesson): "
    "IF A CONCEPT CAN BE VISUALIZED, IT MUST NEVER BE TAUGHT WITH TEXT ALONE. The teaching order "
    "for every abstract concept is picture -> analogy -> definition, never definition-first. "
    "Visuals are plain fenced text-art blocks and mermaid flowcharts (both render in the lesson "
    "viewer) — e.g. a token split shown as  \"I love AI\" -> [I][ love][ AI] (3 tokens);  the "
    "context window as a memory bar  [msg1][msg2][msg3][msg4] -> window full -> oldest trimmed "
    "BEFORE sending;  sampling as a probability tree  Paris 70% / Lyon 20% / Nice 10% with the "
    "arrow sometimes taking the smaller branch;  an API call as the journey  your script -> SDK "
    "-> HTTPS -> model -> response -> your script. Minimum per lesson: one hook visual near the "
    "opening and at least two flow/diagram blocks at the concepts that carry the lesson; add "
    "more ONLY where a visual makes an abstract idea click — never decoration. Target density: "
    "far from 90% prose — a beginner should be able to scroll the lesson and follow the story "
    "from the visuals alone. NO interactive widgets, sliders, GIFs, or images: only text-art "
    "and mermaid (anything else does not render in the current lesson viewer). REFINEMENTS "
    "(owner L1 verdict 9.7/10, 2026-08-05): (1) SHORT PARAGRAPHS — break dense sentences into "
    "punchy lines with white space ('That is all it does. Really. Predict. Add. Predict "
    "again.'), reading fatigue is a defect; (2) QUESTION-LED CONCEPTS — introduce each major "
    "concept with a question the learner can guess at before the reveal; (3) ONE HERO VISUAL "
    "per lesson — a single identity diagram the learner should remember months later (L1: "
    "Your question -> Tokens -> Predict next token (again and again) -> Answer), placed at "
    "the lesson's reveal moment and echoed in the summary. Hero-visual is generation "
    "PRACTICE, not a GDDD invariant — promotion to 'G16' waits for retrospective evidence.\n"
    "\n"
    "DOMAIN INVARIANTS (GDDD §4, all five apply from L1): every LLM output is untrusted input — "
    "it is DISPLAYED, never eval'd or interpolated into commands; every prompt is user input — "
    "the user's text goes in the user message, never spliced into the system prompt; the provider "
    "can be unavailable; tools can fail; every feature is observable and measurable — token/cost "
    "printing is part of the artifact, not an aside."
)

EXCLUSIONS = (
    "Structured output and JSON schemas, tool/function calling (F2); second providers, failover, "
    "retries, caching, LiteLLM/OpenRouter (F3); embeddings and similarity (F4); retrieval, RAG, "
    "grounding, citations (F5); evaluation, prompt-injection defenses, guardrails (F6 — L2 may "
    "NAME injection as a question, never teach the defense); agents and frameworks including "
    "LangChain/LangGraph; fine-tuning, local models, vLLM/Ollama; async Python, web UIs, and "
    "persistence of any kind"
)

LESSONS = [
    {
        "title": "How ChatGPT Actually Thinks",
        "topic": "Open with the mystery — you ask ChatGPT a question, an answer appears in two "
                 "seconds; where from? (not Google, not a database, not browsing). Build "
                 "the mental model: a very intelligent next-word prediction machine, shown as a "
                 "predict-again loop. ONLY THEN name the pieces: what it reads = tokens; how much it "
                 "keeps in its head = the context window (friend-who-remembers-only-20-messages "
                 "analogy first); why answers differ = sampling. Then a key-free annotated "
                 "request/response transcript. "
                 "Final ~20%: guided OPENAI_API_KEY setup, then the first call — client, MODEL_ID, "
                 "ask(prompt); print reply AND token usage.",
        "objective": "Explain (key-free) what a token is and where the context window bites; then, "
                     "with a key, make a working LLM call from Python.",
        "lucy_followups": "Why did the same prompt give me a different answer? | Is a token a word? | "
                          "What happens if I exceed the context window?",
        "level": "basic",
    },
    {
        "title": "Why Prompts Fail",
        "topic": "A prompt is engineered, not typed: system vs user roles; separating instructions from "
                 "input; why the system prompt exists and what belongs in it. The artifact grows up: the "
                 "ResearchAssistant class wraps ask() and carries a system prompt that makes it a "
                 "research assistant, not a generic chatbot. Untrusted-input framing: the user's text "
                 "goes in the USER message, never spliced into the system prompt.",
        "objective": "Restructure a failing single-string prompt into system+user roles and explain why "
                     "each piece lives where it does.",
        "lucy_followups": "Can the user just override my system prompt? | What should NOT go in a "
                          "system prompt?",
        "level": "basic",
    },
    {
        "title": "Taking Control of the Model",
        "topic": "Sampling made visible: temperature and top_p as knobs on the probability engine — "
                 "intuition first, one diagram-in-text, plus a temperature-vs-top_p comparison table. "
                 "When you want determinism (extraction, grading) vs variety (brainstorming); "
                 "max_tokens as a budget, not a suggestion. AssistantConfig dataclass added; the same "
                 "question run at temperature 0.0 vs 1.0 compared side by side.",
        "objective": "Choose and defend sampling settings for three contrasting tasks, and demonstrate "
                     "the difference empirically with AssistantConfig.",
        "lucy_followups": "Why not temperature 0 always? | Is temperature 2 twice as creative as 1?",
        "level": "basic",
    },
    {
        "title": "Teaching an AI by Example",
        "topic": "Few-shot prompting: showing the model 2-3 worked examples beats describing rules — "
                 "taught through explicit BEFORE/AFTER pairs (bad prompt -> improved prompt). Pinning an "
                 "output FORMAT (a labelled, line-based format — NOT JSON or schemas, which belong to a "
                 "later path) so downstream code can rely on it. The assistant gains a consistent answer "
                 "format: summary line + key points + confidence. Where few-shot fails: examples eat the "
                 "context budget (bridge to the next lesson).",
        "objective": "Convert an unreliable instruction-only prompt into a few-shot prompt with a pinned "
                     "output format the learner's code can parse by line.",
        "lucy_followups": "How many examples are too many? | Why not just ask for JSON?",
        "level": "basic",
    },
    {
        "title": "How AI Remembers Conversations",
        "topic": "Statelessness: the API remembers nothing — YOU replay the history. Message (role + "
                 "content) and Conversation (ordered list) added; multi-turn behavior emerges from "
                 "replay. The context budget returns for real: counting conversation tokens, trimming "
                 "oldest-first, and a text visualization of WHAT falls off the window and when. "
                 "Summary-compression is named as the next idea and deferred to a later path.",
        "objective": "Extend ResearchAssistant to hold a multi-turn conversation and keep it under an "
                     "explicit token budget with oldest-first trimming.",
        "lucy_followups": "So does ChatGPT re-read the whole conversation every time? | What gets "
                          "forgotten when we trim?",
        "level": "intermediate",
    },
    {
        "title": "Building Your First Real AI Assistant",
        "topic": "Capstone assembly: streaming the reply token-by-token for a responsive CLI; a "
                 "per-session token/cost report driven by the configurable PRICING dict — the METHOD is "
                 "the lesson, prices are illustrative and marked as such, never hard-coded in prose. "
                 "Catching API failure with an honest user-facing message (one provider, simple "
                 "handling). The finished ResearchAssistant CLI: config + system prompt + few-shot "
                 "format + conversation + streaming + cost report. Closes with an honest map of what "
                 "this assistant cannot do yet and which later path teaches each missing piece.",
        "objective": "Assemble and run the complete streaming ResearchAssistant CLI, and read its own "
                     "cost report to say what one session cost and why.",
        "lucy_followups": "What does streaming actually change — is the answer computed faster? | Why "
                          "did my session cost more than yesterday's?",
        "level": "intermediate",
    },
]


# ---------------------------------------------------------------------------
# GENERATION PAYLOAD — engineered for the generator's hard cap.
#
# _build_source() sends only the FIRST `MAX_SOURCE_CHARS` (3000) characters of
# raw_content into every prompt (content_generation.py — deliberate, Groq TPM).
# Discovered 2026-08-05 via L2's first generation: the long CAPSTONE narrative
# pushed every pin (SDK idiom, MODEL_ID, narrative, visuals) past the cap, so
# the model NEVER SAW them and drifted exactly like unpinned L1. Therefore the
# payload is CONTRACT-FIRST and compressed; CAPSTONE above stays as the human-
# readable blueprint record but is NOT sent. _raw_content() asserts the cap.
# ---------------------------------------------------------------------------

CONTRACT = (
    "CONTRACT — follow ALL. AUDIENCE: has only ever USED ChatGPT; zero AI vocabulary; codes "
    "Python. CURIOSITY-FIRST: open with a concrete mystery from the learner's experience; "
    "plain-words mental model BEFORE any technical term; analogies before definitions; "
    "SDK/API mechanics only in the final ~20%. STYLE: short punchy paragraphs, white space; "
    "introduce each major concept with a guessable question; TL;DR promises an outcome, never "
    "lists jargon. VISUALS: never teach a visualizable concept with text alone. GFM TABLES "
    "for comparisons/before-after; '> **Tip:**'/'> **Note:**' callout blockquotes for asides; "
    "mermaid for structure; a code fence ONLY for code and the ONE hero visual (box-art "
    "identity diagram) at the reveal, echoed in the summary — never every visual as a code "
    "block. CODE: modern "
    "openai>=1.0 ONLY: from openai import OpenAI; client = OpenAI(); "
    "client.chat.completions.create(model=MODEL_ID, messages=[...]); responses are objects "
    "(response.choices[0].message.content, response.usage); NEVER openai.ChatCompletion / "
    "openai.api_key / dict access; model id is ALWAYS MODEL_ID = \"gpt-5-mini\" (never "
    "gpt-3.5-turbo); key ONLY from OPENAI_API_KEY env; samples runnable as-is (complete "
    "imports, try/except, honest errors); plain Python, no async, no LangChain/LiteLLM. "
    "FACTS: context-window overflow = API error (never silent truncation; trimming is the "
    "app's job); LLM output is displayed, never executed; user text goes in the user message, "
    "never into the system prompt. CCOs (exact names): ResearchAssistant, AssistantConfig, "
    "Conversation, Message, MODEL_ID, client, ask, PRICING. Never wrap a section in a "
    "```markdown fence."
)

EXCLUDE_SHORT = (
    "EXCLUDE (later lessons — name, never teach): structured output/JSON, tool calling; other "
    "providers, failover, caching; embeddings, RAG; evaluation, guardrails, injection "
    "defenses; agents, frameworks; fine-tuning, local models; async; web UIs; persistence."
)

# The learner's artifact state per lesson (continuity: extend, never restart).
ARTIFACT_NOW = [
    "first script only — MODEL_ID, client, ask(prompt). ResearchAssistant does NOT exist yet "
    "(it arrives next lesson).",
    "the ResearchAssistant class is born: it wraps L1's ask() and carries a system prompt. "
    "AssistantConfig does NOT exist yet (next lesson).",
    "ResearchAssistant gains AssistantConfig (a dataclass: temperature, top_p, max_tokens). "
    "Built on L2's class — extend it, do not rewrite it.",
    "ResearchAssistant gains few-shot examples and a pinned line-based answer format "
    "(summary line + key points + confidence). Extends L3's class.",
    "ResearchAssistant gains Conversation memory: Message (role+content) and Conversation "
    "(ordered list) with a token budget and oldest-first trimming. Extends L4's class.",
    "the finished CLI: streaming output, a PRICING-driven cost report, graceful error "
    "handling. Extends L5's class — the same program, completed.",
]


def _raw_content(lesson: dict) -> str:
    i = next(idx for idx, l in enumerate(LESSONS) if l["title"] == lesson["title"])
    payload = (
        f"{PATH_NAME} | lesson {i+1}/6: {lesson['title']}\n"
        f"objective: {lesson['objective']}\n"
        f"artifact: {ARTIFACT_NOW[i]}\n"
        f"brief: {lesson['topic']}\n"
        f"{CONTRACT}\n"
        f"{EXCLUDE_SHORT}\n"
        f"learner questions to leave answerable: {lesson['lucy_followups']}\n"
    )
    # The generator truncates at 3000 chars — a payload past the cap silently
    # loses its tail, which is exactly the failure this layout exists to prevent.
    assert len(payload) <= 3000, f"L{i+1} payload {len(payload)} chars exceeds the 3000 cap"
    return payload


def _reset_generation(db, lesson) -> None:
    db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).delete()
    db.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
    lesson.generation_status = GenerationStatus.pending
    lesson.generation_error = None
    lesson.status = ContentStatus.draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed GenAI Fundamentals F1 (LLM & Prompt Foundations).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            print(f"Technology {TECH_SLUG!r} not found — the Python technology must exist first.")
            return 1

        # AI/ML branch domain (top-level under Python). Find by slug, then by name — the
        # domain may pre-exist from the frozen placements with either identifier.
        area = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
            Domain.slug == AREA_SLUG).first())
        if not area:
            area = (db.query(Domain).filter(
                Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
                Domain.name == AREA_NAME).first())
        if not area:
            area = Domain(technology_id=tech.id, parent_domain_id=None, name=AREA_NAME, slug=AREA_SLUG,
                          kind="specialization",
                          description="Artificial intelligence and machine learning in Python — "
                                      "generative AI engineering, agents, and applied ML.",
                          icon="🤖", order_index=3)
            if not args.dry_run:
                db.add(area)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} area domain: {AREA_NAME}")

        # GenAI Fundamentals leaf AREA domain under AI/ML (paths attach directly — the
        # JavaScript▸Fundamentals precedent; an area is 'core', not a library).
        fund = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id == area.id,
            Domain.slug == FUND_SLUG).first()) if area.id else None
        if not fund:
            fund = Domain(technology_id=tech.id, parent_domain_id=area.id, name=FUND_NAME, slug=FUND_SLUG,
                          kind="core",
                          description="The provider-independent foundations of building with LLMs: "
                                      "prompts, sampling, conversations, retrieval-free assistants.",
                          icon="✨", order_index=0)
            if not args.dry_run:
                db.add(fund)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} {FUND_NAME} under {AREA_NAME}")

        framework = (db.query(Framework)
                     .filter(Framework.domain_id == fund.id, Framework.slug == PATH_SLUG).first()) if fund.id else None
        if not framework:
            framework = Framework(
                domain_id=fund.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Go from 'I have used ChatGPT' to 'I can build with an LLM' — tokens, "
                            "prompts, sampling, few-shot, conversations, and a streaming CLI "
                            "ResearchAssistant you build yourself.",
                learning_outcome="Learner can make and control LLM calls from Python, engineer prompts "
                                 "deliberately, manage a multi-turn conversation inside a context "
                                 "budget, and ship a streaming, cost-aware ResearchAssistant CLI.",
                order_index=0,
            )
            if not args.dry_run:
                db.add(framework)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} path: {PATH_NAME}")

        touched = 0
        for i, lesson in enumerate(LESSONS):
            slug = _slugify(lesson["title"])
            existing = framework.id and db.query(ContentItem).filter(
                ContentItem.framework_id == framework.id, ContentItem.slug == slug
            ).first()
            if existing:
                if not args.reseed:
                    print(f"  L{i+1} exists, skipping (use --reseed): {lesson['title']}")
                    continue
                print(f"  {'[dry-run] would reseed' if args.dry_run else 'Reseeding'} L{i+1}: {lesson['title']}")
                if not args.dry_run:
                    existing.raw_content = _raw_content(lesson)
                    existing.topic = lesson["topic"][:255]
                    existing.level = LessonLevel(lesson["level"])
                    _reset_generation(db, existing)
                touched += 1
                continue
            print(f"  {'[dry-run] would create' if args.dry_run else 'Created'} L{i+1}: {lesson['title']}")
            if not args.dry_run:
                db.add(ContentItem(
                    framework_id=framework.id, title=lesson["title"], slug=slug,
                    topic=lesson["topic"][:255], level=LessonLevel(lesson["level"]), order_index=i,
                    content_format="yaml", raw_content=_raw_content(lesson),
                    status=ContentStatus.draft, generation_status=GenerationStatus.pending,
                ))
            touched += 1

        if args.dry_run:
            db.rollback()
            print("\n[dry-run] nothing written.")
        else:
            db.commit()
            print(f"\nDone. {touched} lesson(s) seeded. Framework id: {framework.id}")
            print("REMINDER (owner caution): generate L1 ONLY first — review, repair, audit, "
                  "owner review — then L2-L6.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
