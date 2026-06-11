# AI Generated Start
"""Unified build_dataloader entry for training and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TYPE_CHECKING

from xagent.dataset.contract import ensure_contract, load_contract

if TYPE_CHECKING:
    from torch.utils.data import DataLoader
from xagent.dataset.paths import contract_path
from xagent.dataset.plugins.custom import build_custom_dataloader
from xagent.dataset.plugins.mmoe_pt import build_mmoe_dataloader
from xagent.dataset.plugins.tabular_csv import build_tabular_dataloader
from xagent.m1_task.task_spec import load_task_spec


def uses_dataset_contract(project_id: str) -> bool:
    cp = contract_path(project_id)
    if not cp.exists():
        return False
    contract = load_contract(project_id) or {}
    kind = str(contract.get("kind") or "")
    return kind not in ("", "tabular_csv") or bool(contract.get("schema", {}).get("data_modality") == "sharded_tensor")


def contract_kind(project_id: str) -> str:
    contract = load_contract(project_id) or ensure_contract(project_id)
    return str(contract.get("kind") or "tabular_csv")


def build_dataloader(
    project_id: str,
    split: str = "train",
    *,
    task_spec: dict[str, Any] | None = None,
):
    contract = load_contract(project_id) or ensure_contract(project_id)
    kind = str(contract.get("kind") or "tabular_csv")
    plugin = str((contract.get("loader") or {}).get("plugin") or "")
    if kind == "custom" or plugin.startswith("generated."):
        return build_custom_dataloader(project_id, contract, split)
    if kind == "pt_shards_mmoe" or plugin == "builtin.mmoe_pt":
        return build_mmoe_dataloader(contract, split)
    spec = task_spec or load_task_spec(project_id) or {}
    return build_tabular_dataloader(contract, split, task_spec=spec)


def build_train_val(
    project_id: str,
    *,
    task_spec: dict[str, Any] | None = None,
):
    train_loader = build_dataloader(project_id, "train", task_spec=task_spec)
    val_loader = None
    contract = load_contract(project_id) or {}
    splits = contract.get("splits") if isinstance(contract.get("splits"), dict) else {}
    if splits.get("val"):
        try:
            val_loader = build_dataloader(project_id, "val", task_spec=task_spec)
        except Exception:
            val_loader = None
    return train_loader, val_loader


def resolve_data_path_for_executor(project_id: str) -> Path:
    """Path passed to M8 --data_path (contract root or uploads file)."""
    contract = load_contract(project_id)
    if contract and contract.get("root_path"):
        return Path(str(contract["root_path"])).resolve()
    from xagent.shared.paths import project_dir

    uploads = project_dir(project_id) / "uploads"
    files = sorted(uploads.glob("*")) if uploads.exists() else []
    if not files:
        raise FileNotFoundError(f"no dataset for {project_id}")
    return files[0]

# AI Generated End
