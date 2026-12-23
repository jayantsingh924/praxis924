# Praxis924 - engine contracts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""What an engine implementation must provide.

These are structural `Protocol`s. An implementation does not inherit from them; it
only needs the same attributes and call signatures. The signatures match the
functions callers use today, so the bundled `app.engine.basic` engine can return
the existing modules unchanged.

Types and database models (GoalTarget, LearnerSkillState, ChatMessage, ...) are not
part of the engine. They stay in the public app, and every engine uses them.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Iterator, Optional, Protocol, runtime_checkable
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.prompt_registry import PromptSpec


@runtime_checkable
class PromptProvider(Protocol):
    """Generation prompts, looked up by name (for example "curriculum_designer")."""

    def get(self, name: str) -> PromptSpec: ...

    def names(self) -> list[str]: ...


@runtime_checkable
class MentorBrain(Protocol):
    """Lucy's chat turns and her stored chat data."""

    def send_message(self, db: Session, *, session, user, content: str,
                     grounding_override: dict = None, exercise_attempt_id=None) -> Any: ...

    def build_stream_messages(self, db: Session, *, session, user, content: str,
                              grounding_override: dict = None, exercise_attempt_id=None) -> tuple: ...

    def stream_reply_tokens(self, messages: list, tools: list = None) -> Iterator[str]: ...

    def persist_stream_reply(self, db: Session, *, session, user_message: str, accumulated: str,
                             style_used: str = None, grounding_source: str = None,
                             exercise_attempt_id=None, references: list = None) -> None: ...

    def export_lucy_data(self, db: Session, *, user_id: UUID) -> dict: ...

    def delete_lucy_data(self, db: Session, *, user_id: UUID) -> None: ...


@runtime_checkable
class TutorPolicy(Protocol):
    """How Lucy teaches. `lucy_service` (MentorBrain) does the turn's plumbing:
    persistence, history, curriculum grounding, the safety guardrail and the audit log.
    Each turn it asks the tutor for the style, the persona and the reply.

    Safety and scope instructions are added by lucy_service, never by the tutor, so
    every engine gets the same guardrails. Any text the tutor builds from learner or
    curriculum content must be wrapped with `app.core.prompt_safety.fence_untrusted`."""

    def choose_style(self, db: Session, *, user, session, content: str) -> str: ...

    def persona_prompt(self, *, session, style: str) -> str: ...

    def error_correction_instruction(self, context: str, is_correct: bool) -> str: ...

    def build_tools(self, db: Session, user) -> list: ...

    def add_tool_instruction(self, messages: list, tools: list) -> list: ...

    def run_turn(self, tools: list, messages: list) -> tuple: ...

    def stream_turn(self, tools: list, messages: list) -> Iterator[str]: ...


@runtime_checkable
class ObservationEngine(Protocol):
    """What Lucy notices about a learner, and the actions she recommends based on it."""

    def policy_version(self) -> str: ...

    def refresh_observations(self, db: Session, user_id: UUID, now: Optional[datetime] = None) -> int: ...

    def recommendations(self, db: Session, user_id: UUID, now: Optional[datetime] = None) -> list: ...

    def dismiss(self, db: Session, user_id: UUID, observation_id: UUID) -> bool: ...


@runtime_checkable
class MentorDelivery(Protocol):
    """Lucy's ambient presence on each surface, and the mentor timeline."""

    def get_presence(self, db: Session, user_id: UUID, surface: str, now: datetime) -> Any: ...

    def get_timeline(self, db: Session, user_id: UUID, now: datetime) -> list: ...


@runtime_checkable
class PathPlanner(Protocol):
    """Takes a goal or a job description and returns requirements and a personal roadmap."""

    def analyze(self, db: Session, *, jd_text: str, title: str | None = None) -> dict: ...

    def create_from_jd(self, db: Session, *, user_id: UUID, jd_text: str, title: str | None,
                       goal_type: str | None = None, target_weeks: int | None = None) -> Any: ...

    def create_from_intent(self, db: Session, *, user_id: UUID, goal_type: str, title: str | None = None,
                           source_text: str | None = None, technology_slug: str | None = None) -> Any: ...

    def active_for_user(self, db: Session, user_id: UUID) -> Any: ...

    def build_path(self, db: Session, *, goal, now: datetime | None = None) -> dict: ...


