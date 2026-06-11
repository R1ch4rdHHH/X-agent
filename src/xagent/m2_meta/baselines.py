# AI Generated Start
"""M2b: baseline plan — Model Zoo round-0 (shared with search pipeline)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from xagent.m2_meta.baseline_strategy import (
    build_baseline_entries,
    default_baseline_strategy,
    merge_baseline_strategy_into_manifest,
)
from xagent.m2_meta.manifest import (
    _manifest_input_dim,
    load_manifest,
    normalize_manifest,
)
from xagent.models.template_resolve import resolve_template_id
from xagent.shared.paths import project_dir


def baselines_path(project_id: str) -> Path:
    return project_dir(project_id) / "initial_baselines.yaml"


def _read_baselines_file(project_id: str) -> dict[str, Any] | None:
    path = baselines_path(project_id)
    if not path.exists():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def load_baselines_list(project_id: str) -> list[dict[str, Any]]:
    doc = _read_baselines_file(project_id)
    if doc and isinstance(doc.get("baselines"), list):
        return list(doc["baselines"])
    manifest = _read_legacy_manifest_with_baselines(project_id)
    if manifest and manifest.get("baselines"):
        return list(manifest["baselines"])
    return []


def _read_legacy_manifest_with_baselines(project_id: str) -> dict[str, Any] | None:
    path = project_dir(project_id) / "initial_search_manifest.yaml"
    if not path.exists():
        return None
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not raw.get("baselines"):
        return None
    return raw


def load_plan(project_id: str) -> dict[str, Any] | None:
    manifest = load_manifest(project_id)
    if not manifest:
        return None
    manifest = merge_baseline_strategy_into_manifest(
        manifest,
        project_id,
        _load_task_spec_safe(project_id) or {},
    )
    baselines = load_baselines_list(project_id)
    return {**manifest, "baselines": baselines}


def _load_task_spec_safe(project_id: str) -> dict[str, Any] | None:
    from xagent.m1_task.task_spec import load_task_spec

    return load_task_spec(project_id)


def is_executable_baseline(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    btype = entry.get("type")
    if btype == "ml":
        return bool(entry.get("name") or entry.get("runner"))
    if btype == "zoo":
        return bool(entry.get("name")) and bool(entry.get("template_id"))
    if btype == "nn":
        return bool(entry.get("name")) and bool(entry.get("dsl"))
    return False


def _migrate_legacy_nn_entry(
    entry: dict[str, Any],
    *,
    task_spec: dict[str, Any],
) -> dict[str, Any]:
    tid = str(entry.get("template_id") or "").strip() or resolve_template_id(task_spec)
    name = str(entry.get("name") or f"zoo_{tid}")
    if name == "simple_mlp":
        name = f"zoo_{tid}"
    return {
        "name": name,
        "type": "zoo",
        "template_id": tid,
        "use_catalog_default": True,
        "mutations": [],
    }


def normalize_baselines(
    baselines: list[dict[str, Any]] | None,
    *,
    input_dim: int,
    output_dim: int = 1,
    project_id: str | None = None,
    task_spec: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    del input_dim, output_dim
    ts = task_spec or {}
    manifest = manifest or {}
    if project_id and not ts:
        ts = _load_task_spec_safe(project_id) or {}
    if project_id and not manifest:
        manifest = load_manifest(project_id) or {}
    if project_id:
        manifest = merge_baseline_strategy_into_manifest(manifest, project_id, ts)

    valid: list[dict[str, Any]] = []
    if isinstance(baselines, list):
        for item in baselines:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "nn" and item.get("dsl"):
                valid.append(_migrate_legacy_nn_entry(item, task_spec=ts))
            elif is_executable_baseline(item):
                valid.append(dict(item))

    if not valid and project_id:
        valid = build_baseline_entries(project_id, ts, manifest)
    elif not valid:
        valid = build_baseline_entries("", ts, manifest)

    return valid


def write_baselines(project_id: str, baselines: list[dict[str, Any]], *, version: int = 1) -> Path:
    path = baselines_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"version": version, "project_id": project_id, "baselines": baselines}
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def ensure_baselines_for_project(project_id: str) -> list[dict[str, Any]]:
    from xagent.m1_task.task_spec import load_task_spec
    from xagent.shared.nn_output import infer_nn_output_dim

    manifest = load_manifest(project_id)
    if not manifest:
        raise FileNotFoundError(f"manifest missing for {project_id}")
    task_spec = load_task_spec(project_id) or {}
    manifest = merge_baseline_strategy_into_manifest(manifest, project_id, task_spec)
    output_dim = infer_nn_output_dim(task_spec, project_id)
    dim = _manifest_input_dim(manifest)

    existing = load_baselines_list(project_id)
    fixed = normalize_baselines(
        existing or None,
        input_dim=dim,
        output_dim=output_dim,
        project_id=project_id,
        task_spec=task_spec,
        manifest=manifest,
    )
    if not existing:
        write_baselines(project_id, fixed)
        return fixed
    if json.dumps(fixed, sort_keys=True) != json.dumps(existing, sort_keys=True):
        write_baselines(project_id, fixed)
    return fixed


def ensure_baselines_normalized(project_id: str) -> tuple[list[dict[str, Any]], bool]:
    raw = load_baselines_list(project_id)
    manifest = load_manifest(project_id) or {}
    from xagent.m1_task.task_spec import load_task_spec
    from xagent.shared.nn_output import infer_nn_output_dim

    task_spec = load_task_spec(project_id) or {}
    manifest = merge_baseline_strategy_into_manifest(manifest, project_id, task_spec)
    dim = _manifest_input_dim(manifest)
    output_dim = infer_nn_output_dim(task_spec, project_id)
    fixed = normalize_baselines(
        raw or None,
        input_dim=dim,
        output_dim=output_dim,
        project_id=project_id,
        task_spec=task_spec,
        manifest=manifest,
    )
    changed = json.dumps(raw, sort_keys=True) != json.dumps(fixed, sort_keys=True)
    if changed:
        write_baselines(project_id, fixed)
    return fixed, changed


def default_baselines(
    input_dim: int,
    nn_dsl: dict[str, Any] | None = None,
    *,
    output_dim: int = 1,
    project_id: str | None = None,
    task_spec: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Backward-compatible name; returns zoo + optional ml entries."""
    del input_dim, nn_dsl, output_dim
    ts = task_spec or {}
    manifest: dict[str, Any] = {"baseline_strategy": default_baseline_strategy(project_id or "", ts)}
    if project_id:
        m = load_manifest(project_id)
        if m:
            manifest = merge_baseline_strategy_into_manifest(m, project_id, ts)
    return build_baseline_entries(project_id or "", ts, manifest)

# AI Generated End
