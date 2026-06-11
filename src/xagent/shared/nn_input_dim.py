# AI Generated Start
"""
Resolve NN input feature dimension for compile / train / ModelSpec.

Not hard-coded per project: reads grounded upstream artifacts in priority order.
Callers that already resolved dim (e.g. agent_loop → generate_model_specs) should
pass it through to compile; do not re-infer unless missing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.shared.paths import project_dir


def _manifest_schema_dim(manifest: dict[str, Any] | None) -> int | None:
    if not manifest:
        return None
    schema = manifest.get("nn_input_schema") or {}
    raw = schema.get("input_dim")
    return int(raw) if raw is not None else None


def _layout_schema_dim(project_id: str) -> int | None:
    path = project_dir(project_id) / "dataset" / "layout.json"
    if not path.exists():
        return None
    try:
        layout = json.loads(path.read_text(encoding="utf-8"))
        hints = layout.get("schema_hints") or {}
        raw = hints.get("input_dim")
        return int(raw) if raw is not None else None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def _contract_schema_dim(project_id: str) -> int | None:
    try:
        from xagent.dataset.contract import load_contract

        schema = (load_contract(project_id) or {}).get("schema") or {}
        raw = schema.get("input_dim")
        return int(raw) if raw is not None else None
    except Exception:
        return None


def _diagnostic_dim(project_id: str) -> int | None:
    path = project_dir(project_id) / "data_diagnostic.json"
    if not path.exists():
        return None
    try:
        diag = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(diag, dict):
            return None
        hint = diag.get("input_dim_hint") or (diag.get("tensor_schema") or {}).get("input_dim")
        return int(hint) if hint is not None else None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def _tabular_probe_dim(project_id: str, task_spec: dict[str, Any]) -> int | None:
    try:
        from xagent.m1_task.probe import load_diagnostic
        from xagent.shared.feature_pipeline import probe_feature_output_dim

        dataset = str((task_spec.get("data") or {}).get("dataset_path") or "").strip()
        if not dataset:
            return None
        data_path = Path(dataset)
        if not data_path.is_absolute():
            data_path = project_dir(project_id) / dataset
        if not data_path.exists() or data_path.suffix.lower() in (".yaml", ".yml"):
            return None
        dim = int(
            probe_feature_output_dim(data_path, task_spec, diagnostic=load_diagnostic(project_id))
        )
        return dim if dim > 0 else None
    except Exception:
        return None


def _is_tensor_project(project_id: str) -> bool:
    try:
        from xagent.m2_meta.manifest import _allows_tensor_manifest

        return _allows_tensor_manifest(project_id)
    except Exception:
        return False


def resolve_nn_input_dim(
    project_id: str,
    task_spec: dict[str, Any],
    manifest: dict[str, Any] | None = None,
    *,
    default: int = 8,
) -> int:
    """
    Priority (tensor / sharded):
      layout.json schema_hints → contract.schema → data_diagnostic → manifest.nn_input_schema
    Priority (tabular):
      feature-pipeline probe on real table file → manifest → diagnostic
    Never treat contract.yaml / task paths as CSV.
    """
    if _is_tensor_project(project_id):
        for candidate in (
            _layout_schema_dim(project_id),
            _contract_schema_dim(project_id),
            _diagnostic_dim(project_id),
            _manifest_schema_dim(manifest),
        ):
            if candidate is not None and candidate > 0:
                return candidate
        return default

    probed = _tabular_probe_dim(project_id, task_spec)
    if probed is not None:
        return probed
    for candidate in (_manifest_schema_dim(manifest), _diagnostic_dim(project_id)):
        if candidate is not None and candidate > 0:
            return candidate
    return default


def effective_input_dim(
    *,
    project_id: str,
    task_spec: dict[str, Any],
    manifest: dict[str, Any] | None = None,
    upstream_dim: int | None = None,
    spec_input_dim: int | None = None,
    dsl_entry_dim: int | None = None,
    default: int = 8,
) -> int:
    """
    Single place to merge explicit upstream values with resolve_nn_input_dim.

    Order: upstream_dim (caller) → spec_input_dim (ModelSpec) → dsl_entry_dim (DSL Linear)
    → resolve_nn_input_dim (artifacts). For DSL bundles, if dsl_entry_dim is set, enforce
    max(dsl, resolved) only when dsl might be stale; prefer syncing DSL separately.
    """
    if upstream_dim is not None and upstream_dim > 0:
        return int(upstream_dim)
    if spec_input_dim is not None and spec_input_dim > 0:
        return int(spec_input_dim)
    resolved = resolve_nn_input_dim(project_id, task_spec, manifest, default=default)
    if dsl_entry_dim is not None and dsl_entry_dim > 0:
        return max(int(dsl_entry_dim), resolved)
    return resolved


# AI Generated End
