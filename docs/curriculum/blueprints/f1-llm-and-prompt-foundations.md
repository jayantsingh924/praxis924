# PathBlueprint — F1: LLM & Prompt Foundations (v1.1.0 — FROZEN, curiosity-first narrative)

*v1.1.0 (2026-08-05, owner L1 review — narrative redesign, concept order not content): the
generated L1 was a "developer beginner" lesson, not a "zero" lesson. Owner ruling, binding
for every F1 lesson: the audience is **someone who has only ever used ChatGPT** (codes
Python, knows zero AI vocabulary); every lesson is **curiosity-first** — open with a concrete
mystery from the learner's own experience, build the plain-words mental model ("a very
intelligent next-word prediction machine") BEFORE naming any term ("probability engine"),
analogies before definitions (friend-who-remembers-only-20-messages → context window),
SDK/API mechanics only in the final ~20%, TL;DRs promise outcomes never jargon. Lesson
titles renamed to curiosity-driven episode titles (below); slugs updated in place, lesson
row IDs preserved. L1 hand-rewritten in this order; L2–L6 generate with the narrative pin.*

*v1.0.1 (2026-08-05, freeze-rule repair — implementation evidence, not new design): L1's
first generation drifted exactly where the retrospective predicted (Reference Architecture
Drift): legacy `openai.ChatCompletion` idiom, `gpt-3.5-turbo` instead of `MODEL_ID`,
hard-coded key, and a false "the model silently truncates" claim. L1 was hand-patched
(14 update-only patches; engine audit clean) and four **anti-drift pins** were added to the
seed's invariants: modern openai>=1.0 client idiom only · never any model id but `MODEL_ID`
(never gpt-3.5-turbo) · key only via `OPENAI_API_KEY` env · context-window overflow = API
error, never silent truncation. L2–L6 generate with these pins.*

**Status: FROZEN v1.0 — owner verdict "F1 Blueprint Approved for Freeze", 2026-08-05.**
From here the freeze rule applies: a structural pass means the rest is hand-patchable;
changes to this blueprint follow the methodology's authority model, not new design rounds.

**`MODEL_ID` pinned at freeze:** `"gpt-5-mini"` — stable, widely available, cost-effective,
native to the pinned SDK; swappable at any time per invariant 2 (the curriculum is
model-independent; this value only stabilizes code examples).

**Owner implementation cautions (recorded at freeze):**
1. Model choice must stay stable/available/cost-effective; no lesson depends on
   model-specific behavior (enforced by invariant 2).
2. **Generation discipline:** L1 → self-review → repair → audit → **owner review** → only
   then L2–L6. Never generate the whole path in one shot (the methodology's per-path
   workflow, §2). First path of the GenAI domain ([GDDD v1.1.0](../genai-domain-design.md)) and
the **flagship**: it proves the methodology on a concept-centric AI path and sets the pattern
the whole domain scales on. Authored per the
[methodology blueprint template](../authoring-methodology.md) §1, in its evidence-driven order.

**Placement (canonical terms):** Python ▸ AI/ML ▸ **GenAI Fundamentals** (area) ▸ path
"LLM & Prompt Foundations". Storage (current workaround): leaf Domain `genai-fundamentals`
under the AI/ML branch domain; this path as a Framework row, slug
`llm-and-prompt-foundations`. **Authoring-machine DB only until the integration gates clear
(GDDD Q5 as amended).**

---

## 1. North Star

The learner goes from "I have used ChatGPT" to **"I can build with an LLM"**: they understand
what a model actually does with their text (tokens, context, completion), can engineer a
prompt deliberately instead of guessing, control output behavior (roles, sampling, examples,
format), hold a multi-turn conversation inside a context budget, and finish with a working
command-line **ResearchAssistant** they built themselves — streaming its answers, aware of
its own token cost, and honest when the API fails. No framework, no magic: one SDK, plain
Python, complete understanding of every line.

## 2. Course-Type Philosophy

