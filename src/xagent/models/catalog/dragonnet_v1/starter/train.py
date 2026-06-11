# AI Generated Start
"""Contract training with optional treatment + uplift evaluation (DragonNet catalog starter)."""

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


def _load_model_config() -> dict:
    path = Path(__file__).parent / "model_config.yaml"
    if path.exists():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    ms = Path(__file__).parent / "model_spec.yaml"
    if ms.exists():
        return yaml.safe_load(ms.read_text(encoding="utf-8")) or {}
    return {}


def _bundle_input_dim(cfg: dict) -> int:
    return int((cfg.get("input") or {}).get("dim", 8))


def _task_kind(spec: dict) -> str:
    return str(spec.get("task_type") or "binary_classification")


def _causal_cfg(spec: dict, mcfg: dict) -> dict:
    return {**(spec.get("causal") or {}), **(mcfg.get("causal") or {})}


def _batch_xy(batch, causal: dict) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor | None]:
    t_col = str(causal.get("treatment_column") or "treatment")
    if isinstance(batch, dict):
        x = batch.get("states") or batch.get("x")
        if x is None:
            raise ValueError("batch missing states/x")
        y = batch.get("labels") or batch.get("outcome")
        if y is None:
            raise ValueError("batch missing labels/outcome")
        t = batch.get(t_col) or batch.get("treatment")
        if t is not None:
            return x.float(), y.float(), t.float().reshape(-1, 1)
        return x.float(), y.float(), None
    if isinstance(batch, (list, tuple)) and len(batch) >= 2:
        return batch[0].float(), batch[1].float(), None
    raise ValueError(f"unsupported batch type {type(batch)}")


def _unwrap_logits(out):
    if isinstance(out, dict):
        return out.get("logits") or out.get("mu1") or out.get("y1") or out.get("y0") or next(iter(out.values()))
    return out


def _uplift_score_from_out(out, rule: str = "mu1_minus_mu0"):
    if not isinstance(out, dict):
        return out
    if rule == "mu1_minus_mu0":
        mu0, mu1 = out.get("mu0"), out.get("mu1")
        if mu0 is not None and mu1 is not None:
            return (mu1 - mu0).reshape(-1)
    if rule == "mu1":
        mu1 = out.get("mu1")
        if mu1 is not None:
            return mu1.reshape(-1)
    return _unwrap_logits(out)


def _collect_eval(loader, model, spec: dict, mcfg: dict, max_batches: int = 20):
    causal = _causal_cfg(spec, mcfg)
    eval_cfg = mcfg.get("evaluation") or {}
    uplift_rule = str(eval_cfg.get("uplift_score") or "mu1_minus_mu0")
    t_values = causal.get("treatment_values")
    preds: list[np.ndarray] = []
    truths: list[np.ndarray] = []
    model.eval()
    n = 0
    with torch.no_grad():
        for batch in loader:
            xt, yt, tt = _batch_xy(batch, causal)
            raw = model(xt, t=tt)
            if eval_cfg.get("uplift_score") and isinstance(raw, dict):
                score = _uplift_score_from_out(raw, uplift_rule)
                pred = torch.sigmoid(score).reshape(-1) if _task_kind(spec) != "regression" else score.reshape(-1)
            else:
                logits = _unwrap_logits(raw)
                if _task_kind(spec) == "multiclass":
                    pred = torch.softmax(logits, dim=-1).argmax(dim=-1)
                elif _task_kind(spec) == "regression":
                    pred = logits.reshape(-1)
                else:
                    pred = (torch.sigmoid(logits).reshape(-1) > 0.5).float()
            preds.append(pred.cpu().numpy().ravel())
            if tt is not None and eval_cfg.get("y_true_layout"):
                layout = eval_cfg["y_true_layout"]
                o_idx = layout.index(str(causal.get("outcome_column") or "outcome")) if "outcome" in layout else 0
                t_idx = layout.index(str(causal.get("treatment_column") or "treatment")) if "treatment" in layout else 1
                row = np.stack([yt.cpu().numpy().ravel(), tt.cpu().numpy().ravel()], axis=1)
                truths.append(row)
            else:
                truths.append(yt.cpu().numpy().reshape(-1, 1))
            n += 1
            if n >= max_batches:
                break
    if not preds:
        return np.zeros((1, 1)), np.zeros((1, 1))
    y_pred = np.concatenate(preds)
    y_true = np.concatenate(truths, axis=0)
    if t_values and y_true.shape[1] >= 2:
        mask = np.isin(y_true[:, 1], [float(v) for v in t_values])
        y_true = y_true[mask]
        y_pred = y_pred[mask] if len(y_pred) == len(mask) else y_pred[: len(y_true)]
    return y_true, y_pred.reshape(-1, 1) if y_pred.ndim == 1 else y_pred


