# AI Generated Start
"""M10 ExperimentStore — Parquet per day partition."""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

import pandas as pd

_PARQUET_LOCK = threading.RLock()

from xagent.shared.config import get_data_lake_path, load_config
from xagent.shared.json_util import sanitize_for_json

TERMINAL = frozenset({"succeeded", "failed_oom", "failed_error"})
FAILED = frozenset({"failed_oom", "failed_error"})

COLS = [
    "experiment_id",
    "runner_type",
    "project_id",
    "created_at",
    "directive_id",
    "round_id",
    "parent_experiment_id",
    "dsl_yaml",
    "metrics_json",
    "status",
    "params_json",
    "error_log",
    "execution_time_sec",
    "gpu_peak_memory_mb",
    "primary_score",
    "task_spec_version",
    "dsl_embedding",
]


def _sync_lineage_from_params(row: dict[str, Any]) -> None:
    params: dict[str, Any] = {}
    raw = row.get("params_json")
    if isinstance(raw, str) and raw:
        try:
            params = json.loads(raw)
        except json.JSONDecodeError:
            params = {}
    elif isinstance(raw, dict):
        params = raw
    if row.get("round_id") is None and params.get("round_id") is not None:
        row["round_id"] = params.get("round_id")
    if row.get("parent_experiment_id") is None and params.get("parent_experiment_id") is not None:
        row["parent_experiment_id"] = params.get("parent_experiment_id")


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


def _part_date(ts: pd.Timestamp) -> str:
    t = ts.tz_localize("UTC") if ts.tzinfo is None else ts
    return t.strftime("%Y-%m-%d")


def _norm_row(project_id: str, exp: dict[str, Any]) -> dict[str, Any]:
    row = dict(exp)
    row.setdefault("experiment_id", str(uuid.uuid4()))
    row["project_id"] = project_id
    row.setdefault("runner_type", "nn")
    row.setdefault("status", "queued")
    ts = row.get("created_at")
    row["created_at"] = _now() if ts is None else pd.Timestamp(ts)
    if row["created_at"].tzinfo is None:
        row["created_at"] = row["created_at"].tz_localize("UTC")
    for c in COLS:
        row.setdefault(c, None)
    for jf in ("metrics_json", "params_json"):
        if row.get(jf) is not None and not isinstance(row[jf], str):
            row[jf] = json.dumps(row[jf], ensure_ascii=False)
    if row.get("primary_score") is None and row.get("metrics_json"):
        try:
            m = json.loads(row["metrics_json"])
            if isinstance(m, dict) and "primary_score" in m:
                row["primary_score"] = float(m["primary_score"])
        except (json.JSONDecodeError, TypeError, ValueError):
            pass
    _sync_lineage_from_params(row)
    return {c: row[c] for c in COLS}


def _ensure_cols(df: pd.DataFrame) -> pd.DataFrame:
    for c in COLS:
        if c not in df.columns:
            df[c] = None
    return df[COLS]


