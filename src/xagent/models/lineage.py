# AI Generated Start
"""Experiment bundle lineage (Model Zoo v2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.models.model_config import DeviationRecord, ModelConfig


def read_lineage(bundle_dir: str | Path) -> dict[str, Any]:
    meta_path = Path(bundle_dir) / "metadata.json"
    if not meta_path.exists():
        return {}
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return dict(meta.get("lineage") or meta)


def write_lineage(bundle_dir: str | Path, patch: dict[str, Any]) -> dict[str, Any]:
    root = Path(bundle_dir)
    meta_path = root / "metadata.json"
    meta: dict[str, Any] = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            meta = {}
    lineage = {**(meta.get("lineage") or {}), **patch}
    meta["lineage"] = lineage
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "lineage.json").write_text(json.dumps(lineage, ensure_ascii=False, indent=2), encoding="utf-8")
    return lineage


def record_materialize(
    bundle_dir: str | Path,
    model_config: ModelConfig,
    *,
    channel: str,
    directive_id: int | None = None,
    parent_experiment_id: str | None = None,
) -> None:
    write_lineage(
        bundle_dir,
        {
            "template_id": model_config.template_id,
            "model_config_snapshot": model_config.to_dict(),
            "channel": channel,
            "use_starter": model_config.use_starter,
            "directive_id": directive_id,
            "parent_experiment_id": parent_experiment_id,
            "deviation": model_config.deviation.model_dump(mode="python"),
        },
    )


def record_deviation(
    bundle_dir: str | Path,
    deviation: DeviationRecord | dict[str, Any],
    *,
    metrics_summary: dict[str, Any] | None = None,
) -> None:
    patch: dict[str, Any] = {
        "deviation": deviation.model_dump(mode="python") if hasattr(deviation, "model_dump") else dict(deviation),
    }
    if metrics_summary:
        patch["metrics_summary"] = metrics_summary
    write_lineage(bundle_dir, patch)
# AI Generated End