def _causal_loss(out, y, t, mcfg: dict, spec: dict):
    loss_ref = str((mcfg.get("training") or {}).get("loss_ref") or "dragonnet_factual")
    try:
        from xagent.shared.causal_training import dragonnet_factual_loss

        return dragonnet_factual_loss(out, y, t)
    except ImportError:
        pass
    logits = _unwrap_logits(out)
    return nn.functional.binary_cross_entropy_with_logits(logits, y)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--data_path", default="")
    parser.add_argument("--project_id", default="")
    parser.add_argument("--experiment_id", default="")
    parser.add_argument("--task_spec", default="")
    args = parser.parse_args()
    mcfg = _load_model_config()
    spec_path = Path(args.task_spec) if args.task_spec else Path(__file__).parent / "task_spec.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}
    model = GeneratedModel()
    in_dim = _bundle_input_dim(mcfg)
    if args.dry_run:
        x = torch.randn(4, in_dim)
        with torch.no_grad():
            y = _unwrap_logits(model(x))
        print(f"dry_run ok · input {tuple(x.shape)} → {tuple(y.shape)}", flush=True)
        if dry_run_fit_check is not None:
            dry_run_fit_check(model, x, spec, hp={})
        return
    if build_train_val is None or not args.project_id:
        raise RuntimeError("contract training requires xagent.dataset and --project_id")
    train_loader, val_loader = build_train_val(args.project_id, task_spec=spec)
    hp_path = Path(__file__).parent / "training_hyperparams.json"
    hp = json.loads(hp_path.read_text(encoding="utf-8")) if hp_path.exists() else {}
    lr = float(hp.get("learning_rate", mcfg.get("training", {}).get("learning_rate", 1e-3)))
    epochs = int(hp.get("epochs", mcfg.get("training", {}).get("epochs", 5)))
    steps = int(hp.get("steps_per_epoch", 10))
    loss_fn = build_torch_loss(spec, hp) if build_torch_loss else nn.BCEWithLogitsLoss()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    causal = _causal_cfg(spec, mcfg)
    report_progress(20, "catalog train")
    for ep in range(epochs):
        model.train()
        for step, batch in enumerate(train_loader):
            if step >= steps:
                break
            xt, yt, tt = _batch_xy(batch, causal)
            opt.zero_grad()
            out = model(xt, t=tt) if tt is not None else model(xt)
            if isinstance(out, dict) and tt is not None:
                loss = _causal_loss(out, yt, tt, mcfg, spec)
            else:
                loss = loss_fn(_unwrap_logits(out), yt)
            loss.backward()
            opt.step()
    eval_loader = train_loader if val_loader is None else val_loader
    yt, pred = _collect_eval(eval_loader, model, spec, mcfg)
    if evaluate_task_metrics is not None:
        metrics = evaluate_task_metrics(yt, pred, spec)
    else:
        metrics = {"primary_score": 0.0, "final_cost": 0.0}
    out_dir = Path(__file__).parent
    torch.save({"state_dict": model.state_dict()}, out_dir / "model.pt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    report_progress(100, "完成")


if __name__ == "__main__":
    main()
# AI Generated End
