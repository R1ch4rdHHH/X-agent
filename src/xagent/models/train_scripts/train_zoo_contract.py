# AI Generated Start
"""NN training via dataset contract + build_dataloader (P2)."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import yaml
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
    from xagent.dataset.runtime import build_train_val
except ImportError:
    build_train_val = None


def _task_kind(spec: dict) -> str:
    tt = str(spec.get("task_type") or "binary_classification")
    if tt == "regression":
        return "regression"
    if tt in ("multiclass", "multiclass_classification"):
        return "multiclass"
    return "binary"


def _bundle_input_dim() -> int:
    meta_path = Path(__file__).parent / "metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8")) or {}
        if meta.get("input_dim") is not None:
            return int(meta["input_dim"])
    ms_path = Path(__file__).parent / "model_spec.yaml"
    if ms_path.exists():
        ms = yaml.safe_load(ms_path.read_text(encoding="utf-8")) or {}
        return int((ms.get("input") or {}).get("dim", 8))
    return 8


def _batch_xy(batch) -> tuple[torch.Tensor, torch.Tensor]:
    if isinstance(batch, dict):
        x = batch.get("states")
        y = batch.get("labels")
        if x is None:
            raise ValueError("batch missing states")
        if y is None:
            raise ValueError("batch missing labels")
        return x.float(), y.float()
    if isinstance(batch, (list, tuple)) and len(batch) >= 2:
        return batch[0].float(), batch[1].float()
    raise ValueError(f"unsupported batch type {type(batch)}")


def _unwrap_logits(out):
    if isinstance(out, dict):
        return out.get("logits") or out.get("y0") or next(iter(out.values()))
    return out


def _collect_eval(loader, model, spec: dict, max_batches: int = 20) -> tuple[np.ndarray, np.ndarray]:
    preds: list[np.ndarray] = []
    truths: list[np.ndarray] = []
    model.eval()
    n = 0
    with torch.no_grad():
        for batch in loader:
            xt, yt = _batch_xy(batch)
            logits = _unwrap_logits(model(xt))
            if _task_kind(spec) == "multiclass":
                prob = torch.softmax(logits, dim=-1)
                pred = prob.argmax(dim=-1)
            elif _task_kind(spec) == "regression":
                pred = logits.reshape(-1)
            else:
                pred = (torch.sigmoid(logits).reshape(-1) > 0.5).float()
            preds.append(pred.cpu().numpy().ravel())
            truths.append(yt.cpu().numpy().ravel())
            n += 1
            if n >= max_batches:
                break
    if not preds:
        return np.zeros(1), np.zeros(1)
    return np.concatenate(truths), np.concatenate(preds)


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
        print(f"dry_run ok · contract input {tuple(x.shape)} → {tuple(y.shape)}", flush=True)
        if dry_run_fit_check is not None:
            dry_run_fit_check(model, x, spec, hp={})
        return
    if build_train_val is None or not args.project_id:
        raise RuntimeError("contract training requires xagent.dataset and --project_id")
    train_loader, val_loader = build_train_val(args.project_id, task_spec=spec)
    hp_path = Path(__file__).parent / "training_hyperparams.json"
    hp = json.loads(hp_path.read_text(encoding="utf-8")) if hp_path.exists() else {}
    lr = float(hp.get("learning_rate", 1e-3))
    epochs = int(hp.get("epochs", 5))
    steps_per_epoch = int(hp.get("steps_per_epoch", 10))
    n_classes = None
    loss_fn = (
        build_torch_loss(spec, hp, n_classes=n_classes)
        if build_torch_loss is not None
        else nn.BCEWithLogitsLoss()
    )
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    report_progress(20, "contract dataloader 训练")
    for ep in range(epochs):
        model.train()
        for step, batch in enumerate(train_loader):
            if step >= steps_per_epoch:
                break
            xt, yt = _batch_xy(batch)
            opt.zero_grad()
            loss = loss_fn(_unwrap_logits(model(xt)), yt)
            loss.backward()
            opt.step()
        report_progress(20 + int(60 * (ep + 1) / epochs), f"epoch {ep + 1}/{epochs}")
    # Avoid `val_loader or train_loader` — DataLoader.__bool__ may call len() on IterableDataset.
    eval_loader = train_loader if val_loader is None else val_loader
    yt, pred = _collect_eval(eval_loader, model, spec)
    if evaluate_task_metrics is not None:
        metrics = evaluate_task_metrics(yt.astype("float32"), pred.astype("float32"), spec)
    else:
        metrics = {"primary_score": 0.0, "final_cost": 0.0}
    out_dir = Path(__file__).parent
    torch.save({"state_dict": model.state_dict()}, out_dir / "model.pt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    report_progress(100, "完成")


if __name__ == "__main__":
    main()
# AI Generated End
