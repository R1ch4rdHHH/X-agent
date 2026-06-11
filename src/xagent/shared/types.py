# AI Generated Start
"""Shared types — see docs/INTERFACE_CONTRACTS.md."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ProjectState(str, Enum):
    INIT = "init"
    AWAITING_INTENT = "awaiting_intent"
    TASK_DEFINE = "task_define"
    MANIFEST_READY = "manifest_ready"
    BASELINING = "baselining"
    TASK_REVIEW = "task_review"
    TASK_REVISE = "task_revise"
    SEARCHING = "searching"
    OPTIMIZING = "optimizing"
    FINAL_EVAL = "final_eval"
    COMPLETED = "completed"
    PAUSED = "paused"


@dataclass
class SearchDirective:
    directive_id: int
    action: str
    target: str = "nn"
    count: int = 1
    strategy: str | None = None
    mutation_focus: str | None = None
    base_experiment: str | None = None
    parent_experiment_id: str | None = None
    constraints: dict[str, Any] = field(default_factory=dict)
    hyperparams: dict[str, Any] = field(default_factory=dict)
    model_config: dict[str, Any] = field(default_factory=dict)
    coding_brief: str = ""
    rationale: str = ""
    proposal_brief: str = ""


@dataclass
class SearchRoundResult:
    round_id: int
    directive_id: int
    action: str
    proposal_brief: str
    experiment_ids: list[str]
    parent_experiment_id: str | None
    insight_ids: list[str]
    round_summary: str
    best_score_in_round: float | None
    status: str


@dataclass
class Task:
    id: str
    experiment_id: str
    project_id: str
    runner_type: str
    priority: int = 0
    status: str = "queued"
    code_bundle_path: str | None = None
    dsl_yaml: str | None = None
    ml_runner: str | None = None
    ml_config_json: dict[str, Any] | None = None
    directive_id: int | None = None
    retry_count: int = 0


@dataclass
class ExperimentArtifact:
    experiment_id: str
    metrics: dict[str, Any]
    model_path: str | None
    logs_path: str
    gpu_peak_memory_mb: float
    execution_time_sec: float
    status: str
    artifact_dir: str
    model_bundle_path: str | None = None


@dataclass
class TaskChallenge:
    severity: str
    description: str
    suggestion: str


@dataclass
class TaskChallengeReport:
    challenges: list[TaskChallenge]
    auto_fixable: bool = False
    proposed_spec_delta: dict[str, Any] = field(default_factory=dict)
# AI Generated End
