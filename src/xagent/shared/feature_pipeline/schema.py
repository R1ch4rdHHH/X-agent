# AI Generated Start
"""Normalize declarative feature_pipeline in task_spec."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

_CANONICAL_OPS = ("encode_categorical", "binning", "interaction", "scale")
_DEFAULT_MAX_CATEGORIES = 32
_DEFAULT_MAX_OUTPUT_DIM = 512
_DEFAULT_MAX_PAIRS = 10


def default_feature_pipeline(*, has_categorical: bool = True) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    if has_categorical:
        steps.append(
            {
                "op": "encode_categorical",
                "columns": "auto",
                "method": "one_hot",
                "max_categories": _DEFAULT_MAX_CATEGORIES,
                "handle_unknown": "ignore",
            }
        )
    steps.append({"op": "scale", "columns": "auto", "method": "standard"})
    return {"version": 1, "input_columns": None, "max_output_dim": _DEFAULT_MAX_OUTPUT_DIM, "steps": steps}


def _sort_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    order = {op: i for i, op in enumerate(_CANONICAL_OPS)}
    return sorted(steps, key=lambda s: order.get(str(s.get("op")), 99))


def normalize_feature_pipeline(
    raw: Any,
    *,
    diagnostic: dict[str, Any] | None = None,
    has_categorical: bool | None = None,
) -> dict[str, Any]:
    if has_categorical is None and diagnostic:
        stats = diagnostic.get("column_stats") or []
        has_categorical = any(
            str(c.get("dtype", "")).startswith("object") or c.get("nunique", 0) < 50
            for c in stats
            if c.get("name")
        )
    if has_categorical is None:
        has_categorical = True

    if not isinstance(raw, dict) or not raw.get("steps"):
        base = default_feature_pipeline(has_categorical=bool(has_categorical))
    else:
        base = deepcopy(raw)
        base.setdefault("version", 1)
        base.setdefault("max_output_dim", _DEFAULT_MAX_OUTPUT_DIM)
        steps = [s for s in (base.get("steps") or []) if isinstance(s, dict) and s.get("op") in _CANONICAL_OPS]
        if not any(s.get("op") == "scale" for s in steps):
            steps.append({"op": "scale", "columns": "auto", "method": "standard"})
        base["steps"] = _sort_steps(steps)

    if not has_categorical:
        base["steps"] = [s for s in base["steps"] if s.get("op") != "encode_categorical"]
    return base
# AI Generated End
