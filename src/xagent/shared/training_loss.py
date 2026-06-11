# AI Generated Start
"""Declarative training_loss from task_spec → PyTorch loss (scheme A)."""

from __future__ import annotations

from typing import Any

import numpy as np

_VALID_KINDS: dict[str, frozenset[str]] = {
    "binary_classification": frozenset({"bce", "focal"}),
    "multiclass": frozenset({"cross_entropy", "focal"}),
    "regression": frozenset({"mse"}),
}

_DEFAULT_KIND: dict[str, str] = {
    "binary_classification": "bce",
    "multiclass": "cross_entropy",
    "regression": "mse",
}


def _task_type(spec: dict[str, Any]) -> str:
    tt = str(spec.get("task_type") or "binary_classification")
    if tt not in _VALID_KINDS:
        return "binary_classification"
    return tt


def default_training_loss(
    task_type: str,
    *,
    fp_cost: float = 5.0,
    fn_cost: float = 2000.0,
) -> dict[str, Any]:
    """Default declarative training loss from task type and business costs."""
    kind = _DEFAULT_KIND.get(task_type, "bce")
    out: dict[str, Any] = {"kind": kind, "label_smoothing": 0.0}
    if task_type == "binary_classification":
        out["pos_weight"] = "auto"
        if kind == "focal":
            out["focal_gamma"] = 2.0
    elif task_type == "multiclass":
        out["class_weight"] = "auto"
        if kind == "focal":
            out["focal_gamma"] = 2.0
    elif task_type == "regression":
        out["reduction"] = "mean"
    return out


def normalize_training_loss(
    task_type: str,
    raw: Any,
    *,
    fp_cost: float = 5.0,
    fn_cost: float = 2000.0,
) -> dict[str, Any]:
    """
    Validate/coerce LLM or user training_loss block.
    pos_weight/class_weight 'auto' are resolved at train time from data or cost_matrix.
    """
    base = default_training_loss(task_type, fp_cost=fp_cost, fn_cost=fn_cost)
    if not isinstance(raw, dict):
        return base
    kind = str(raw.get("kind") or base["kind"]).lower().replace("-", "_")
    allowed = _VALID_KINDS.get(task_type, _VALID_KINDS["binary_classification"])
    if kind not in allowed:
        kind = base["kind"]
    out = dict(base)
    out["kind"] = kind
    if "label_smoothing" in raw:
        out["label_smoothing"] = float(raw["label_smoothing"])
    if kind == "focal" and raw.get("focal_gamma") is not None:
        out["focal_gamma"] = float(raw["focal_gamma"])
    if task_type == "binary_classification":
        pw = raw.get("pos_weight", out.get("pos_weight"))
        if pw is not None:
            out["pos_weight"] = pw
    if task_type == "multiclass":
        cw = raw.get("class_weight", out.get("class_weight"))
        if cw is not None:
            out["class_weight"] = cw
    return out


def _auto_pos_weight(fp_cost: float, fn_cost: float) -> float:
    fp = max(float(fp_cost), 1e-6)
    fn = max(float(fn_cost), 1e-6)
    return float(min(max(fn / fp, 1.0), 1000.0))


def _class_weights_from_counts(counts: np.ndarray, fn_cost: float, fp_cost: float) -> np.ndarray:
    """Inverse-frequency weights; scale positive class by fn/fp when binary-like K=2."""
    counts = np.asarray(counts, dtype=np.float64)
    counts = np.maximum(counts, 1.0)
    w = counts.sum() / (len(counts) * counts)
    if len(counts) == 2:
        ratio = _auto_pos_weight(fp_cost, fn_cost)
        w[1] = w[1] * ratio
    return w / w.mean()


def _resolve_pos_weight(cfg: dict[str, Any], spec: dict[str, Any], hp: dict[str, Any] | None) -> float | None:
    if hp and hp.get("pos_weight") is not None:
        return float(hp["pos_weight"])
    pw = cfg.get("pos_weight")
    if pw is None or pw == "auto":
        cm = spec.get("cost_matrix") or {}
        fp = float((cm.get("false_positive") or {}).get("cost", 5))
        fn = float((cm.get("false_negative") or {}).get("cost", 2000))
        return _auto_pos_weight(fp, fn)
    if isinstance(pw, (int, float)):
        return float(pw)
    return None


def _resolve_class_weight(
    cfg: dict[str, Any],
    spec: dict[str, Any],
    y_train: np.ndarray | None,
    n_classes: int | None,
) -> np.ndarray | None:
    cw = cfg.get("class_weight")
    if cw is None:
        return None
    if isinstance(cw, list):
        arr = np.asarray([float(x) for x in cw], dtype=np.float32)
        return arr
    if cw != "auto":
        return None
    cm = spec.get("cost_matrix") or {}
    fp = float((cm.get("false_positive") or {}).get("cost", 5))
    fn = float((cm.get("false_negative") or {}).get("cost", 2000))
    if y_train is not None and len(y_train):
        labels = np.asarray(y_train).astype(np.int64).ravel()
        k = int(n_classes or (labels.max() + 1))
        counts = np.bincount(labels, minlength=max(k, 1))[:k]
        return _class_weights_from_counts(counts, fn, fp).astype(np.float32)
    if n_classes and n_classes > 0:
        return np.ones(n_classes, dtype=np.float32)
    return None


