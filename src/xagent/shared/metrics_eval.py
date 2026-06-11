# AI Generated Start
"""Evaluate task_spec cost_function_definition on hold-out predictions."""

from __future__ import annotations

import ast
from typing import Any

import numpy as np

_ALLOWED_BUILTINS: dict[str, Any] = {
    "abs": abs,
    "float": float,
    "int": int,
    "len": len,
    "max": max,
    "min": min,
    "round": round,
    "sum": sum,
    "range": range,
}


def _cost_matrix_from_spec(spec: dict[str, Any]) -> dict[str, float]:
    cm = spec.get("cost_matrix") or {}
    if not isinstance(cm, dict):
        cm = {}
    fp = cm.get("false_positive") or {}
    fn = cm.get("false_negative") or {}
    if not isinstance(fp, dict):
        fp = {}
    if not isinstance(fn, dict):
        fn = {}
    return {
        "fp_cost": float(fp.get("cost", 5)),
        "fn_cost": float(fn.get("cost", 2000)),
    }


def _confusion_counts(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, int]:
    yt = np.asarray(y_true).astype(float).ravel()
    yp = np.asarray(y_pred).astype(float).ravel()
    fp = int(((yt == 0) & (yp == 1)).sum())
    fn = int(((yt == 1) & (yp == 0)).sum())
    tp = int(((yt == 1) & (yp == 1)).sum())
    tn = int(((yt == 0) & (yp == 0)).sum())
    return {"fp": fp, "fn": fn, "tp": tp, "tn": tn}


def is_executable_cost_definition(definition: str) -> bool:
    """True if definition is non-empty and parses as Python (not natural-language prose)."""
    text = (definition or "").strip()
    if not text:
        return False
    try:
        ast.parse(text, mode="exec")
        return True
    except SyntaxError:
        try:
            ast.parse(text, mode="eval")
            return True
        except SyntaxError:
            return False


def _default_multiclass_cost_definition() -> str:
    return (
        "def cost_function(y_true, y_pred):\n"
        "    import numpy as np\n"
        "    return float(np.sum(np.asarray(y_true).ravel() != np.asarray(y_pred).ravel()))"
    )


def _f1(yt: np.ndarray, yp: np.ndarray, average: str) -> float:
    from sklearn.metrics import f1_score

    labels = np.unique(np.concatenate([yt, yp]))
    return float(
        f1_score(
            yt.astype(int),
            yp.astype(int),
            average=average,
            labels=labels,
            zero_division=0,
        )
    )


def _sanitize_cost_definition(text: str) -> str:
    """Drop import lines; exec namespace already provides np."""
    lines: list[str] = []
    for ln in text.splitlines():
        stripped = ln.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            continue
        lines.append(ln)
    return "\n".join(lines)


def _run_definition(
    definition: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray | None,
    *,
    extra: dict[str, Any] | None = None,
) -> float:
    text = _sanitize_cost_definition((definition or "").strip())
    if not text:
        counts = _confusion_counts(y_true, y_pred)
        return float(counts["fp"] * 5 + counts["fn"] * 2000)

    yt_arr = np.asarray(y_true).astype(float)
    yp = np.asarray(y_pred).astype(float).ravel()
    if yt_arr.ndim >= 2 and yt_arr.shape[1] >= 2:
        yt = yt_arr
        counts = {"fp": 0, "fn": 0, "tp": 0, "tn": 0}
    else:
        yt = yt_arr.ravel()
        counts = _confusion_counts(yt, yp)
    ns: dict[str, Any] = {
        "__builtins__": _ALLOWED_BUILTINS,
        "np": np,
        "y_true": yt,
        "y_pred": yp,
        "y_prob": None if y_prob is None else np.asarray(y_prob).astype(float).ravel(),
        **counts,
    }
    if extra:
        ns.update(extra)

    local: dict[str, Any] = {}
    try:
        exec(compile(text, "<cost_function_definition>", "exec"), ns, local)  # noqa: S102
    except SyntaxError:
        return float(eval(text, {**ns, **local}, local))  # noqa: S307

    merged = {**ns, **local}
    for name in ("cost_function", "custom_cost"):
        fn = merged.get(name)
        if callable(fn):
            try:
                return float(fn(merged["y_true"], merged["y_pred"]))
            except TypeError:
                return float(fn(merged["y_true"], merged["y_pred"], merged.get("y_prob")))
    for key in ("cost", "raw_cost", "total_cost", "final_cost"):
        if key in merged:
            return float(merged[key])

    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if lines:
        last = lines[-1].strip()
        if not last.startswith(("def ", "class ")):
            try:
                return float(eval(last, merged, local))  # noqa: S307
            except Exception:
                pass
    raise ValueError("cost_function_definition 未产生 cost / cost_function 结果")


