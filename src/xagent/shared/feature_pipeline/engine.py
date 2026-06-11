# AI Generated Start
"""Fit/transform tabular feature_pipeline (encode, binning, interaction, scale)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from xagent.shared.feature_pipeline.schema import normalize_feature_pipeline


@dataclass
class FeaturePipelineState:
    feature_names: list[str] = field(default_factory=list)
    categorical: dict[str, dict[str, Any]] = field(default_factory=dict)
    binning: dict[str, dict[str, Any]] = field(default_factory=dict)
    interaction_pairs: list[tuple[str, str]] = field(default_factory=list)
    scale_method: str = "standard"
    scaler: StandardScaler | None = None
    max_output_dim: int = 512
    column_order: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "feature_names": self.feature_names,
            "categorical": self.categorical,
            "binning": self.binning,
            "interaction_pairs": [list(p) for p in self.interaction_pairs],
            "scale_method": self.scale_method,
            "scaler_mean": self.scaler.mean_.tolist() if self.scaler is not None else None,
            "scaler_scale": self.scaler.scale_.tolist() if self.scaler is not None else None,
            "max_output_dim": self.max_output_dim,
            "column_order": self.column_order,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FeaturePipelineState:
        st = cls(
            feature_names=list(d.get("feature_names") or []),
            categorical=dict(d.get("categorical") or {}),
            binning=dict(d.get("binning") or {}),
            interaction_pairs=[tuple(p) for p in (d.get("interaction_pairs") or [])],
            scale_method=str(d.get("scale_method") or "standard"),
            max_output_dim=int(d.get("max_output_dim") or 512),
            column_order=list(d.get("column_order") or []),
        )
        if d.get("scaler_mean") is not None and d.get("scaler_scale") is not None:
            sc = StandardScaler()
            sc.mean_ = np.asarray(d["scaler_mean"], dtype=np.float64)
            sc.scale_ = np.asarray(d["scaler_scale"], dtype=np.float64)
            sc.n_features_in_ = len(sc.mean_)
            st.scaler = sc
        return st


def _select_input_columns(
    df: pd.DataFrame,
    spec: dict[str, Any],
    pipeline_spec: dict[str, Any],
) -> list[str]:
    target = (spec.get("data") or {}).get("target_column", "target")
    forbidden = set((spec.get("constraints") or {}).get("forbidden_features") or [])
    whitelist = (spec.get("data") or {}).get("feature_columns")
    if whitelist:
        cols = [c for c in whitelist if c in df.columns and c != target and c not in forbidden]
    else:
        inp = pipeline_spec.get("input_columns")
        if inp:
            cols = [c for c in inp if c in df.columns and c != target and c not in forbidden]
        else:
            cols = [c for c in df.columns if c != target and c not in forbidden]
    return cols


def _categorical_columns(df: pd.DataFrame, cols: list[str]) -> list[str]:
    out: list[str] = []
    for c in cols:
        if c not in df.columns:
            continue
        if not pd.api.types.is_numeric_dtype(df[c]):
            out.append(c)
    return sorted(set(out))


def _numeric_columns(df: pd.DataFrame, cols: list[str], cat_cols: set[str]) -> list[str]:
    return [c for c in cols if c in df.columns and c not in cat_cols and pd.api.types.is_numeric_dtype(df[c])]


def _top_categories(series: pd.Series, k: int) -> list[Any]:
    vc = series.value_counts(dropna=True)
    return list(vc.index[:k])


def _encode_column(series: pd.Series, meta: dict[str, Any]) -> pd.DataFrame:
    method = meta.get("method", "one_hot")
    cats = meta.get("categories") or []
    other = meta.get("other_label", "__other__")
    s = series.fillna("__nan__").astype(str)
    mapped = s.where(s.isin([str(c) for c in cats]), other=str(other))
    if method == "ordinal":
        mapping = {str(c): i for i, c in enumerate(cats)}
        mapping[str(other)] = len(cats)
        mapping["__nan__"] = len(cats)
        return pd.DataFrame({meta["column"]: mapped.map(lambda x: mapping.get(x, len(cats))).astype(np.float32)})
    frames = []
    for c in cats:
        col_name = f"{meta['column']}__{c}"
        frames.append(pd.DataFrame({col_name: (mapped == str(c)).astype(np.float32)}))
    frames.append(pd.DataFrame({f"{meta['column']}__{other}": (mapped == str(other)).astype(np.float32)}))
    return pd.concat(frames, axis=1)


def _apply_binning(series: pd.Series, meta: dict[str, Any]) -> pd.Series:
    col = meta["column"]
    edges = meta.get("edges")
    if edges is not None:
        bins = np.asarray(edges, dtype=np.float64)
        return pd.cut(series.astype(float), bins=bins, labels=False, include_lowest=True).astype(float)
    n_bins = int(meta.get("n_bins", 5))
    strategy = meta.get("strategy", "quantile")
    train_vals = meta.get("train_values")
    if strategy == "uniform":
        lo, hi = float(np.nanmin(train_vals)), float(np.nanmax(train_vals))
        bins = np.linspace(lo, hi, n_bins + 1)
    else:
        qs = np.linspace(0, 1, n_bins + 1)
        bins = np.unique(np.quantile(train_vals, qs))
        if len(bins) < 2:
            bins = np.array([lo := float(np.nanmin(train_vals)), hi := float(np.nanmax(train_vals)) + 1e-6])
    return pd.cut(series.astype(float), bins=bins, labels=False, include_lowest=True).astype(float).rename(col)


def _auto_interaction_pairs(df: pd.DataFrame, num_cols: list[str], max_pairs: int) -> list[tuple[str, str]]:
    if len(num_cols) < 2:
        return []
    scores: list[tuple[float, tuple[str, str]]] = []
    for i, a in enumerate(num_cols):
        va = df[a].astype(float).fillna(0).values
        var_a = float(np.var(va))
        for b in num_cols[i + 1 :]:
            vb = df[b].astype(float).fillna(0).values
            scores.append((var_a * float(np.var(vb)), (a, b)))
    scores.sort(reverse=True, key=lambda x: x[0])
    return [p for _, p in scores[:max_pairs]]


def _truncate_features(X: np.ndarray, names: list[str], max_dim: int) -> tuple[np.ndarray, list[str]]:
    if X.shape[1] <= max_dim:
        return X, names
    var = np.var(X, axis=0)
    keep = np.argsort(var)[::-1][:max_dim]
    return X[:, keep], [names[i] for i in keep]


def fit_feature_pipeline(
    df: pd.DataFrame,
    spec: dict[str, Any],
    *,
    diagnostic: dict[str, Any] | None = None,
) -> FeaturePipelineState:
    pipeline_spec = normalize_feature_pipeline(spec.get("feature_pipeline"), diagnostic=diagnostic)
    cols = _select_input_columns(df, spec, pipeline_spec)
    work = df[cols].copy()
    cat_cols = set(_categorical_columns(work, cols))
    num_cols = _numeric_columns(work, cols, cat_cols)

    state = FeaturePipelineState(
        max_output_dim=int(pipeline_spec.get("max_output_dim") or 512),
        column_order=cols,
    )

    for step in pipeline_spec.get("steps") or []:
        op = step.get("op")
        if op == "encode_categorical":
            use_cols = step.get("columns")
            if use_cols == "auto" or not use_cols:
                enc_cols = list(cat_cols)
            else:
                enc_cols = [c for c in use_cols if c in work.columns]
            if not enc_cols:
                continue
            k = int(step.get("max_categories", 32))
            for c in enc_cols:
                cats = _top_categories(work[c], k)
                state.categorical[c] = {
                    "column": c,
                    "method": step.get("method", "one_hot"),
                    "categories": cats,
                    "other_label": "__other__",
                }
        elif op == "binning":
            use_cols = step.get("columns") or []
            for c in use_cols:
                if c not in work.columns or c in cat_cols:
                    continue
                meta: dict[str, Any] = {
                    "column": c,
                    "strategy": step.get("strategy", "quantile"),
                    "n_bins": int(step.get("n_bins", 5)),
                    "train_values": work[c].astype(float).dropna().values,
                }
                if step.get("edges") and isinstance(step["edges"], dict):
                    meta["edges"] = step["edges"].get(c)
                state.binning[c] = meta
        elif op == "interaction":
            pairs = step.get("pairs")
            if pairs:
                state.interaction_pairs = [tuple(p) for p in pairs if len(p) == 2]
            else:
                max_pairs = int(step.get("max_pairs", 10))
                state.interaction_pairs = _auto_interaction_pairs(work, num_cols, max_pairs)
        elif op == "scale":
            state.scale_method = str(step.get("method", "standard"))

    return state


def transform_with_state(df: pd.DataFrame, spec: dict[str, Any], state: FeaturePipelineState) -> tuple[np.ndarray, list[str]]:
    cols = state.column_order or _select_input_columns(df, spec, spec.get("feature_pipeline") or {})
    work = df[cols].copy().fillna(0)
    cat_cols = set(state.categorical)
    parts: list[pd.DataFrame] = []

    for c in cols:
        if c in cat_cols:
            continue
        if c in state.binning:
            continue
        if pd.api.types.is_numeric_dtype(work[c]):
            parts.append(work[[c]].astype(np.float32))

    for c, meta in state.categorical.items():
        if c in work.columns:
            parts.append(_encode_column(work[c], meta))

    for c, meta in state.binning.items():
        if c in work.columns:
            binned = _apply_binning(work[c], meta)
            parts.append(binned.to_frame())

    base = pd.concat(parts, axis=1) if parts else pd.DataFrame(index=work.index)
    for a, b in state.interaction_pairs:
        if a in work.columns and b in work.columns:
            name = f"{a}_x_{b}"
            base[name] = work[a].astype(float) * work[b].astype(float)

    if state.scale_method != "none" and not base.empty:
        if state.scaler is None:
            sc = StandardScaler()
            arr = sc.fit_transform(base.values.astype(np.float32))
            state.scaler = sc
        else:
            arr = state.scaler.transform(base.values.astype(np.float32))
    else:
        arr = base.values.astype(np.float32)

    names = list(base.columns)
    arr, names = _truncate_features(arr, names, state.max_output_dim)
    state.feature_names = names
    return arr.astype(np.float32), names


def fit_transform_features(
    df: pd.DataFrame,
    spec: dict[str, Any],
    *,
    diagnostic: dict[str, Any] | None = None,
) -> tuple[np.ndarray, FeaturePipelineState, list[str]]:
    state = fit_feature_pipeline(df, spec, diagnostic=diagnostic)
    X, names = transform_with_state(df, spec, state)
    return X, state, names


def probe_feature_output_dim(
    data_path: str | Path,
    spec: dict[str, Any],
    *,
    diagnostic: dict[str, Any] | None = None,
) -> int:
    path = Path(data_path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)
    X, _, _ = fit_transform_features(df, spec, diagnostic=diagnostic)
    return int(X.shape[1]) if X.size else 1


def save_pipeline_state(path: str | Path, state: FeaturePipelineState) -> None:
    Path(path).write_text(json.dumps(state.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")


def load_pipeline_state(path: str | Path) -> FeaturePipelineState:
    return FeaturePipelineState.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
# AI Generated End
