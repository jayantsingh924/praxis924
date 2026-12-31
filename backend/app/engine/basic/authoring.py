# Praxis924 - the basic lesson-authoring policy for the open-source engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Deliberately simple prompts for LLMService's content methods.

Each method keeps the production signature, the no-provider placeholder and the reply
parsing, so the app, the generation pipeline and CI behave the same. Only the prompts
are short and generic. The production prompts are in the private engine package.

`BasicAuthoring(llm)` wraps the app's LLMService. Attributes this class does not
define (`_chat`, `_run_llm`, `available`, the JSON helpers, ...) are read from it.
"""
import json  # noqa: F401
import re  # noqa: F401

from app.core.config import settings  # noqa: F401
from app.integrations.ai.llm_service import _strip_echoed_context_header, logger  # noqa: F401
from app.core.prompt_safety import fence_untrusted
from app.domains.curriculum.prompts import ANGLE_INSTRUCTIONS
from app.engine.basic import prompts as T  # text pieces
from app.engine.basic import prompts_langfuse as P  # prompts


class BasicAuthoring:
    name = "basic"

    def __init__(self, llm):
        self._llm = llm

    def __getattr__(self, attr):
        return getattr(self._llm, attr)

    def _ask(self, spec, *, system: dict | None = None, use_cache: bool = True, **user):
        """Run a single-turn PromptSpec with its own temperature and max_tokens."""
        system_prompt = spec.render_system(**system) if system is not None else spec.system_prompt
        return self._run_llm(system_prompt, spec.render_user(**user), temperature=spec.temperature,
                             max_tokens=spec.max_tokens, use_cache=use_cache)

    def _chat_spec(self, spec, **user):
        """Like _ask, but through _chat with an explicit [system, user] message list."""
        return self._chat(spec.messages(**user), temperature=spec.temperature, max_tokens=spec.max_tokens)

    def optimize_content(self, raw_content: str, *, technology: str, framework: str, title: str) -> str:
        """Returns improved lesson Markdown, or the raw content if no provider/call fails."""
        if not self.available:
            logger.warning("optimize_content called without an LLM provider; returning raw content.")
            return raw_content
        return self._ask(P.OPTIMIZE_CONTENT, technology=technology, framework=framework, title=title,
                         raw_content=raw_content) or raw_content

    def generate_section(self, *, section_label: str, instructions: str, title: str, topic: str, source: str,
                          level: str = "basic", previously_written: str = "", exclusions=None,
                          pinned_version: str | None = None, evidence_grounded: bool = False,
                          existing_visuals: list | None = None):
        """Returns section Markdown; a placeholder in dev mode; None if the provider call fails."""
        if not self.available:
            if section_label.strip().lower() == "summary":  # plain sentences only, as the content gate asks
                return f"This lesson covers **{title}**. Configure HF_TOKEN for AI-authored content."
            return (
                f"## {section_label}\n\n_{instructions}_\n\n"
                f"This section covers **{title}**{f' — {topic}' if topic else ''}, based on the source below. "
                f"Configure HF_TOKEN for AI-authored content.\n\n"
                f"```\n{(source or '').strip()[:600]}\n```"
            )
        avoid = T.AVOID_REPEAT.format(previously_written=previously_written) if previously_written else ""
        out = self._ask(P.GENERATE_SECTION, title=title, topic=topic or '-', level=level,
                        section_label=section_label, instructions=instructions, avoid=avoid,
                        source=source or '(no source provided)')
        return out if (out and out.strip()) else None

    def score_section(self, *, section_label: str, content: str, title: str = "", level: str = "basic") -> int:
        """Returns a 0-10 quality score (8 in dev mode, 7 if the reply is unusable)."""
        if not self.available:
            return 8  # fallback: assume acceptable so the loop ends
        out = self._ask(P.SCORE_SECTION, title=title or '-', level=level, section_label=section_label,
                        content=content)
        if not out:
            return 7
        m = re.search(r"\d+", out)
        if not m:
            return 7
        return max(0, min(10, int(m.group())))

    def improve_section(self, *, section_label: str, content: str, source: str, score: int,
                         title: str = "", level: str = "basic", exclusions=None,
                         pinned_version: str | None = None,
                         evidence_grounded: bool = False, previously_written: str = "",
                         existing_visuals: list | None = None) -> str:
        """Returns improved section Markdown, or the original content if unavailable/failed."""
        if not self.available:
            return content
        avoid = T.AVOID_REPEAT.format(previously_written=previously_written) if previously_written else ""
        return self._ask(P.IMPROVE_SECTION, title=title or '-', level=level, section_label=section_label,
                         score=score, content=content, source=source or '(none)', avoid=avoid) or content

    def revise_section(self, *, section_label: str, content: str, instruction: str,
                       title: str, topic: str, source: str,
                       existing_visuals: list | None = None) -> str | None:
        """Returns the revised section Markdown, or None if unavailable/failed."""
        if not self.available:
            return None
        out = self._ask(P.REVISE_SECTION, title=title, topic=topic or '-', section_label=section_label,
                        instruction=instruction, content=content, source=source or '(none)')
        return out if (out and out.strip()) else None

    def revise_exercise(self, *, kind: str, kind_label: str, question: str,
                        options: list | None, answer: str, solution: str,
                        instruction: str, title: str, topic: str, source: str,
                        lesson_content: str = "") -> dict | None:
        """Returns a dict with question/options/answer/solution, or None if unavailable/failed."""
        if not self.available:
            return None
        current = json.dumps({
            "question": question, "options": options or [],
            "answer": answer or "", "solution": solution or "",
        })
        out = self._ask(P.REVISE_EXERCISE, title=title, topic=topic or '-', kind_label=kind_label,
                        instruction=instruction, current=current,
                        lesson_content=(lesson_content or '(none)')[:3000], source=source or '(none)')
        parsed = self._safe_json_dict(out)
        return parsed or None

    def translate_section(self, *, section_label: str, content: str, title: str, topic: str,
                          target_language: str) -> str | None:
        """Returns the translated section Markdown, or None if unavailable/failed."""
        if not self.available:
            return None
        language_name = self._LANGUAGE_NAMES.get(target_language, target_language)
        out = self._ask(P.TRANSLATE_SECTION, system={"language_name": language_name}, title=title,
                        topic=topic or '-', section_label=section_label, content=content)
        return _strip_echoed_context_header(out) if (out and out.strip()) else None

    def translate_exercise(self, *, question: str, options: list | None, solution: str,
                           target_language: str) -> dict | None:
        """Returns a dict with question/options/solution, or None if unavailable/failed."""
        if not self.available:
            return None
        language_name = self._LANGUAGE_NAMES.get(target_language, target_language)
        opts = options or []
        exercise = json.dumps({"question": question, "options": opts, "solution": solution or ""})
        for attempt in range(2):
            out = self._ask(P.TRANSLATE_EXERCISE,
                            system={"language_name": language_name, "option_count": len(opts)},
                            exercise=exercise, option_count=len(opts))
            parsed = self._safe_json_dict(out)
            if parsed:
                return parsed
        return None

    def extract_lesson_metadata(self, title: str, lesson_content: str) -> dict:
        """Return a dict of lesson metadata (type, difficulty, objectives, skills, exercise capabilities)."""
        if not self.available:
            return {
                "lesson_type": "theory",
                "difficulty": "beginner",
                "learning_objectives": ["Understand the core concept of the lesson"],
                "skills": ["conceptual"],
                "exercise_capabilities": ["mcq", "fill_blank"]
            }
        out = self._ask(P.EXTRACT_LESSON_METADATA, title=title, lesson_content=lesson_content[:3000])
        parsed = self._safe_json_dict(out)
        return parsed

    def generate_exercises(self, *, kind: str, kind_label: str, title: str, topic: str, source: str, count: int,
                            lesson_content: str = "", objective: str = "", avoid: list | None = None,
                            pinned_version: str | None = None,
                            evidence_grounded: bool = False,
                            anchor_hints: list | None = None,
                            rejection_context: dict | None = None,
                            cognitive_angle: str = "") -> list | None:
        """Return a list of exercise dicts, [] on unusable output, or None on provider failure."""
        if not self.available:
            return self._fallback_exercises(kind, title, count)
        extra = T.EXERCISE_FOCUS.format(objective=objective) if objective else ""
        angle = ANGLE_INSTRUCTIONS.get(cognitive_angle)
        if angle:
            extra += T.EXERCISE_STYLE.format(angle=angle)
        if avoid:
            extra += T.EXERCISE_AVOID_HEADER + "\n".join(
                T.EXERCISE_AVOID_ITEM.format(question=q) for q in avoid if q) + "\n"
        options_hint = T.OPTIONS_HINT_MCQ if kind == 'mcq' else T.OPTIONS_HINT_OTHER
        out = self._ask(P.GENERATE_EXERCISES, use_cache=False, title=title, topic=topic or '-', extra=extra,
                        lesson_content=(lesson_content or '(none)')[:3000], source=source or '(none)',
                        count=count, kind_label=kind_label, options_hint=options_hint)
        if out is None:
            return None
        return self._coerce_exercise_items(self._safe_json_list(out))

    def generate_glossary(self, *, title: str, lesson_content: str, max_terms: int = 8) -> list:
        """Return a list of {"term", "definition"} dicts ([] on any failure)."""
        if not self.available or not (lesson_content or "").strip():
            return []
        out = self._ask(P.GENERATE_GLOSSARY, title=title, lesson_content=lesson_content[:4000],
                        max_terms=max_terms)
        parsed = self._safe_json_list(out)
        if not parsed:
            return []
        return [
            {"term": str(item.get("term", "")).strip(), "definition": str(item.get("definition", "")).strip()}
            for item in parsed
            if isinstance(item, dict) and str(item.get("term", "")).strip() and str(item.get("definition", "")).strip()
        ]

    def review_lesson(self, *, title: str, topic: str, level: str, lesson_content: str) -> dict | None:
        """Return {"scores", "findings", "suggestions"} for the lesson, or None on failure."""
        if not self.available:
            return {
                "scores": {"accuracy": 8, "pedagogy": 8, "completeness": 8, "beginner_friendly": 8},
                "findings": [],
                "suggestions": [{
                    "issue": "No LLM provider configured — placeholder review.",
                    "recommendation": "Set GROQ_API_KEY / GEMINI_API_KEY / HF_TOKEN for a real AI review.",
                    "priority": "low",
                }],
            }
        spec = P.REVIEW_LESSON
        messages = spec.messages(title=title, topic=topic or '-', level=level, lesson_content=lesson_content)
        forced = (settings.REVIEW_LLM_PROVIDER or "").strip().lower()
        queries = {
            "openai": self._query_openai,
            "openrouter": self._query_openrouter,
            "nvidia": self._query_nvidia,
            "groq": self._query_groq,
            "gemini": self._query_gemini,
            "hf": self._query_huggingface,
        }
        if forced in queries:
            out = queries[forced](messages, temperature=spec.temperature, max_tokens=spec.max_tokens)
        else:
            out = self._chat(messages, temperature=spec.temperature, max_tokens=spec.max_tokens)
        parsed = self._safe_json_dict(out)
        raw_scores = parsed.get("scores")
        if not isinstance(raw_scores, dict):
            return None

        def _clamp(value, lo, hi, default):
            try:
                return max(lo, min(hi, float(value)))
            except (TypeError, ValueError):
                return default

        scores = {
            dim: _clamp(raw_scores.get(dim), 0.0, 10.0, 5.0)
            for dim in ("accuracy", "pedagogy", "completeness", "beginner_friendly")
        }
        findings = []
        for f in parsed.get("findings") or []:
            if not isinstance(f, dict) or not str(f.get("note", "")).strip():
                continue
            findings.append({
                "severity": str(f.get("severity", "medium")).strip().lower() or "medium",
                "area": str(f.get("area", "accuracy")).strip().lower() or "accuracy",
                "note": str(f["note"]).strip(),
                "confidence": _clamp(f.get("confidence"), 0.0, 1.0, 0.5),
            })
        suggestions = []
        for s in parsed.get("suggestions") or []:
            if not isinstance(s, dict) or not str(s.get("recommendation", "")).strip():
                continue
            suggestions.append({
                "issue": str(s.get("issue", "")).strip(),
                "recommendation": str(s["recommendation"]).strip(),
                "priority": str(s.get("priority", "medium")).strip().lower() or "medium",
            })
        return {"scores": scores, "findings": findings, "suggestions": suggestions}

    def review_exercises(self, *, title: str, topic: str, lesson_content: str,
                         exercises: list) -> list | None:
        """Return a list of {"index", "verdict", "note"} for flagged exercises, or None if not audited."""
        if not self.available or not exercises:
            return None
        listing = [
            T.REVIEW_EXERCISE_ITEM.format(
                index=i, question=ex.get("question", ""),
                options=json.dumps([str(o) for o in (ex.get("options") or [])]), answer=ex.get("answer", ""),
            )
            for i, ex in enumerate(exercises)
        ]
        spec = P.REVIEW_EXERCISES
        messages = spec.messages(title=title, topic=topic or '-', lesson_content=(lesson_content or '(none)')[:3000],
                                 exercises="\n\n".join(listing))
        forced = (settings.REVIEW_LLM_PROVIDER or "").strip().lower()
        queries = {
            "openai": self._query_openai,
            "openrouter": self._query_openrouter,
            "nvidia": self._query_nvidia,
            "groq": self._query_groq,
            "gemini": self._query_gemini,
            "hf": self._query_huggingface,
        }
        if forced in queries:
            out = queries[forced](messages, temperature=spec.temperature, max_tokens=spec.max_tokens)
        else:
            out = self._chat(messages, temperature=spec.temperature, max_tokens=spec.max_tokens)
        parsed = self._safe_json_dict(out)
        raw = parsed.get("verdicts")
        if raw is None:
            if isinstance(parsed, list):
                raw = parsed
            else:
                lists = [v for v in parsed.values() if isinstance(v, list) and v]
                raw = lists[0] if len(lists) == 1 else None
        if not isinstance(raw, list):
            return None

        verdicts = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            try:
                index = int(entry.get("index"))
            except (TypeError, ValueError):
                continue
            if not 0 <= index < len(exercises):
                continue
            verdict = str(entry.get("verdict", "")).strip().lower()
            if verdict not in ("wrong", "ambiguous"):
                continue
            verdicts.append({
                "index": index,
                "verdict": verdict,
                "note": str(entry.get("note", "")).strip(),
            })
        return verdicts

    def classify_technology(self, *, name: str, description: str = "", existing_names: list[str] | None = None) -> dict | None:
        """Return {"kind", "parent_name", "confidence", "reason"}, or None if unavailable/unusable."""
        if not self.available:
            return None
        existing = ", ".join(sorted(existing_names or [])) or "(none yet)"
        parsed = self._safe_json_dict(self._chat_spec(
            P.CLASSIFY_TECHNOLOGY, name=name, description=description or '-', existing=existing))
        kind = str(parsed.get("kind", "")).strip().lower()
        if kind not in {"technology", "framework", "library"}:
            return None
        raw_parent = parsed.get("parent_name")
        parent_name = str(raw_parent).strip() if raw_parent else None
        try:
            confidence = max(0.0, min(1.0, float(parsed.get("confidence"))))
        except (TypeError, ValueError):
            confidence = 0.5
        return {
            "kind": kind,
            "parent_name": parent_name or None,
            "confidence": confidence,
            "reason": str(parsed.get("reason", "")).strip() or None,
        }

    def restructure_syllabus(self, *, subject: str, lessons: list, feedback: str,
                             max_lessons: int = 50) -> dict | None:
        """Return {"rationale", "lessons": [...]} for the revised syllabus, or None if unusable."""
        if not self.available:
            return None
        catalog = "\n".join(
            T.RESTRUCTURE_LESSON_LINE.format(id=l["id"], title=l.get("title", ""),
                                                topic=l.get("topic", "") or "", level=l.get("level", ""))
            for l in lessons
        )
        out = self._ask(P.RESTRUCTURE_SYLLABUS, subject=subject, catalog=catalog, feedback=feedback,
                        max_lessons=max_lessons)
        parsed = self._safe_json_list(out)
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else None
        if not obj or not isinstance(obj.get("lessons"), list) or not obj["lessons"]:
            return None
        return obj

    def arrange_lessons(self, *, subject: str, lessons: list) -> dict:
        """Return {"order": [lesson id, ...], "rationale": str | None} for existing lessons."""
        known_ids = [str(l["id"]) for l in lessons]

        def _result(order, rationale=None):
            # Keep only known ids (de-duped), then append any the model left out.
            seen, clean = set(), []
            for cid in order:
                cid = str(cid)
                if cid in known_ids and cid not in seen:
                    seen.add(cid)
                    clean.append(cid)
            clean.extend(cid for cid in known_ids if cid not in seen)
            return {"order": clean, "rationale": rationale}

        if not self.available or len(lessons) < 2:
            return _result(known_ids, "AI unavailable — kept the current order." if not self.available else None)

        catalog = "\n".join(
            T.ARRANGE_LESSON_LINE.format(id=l["id"], title=l.get("title", ""), level=l.get("level", ""))
            for l in lessons
        )
        out = self._ask(P.ARRANGE_LESSONS, subject=subject, catalog=catalog)
        parsed = self._safe_json_list(out)
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        order = obj.get("order") if isinstance(obj.get("order"), list) else known_ids
        rationale = obj.get("rationale") if isinstance(obj.get("rationale"), str) else None
        return _result(order, rationale)

    def generate_challenge_list(
        self, *, title: str, topic: str, source: str, level: str = "basic", strict: bool = False,
    ) -> list[dict]:
        """Return a list of {title, difficulty, topics, blurb} challenge summaries."""
        difficulty = self._DIFFICULTY_BY_LEVEL.get((level or "basic").lower(), "Easy")

        def _fallback():
            if strict:
                return []
            return [{
                "title": f"Practice: {title}",
                "difficulty": difficulty,
                "topics": [t for t in [topic] if t],
                "blurb": f'A hands-on exercise covering the key idea of "{title}".',
            }]
        if not self.available:
            return _fallback()
        parsed = self._safe_json_list(self._ask(P.CHALLENGE_LIST, title=title, topic=topic or '-',
                                                difficulty=difficulty, source=(source or '')[:2000]))
        items: list[dict] = []
        for obj in parsed or []:
            if not isinstance(obj, dict):
                continue
            q_title = str(obj.get("title") or "").strip()
            if not q_title:
                continue
            diff = str(obj.get("difficulty") or difficulty).strip().capitalize()
            if diff not in ("Easy", "Medium", "Hard"):
                diff = difficulty
            topics = obj.get("topics")
            topics = [str(x).strip() for x in topics if str(x).strip()] if isinstance(topics, list) else []
            items.append({
                "title": q_title,
                "difficulty": diff,
                "topics": topics or ([topic] if topic else []),
                "blurb": str(obj.get("blurb") or "").strip(),
            })
        return items or _fallback()

    def generate_coding_challenge(
        self, *, title: str, topic: str, source: str, level: str = "basic",
        focus_title: str | None = None, focus_difficulty: str | None = None,
        focus_hint: str | None = None, strict: bool = False,
    ) -> dict | None:
        """Return one challenge dict {title, description, starting_code, difficulty, topics, examples, constraints, hints, follow_up}, or None."""
        difficulty = self._DIFFICULTY_BY_LEVEL.get((level or "basic").lower(), "Easy")
        if focus_difficulty and focus_difficulty.strip().capitalize() in ("Easy", "Medium", "Hard"):
            difficulty = focus_difficulty.strip().capitalize()

        def _fallback():
            if strict:
                return None
            return {
                "title": focus_title or f"Practice: {title}",
                "description": (
                    f"Write a Python function that demonstrates a key idea from \"{title}\". "
                    "Configure an LLM provider for a lesson-specific challenge."
                ),
                "starting_code": "def solution():\n    # Your code here\n    pass\n",
                "difficulty": difficulty,
                "topics": [t for t in [topic] if t],
                "examples": [],
                "constraints": [],
                "hints": [],
                "follow_up": None,
            }
        if not self.available:
            return _fallback()
        focus = ""
        if focus_title:
            hint = T.CHALLENGE_FOCUS_HINT.format(focus_hint=focus_hint) if focus_hint else ""
            focus = T.CHALLENGE_FOCUS.format(focus_title=focus_title, hint=hint)
        parsed = self._safe_json_list(self._ask(P.CODING_CHALLENGE, title=title, topic=topic or '-',
                                                difficulty=difficulty, source=(source or '')[:2000], focus=focus))
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        if not obj.get("description"):
            return _fallback()

        def _str_list(val) -> list[str]:
            if not isinstance(val, list):
                return []
            return [str(x).strip() for x in val if str(x).strip()]

        examples = []
        if isinstance(obj.get("examples"), list):
            for ex in obj["examples"]:
                if not isinstance(ex, dict):
                    continue
                inp, out = ex.get("input"), ex.get("output")
                if inp is None and out is None:
                    continue
                expl = ex.get("explanation")
                examples.append({
                    "input": str(inp if inp is not None else ""),
                    "output": str(out if out is not None else ""),
                    "explanation": str(expl).strip() if expl else None,
                })

        diff = str(obj.get("difficulty") or difficulty).strip().capitalize()
        if diff not in ("Easy", "Medium", "Hard"):
            diff = difficulty
        follow = str(obj.get("follow_up") or "").strip() or None

        return {
            "title": focus_title or str(obj.get("title") or f"Practice: {title}"),
            "description": str(obj["description"]),
            "starting_code": str(obj.get("starting_code") or "def solution():\n    pass\n"),
            "difficulty": diff,
            "topics": _str_list(obj.get("topics")) or ([topic] if topic else []),
            "examples": examples,
            "constraints": _str_list(obj.get("constraints")),
            "hints": _str_list(obj.get("hints")),
            "follow_up": follow,
        }

    def grade_code(self, *, challenge: str, code: str) -> dict:
        """Return {"passed": bool, "feedback": str, "scores": {correctness, complexity, style} | None}."""
        if not self.available:
            return {
                "passed": False, "scores": None,
                "feedback": "AI grader unavailable — configure an LLM provider to get live feedback.",
            }
        # fence_untrusted strips forged markers so the learner cannot escape the code block.
        parsed = self._safe_json_list(self._ask(P.GRADE_CODE, challenge=challenge, code=fence_untrusted(code)))
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        if "feedback" not in obj:
            return {"passed": False, "scores": None, "feedback": "Could not grade the submission. Please try again."}

        def _clamp(val) -> int | None:
            try:
                return max(0, min(100, int(val)))
            except (TypeError, ValueError):
                return None

        scores = None
        raw = obj.get("scores")
        if isinstance(raw, dict):
            clamped = {k: _clamp(raw.get(k)) for k in ("correctness", "complexity", "style")}
            if all(v is not None for v in clamped.values()):
                scores = clamped
        return {"passed": bool(obj.get("passed")), "scores": scores, "feedback": str(obj["feedback"])}

    def interview_plan(self, *, subject: str, level: str, language: str, lessons: list[dict], avoid: list[str]) -> dict | None:
        """Interview questions written from the lessons, as the model returned them, or None."""
        if not self.available:
            return None
        spec = P.INTERVIEW_PLAN
        user = spec.render_user(
            subject=subject, level=level,
            lessons="\n\n".join(f"### Lesson {n}: {l['title']}\n{l['content']}" for n, l in enumerate(lessons, 1)),
            coding=T.INTERVIEW_CODING_TASK.format(language=language) if language else T.INTERVIEW_NO_CODING,
            avoid="\n".join(f"- {q}" for q in avoid) or "(none)",
        )
        # Never cached: the same lessons must give different questions next time.
        reply = self._run_llm(spec.system_prompt, user, temperature=spec.temperature, max_tokens=spec.max_tokens,
                              use_cache=False)
        return self._safe_json_dict(reply) or None

    def interview_grade(self, *, kind: str, level: str, question: str, key_points: list[str], answer: str,
                        note: str = "") -> dict | None:
        """{"score": 0-100, "feedback": str, "follow_up": str} for one answer, or None if it could not be marked."""
        if not self.available:
            return None
        spec = P.INTERVIEW_GRADE
        user = spec.render_user(
            kind={"coding": "code", "fill_blank": "fill in the blank"}.get(kind, "explanation"), level=level, question=question,
            key_points="\n".join(f"- {p}" for p in key_points), answer=fence_untrusted(answer), note=note or "(none)",
        )
        # Never cached: a reply that could not be read must not come back on the next try.
        obj = self._safe_json_dict(self._run_llm(spec.system_prompt, user, temperature=spec.temperature,
                                                 max_tokens=spec.max_tokens, use_cache=False))
        try:
            score = max(0, min(100, int(obj["score"])))
        except (KeyError, TypeError, ValueError):
            return None
        return {"score": score, "feedback": str(obj.get("feedback") or "").strip(),
                "follow_up": str(obj.get("follow_up") or "").strip()}

    def generate_roadmap(
        self,
        role: str,
        experience: str,
        skills: str,
        *,
        goal: str = "skill_enhancement",
        focus: str = "",
        timeline_weeks: int = 4,
        track: str = "",
    ) -> str:
        """Return a learning roadmap as a raw JSON-array string ("" when unavailable)."""
        weeks = max(2, min(int(timeline_weeks or 4), 12))
        if not self.available:
            return ""
        spec = P.WEEKLY_ROADMAP
        messages = spec.messages(system={
            "weeks": weeks, "goal": goal, "role": role, "track": track or 'general', "experience": experience,
            "focus": focus or 'balanced', "skills": skills,
        })
        return self._chat(messages, temperature=spec.temperature, max_tokens=spec.max_tokens) or ""
