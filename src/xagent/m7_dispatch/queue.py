# AI Generated Start
"""M7: experiment enqueue (MVP stub; real M8 in group C)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from xagent.shared.stores import ExperimentStore


def enqueue_experiment(
    project_id: str,
    *,
    runner_type: str,
    code_bundle_path: str | None = None,
    dsl_yaml: str | None = None,
    ml_runner: str | None = None,
    ml_config_json: dict | None = None,
    params_json: dict | None = None,
    priority: int = 0,
) -> str:
    eid = str(uuid.uuid4())
    row: dict[str, Any] = {
        "experiment_id": eid,
        "runner_type": runner_type,
        "status": "queued",
        "params_json": params_json or {},
    }
    if params_json:
        if params_json.get("round_id") is not None:
            row["round_id"] = params_json.get("round_id")
        if params_json.get("parent_experiment_id") is not None:
            row["parent_experiment_id"] = params_json.get("parent_experiment_id")
    merged = dict(params_json or {})
    if code_bundle_path:
        merged["code_bundle_path"] = code_bundle_path
    if ml_runner:
        merged["ml_runner"] = ml_runner
        merged["config"] = ml_config_json or {}
    if merged:
        row["params_json"] = merged
    if dsl_yaml:
        row["dsl_yaml"] = dsl_yaml
    ExperimentStore().append_experiment(project_id, row)
    return eid
# AI Generated End