@runtime_checkable
class RoadmapPolicy(Protocol):
    """What a goal asks for. PathPlanner (GoalPathService) keeps the plumbing: it saves
    goals and builds the roadmap response, gap status and prerequisite order. It asks
    this policy which skills a job description requires, which canonical skill a
    requirement label means, and what to call the goal.

    `extract_requirements` returns `goal_path_service.Requirement` objects. `map_skill`
    returns one of the given `SkillNode`s, or None when nothing truly matches. An
    unmapped requirement is the honest answer, and it reaches admin as a content gap."""

    def infer_title(self, jd_text: str) -> str: ...

    def suggest_related_roles(self, jd_text: str, title: str | None = None) -> list[str]: ...

    def extract_requirements(self, db: Session, jd_text: str) -> list: ...

    def map_skill(self, skills: list, label: str, terms: list[str]) -> Any: ...


@runtime_checkable
class AuthoringPolicy(Protocol):
    """Lesson-authoring prompts. Called with the app's LLMService, it returns an object
    that has every method in AUTHORING_METHODS, with the same signatures and return
    shapes as LLMService's delegators. That object calls back into the service for
    `_chat`, `_run_llm` and the JSON helpers, so failover and caching stay in one place."""

    def __call__(self, llm) -> Any: ...


# The LLMService methods that delegate to the engine's authoring policy.
AUTHORING_METHODS: tuple[str, ...] = (
    "optimize_content", "generate_section", "score_section", "improve_section", "revise_section",
    "revise_exercise", "translate_section", "translate_exercise", "extract_lesson_metadata",
    "generate_exercises", "generate_glossary", "review_lesson", "review_exercises",
    "classify_technology", "restructure_syllabus", "arrange_lessons", "generate_challenge_list",
    "generate_coding_challenge", "grade_code", "interview_question", "interview_evaluate",
    "generate_roadmap",
)


@runtime_checkable
class LearnerModel(Protocol):
    """Where the learner stands: their overall state, where to resume, and their journey."""

    def state(self, db: Session, user) -> dict: ...

    def resume(self, db: Session, user_id) -> dict: ...

    def journey_paths(self, db: Session, user_id, tech_slug: str | None) -> list: ...


@runtime_checkable
class MissionComposer(Protocol):
    """Today's mission: what the learner should do next, within their time budget."""

    def compose(self, db: Session, user, now: datetime) -> Any: ...

    def skip_item(self, db: Session, user, now: datetime, item_id: str) -> bool: ...


@runtime_checkable
class Engine(Protocol):
    """One installed engine: a name plus one object per part."""

    name: str
    prompts: PromptProvider
    mentor: MentorBrain
    tutor: TutorPolicy
    observations: ObservationEngine
    delivery: MentorDelivery
    path_planner: PathPlanner
    roadmap: RoadmapPolicy
    authoring: AuthoringPolicy
    learner: LearnerModel
    missions: MissionComposer


# Prompt name -> the placeholders its user_template must use, exactly. llm_service fills
# these and parses the reply, so an engine's prompt may reword anything else but not these.
PROMPT_FIELDS: dict[str, frozenset[str]] = {
    "curriculum_designer": frozenset({"technology", "target_role", "target_audience", "current_experience",
                                      "learning_goal", "target_duration", "learning_style"}),
    "curriculum_planner": frozenset({"technology", "target_role", "target_audience", "current_experience",
                                     "learning_goal", "target_duration", "learning_style", "existing_domains"}),
    "lesson_planner": frozenset({"technology", "domain", "path", "description", "outcome", "level", "notes",
                                 "siblings"}),
    "learning_path_designer": frozenset({"goal", "technology", "learning_level"}),
    "curriculum_gap_reviewer": frozenset({"technology", "target_role", "path_lines"}),
    "curriculum_granularity_reviewer": frozenset({"technology", "target_role", "path_lines"}),
    "syllabus_designer": frozenset({"subject", "technology", "framework", "notes"}),
}


# Part name -> the contract it must satisfy. The loader checks every part at startup.
PARTS: dict[str, type] = {
    "prompts": PromptProvider,
    "mentor": MentorBrain,
    "tutor": TutorPolicy,
    "observations": ObservationEngine,
    "delivery": MentorDelivery,
    "path_planner": PathPlanner,
    "roadmap": RoadmapPolicy,
    "authoring": AuthoringPolicy,
    "learner": LearnerModel,
    "missions": MissionComposer,
}
