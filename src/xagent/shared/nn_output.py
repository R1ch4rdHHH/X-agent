# AI Generated Start
"""Infer NN output dimension from task_spec and project data."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from xagent.shared.paths import project_dir


def infer_nn_output_dim(task_spec: dict[str, Any], project_id: str | None = None) -> int:
    """
    binary/regression → 1; multiclass → nunique(target) from uploads/raw.csv when possible.
    """
    tt = str(task_spec.get("task_type") or "binary_classification")
    if tt in ("binary_classification", "regression"):
        return 1
    if tt not in ("multiclass", "multiclass_classification"):
        return 1
    n = _multiclass_count_from_data(task_spec, project_id)
    return max(int(n), 2) if n else 3


def _multiclass_count_from_data(task_spec: dict[str, Any], project_id: str | None) -> int | None:
    if not project_id:
        return None
    root = project_dir(project_id) / "uploads"
    paths = list(root.glob("raw.*"))
    if not paths:
        return None
    target = (task_spec.get("data") or {}).get("target_column") or "target"
    try:
        path = paths[0]
        if path.suffix.lower() in (".xlsx", ".xls"):
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path)
        if target not in df.columns:
            return None
        return int(df[target].nunique(dropna=True))
    except Exception:
        return None
# AI Generated End
