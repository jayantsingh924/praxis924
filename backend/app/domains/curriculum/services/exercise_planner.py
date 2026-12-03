# Praxis924 — dynamic, learning-objective driven exercise planner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.domains.curriculum.models.content import ExerciseType

# Cognitive-angle rotation (2026-08-17 fix): the planner used to give every slot the
# identical `kind_label` ("multiple-choice (MCQ)") with no signal beyond `objective` —
# and when a lesson's extracted `learning_objectives` list was short (2-3 items), 10
# slots round-robin over it and repeatedly target the SAME concept. Even where
# objectives did differ, nothing told the model to vary the question's FORMAT, so it
# defaulted to one habitual stem per lesson ("In the provided code example, what will
# happen if...") reworded 8-10 times — real content underneath, but read as templated,
# not varied. `cognitive_angle` is a second, ORTHOGONAL rotation (by slot index, not by
# objective) so two slots sharing an objective still ask about it in different ways.
# Deterministic — never LLM output — so it stays stable across regeneration like the
# rest of slot planning. It is NOT part of `slot_key`: identity must never depend on a
# field that could change if the angle catalog is ever reordered (ADR 0010).
COGNITIVE_ANGLES: List[str] = [
    "predict_output", "spot_the_bug", "choose_correct_usage", "complete_the_code",
    "compare_behavior", "trace_execution", "reasoning_why", "edge_case",
]

# Angles whose evidence is intrinsically the LESSON'S OWN worked example, not the research
# pack's prose (2026-08-18, Phase A of the anchoring-relevance fix). A `predict_output`
# question tracing the lesson's own code shares no identifier with a research pack's
# ABSTRACT description of the same concept — different concrete code, same idea — so 100%
# of attempts failed the evidence-anchoring gate even against a topically CORRECT pack
# (found regenerating Loop Control / Variable Scope after their pack's mismatched source
# was fixed). `exercise_validators.validate_question_anchoring` accepts a second,
# ADDITIVE anchor pool (`lesson_code_evidence`) for exactly these angles — never for
# `choose_correct_usage`/`complete_the_code` (code already lives in THEIR options, not
# the question) or `reasoning_why`/`edge_case` (no code needed at all). Deliberately a
# SUBSET of COGNITIVE_ANGLES, not derived from it — new angles default to NOT
# code-grounded until someone decides otherwise.
CODE_GROUNDED_ANGLES: set = {"predict_output", "trace_execution", "spot_the_bug"}

# 2026-08-17 follow-up fix: reviewing a real diversity-fix batch before publish found
# ~1/3 of exercises on these three angles said "the following code snippet" and then
# never showed one — the angle asked the model to reason ABOUT code without a hard
# requirement that the code be embedded, and the model complied with the FORMAT while
# dropping the code. `_EMBED_CODE_REMINDER` is appended to each affected angle's own
# instruction (not a separate prompt block) so it reads as part of THAT instruction,
# not a generic rule easy to skim past. `exercise_validators.references_uncontained_code`
# is the deterministic backstop — this reminder reduces how often that gate has to
# reject and retry a slot, it is not the only line of defense.
_EMBED_CODE_REMINDER = (
    " You MUST paste the actual code as a fenced ```python code block directly inside "
    "the question text itself — never write \"the following code\" or \"this snippet\" "
    "without literally including it right there."
)

ANGLE_INSTRUCTIONS: Dict[str, str] = {
    "predict_output": (
        "Show a short code snippet using this lesson's own concepts and ask what it "
        "prints, returns, or evaluates to." + _EMBED_CODE_REMINDER
    ),
    "spot_the_bug": (
        "Show a short snippet with a subtle, realistic mistake related to this lesson's "
        "topic and ask what is wrong with it or which part causes the problem." + _EMBED_CODE_REMINDER
    ),
    "choose_correct_usage": (
        "Give several short snippets and ask which one correctly achieves a stated "
        "behavior (the others should be plausible-looking misuses, not silly distractors)."
    ),
    "complete_the_code": (
        "Describe a behavior and ask which option correctly completes or fills a gap in "
        "a snippet to achieve it."
    ),
    "compare_behavior": (
        "Give two similar snippets and ask how their behavior or output differs." + _EMBED_CODE_REMINDER
    ),
    "trace_execution": (
        "Ask the learner to trace execution step by step — e.g. what a variable holds, "
        "or what runs next, at a specific point in a snippet." + _EMBED_CODE_REMINDER
    ),
    "reasoning_why": (
        "Ask WHY a construct behaves a certain way or WHEN to prefer one approach over "
        "another, grounded in this lesson's own examples — not a bare definition."
    ),
    "edge_case": (
        "Ask about a boundary or edge case specific to this lesson's topic (e.g. empty "
        "input, zero iterations, no match found)."
    ),
}


