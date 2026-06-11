# AI Generated Start
"""L3: dataset contract load/save and defaults from layout."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from xagent.dataset.paths import contract_path
from xagent.dataset.profile.scan import load_layout


def load_contract(project_id: str) -> dict[str, Any] | None:
    cp = contract_path(project_id)
    if not cp.exists():
        return None
    return yaml.safe_load(cp.read_text(encoding="utf-8")) or {}


def write_contract(project_id: str, contract: dict[str, Any]) -> dict[str, Any]:
    cp = contract_path(project_id)
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(yaml.safe_dump(contract, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return contract


def default_contract_from_layout(project_id: str, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = layout or load_layout(project_id) or {}
    kind = str(layout.get("detected_kind") or "tabular_csv")
    root = str(layout.get("root_path") or "")
    hints = layout.get("schema_hints") if isinstance(layout.get("schema_hints"), dict) else {}
    if kind == "pt_shards_mmoe":
        return {
            "version": 1,
            "kind": "pt_shards_mmoe",
            "root_path": root,
            "splits": {
                "train": {"pattern": "train/*/*.pt"},
                "val": {"pattern": "val/*/*.pt"},
                "test": {"pattern": "test/*/*.pt"},
            },
            "loader": {
                "plugin": "builtin.mmoe_pt",
                "args": {"batch_size": 256, "num_workers": 0, "max_batches_per_epoch": 32},
            },
            "schema": {
                "input_dim": int(hints.get("input_dim") or 8),
                "label": "outcome",
                "feature_tensor": "states",
                "data_modality": "sharded_tensor",
            },
            "sidecars": {
                k: f"sidecars/{k}"
                for k in ("cat_feat_mappings.json", "state_names.txt", "build_results.json")
                if (Path(root) / k).exists()
            },
        }
    return {
        "version": 1,
        "kind": "tabular_csv",
        "root_path": root,
        "loader": {
            "plugin": "builtin.tabular_csv",
            "args": {"batch_size": 256},
        },
        "schema": {
            "input_dim": int(hints.get("input_dim") or 8),
            "data_modality": "tabular",
            "feature_columns": hints.get("feature_columns") or [],
        },
    }


def ensure_contract(project_id: str) -> dict[str, Any]:
    existing = load_contract(project_id)
    if existing:
        return existing
    contract = default_contract_from_layout(project_id)
    return write_contract(project_id, contract)

# AI Generated End
