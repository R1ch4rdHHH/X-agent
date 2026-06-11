# AI Generated Start
"""Probe dataset contract / shards for uplift evaluation requirements."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_project_contract(project_id: str) -> dict[str, Any]:
    from xagent.shared.paths import project_dir

    path = project_dir(project_id) / "dataset" / "contract.yaml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def probe_treatment_available(project_id: str, *, treatment_column: str = "treatment") -> dict[str, Any]:
    """
    Check whether treatment can be loaded for uplift metrics.
    Returns {ok, reason, kind, treatment_keys_found}.
    """
    contract = load_project_contract(project_id)
    kind = str(contract.get("kind") or "")
    root = Path(str(contract.get("root_path") or ""))
    found_keys: list[str] = []

    if kind == "pt_shards_mmoe" and root.is_dir():
        import torch

        for split in ("train", "val", "test"):
            sp = root / split
            if not sp.is_dir():
                continue
            for pt in sorted(sp.rglob("*.pt"))[:3]:
                try:
                    data = torch.load(pt, weights_only=True, map_location="cpu")
                except Exception:
                    continue
                if isinstance(data, dict):
                    for k in ("treatment", "t", "arm", "action", treatment_column):
                        if k in data:
                            found_keys.append(k)
                if found_keys:
                    return {
                        "ok": True,
                        "reason": f"found treatment-like keys in shard: {sorted(set(found_keys))}",
                        "kind": kind,
                        "treatment_keys_found": sorted(set(found_keys)),
                    }
        return {
            "ok": False,
            "reason": "pt shards missing treatment/t/arm/action columns — Qini/uplift 无法计算",
            "kind": kind,
            "treatment_keys_found": [],
        }

    schema = contract.get("schema") or {}
    if schema.get("treatment_column") or schema.get("treatment"):
        return {"ok": True, "reason": "contract.schema declares treatment", "kind": kind, "treatment_keys_found": ["schema"]}

    return {
        "ok": False,
        "reason": f"contract kind={kind or 'unknown'} 未声明 treatment，且未在 shard 中探测到",
        "kind": kind,
        "treatment_keys_found": [],
    }
# AI Generated End