def evaluate_task_metrics(
    y_true: Any,
    y_pred: Any,
    spec: dict[str, Any],
    *,
    y_prob: Any | None = None,
) -> dict[str, Any]:
    """
    Run spec primary_metric. For custom_cost uses cost_function_definition.
    primary_score: higher is better (custom_cost → -cost).
    Supports 2D y_true (e.g. outcome + treatment) for uplift/Qini cost functions.
    """
    yt_arr = np.asarray(y_true).astype(float)
    yp = np.asarray(y_pred).astype(float).ravel()
    ypr = None if y_prob is None else np.asarray(y_prob).astype(float).ravel()
    primary_metric = str(spec.get("primary_metric") or "custom_cost")
    definition = str(spec.get("cost_function_definition") or "")

    if primary_metric == "custom_cost" or is_executable_cost_definition(definition):
        if yt_arr.ndim >= 2 and yt_arr.shape[1] >= 2:
            yt_for_cost = yt_arr
            counts = {"fp": 0, "fn": 0, "tp": 0, "tn": 0}
        else:
            yt_for_cost = yt_arr.ravel()
            counts = _confusion_counts(yt_for_cost, yp)
    else:
        yt_for_cost = yt_arr.ravel()
        counts = _confusion_counts(yt_for_cost, yp)

    extra = _cost_matrix_from_spec(spec)

    if primary_metric == "custom_cost":
        cost = _run_definition(definition, yt_for_cost, yp, ypr, extra=extra)
        return {
            "final_cost": float(cost),
            "primary_score": -float(cost),
            **counts,
        }

    if primary_metric in ("accuracy", "acc"):
        yt = yt_arr.ravel()
        acc = float((yt == yp).mean())
        return {"primary_score": acc, "final_cost": 1.0 - acc, "accuracy": acc, **counts}

    if primary_metric in ("mse", "rmse"):
        yt = yt_arr.ravel()
        mse = float(np.mean((yt - yp) ** 2))
        score = -mse if primary_metric == "mse" else -float(np.sqrt(mse))
        return {"primary_score": score, "final_cost": mse, "mse": mse, **counts}

    if primary_metric in ("f1", "f1_macro"):
        yt = yt_arr.ravel()
        f1 = _f1(yt, yp, "macro")
        return {"primary_score": f1, "final_cost": 1.0 - f1, "f1_macro": f1, **counts}
    if primary_metric == "f1_micro":
        yt = yt_arr.ravel()
        f1 = _f1(yt, yp, "micro")
        return {"primary_score": f1, "final_cost": 1.0 - f1, "f1_micro": f1, **counts}
    if primary_metric == "f1_weighted":
        yt = yt_arr.ravel()
        f1 = _f1(yt, yp, "weighted")
        return {"primary_score": f1, "final_cost": 1.0 - f1, "f1_weighted": f1, **counts}

    if primary_metric == "custom_cost" or is_executable_cost_definition(definition):
        try:
            cost = _run_definition(definition, yt_for_cost, yp, ypr, extra=extra)
            return {"final_cost": float(cost), "primary_score": -float(cost), **counts}
        except (ValueError, SyntaxError, TypeError):
            pass

    yt = yt_arr.ravel()
    acc = float((yt == yp).mean())
    return {"primary_score": acc, "final_cost": 1.0 - acc, "accuracy": acc, **counts}
# AI Generated End
