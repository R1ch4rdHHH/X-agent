# AI Generated Start
"""Tabular VAE Model Zoo training script."""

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


def _numeric_x(df: pd.DataFrame, spec: dict) -> np.ndarray:
    forbidden = set(spec.get("constraints", {}).get("forbidden_features") or [])
    target = (spec.get("data") or {}).get("target_column")
    cols = [c for c in df.columns if c not in forbidden and c != target]
    return df[cols].select_dtypes(include=["number"]).fillna(0).values.astype("float32")


def _vae_loss(out, x):
    if isinstance(out, dict):
        recon = out.get("recon") or out.get("x_recon")
        mu, logvar = out.get("mu"), out.get("logvar")
        if recon is not None and mu is not None and logvar is not None:
            recon_l = nn.functional.mse_loss(recon, x)
            kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
            return recon_l + 0.01 * kl
        if recon is not None:
            return nn.functional.mse_loss(recon, x)
    return nn.functional.mse_loss(out, x)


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
        with torch.no_grad():
            out = model(x)
        shape = tuple(out.shape) if torch.is_tensor(out) else {k: tuple(v.shape) for k, v in out.items()}
        print(f"dry_run ok · vae forward {shape}", flush=True)
        return
    data_path = Path(args.data_path)
    df = pd.read_csv(data_path) if data_path.suffix.lower() == ".csv" else pd.read_excel(data_path)
    X = _numeric_x(df, spec)
    idx = np.arange(len(X))
    tr_idx, _ = train_test_split(idx, test_size=0.2, random_state=42)
    hp = json.loads((Path(__file__).parent / "training_hyperparams.json").read_text(encoding="utf-8")) if (
        Path(__file__).parent / "training_hyperparams.json"
    ).exists() else {}
    opt = torch.optim.Adam(model.parameters(), lr=float(hp.get("learning_rate", 1e-3)))
    epochs = int(hp.get("epochs", 5))
    for _ in range(epochs):
        model.train()
        sel = np.random.choice(tr_idx, size=min(64, len(tr_idx)), replace=False)
        xt = torch.tensor(X[sel], dtype=torch.float32)
        opt.zero_grad()
        loss = _vae_loss(model(xt), xt)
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