This is a **concept-centric foundations path**, not a framework path (course type per the
methodology: the continuity artifact is an evolving *program*, not an API contract). Its
philosophy, inherited from the GDDD (§3) and load-bearing for every lesson:

- **Intuition before API.** Every lesson opens with a visual/mental model (what the model
  *does*) before any code. The SDK is notation; the mental model is the subject.
- **The LLM is a probabilistic component the learner's *code* controls.** Lessons teach
  reducing uncertainty — pinning format, bounding context, measuring cost — never "prompt
  magic".
- **Nothing is hidden.** No wrapper libraries, no chains, no agents: the learner sees the
  raw request/response shape so that every later abstraction (F2–F6, frameworks) lands on
  understanding, not on faith.

## 3. Invariants

**Universal Invariants** — inherited, referenced not restated (methodology §1.3): the
artifact evolves and is never rewritten; each lesson extends, never contradicts, the last;
freeze rule; deterministic rules + human authority.

**Domain Invariants** — inherited from GDDD §4 (G9), all five apply from Lesson 1: LLM
output is untrusted input (it is *displayed*, never `eval`'d or interpolated into commands);
every prompt is user input; the provider can be unavailable; tools can fail; observable and
measurable (token/cost printing is part of the artifact, not an aside).

**Path-local invariants (this path's own rules):**

1. **One SDK, pinned:** the official `openai` Python SDK against an OpenAI-compatible
   endpoint. No LangChain, no LiteLLM, no second provider — provider differences and
   failover are F3's subject, explicitly excluded here.
2. **The model id is a single pinned constant `MODEL_ID`** used in every code sample; its
   concrete value is fixed once at generation freeze (model names drift; the *constant* is
   the CCO, per GDDD §7). **The curriculum teaches model-independent concepts — `MODEL_ID`
   exists only to stabilize code examples** (owner fix #3): no lesson may hinge on a specific
   model's behavior, and a future model swap must never require a lesson rewrite, only a new
   constant value.
3. **Every code sample is runnable as-is** by a learner with an API key in `OPENAI_API_KEY`
   — complete imports, no elided fragments, no pseudo-code.
4. **API errors are caught and reported honestly** (a simple try/except with a clear
   message) from the first call onward — but retry/failover logic is out of scope (F3).
5. **Plain Python only:** standard library + the pinned SDK. No async, no classes-for-the-
   sake-of-classes — `ResearchAssistant` is introduced when state makes it earn its place
   (L2), not before.
6. **The key gate lives at the END of L1 only** (owner fix #1): L1 is structured
   theory → visual intuition → worked demo (a real, annotated request/response transcript
   that requires nothing to run) → API-key setup (guided) → first call. A learner without a
   key completes **70–80% of L1** — every concept and the demo — and only the final "run it
   yourself" step needs the key. From L2 onward the key is assumed.
7. **Cost is never hard-coded** (owner fix #2): cost calculation must use configurable
   pricing constants (the `PRICING` dict) or provider metadata — never hard-coded per-token
   prices in lesson prose. Prices drift; the *method* of measuring cost is the lesson,
   numbers are illustrative and marked as such.

## 4. Critical Continuity Objects (CCOs)

Pinned exact names — the generator must never rename or re-invent these (evidence: the
`priority`-vs-`tasks` controlled result, retrospective §2):

| CCO | What it is | First appears |
|---|---|---|
| `MODEL_ID` | the pinned model-id constant | L1 |
| `client` | the SDK client instance | L1 |
| `ask` | the one function/method that sends a prompt and returns the reply text | L1 |
| `ResearchAssistant` | the capstone class owning config + conversation | L2 |
| `AssistantConfig` | temperature/max_tokens/system-prompt settings (a dataclass) | L3 |
| `Conversation` | the ordered message history the assistant replays | L5 |
| `Message` | one turn: `role` + `content` | L5 |
| `PRICING` | the configurable per-model pricing dict the cost report reads (never hard-coded prices) | L6 |

Canonical concept terms (Appendix A of the GDDD is binding): token, context window, prompt,
completion, sampling, few-shot. No persistence in this path: `expected_persistence_objects`
is empty.

## 5. Lesson Sequence (6 lessons)

The continuity artifact — the same program growing every lesson, never a fresh script:

```
L1: ask() one-shot call            → L2: ResearchAssistant with a system prompt
→ L3: + AssistantConfig (sampling) → L4: + few-shot examples & pinned output format
→ L5: + Conversation memory        → L6: + streaming, token/cost report, graceful errors
```

| # | Title | Topic (what the lesson teaches) | Objective (observable) | Level |
|---|---|---|---|---|
| 1 | **How ChatGPT Actually Thinks** | What actually happens to your text: tokens, the context window, and the completion. Visual model of "text in → probability engine → text out". **Key-free first 70–80%** (invariant 6): concepts + a fully annotated real request/response demo transcript, so the lesson teaches completely before any account exists. Then: guided API-key setup (`OPENAI_API_KEY`), and the first runnable call — `client`, `MODEL_ID`, an `ask(prompt)` function; printing the reply AND the token usage from the response object. Why the same prompt can give different answers. | Explain (key-free) what a token is and where the context window bites; then, with a key, make a working LLM call from Python. | basic |
| 2 | **Why Prompts Fail** | A prompt is engineered, not typed: system vs user roles; separating *instructions* from *input*; why the system prompt exists and what belongs in it. The artifact grows up: `ResearchAssistant` class wraps `ask` and carries a system prompt that makes it a research assistant, not a generic chatbot. Untrusted-input framing: the user's text goes in the *user* message, never spliced into the system prompt. | Restructure a failing single-string prompt into system+user roles and explain why each piece lives where it does. | basic |
| 3 | **Taking Control of the Model** | Sampling made visible: temperature and top-p as knobs on the probability engine (intuition first, one diagram-in-text); when you want determinism (extraction, grading) vs variety (brainstorming); `max_tokens` as a budget, not a suggestion. `AssistantConfig` dataclass added; the same question run at 0.0 vs 1.0 compared side by side. | Choose and defend sampling settings for three contrasting tasks, and demonstrate the difference empirically with `AssistantConfig`. | basic |
| 4 | **Teaching an AI by Example** | Few-shot prompting: showing the model 2–3 worked examples beats describing the rules; pinning an output *format* (a labelled, line-based format — NOT JSON/schemas, which are F2's subject) so downstream code can rely on it. The assistant gains a consistent answer format: summary line + key points + confidence. Where few-shot fails (examples eat context budget — bridge to L5). | Convert an unreliable instruction-only prompt into a few-shot prompt with a pinned output format the learner's code can parse by line. | basic |
| 5 | **How AI Remembers Conversations** | Statelessness: the API remembers nothing — *you* replay the history. `Message` (role+content) and `Conversation` (ordered list) added; multi-turn behavior emerges from replay. The context budget returns for real: counting conversation tokens, trimming oldest-first, and what is lost when you trim. (Summary-compression is named as the next idea and deferred — F5/frameworks.) | Extend `ResearchAssistant` to hold a multi-turn conversation and keep it under an explicit token budget with oldest-first trimming. | intermediate |
| 6 | **Building Your First Real AI Assistant** | Capstone assembly: streaming the reply token-by-token for a responsive CLI; a per-session token/cost report driven by the configurable `PRICING` dict (invariant 7 — the *method* is the lesson, prices are illustrative); catching API failure with an honest user-facing message (one provider, simple handling — resilience beyond this is F3). The finished `ResearchAssistant` CLI: config + system prompt + few-shot format + conversation + streaming + cost report. Closes with an honest map: what this assistant cannot do yet (tools → F2, resilience → F3, real knowledge → F4/F5, safety → F6). | Assemble and run the complete streaming ResearchAssistant CLI, and read its own cost report to say what one session cost and why. | intermediate |

**Per-lesson anticipated Lucy follow-ups** (v1.0.1 flagship ruling — the lesson and the
mentor are designed together; generation must leave these questions *answerable from lesson
content*, and they seed Lucy's grounding):

- L1: "Why did the same prompt give me a different answer?" · "Is a token a word?" · "What
  happens if I exceed the context window?"
- L2: "Can the user just override my system prompt?" (seeds F6 without teaching it) · "What
  should NOT go in a system prompt?"
- L3: "Why not temperature 0 always?" · "Is temperature 2 twice as creative as 1?"
- L4: "How many examples are too many?" · "Why not just ask for JSON?" (→ named as F2)
- L5: "So does ChatGPT re-read the whole conversation every time?" · "What gets forgotten
  when we trim?"
- L6: "What does streaming actually change — is the answer computed faster?" · "Why did my
  session cost more than yesterday's?"

## 6. Explicit Exclusions (belong to later paths — name them, never teach them)

Structured output & JSON schemas, tool/function calling (**F2**) · second providers,
failover, retries, caching, LiteLLM/OpenRouter (**F3**) · embeddings, similarity
(**F4**) · retrieval, RAG, grounding, citations (**F5**) · evaluation, prompt injection
defenses, guardrails (**F6** — L2 may *name* injection as a question, never teach the
defense) · agents, frameworks, LangChain/LangGraph (**Agent Frameworks area**) ·
fine-tuning, local models, vLLM/Ollama (**future**) · async Python, web UIs, persistence.

## 7. Registry entry (added to `curriculum_validation.BLUEPRINTS` at freeze)

```python
"llm-and-prompt-foundations": PathBlueprint(
    slug="llm-and-prompt-foundations",
    expected_persistence_objects=set(),
    ccos=["ResearchAssistant", "AssistantConfig", "Conversation", "Message",
          "MODEL_ID", "client", "ask", "PRICING"],
    prev_ref=None,          # first path of the domain
    capstone_name="ResearchAssistant",
),
```

**Generation-stage notes (owner's optional improvements — not freeze blockers, carried into
the seed prompts):** L3 gets a temperature-vs-top_p comparison table · L4 gets before/after
"bad prompt → improved prompt" examples · L5 gets a text-visualization of context trimming
(what falls off the window and when).

**Retrospective candidates (owner, 2026-08-05 — deliberately NOT invariants: the design is
frozen, and these are hypotheses awaiting evidence from 20–30 real learners in the F1
retrospective):**
- **"G16" Hero Visual** — every lesson carries ONE unforgettable visual (its
  Feynman-diagram / OSI-model / git-graph equivalent); promoted to an invariant only if
  retention evidence supports it.
- **Progressive reveal** — teach by discovery: picture → question → learner's guess →
  reveal → definition (show "I love AI", ask "how many pieces does the machine read?",
  pause, then split) instead of presenting the finished visual immediately.
- **Praxis visual language** — one consistent icon/notation set across all lessons (tokens
  always `[Hello][World]`, memory always 🧠, API always ⇄) so the notation itself becomes
  learned vocabulary across 300+ lessons.

## 8. Freeze checklist (lifecycle stages this blueprint feeds)

- [x] Owner review → **FROZEN v1.0** 2026-08-05; `MODEL_ID` = `"gpt-5-mini"`
- [x] Registry entry in `curriculum_validation.py` (this branch)
- [x] Seed script `app/scripts/seed_genai_f1.py` encodes this blueprint verbatim
      (CAPSTONE/EXCLUSIONS/LESSONS shape, per the `seed_react_path1.py` precedent), creating
      the AI/ML-branch → `genai-fundamentals` leaf → path rows **locally only**
- [ ] Local DBOS generation — **L1 first, then owner review, then L2–L6** (owner caution #2)
      → self-review + repair → audit (0 findings) → export pool
- [ ] **HOLD here** until Backup + Skill Tagging complete → canonical-IA amendment merge →
      CCSS → publish (GDDD §12 arc order)
