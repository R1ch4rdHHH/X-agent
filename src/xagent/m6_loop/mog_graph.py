# AI Generated Start
"""MOG-style experiment lineage graph from M10 + search rounds."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from xagent.m6_loop.search_rounds import list_rounds
from xagent.shared.json_util import sanitize_for_json
from xagent.shared.stores import ExperimentStore


def _params(row: dict) -> dict[str, Any]:
    raw = row.get("params_json")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    return {}


def build_experiment_graph(project_id: str, experiments_df: pd.DataFrame | None = None) -> dict[str, Any]:
    df = experiments_df if experiments_df is not None else ExperimentStore().get_experiments(project_id)
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    if not df.empty:
        for _, row in df.iterrows():
            r = row.to_dict()
            p = _params(r)
            eid = str(r.get("experiment_id", ""))
            nodes.append(
                {
                    "id": eid,
                    "label": eid[:8],
                    "round_id": r.get("round_id") or p.get("round_id"),
                    "status": r.get("status"),
                    "primary_score": r.get("primary_score"),
                    "runner_type": r.get("runner_type"),
                }
            )
            parent = r.get("parent_experiment_id") or p.get("parent_experiment_id")
            if parent and str(parent) != eid:
                edges.append({"from": str(parent), "to": eid, "kind": "mutation"})
    rounds = list_rounds(project_id, tail=100)
    for rnd in rounds:
        rid = f"round_{rnd.get('round_id')}"
        nodes.append(
            {
                "id": rid,
                "label": f"R{rnd.get('round_id')}",
                "kind": "round",
                "proposal_brief": rnd.get("proposal_brief"),
            }
        )
        for eid in rnd.get("experiment_ids") or []:
            edges.append({"from": rid, "to": str(eid), "kind": "round_member"})
    return {"nodes": nodes, "edges": edges, "rounds": rounds}
# AI Generated End