def build_torch_loss(
    spec: dict[str, Any],
    hp: dict[str, Any] | None = None,
    *,
    y_train: np.ndarray | None = None,
    n_classes: int | None = None,
):
    """Build nn loss module from spec.training_loss (+ optional search hyperparams)."""
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    task_type = _task_type(spec)
    cfg = normalize_training_loss(
        task_type,
        spec.get("training_loss"),
        fp_cost=float((spec.get("cost_matrix") or {}).get("false_positive", {}).get("cost", 5)),
        fn_cost=float((spec.get("cost_matrix") or {}).get("false_negative", {}).get("cost", 2000)),
    )
    kind = cfg["kind"]
    label_smoothing = float(cfg.get("label_smoothing") or 0.0)
    gamma = float(cfg.get("focal_gamma") or 2.0)

    class _BinaryFocalLoss(nn.Module):
        def __init__(self, pos_weight: torch.Tensor | None, gamma_: float):
            super().__init__()
            self.gamma = gamma_
            self.pos_weight = pos_weight

        def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
            logits = logits.view(-1)
            targets = targets.view(-1)
            bce = F.binary_cross_entropy_with_logits(
                logits, targets, reduction="none", pos_weight=self.pos_weight
            )
            prob = torch.sigmoid(logits)
            pt = torch.where(targets >= 0.5, prob, 1 - prob)
            return (((1 - pt) ** self.gamma) * bce).mean()

    class _MulticlassFocalLoss(nn.Module):
        def __init__(self, weight: torch.Tensor | None, gamma_: float, smoothing: float):
            super().__init__()
            self.gamma = gamma_
            self.weight = weight
            self.smoothing = smoothing

        def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
            ce = F.cross_entropy(
                logits,
                targets.long(),
                weight=self.weight,
                reduction="none",
                label_smoothing=self.smoothing,
            )
            pt = torch.exp(-ce)
            return (((1 - pt) ** self.gamma) * ce).mean()

    if task_type == "regression":
        return nn.MSELoss()

    if task_type == "multiclass":
        weight = _resolve_class_weight(cfg, spec, y_train, n_classes)
        w_t = torch.tensor(weight, dtype=torch.float32) if weight is not None else None
        if kind == "focal":
            return _MulticlassFocalLoss(w_t, gamma, label_smoothing)
        return nn.CrossEntropyLoss(weight=w_t, label_smoothing=label_smoothing)

    pw = _resolve_pos_weight(cfg, spec, hp)
    pw_t = torch.tensor([pw], dtype=torch.float32) if pw is not None else None
    if kind == "focal":
        return _BinaryFocalLoss(pw_t, gamma)
    return nn.BCEWithLogitsLoss(pos_weight=pw_t)


def _unwrap_forward_tensor(out: Any) -> Any:
    """Causal / multi-head zoo modules may return dict; pick a logits-like tensor."""
    import torch

    if not isinstance(out, dict):
        return out
    for key in ("logits", "outcome", "pred", "y", "y_hat", "mu1", "y1", "pi", "mu0"):
        val = out.get(key)
        if torch.is_tensor(val):
            return val
    for val in out.values():
        if torch.is_tensor(val):
            return val
    raise ValueError(f"model forward returned dict without tensor values: {list(out.keys())}")


def dry_run_fit_check(model, x, spec: dict[str, Any], hp: dict[str, Any] | None = None) -> None:
    """One forward + loss step; raises on shape/kind mismatch."""
    import torch

    task_type = _task_type(spec)
    out = _unwrap_forward_tensor(model(x))
    n_out = int(out.shape[-1])
    loss_fn = build_torch_loss(spec, hp, y_train=None, n_classes=n_out if task_type == "multiclass" else None)

    if task_type == "multiclass":
        if n_out < 2:
            raise ValueError(f"multiclass 需要 out_features>=2，当前为 {n_out}")
        yt = torch.randint(0, n_out, (x.shape[0],), dtype=torch.long)
        loss_fn(out, yt)
    elif task_type == "regression":
        if n_out != 1:
            raise ValueError(f"regression 输出维度应为 1，当前 out={tuple(out.shape)}")
        yt = torch.randn(x.shape[0], 1, dtype=torch.float32)
        loss_fn(out, yt)
    else:
        if n_out != 1:
            raise ValueError(f"binary 输出维度应为 1，当前 out={tuple(out.shape)}")
        yt = torch.randint(0, 2, (x.shape[0], 1)).float()
        loss_fn(out, yt)
# AI Generated End
