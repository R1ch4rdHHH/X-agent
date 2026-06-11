# AI Generated Start
"""Rule-based dataset profile scanners (no LLM)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any


_DATE_DIR = re.compile(r"^\d{8}$")


def _suffix_counts(root: Path, max_files: int = 5000) -> dict[str, int]:
    counts: dict[str, int] = {}
    n = 0
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            ext = Path(name).suffix.lower() or "(none)"
            counts[ext] = counts.get(ext, 0) + 1
            n += 1
            if n >= max_files:
                return counts
    return counts


def _list_split_dirs(root: Path, split: str) -> list[str]:
    sp = root / split
    if not sp.is_dir():
        return []
    subs = [d.name for d in sp.iterdir() if d.is_dir()]
    dated = sorted([d for d in subs if _DATE_DIR.match(d)])
    if dated:
        return dated
    return subs


def _glob_pt_shards(root: Path, split: str) -> list[str]:
    sp = root / split
    if not sp.is_dir():
        return []
    out: list[str] = []
    for dirpath, _, filenames in os.walk(sp):
        for name in filenames:
            if name.endswith(".pt"):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


def _sample_pt_keys(path: str) -> dict[str, Any]:
    try:
        import torch
    except ImportError:
        return {"error": "torch not installed", "path": path}
    try:
        data = torch.load(path, weights_only=True, map_location="cpu")
    except Exception as exc:
        return {"error": str(exc), "path": path}
    if not isinstance(data, dict):
        return {"path": path, "type": type(data).__name__}
    sample: dict[str, Any] = {"path": path, "keys": list(data.keys())}
    tensors: dict[str, Any] = {}
    for k, v in data.items():
        if hasattr(v, "shape"):
            tensors[k] = {"shape": list(v.shape), "dtype": str(v.dtype)}
    sample["tensors"] = tensors
    if "states" in tensors:
        sample["num_features"] = int(tensors["states"]["shape"][-1])
    return sample


def _read_sidecars(root: Path) -> dict[str, Any]:
    sidecars: dict[str, Any] = {}
    for name in (
        "cat_feat_mappings.json",
        "state_names.txt",
        "build_results.json",
    ):
        p = root / name
        if not p.is_file():
            continue
        if name.endswith(".json"):
            try:
                sidecars[name] = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                sidecars[name] = {"_error": "invalid json"}
        else:
            lines = p.read_text(encoding="utf-8").strip().splitlines()
            sidecars[name] = {"line_count": len(lines), "preview": lines[:5]}
    return sidecars


def detect_kind(root: Path, suffix_counts: dict[str, int]) -> str:
    pt = suffix_counts.get(".pt", 0)
    csv = suffix_counts.get(".csv", 0)
    parquet = suffix_counts.get(".parquet", 0)
    if pt > 0:
        for split in ("train", "val", "test"):
            if (root / split).is_dir() and _glob_pt_shards(root, split):
                return "pt_shards_mmoe"
        return "custom"
    if csv == 1 and sum(suffix_counts.values()) <= 2:
        return "tabular_csv"
    if parquet > 0:
        return "tabular_parquet"
    if csv > 0:
        return "tabular_csv"
    return "custom"


def scan_pt_shards_mmoe(root: Path) -> dict[str, Any]:
    suffix_counts = _suffix_counts(root)
    splits: dict[str, Any] = {}
    total_shards = 0
    sample_batches: dict[str, Any] = {}
    for split in ("train", "val", "test"):
        shards = _glob_pt_shards(root, split)
        total_shards += len(shards)
        splits[split] = {
            "shard_count": len(shards),
            "date_dirs": _list_split_dirs(root, split),
            "sample_paths": shards[:2],
        }
        if shards:
            sample_batches[split] = _sample_pt_keys(shards[0])
    num_features = None
    for sb in sample_batches.values():
        if isinstance(sb, dict) and sb.get("num_features"):
            num_features = sb["num_features"]
            break
    return {
        "detected_kind": "pt_shards_mmoe",
        "root_path": str(root.resolve()),
        "suffix_counts": suffix_counts,
        "splits": splits,
        "total_shards": total_shards,
        "sample_batches": sample_batches,
        "sidecars": _read_sidecars(root),
        "schema_hints": {
            "input_dim": num_features,
            "label_keys": ["outcome", "y_pk"],
            "feature_keys": ["states", "cat_states"],
            "data_modality": "sharded_tensor",
        },
    }


def scan_tabular_csv(root: Path, csv_path: Path | None = None) -> dict[str, Any]:
    path = csv_path or root
    if path.is_dir():
        files = sorted(path.glob("*.csv"))
        path = files[0] if files else path
    profile: dict[str, Any] = {
        "detected_kind": "tabular_csv",
        "root_path": str(path.resolve()),
        "suffix_counts": _suffix_counts(path.parent if path.is_file() else path),
        "data_modality": "tabular",
    }
    try:
        import pandas as pd

        df = pd.read_csv(path, nrows=200)
        profile["columns"] = list(df.columns)
        profile["row_sample"] = int(len(df))
        numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        profile["schema_hints"] = {
            "input_dim": max(len(numeric) - 1, 1),
            "feature_columns": numeric,
            "data_modality": "tabular",
        }
    except Exception as exc:
        profile["read_error"] = str(exc)
    return profile


def scan_path(path: Path) -> dict[str, Any]:
    path = path.expanduser().resolve()
    if path.is_file():
        if path.suffix.lower() == ".csv":
            return scan_tabular_csv(path.parent, path)
        return {
            "detected_kind": "custom",
            "root_path": str(path),
            "suffix_counts": {path.suffix.lower(): 1},
            "data_modality": "unknown",
        }
    if not path.is_dir():
        raise FileNotFoundError(path)
    suffix_counts = _suffix_counts(path)
    kind = detect_kind(path, suffix_counts)
    if kind == "pt_shards_mmoe":
        return scan_pt_shards_mmoe(path)
    if kind == "tabular_csv":
        return scan_tabular_csv(path)
    return {
        "detected_kind": kind,
        "root_path": str(path),
        "suffix_counts": suffix_counts,
        "data_modality": "unknown",
    }

# AI Generated End
