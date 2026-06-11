# AI Generated Start
"""Tabular CSV loader for contract-based training."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset


def _resolve_csv_path(contract: dict[str, Any]) -> Path:
    root = Path(str(contract.get("root_path") or ""))
    if root.is_file() and root.suffix.lower() == ".csv":
        return root
    if root.is_dir():
        files = sorted(root.glob("*.csv"))
        if files:
            return files[0]
    uploads = root.parent / "uploads" if root.name == "dataset" else None
    if uploads and uploads.is_dir():
        files = sorted(uploads.glob("*"))
        if files:
            return files[0]
    raise FileNotFoundError(f"no csv for contract root {root}")


def build_tabular_dataloader(
    contract: dict[str, Any],
    split: str,
    *,
    task_spec: dict[str, Any] | None = None,
) -> DataLoader:
    del split  # tabular uses holdout in train script; validation split via contract unused here
    path = _resolve_csv_path(contract)
    df = pd.read_csv(path)
    spec = task_spec or {}
    target = spec.get("data", {}).get("target_column", "target")
    forbidden = set(spec.get("constraints", {}).get("forbidden_features") or [])
    cols = [c for c in df.columns if c != target and c not in forbidden]
    X = df[cols].select_dtypes(include=["number"]).fillna(0).values.astype("float32")
    y = df[target].values
    if str(spec.get("task_type", "")).startswith("binary"):
        pos = spec.get("data", {}).get("positive_label", 1)
        y = (y == pos).astype("float32")
    else:
        y = y.astype("float32")
    args = (contract.get("loader") or {}).get("args") or {}
    bs = int(args.get("batch_size", 256)) or len(X)
    ds = TensorDataset(torch.tensor(X), torch.tensor(y.reshape(-1, 1)))
    return DataLoader(ds, batch_size=min(bs, len(ds)), shuffle=True)

# AI Generated End