class ExperimentStore:
    def __init__(self, base_path: str | Path | None = None) -> None:
        if base_path is None:
            base_path = get_data_lake_path(load_config())
        self.base_path = Path(base_path)

    def _exp_root(self, project_id: str) -> Path:
        return self.base_path / "projects" / project_id / "experiments"

    def _part_file(self, project_id: str, date_str: str) -> Path:
        return self._exp_root(project_id) / f"partition_date={date_str}" / "experiments.parquet"

    def append_experiment(self, project_id: str, experiment: dict[str, Any]) -> str:
        with _PARQUET_LOCK:
            row = _norm_row(project_id, experiment)
            date_str = _part_date(row["created_at"])
            path = self._part_file(project_id, date_str)
            path.parent.mkdir(parents=True, exist_ok=True)
            new_df = pd.DataFrame([row])
            if path.exists() and path.stat().st_size > 0:
                try:
                    old = pd.read_parquet(path)
                except Exception:
                    old = pd.DataFrame(columns=COLS)
                out = pd.concat([old, new_df], ignore_index=True)
            else:
                out = new_df
            out.to_parquet(path, index=False)
            return str(row["experiment_id"])

    def get_experiments(self, project_id: str) -> pd.DataFrame:
        root = self._exp_root(project_id)
        if not root.exists():
            return pd.DataFrame(columns=COLS)
        files = list(root.glob("partition_date=*/experiments.parquet"))
        if not files:
            return pd.DataFrame(columns=COLS)
        parts: list[pd.DataFrame] = []
        for f in sorted(files):
            if f.stat().st_size == 0:
                continue
            try:
                parts.append(pd.read_parquet(f))
            except Exception:
                continue
        if not parts:
            return pd.DataFrame(columns=COLS)
        df = pd.concat(parts, ignore_index=True)
        return _ensure_cols(df)

    def get_latest_experiments(self, project_id: str, n: int = 10) -> pd.DataFrame:
        df = self.get_experiments(project_id)
        if df.empty:
            return df
        return df.sort_values("created_at", ascending=False).head(n)

    def get_best_experiment(
        self, project_id: str, metric_col: str = "primary_score"
    ) -> dict[str, Any] | None:
        df = self.get_experiments(project_id)
        ok = df[df["status"] == "succeeded"]
        if ok.empty or metric_col not in ok.columns:
            return None
        # AI Generated Start — primary_score may be object/string in legacy parquet
        scores = pd.to_numeric(ok[metric_col], errors="coerce")
        ok = ok.assign(**{metric_col: scores}).dropna(subset=[metric_col])
        if ok.empty:
            return None
        return sanitize_for_json(ok.loc[ok[metric_col].idxmax()].to_dict())
        # AI Generated End

    def update_experiment_status(
        self, project_id: str, experiment_id: str, **fields: Any
    ) -> None:
        with _PARQUET_LOCK:
            df = self.get_experiments(project_id)
            if df.empty or not (df["experiment_id"] == experiment_id).any():
                raise KeyError(experiment_id)
            row = df.loc[df["experiment_id"] == experiment_id].iloc[0]
            date_str = _part_date(pd.Timestamp(row["created_at"]))
            path = self._part_file(project_id, date_str)
            part_df = pd.read_parquet(path)
            mask = part_df["experiment_id"] == experiment_id
            for k, v in fields.items():
                if k not in COLS:
                    continue
                if k in ("metrics_json", "params_json") and v is not None and not isinstance(v, str):
                    v = json.dumps(v, ensure_ascii=False)
                part_df.loc[mask, k] = v
            part_df.to_parquet(path, index=False)

    def rebuild_m6a_state(self, project_id: str, budget_total: int = 50) -> dict[str, Any]:
        df = self.get_experiments(project_id)
        if df.empty:
            return {
                "experiments": [],
                "best_experiment_id": None,
                "performance_trend": None,
                "budget_used": 0,
                "budget_total": budget_total,
                "failed_experiments": {},
            }
        term = df[df["status"].isin(TERMINAL)]
        failed = {
            str(s): int((df["status"] == s).sum())
            for s in FAILED
            if (df["status"] == s).any()
        }
        ok = df[df["status"] == "succeeded"].sort_values("created_at", ascending=False)
        trend = None
        if not ok.empty and "primary_score" in ok.columns:
            recent = pd.to_numeric(ok.head(10)["primary_score"], errors="coerce").dropna()
            if len(recent):
                trend = float(recent.mean())
        best = self.get_best_experiment(project_id)
        snap_cols = [c for c in COLS if c != "dsl_embedding"]
        records = df.sort_values("created_at", ascending=False).head(50)[snap_cols].to_dict("records")
        return sanitize_for_json(
            {
                "experiments": records,
                "best_experiment_id": best.get("experiment_id") if best else None,
                "performance_trend": trend,
                "budget_used": int(len(term)),
                "budget_total": budget_total,
                "failed_experiments": failed,
            }
        )
# AI Generated End
