# AI Generated Start
"""Agent Loop persistent state: stagnation, best score, last reflect."""

from __future__ import annotations

import json
from typing import Any

from xagent.shared.paths import project_dir


def _path(project_id: str):
    return project_dir(project_id) / "agent_loop_state.json"


def load_loop_state(project_id: str) -> dict[str, Any]:
    path = _path(project_id)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_loop_state(project_id: str, state: dict[str, Any]) -> None:
    path = _path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def record_round_outcome(
    project_id: str,
    *,
    best_score_in_round: float | None,
    round_id: int,
    budget_used: int,
) -> dict[str, Any]:
    state = load_loop_state(project_id)
    prev_best = state.get("best_score_overall")
    stagnation = int(state.get("stagnation_rounds") or 0)
    if (
        best_score_in_round is not None
        and prev_best is not None
        and float(best_score_in_round) <= float(prev_best)
    ):
        stagnation += 1
    elif best_score_in_round is not None:
        stagnation = 0
        if prev_best is None or float(best_score_in_round) > float(prev_best):
            state["best_score_overall"] = float(best_score_in_round)
    state["stagnation_rounds"] = stagnation
    state["last_round_id"] = round_id
    state["last_reflect_budget_used"] = budget_used
    save_loop_state(project_id, state)
    return state


def get_stagnation_rounds(project_id: str) -> int:
    return int(load_loop_state(project_id).get("stagnation_rounds") or 0)
# AI Generated End
