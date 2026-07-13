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
        exercise_capabilities = [str(cap).strip().lower() for cap in raw_metadata.get("exercise_capabilities", []) if str(cap).strip()]

        # Standardize allowed capabilities matching ExerciseType enum values
        allowed_caps = {ExerciseType.mcq.value, ExerciseType.fill_blank.value, ExerciseType.calculation.value}
        capabilities = [cap for cap in exercise_capabilities if cap in allowed_caps]
        
        # Default capabilities if empty
        if not capabilities:
            capabilities = [ExerciseType.mcq.value, ExerciseType.fill_blank.value]

        # --- Python Deterministic Override Rules ---
        # 1. Setup / Installation lessons should NEVER generate calculation problems
        if lesson_type in ("setup", "installation"):
            if ExerciseType.calculation.value in capabilities:
                capabilities.remove(ExerciseType.calculation.value)
            if "mathematical" in skills:
                skills.remove("mathematical")
            # Setup lessons should emphasize procedural skill
            if "procedural" not in skills:
                skills.append("procedural")
            # Always ensure fill_blank or mcq are present for configuration/setup
            if ExerciseType.fill_blank.value not in capabilities:
                capabilities.append(ExerciseType.fill_blank.value)

        # 2. Pure theory lessons shouldn't have calculation unless mathematical skill is specified
        if lesson_type == "theory" and "mathematical" not in skills:
            if ExerciseType.calculation.value in capabilities:
                capabilities.remove(ExerciseType.calculation.value)

        # Ensure we have at least one capability remaining
        if not capabilities:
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
        for i in range(target_count):
            cap_str = capabilities[i % len(capabilities)]
            exercise_type, label = cap_details[cap_str]
            
            # Map slots to objectives round-robin to ensure equal coverage
            obj = objectives[i % len(objectives)]
            
            slots.append(ExerciseSlot(
                exercise_type=exercise_type,
                kind_label=label,
                objective=obj
            ))
            
        return slots

exercise_planner = ExercisePlanner()
