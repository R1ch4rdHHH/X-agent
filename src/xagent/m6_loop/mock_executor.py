# AI Generated Start
"""Mock M8 for CP-B — simulated tqdm logs + progress."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from xagent.m8_sandbox.stream_runner import write_progress_file
from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore


def _simulate_training(
    project_id: str,
    experiment_id: str,
    *,
    runner_type: str,
    label: str,
    primary_score: float,
    code_bundle_path: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    store = ExperimentStore()
    art = artifact_dir(project_id, experiment_id)
    art.mkdir(parents=True, exist_ok=True)
    logs_path = art / "logs.txt"
    progress_path = art / "progress.json"
    store.update_experiment_status(project_id, experiment_id, status="running")
    from xagent.m8_sandbox.code_snapshot import persist_experiment_code_snapshot
    from xagent.shared.types import Task

    task = Task(
        id=experiment_id,
        experiment_id=experiment_id,
        project_id=project_id,
        runner_type=runner_type,
        code_bundle_path=code_bundle_path,
        ml_runner=(extra or {}).get("ml_runner"),
        ml_config_json=(extra or {}).get("config") or (extra or {}).get("ml_config"),
    )
    persist_experiment_code_snapshot(art, task, phase="pre_train")

    steps = [
        (10, "准备数据"),
        (30, f"训练 ({label})"),
        (70, "评估指标"),
        (90, "写入产物"),
        (100, "完成"),
    ]
    from xagent.m4_codegen.model_structure import structure_log_header

    header = structure_log_header(code_bundle_path, runner_type=runner_type)
    logs_path.write_text(header or f"[mock] {runner_type} {label}\n", encoding="utf-8")
    for pct, msg in steps:
        write_progress_file(progress_path, pct, msg)
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        line = f"{pct:3d}%|{bar}| {msg}\n"
        logs_path.write_text(logs_path.read_text(encoding="utf-8") + line, encoding="utf-8")
        time.sleep(0.35)

    store.update_experiment_status(
        project_id,
        experiment_id,
        status="succeeded",
        metrics_json={"primary_score": primary_score, "final_cost": 100.0},
        primary_score=primary_score,
        **(extra or {}),
    )
    persist_experiment_code_snapshot(art, task, phase="post_train")


def mock_execute_nn(
    project_id: str,
    *,
    code_bundle_path: str,
    dsl_yaml: str,
    directive_id: int | None = None,
    primary_score: float = 0.85,
    params_json: dict[str, Any] | None = None,
) -> str:
    store = ExperimentStore()
    eid = str(uuid.uuid4())
    merged = {"code_bundle_path": code_bundle_path, **(params_json or {})}
    store.append_experiment(
        project_id,
        {
            "experiment_id": eid,
            "runner_type": "nn",
            "status": "queued",
            "directive_id": directive_id,
            "dsl_yaml": dsl_yaml,
            "params_json": merged,
            "round_id": merged.get("round_id"),
            "parent_experiment_id": merged.get("parent_experiment_id"),
        },
    )
    bname = merged.get("baseline_name") or "nn"
    _simulate_training(
        project_id,
        eid,
        runner_type="nn",
        label=f"NN 基线 {bname} (mock)",
        primary_score=primary_score,
        code_bundle_path=code_bundle_path,
    )
    return eid


def mock_execute_ml(
    project_id: str,
    *,
    ml_runner: str = "train_xgboost",
    primary_score: float = 0.75,
    params_json: dict[str, Any] | None = None,
) -> str:
    store = ExperimentStore()
    eid = str(uuid.uuid4())
    merged = {"ml_runner": ml_runner, **(params_json or {})}
    store.append_experiment(
        project_id,
        {
            "experiment_id": eid,
            "runner_type": "ml",
            "status": "queued",
            "params_json": merged,
        },
    )
    bname = merged.get("baseline_name") or ml_runner
    _simulate_training(
        project_id,
        eid,
        runner_type="ml",
        label=f"ML 基线 {bname} (mock)",
        primary_score=primary_score,
        extra=merged,
    )
    return eid
# AI Generated End
