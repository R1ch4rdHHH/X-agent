# AI Generated Start
"""M7: dequeue + dispatch M8, update M10."""

from __future__ import annotations

import json
from typing import Any

from xagent.m8_sandbox.executor import execute_experiment
from xagent.m1_task.task_spec import load_task_spec
from xagent.m7_dispatch.queue import enqueue_experiment
from xagent.shared.config import load_config
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import ExperimentArtifact, Task


def _row_to_task(project_id: str, row: dict[str, Any]) -> Task:
    params: dict[str, Any] = {}
    raw = row.get("params_json")
    if isinstance(raw, str) and raw:
        try:
            params = json.loads(raw)
        except json.JSONDecodeError:
            params = {}
    elif isinstance(raw, dict):
        params = raw
    return Task(
        id=str(row["experiment_id"]),
        experiment_id=str(row["experiment_id"]),
        project_id=project_id,
        runner_type=str(row.get("runner_type") or "nn"),
        code_bundle_path=params.get("code_bundle_path"),
        dsl_yaml=row.get("dsl_yaml"),
        ml_runner=params.get("ml_runner"),
        ml_config_json=params.get("config") or params.get("ml_config"),
        directive_id=row.get("directive_id"),
        status=str(row.get("status") or "queued"),
    )


def run_experiment_sync(
    project_id: str,
    experiment_id: str,
    *,
    skip_gpu_check: bool | None = None,
) -> ExperimentArtifact:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    row = df[df["experiment_id"] == experiment_id]
    if row.empty:
        raise KeyError(experiment_id)
    task = _row_to_task(project_id, row.iloc[0].to_dict())
    task_spec = load_task_spec(project_id) or {}
    store.update_experiment_status(project_id, experiment_id, status="running")
    artifact = execute_experiment(task, task_spec, skip_gpu_check=skip_gpu_check)
    store.update_experiment_status(
        project_id,
        experiment_id,
        status=artifact.status,
        metrics_json=artifact.metrics,
        primary_score=artifact.metrics.get("primary_score"),
        execution_time_sec=artifact.execution_time_sec,
        gpu_peak_memory_mb=artifact.gpu_peak_memory_mb,
        error_log=None if artifact.status == "succeeded" else artifact.logs_path,
    )
    if artifact.status == "succeeded":
        from xagent.m8_sandbox.checkpoint_retention import prune_non_topn_weights

        prune_non_topn_weights(project_id)
    return artifact


def enqueue_and_run(
    project_id: str,
    *,
    runner_type: str,
    code_bundle_path: str | None = None,
    dsl_yaml: str | None = None,
    ml_runner: str | None = None,
    ml_config_json: dict | None = None,
    directive_id: int | None = None,
    skip_gpu_check: bool | None = None,
    params_json: dict[str, Any] | None = None,
) -> tuple[str, ExperimentArtifact]:
    params: dict[str, Any] = dict(params_json or {})
    if code_bundle_path:
        params["code_bundle_path"] = code_bundle_path
    if ml_runner:
        params["ml_runner"] = ml_runner
        params["config"] = ml_config_json or {}
    eid = enqueue_experiment(
        project_id,
        runner_type=runner_type,
        code_bundle_path=code_bundle_path,
        dsl_yaml=dsl_yaml,
        params_json=params,
    )
    store = ExperimentStore()
    updates: dict[str, Any] = {}
    if directive_id is not None:
        updates["directive_id"] = directive_id
    if params:
        updates["params_json"] = params
    if updates:
        store.update_experiment_status(project_id, eid, **updates)
    return eid, run_experiment_sync(project_id, eid, skip_gpu_check=skip_gpu_check)


def use_mock_executor() -> bool:
    return bool(load_config().get("execution", {}).get("use_mock_executor", False))
# AI Generated End