class LessonMetadata(BaseModel):
    lesson_type: str = Field(description="Pedagogical type of the lesson: setup, theory, programming, database, algorithms, etc.")
    difficulty: str = Field(default="beginner", description="Difficulty level: beginner, intermediate, advanced")
    learning_objectives: List[str] = Field(default_factory=list, description="Core learning objectives taught in this lesson")
    skills: List[str] = Field(default_factory=list, description="Target skills, e.g. conceptual, procedural, coding, mathematical, analytical")
    exercise_capabilities: List[str] = Field(default_factory=list, description="List of logical exercise types to generate: mcq, fill_blank, calculation")

class ExerciseSlot(BaseModel):
    exercise_type: ExerciseType
    kind_label: str
    objective: str
    # Business identity of the slot: "<type>.<variant>.<ordinal>", e.g. "mcq.std.03".
    # Persistence upserts by (lesson_id, slot_key), so this key — not the row UUID —
    # is what survives regeneration. The variant segment is "std" for everything the
    # planner emits today; it exists so future kinds (coding.easy.00, project.core.01)
    # can be added without re-keying existing rows. Difficulty is deliberately NOT
    # the variant: it comes from LLM-extracted metadata, which can phrase things
    # differently between runs — an identity key must never depend on LLM output.
    slot_key: str
    # Deterministic question-format hint, NOT identity (see COGNITIVE_ANGLES above).
    cognitive_angle: str = ""

class ExercisePlanner:
    def validate_metadata(self, raw_metadata: Dict[str, Any]) -> LessonMetadata:
        """Parse and sanitize LLM-extracted metadata using strict Python validation rules."""
        # Standardize strings for key matching
        lesson_type = str(raw_metadata.get("lesson_type", "theory")).strip().lower()
        difficulty = str(raw_metadata.get("difficulty", "beginner")).strip().lower()
        
        learning_objectives = [str(obj).strip() for obj in raw_metadata.get("learning_objectives", []) if str(obj).strip()]
        if not learning_objectives:
            learning_objectives = ["Understand the core concept of the lesson"]

        skills = [str(sk).strip().lower() for sk in raw_metadata.get("skills", []) if str(sk).strip()]

        # --- Python Deterministic Override Rules ---
        if lesson_type in ("setup", "installation"):
            if "mathematical" in skills:
                skills.remove("mathematical")
            if "procedural" not in skills:
                skills.append("procedural")

        # Exercises are MCQ-only platform-wide (fill_blank/calculation are legacy kinds
        # kept in the enum for old rows, but never generated for new lessons).
        capabilities = [ExerciseType.mcq.value]

        return LessonMetadata(
            lesson_type=lesson_type,
            difficulty=difficulty,
            learning_objectives=learning_objectives,
            skills=skills,
            exercise_capabilities=capabilities
        )

    def plan_exercises(self, metadata: LessonMetadata, target_count: int = 5) -> List[ExerciseSlot]:
        """Determine exercise counts and map each question slot directly to a learning objective to ensure coverage."""
        capabilities = metadata.exercise_capabilities
        objectives = metadata.learning_objectives
        
        # Map capability string to Enum and human label
        cap_details = {
            ExerciseType.mcq.value: (ExerciseType.mcq, "multiple-choice (MCQ)"),
            ExerciseType.fill_blank.value: (ExerciseType.fill_blank, "fill-in-the-blank"),
            ExerciseType.calculation.value: (ExerciseType.calculation, "calculation problem"),
        }

        # 1. Distribute capabilities evenly across target slots
        # E.g., if target is 5 and capabilities are [mcq, fill_blank], allocate slots
        slots = []
        ordinal_by_type: Dict[ExerciseType, int] = {}
        for i in range(target_count):
            cap_str = capabilities[i % len(capabilities)]
            exercise_type, label = cap_details[cap_str]

            # Map slots to objectives round-robin to ensure equal coverage
            obj = objectives[i % len(objectives)]

            # Positional identity: ordinal within this exercise type. Purely a
            # function of plan shape (target_count + capability order), never of
            # LLM output — see the contract tests in test_exercise_identity_contract.py.
            ordinal = ordinal_by_type.get(exercise_type, 0)
            ordinal_by_type[exercise_type] = ordinal + 1

            slots.append(ExerciseSlot(
                exercise_type=exercise_type,
                kind_label=label,
                objective=obj,
                slot_key=f"{exercise_type.value}.std.{ordinal:02d}",
                cognitive_angle=COGNITIVE_ANGLES[i % len(COGNITIVE_ANGLES)],
            ))

        return slots

exercise_planner = ExercisePlanner()
