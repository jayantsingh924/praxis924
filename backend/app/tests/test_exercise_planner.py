# Unit tests for ExercisePlanner service.
# Copyright (c) 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.

import pytest
from app.domains.curriculum.services.exercise_planner import exercise_planner
from app.domains.curriculum.models.content import ExerciseType

def test_planner_setup_lesson_overrides():
    """Verify that setup lessons have their calculation capability removed and procedural skill added."""
    raw_metadata = {
        "lesson_type": "setup",
        "difficulty": "beginner",
        "learning_objectives": ["Install Python", "Configure PATH"],
        "skills": ["conceptual", "mathematical"],
        "exercise_capabilities": ["mcq", "fill_blank", "calculation"]
    }
    
    validated = exercise_planner.validate_metadata(raw_metadata)
    
    assert validated.lesson_type == "setup"
    assert "procedural" in validated.skills
    assert "mathematical" not in validated.skills
    assert ExerciseType.calculation.value not in validated.exercise_capabilities
    assert ExerciseType.mcq.value in validated.exercise_capabilities

def test_planner_theory_lesson_overrides():
    """Verify that theory lessons without mathematical skills specified have calculation removed."""
    raw_metadata = {
        "lesson_type": "theory",
        "difficulty": "intermediate",
        "learning_objectives": ["Understand variables"],
        "skills": ["conceptual"],
        "exercise_capabilities": ["mcq", "calculation"]
    }
    
    validated = exercise_planner.validate_metadata(raw_metadata)
    
    assert validated.lesson_type == "theory"
    assert ExerciseType.calculation.value not in validated.exercise_capabilities
    assert ExerciseType.mcq.value in validated.exercise_capabilities

def test_planner_trace_objectives_round_robin():
    """Verify that planned exercise slots cover learning objectives in a balanced round-robin manner."""
    raw_metadata = {
        "lesson_type": "programming",
        "difficulty": "advanced",
        "learning_objectives": ["LO1", "LO2", "LO3"],
        "skills": ["coding"],
        "exercise_capabilities": ["mcq", "fill_blank"]
    }
    
    validated = exercise_planner.validate_metadata(raw_metadata)
    slots = exercise_planner.plan_exercises(validated, target_count=5)
    
    assert len(slots) == 5
    # Verify round robin coverage of objectives: LO1, LO2, LO3, LO1, LO2
    assert slots[0].objective == "LO1"
    assert slots[1].objective == "LO2"
    assert slots[2].objective == "LO3"
    assert slots[3].objective == "LO1"
    assert slots[4].objective == "LO2"
