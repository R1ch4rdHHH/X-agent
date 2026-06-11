# AI Generated Start
"""Resolve baseline experiment rows for search parent linking."""

from __future__ import annotations

from typing import Any

import pandas as pd

from xagent.m2_meta.baselines import load_baselines_list
from xagent.shared.stores import ExperimentStore


def _parse_params(raw: Any) -> dict[str, Any]:
    import json

    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    return {}


def find_baseline_experiment_id(
    project_id: str,
    *,
    prefer_zoo: bool = True,
) -> str | None:
    """
    Primary baseline NN (zoo) experiment for search parent.
    Falls back to any succeeded baseline, then best terminal baseline.
    """
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return None
    names = load_baselines_list(project_id)
    zoo_names = {str(b.get("name")) for b in names if b.get("type") == "zoo"}
    nn_legacy = {str(b.get("name")) for b in names if b.get("type") in ("zoo", "nn")}
    candidates: list[tuple[int, str]] = []
    for _, row in df.iterrows():
        params = _parse_params(row.get("params_json"))
        if not params.get("is_baseline"):
            continue
        bname = str(params.get("baseline_name") or "")
        if bname not in nn_legacy and not params.get("template_id"):
            continue
        st = str(row.get("status") or "")
        rank = {"succeeded": 100, "running": 50, "queued": 40, "failed_error": 10}.get(st, 5)
        if prefer_zoo and bname in zoo_names:
            rank += 200
        elif params.get("template_id"):
            rank += 150
        eid = str(row.get("experiment_id") or "")
        if eid:
            candidates.append((rank, eid))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (-x[0], x[1]))
    return candidates[0][1]


def baseline_experiments_exist(project_id: str) -> bool:
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return False
    for _, row in df.iterrows():
        if _parse_params(row.get("params_json")).get("is_baseline"):
            return True
    return False

# AI Generated End
