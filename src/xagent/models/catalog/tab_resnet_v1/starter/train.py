# AI Generated Start
"""NN training via catalog starter (discriminative)."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import yaml
from model import GeneratedModel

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
    p = Path(__file__).parent / "model_config.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}


def _bundle_input_dim(cfg: dict) -> int:
    return int((cfg.get("input") or {}).get("dim", 8))


def _batch_xy(batch):
    if isinstance(batch, dict):
        x = batch.get("states") or batch.get("x")
        y = batch.get("labels")
        return x.float(), y.float()
    return batch[0].float(), batch[1].float()


def _unwrap_logits(out):
    if isinstance(out, dict):
        return out.get("logits") or next(iter(out.values()))
    return out


def _collect_eval(loader, model, spec: dict, max_batches: int = 20):
    preds, truths = [], []
    model.eval()
    n = 0
    with torch.no_grad():
        for batch in loader:
            xt, yt = _batch_xy(batch)
            logits = _unwrap_logits(model(xt))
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
    mcfg = _load_model_config()
    spec_path = Path(args.task_spec) if args.task_spec else Path(__file__).parent / "task_spec.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}
    model = GeneratedModel()
    in_dim = _bundle_input_dim(mcfg)
    if args.dry_run:
        x = torch.randn(4, in_dim)
        with torch.no_grad():
            y = _unwrap_logits(model(x))
        print(f"dry_run ok · {tuple(x.shape)} → {tuple(y.shape)}", flush=True)
        if dry_run_fit_check:
            dry_run_fit_check(model, x, spec, hp={})
        return
    if not build_train_val or not args.project_id:
        raise RuntimeError("requires project_id")
    train_loader, val_loader = build_train_val(args.project_id, task_spec=spec)
    hp_path = Path(__file__).parent / "training_hyperparams.json"
    hp = json.loads(hp_path.read_text(encoding="utf-8")) if hp_path.exists() else {}
    lr = float(hp.get("learning_rate", 1e-3))
    epochs = int(hp.get("epochs", 5))
    loss_fn = build_torch_loss(spec, hp) if build_torch_loss else nn.BCEWithLogitsLoss()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for _ in range(epochs):
        model.train()
        for step, batch in enumerate(train_loader):
            if step >= 10:
                break
            xt, yt = _batch_xy(batch)
            opt.zero_grad()
            loss_fn(_unwrap_logits(model(xt)), yt).backward()
            opt.step()
    eval_loader = val_loader or train_loader
    yt, pred = _collect_eval(eval_loader, model, spec)
    metrics = evaluate_task_metrics(yt, pred, spec) if evaluate_task_metrics else {"primary_score": 0.0}
    out_dir = Path(__file__).parent
    torch.save({"state_dict": model.state_dict()}, out_dir / "model.pt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")


if __name__ == "__main__":
    main()
# AI Generated End
