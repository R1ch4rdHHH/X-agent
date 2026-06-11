# AI Generated Start
"""M1b: data diagnostic probe (pandas only)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from xagent.shared.paths import project_dir

_TARGET_PATTERNS = re.compile(
    r"^(target|label|y|churn|is_churn|outcome|class)$|_(target|label)$",
    re.I,
)
_ID_PATTERNS = re.compile(r"id$|_id$|^id_|uuid|guid", re.I)
_TIME_PATTERNS = re.compile(r"date|time|timestamp|created|updated", re.I)


def _infer_target(df: pd.DataFrame) -> str | None:
    for col in df.columns:
        if _TARGET_PATTERNS.search(str(col)):
            return str(col)
    for col in df.columns:
        if df[col].dtype in ("bool", "int64", "float64"):
            nun = df[col].nunique(dropna=True)
            if 1 < nun <= 20:
                return str(col)
    return None


def _column_stats(df: pd.DataFrame) -> list[dict[str, Any]]:
    stats = []
    for col in df.columns:
        s = df[col]
        stats.append(
            {
                "name": str(col),
                "type": "numeric" if pd.api.types.is_numeric_dtype(s) else "categorical",
                "missing_pct": float(s.isna().mean()),
                "nunique": int(s.nunique(dropna=True)),
            }
        )
    return stats


def _leakage_risks(df: pd.DataFrame, target: str | None) -> list[dict[str, Any]]:
    risks: list[dict[str, Any]] = []
    y = df[target] if target and target in df.columns else None
    for col in df.columns:
        if col == target:
            continue
        reason = None
        severity = "low"
        if _ID_PATTERNS.search(str(col)):
            reason = "identifier_like"
            severity = "high"
        elif _TIME_PATTERNS.search(str(col)):
            reason = "datetime_like"
            severity = "medium"
        elif y is not None and pd.api.types.is_numeric_dtype(df[col]):
            try:
                corr = abs(float(df[col].corr(pd.to_numeric(y, errors="coerce"))))
                if corr > 0.9:
                    reason = "high_correlation_with_target"
                    severity = "high"
            except Exception:
                pass
        if reason:
            risks.append({"column": str(col), "reason": reason, "severity": severity})
    return risks


def run_probe(dataset_path: str | Path) -> dict[str, Any]:
    path = Path(dataset_path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)
    target = _infer_target(df)
    imbalance = None
    if target and target in df.columns:
        vc = df[target].value_counts(normalize=True, dropna=True)
        if len(vc):
            imbalance = float(vc.min())
    high_card = [str(c) for c in df.columns if df[c].nunique(dropna=True) > 0.5 * len(df)]
    return {
        "row_count": int(len(df)),
        "column_stats": _column_stats(df),
        "suggested_target": target,
        "target_imbalance_ratio": imbalance,
        "leakage_risks": _leakage_risks(df, target),
        "high_cardinality_cols": high_card,
    }


def run_data_probe(project_id: str, dataset_path: str | Path) -> dict[str, Any]:
    report = run_probe(dataset_path)
    out = project_dir(project_id) / "data_diagnostic.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def load_diagnostic(project_id: str) -> dict[str, Any] | None:
    path = project_dir(project_id) / "data_diagnostic.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def run_tensor_probe(project_id: str) -> dict[str, Any]:
    """Probe sharded tensor datasets from layout.json (P0)."""
    from xagent.dataset.profile.scan import load_layout

    layout = load_layout(project_id) or {}
    hints = layout.get("schema_hints") if isinstance(layout.get("schema_hints"), dict) else {}
    splits = layout.get("splits") if isinstance(layout.get("splits"), dict) else {}
    shard_total = int(layout.get("total_shards") or 0)
    report: dict[str, Any] = {
        "probe_type": "tensor_shards",
        "detected_kind": layout.get("detected_kind"),
        "row_count": None,
        "shard_count": shard_total,
        "splits": {k: v.get("shard_count") for k, v in splits.items() if isinstance(v, dict)},
        "suggested_target": "outcome",
        "column_stats": [],
        "leakage_risks": [],
        "high_cardinality_cols": [],
        "tensor_schema": hints,
        "input_dim_hint": hints.get("input_dim"),
    }
    out = project_dir(project_id) / "data_diagnostic.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report
# AI Generated End
