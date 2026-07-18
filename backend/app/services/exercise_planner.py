# Praxis924 — dynamic, learning-objective driven exercise planner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.models.content import ExerciseType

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
            ))

        return slots

exercise_planner = ExercisePlanner()
