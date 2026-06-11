# AI Generated Start
"""Discriminative Model Zoo training script (copied into code_bundle as train.py)."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import yaml
from sklearn.model_selection import train_test_split

from model import GeneratedModel

try:
    from xagent.shared.train_progress import report_progress
except ImportError:

    def report_progress(pct, message=""):
        print(f"XAGENT_PROGRESS pct={pct} msg={message}", flush=True)


try:
    from xagent.shared.metrics_eval import evaluate_task_metrics
except ImportError:
    evaluate_task_metrics = None

try:
    from xagent.shared.training_loss import build_torch_loss, dry_run_fit_check
except ImportError:
    build_torch_loss = None
    dry_run_fit_check = None

try:
    from xagent.shared.feature_pipeline import (
        fit_feature_pipeline,
        save_pipeline_state,
        transform_with_state,
    )
except ImportError:
    fit_feature_pipeline = None
    transform_with_state = None
    save_pipeline_state = None


def _task_kind(spec: dict) -> str:
    tt = str(spec.get("task_type") or "binary_classification")
    if tt == "regression":
        return "regression"
    if tt in ("multiclass", "multiclass_classification"):
        return "multiclass"
    return "binary"


def _bundle_input_dim() -> int:
    ms_path = Path(__file__).parent / "model_spec.yaml"
    if ms_path.exists():
        ms = yaml.safe_load(ms_path.read_text(encoding="utf-8")) or {}
        return int((ms.get("input") or {}).get("dim", 8))
    return 8


def _encode_multiclass(y: np.ndarray) -> np.ndarray:
    y = np.asarray(y)
    uniq = np.unique(y)
    if len(uniq) and np.allclose(y, y.astype(int)):
        if set(int(v) for v in uniq) <= set(range(len(uniq))):
            return y.astype(np.int64)
    mapping = {v: i for i, v in enumerate(sorted(uniq, key=lambda x: (str(type(x)), x)))}
    return np.array([mapping[v] for v in y], dtype=np.int64)


def _read_frame(data_path: Path) -> pd.DataFrame:
    if data_path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(data_path)
    return pd.read_csv(data_path)


def _target_y(df: pd.DataFrame, spec: dict):
    target = spec.get("data", {}).get("target_column", "target")
    y = df[target].values
    kind = _task_kind(spec)
    if kind == "binary":
        y = (y == spec.get("data", {}).get("positive_label", 1)).astype("float32")
        return y.reshape(-1, 1)
    if kind == "multiclass":
        return _encode_multiclass(y)
    return y.astype("float32").reshape(-1, 1)


def _legacy_numeric_xy(df: pd.DataFrame, spec: dict):
    target = spec.get("data", {}).get("target_column", "target")
    forbidden = set(spec.get("constraints", {}).get("forbidden_features") or [])
    cols = [c for c in df.columns if c != target and c not in forbidden]
    X = df[cols].select_dtypes(include=["number"]).fillna(0).values.astype("float32")
    return X, _target_y(df, spec)


def _prepare_xy(df: pd.DataFrame, spec: dict, tr_idx, te_idx):
    y = _target_y(df, spec)
    if fit_feature_pipeline is None or transform_with_state is None:
        X, _ = _legacy_numeric_xy(df, spec)
        return X[tr_idx], X[te_idx], y[tr_idx], y[te_idx], None
    state = fit_feature_pipeline(df.iloc[tr_idx], spec)
    Xtr, _ = transform_with_state(df.iloc[tr_idx], spec, state)
    Xte, _ = transform_with_state(df.iloc[te_idx], spec, state)
    return Xtr, Xte, y[tr_idx], y[te_idx], state


def _batch_targets(yt_np: np.ndarray, spec: dict) -> torch.Tensor:
    if _task_kind(spec) == "multiclass":
        return torch.tensor(yt_np, dtype=torch.long)
    return torch.tensor(yt_np, dtype=torch.float32)


def _unwrap_logits(out):
    if isinstance(out, dict):
        return out.get("logits") or out.get("y0") or next(iter(out.values()))
    return out


def _predict_holdout(model, Xte: np.ndarray, spec: dict):
    kind = _task_kind(spec)
    with torch.no_grad():
        logits = _unwrap_logits(model(torch.tensor(Xte, dtype=torch.float32)))
        if kind == "multiclass":
            prob = torch.softmax(logits, dim=-1).numpy()
            pred = prob.argmax(axis=1).astype("float32")
            return pred, prob
        if kind == "regression":
            pred = logits.numpy().ravel().astype("float32")
            return pred, None
        prob = torch.sigmoid(logits).numpy().ravel()
        pred = (prob > 0.5).astype("float32")
        return pred, prob


def _fallback_loss_fn(spec: dict, hp: dict):
    kind = _task_kind(spec)
    if kind == "multiclass":
        return nn.CrossEntropyLoss()
    if kind == "regression":
        return nn.MSELoss()
    pos_weight = hp.get("pos_weight")
    if pos_weight is not None:
        pw = torch.tensor([float(pos_weight)], dtype=torch.float32)
        return nn.BCEWithLogitsLoss(pos_weight=pw)
    return nn.BCEWithLogitsLoss()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--data_path", default="")
    parser.add_argument("--project_id", default="")
    parser.add_argument("--experiment_id", default="")
    parser.add_argument("--task_spec", default="")
    args = parser.parse_args()
    spec_path = Path(args.task_spec) if args.task_spec else Path(__file__).parent / "task_spec.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}
    model = GeneratedModel()
    in_dim = _bundle_input_dim()
    if args.dry_run:
        x = torch.randn(4, in_dim)
        with torch.no_grad():
            y = _unwrap_logits(model(x))
        print(f"dry_run ok · input {tuple(x.shape)} → output {tuple(y.shape)}", flush=True)
        if dry_run_fit_check is not None:
            dry_run_fit_check(model, x, spec, hp={})
        else:
            _fallback_loss_fn(spec, {})(_unwrap_logits(model(x)), torch.zeros(x.shape[0], 1))
        return
    data_path = Path(args.data_path)
    df = _read_frame(data_path)
    idx = np.arange(len(df))
    tr_idx, te_idx = train_test_split(
        idx,
        test_size=float(spec.get("test_size", 0.2)),
        random_state=int(spec.get("random_seed", 42)),
    )
    Xtr, Xte, ytr, yte, fp_state = _prepare_xy(df, spec, tr_idx, te_idx)
    hp_path = Path(__file__).parent / "training_hyperparams.json"
    hp = json.loads(hp_path.read_text(encoding="utf-8")) if hp_path.exists() else {}
    lr = float(hp.get("learning_rate", 1e-3))
    epochs = int(hp.get("epochs", 5))
    batch_size = int(hp.get("batch_size", 0)) or len(Xtr)
    n_classes = int(np.max(ytr)) + 1 if _task_kind(spec) == "multiclass" and len(ytr) else None
    loss_fn = (
        build_torch_loss(spec, hp, y_train=ytr, n_classes=n_classes)
        if build_torch_loss is not None
        else _fallback_loss_fn(spec, hp)
    )
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    report_progress(20, "开始 NN 训练")
    for ep in range(epochs):
        model.train()
        sel = torch.randperm(len(Xtr))[:batch_size]
        xt = torch.tensor(Xtr[sel], dtype=torch.float32)
        yt = _batch_targets(ytr[sel], spec)
        opt.zero_grad()
        loss = loss_fn(_unwrap_logits(model(xt)), yt)
        loss.backward()
        opt.step()
        report_progress(20 + int(60 * (ep + 1) / epochs), f"epoch {ep + 1}/{epochs}")
    model.eval()
    pred, prob = _predict_holdout(model, Xte, spec)
    yt = np.asarray(yte)
    if _task_kind(spec) == "multiclass":
        yt = yt.astype(np.int64).ravel()
    else:
        yt = yt.astype("float32").ravel()
    if evaluate_task_metrics is not None:
        metrics = evaluate_task_metrics(yt, pred, spec, y_prob=prob)
    else:
        metrics = {"primary_score": 0.0, "final_cost": 0.0}
    out_dir = Path(__file__).parent
    torch.save({"state_dict": model.state_dict()}, out_dir / "model.pt")
    if fp_state is not None and save_pipeline_state is not None:
        save_pipeline_state(out_dir / "feature_pipeline.json", fp_state)
    (out_dir / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    report_progress(100, "完成")


if __name__ == "__main__":
    main()
# AI Generated End
