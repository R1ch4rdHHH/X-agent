# AI Generated Start
"""Causal Model Zoo training script (DragonNet / TARNet / S-T learner)."""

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


def _bundle_input_dim() -> int:
    ms_path = Path(__file__).parent / "model_spec.yaml"
    if ms_path.exists():
        ms = yaml.safe_load(ms_path.read_text(encoding="utf-8")) or {}
        return int((ms.get("input") or {}).get("dim", 8))
    return 8


def _causal_columns(spec: dict) -> tuple[str, str]:
    causal = spec.get("causal") or {}
    data = spec.get("data") or {}
    t_col = str(causal.get("treatment_column") or "treatment")
    y_col = str(causal.get("outcome_column") or data.get("target_column") or "target")
    return t_col, y_col


def _causal_xy(df: pd.DataFrame, spec: dict):
    t_col, y_col = _causal_columns(spec)
    forbidden = set(spec.get("constraints", {}).get("forbidden_features") or [])
    drop = {t_col, y_col} | forbidden
    cols = [c for c in df.columns if c not in drop]
    X = df[cols].select_dtypes(include=["number"]).fillna(0).values.astype("float32")
    t = df[t_col].astype("float32").values.reshape(-1, 1)
    y = df[y_col].astype("float32").values.reshape(-1, 1)
    if y.max() > 1.0 or len(np.unique(y)) > 2:
        y = (y > np.median(y)).astype("float32")
    return X, t, y


def _causal_loss(out, y, t):
    if isinstance(out, dict):
        y0, y1 = out.get("y0"), out.get("y1")
        if y0 is not None and y1 is not None:
            pred = t * y1 + (1.0 - t) * y0
            return nn.functional.binary_cross_entropy_with_logits(pred, y)
        logits = out.get("logits") or out.get("y0")
        return nn.functional.binary_cross_entropy_with_logits(logits, y)
    return nn.functional.binary_cross_entropy_with_logits(out, y)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--data_path", default="")
    parser.add_argument("--task_spec", default="")
    args = parser.parse_args()
    spec_path = Path(args.task_spec) if args.task_spec else Path(__file__).parent / "task_spec.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}
    model = GeneratedModel()
    in_dim = _bundle_input_dim()
    if args.dry_run:
        x = torch.randn(4, in_dim)
        t = torch.randint(0, 2, (4, 1)).float()
        with torch.no_grad():
            out = model(x, t=t)
        shape = tuple(out.shape) if torch.is_tensor(out) else {k: tuple(v.shape) for k, v in out.items()}
        print(f"dry_run ok · causal forward {shape}", flush=True)
        return
    data_path = Path(args.data_path)
    if data_path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(data_path)
    else:
        df = pd.read_csv(data_path)
    X, t_arr, y_arr = _causal_xy(df, spec)
    idx = np.arange(len(df))
    tr_idx, te_idx = train_test_split(idx, test_size=float(spec.get("test_size", 0.2)), random_state=42)
    hp = {}
    hp_path = Path(__file__).parent / "training_hyperparams.json"
    if hp_path.exists():
        hp = json.loads(hp_path.read_text(encoding="utf-8"))
    lr = float(hp.get("learning_rate", 1e-3))
    epochs = int(hp.get("epochs", 5))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    report_progress(10, "causal train")
    for _ in range(epochs):
        model.train()
        sel = np.random.choice(tr_idx, size=min(64, len(tr_idx)), replace=False)
        xt = torch.tensor(X[sel], dtype=torch.float32)
        tt = torch.tensor(t_arr[sel], dtype=torch.float32)
        yt = torch.tensor(y_arr[sel], dtype=torch.float32)
        opt.zero_grad()
        loss = _causal_loss(model(xt, t=tt), yt, tt)
        loss.backward()
        opt.step()
    metrics = {"primary_score": -float(loss.item()), "final_cost": float(loss.item())}
    out_dir = Path(__file__).parent
    torch.save({"state_dict": model.state_dict()}, out_dir / "model.pt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    report_progress(100, "完成")


if __name__ == "__main__":
    main()
# AI Generated End
