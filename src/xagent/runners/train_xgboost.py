# AI Generated Start
"""ADR-010: ML baseline runner — tabular CSV training."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from tqdm import tqdm

from xagent.shared.feature_pipeline import fit_feature_pipeline, save_pipeline_state, transform_with_state
from xagent.shared.metrics_eval import evaluate_task_metrics
from xagent.shared.train_progress import log_line, report_progress


def _read_frame(data_path: Path) -> pd.DataFrame:
    if data_path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(data_path)
    return pd.read_csv(data_path)


def _target_series(df: pd.DataFrame, spec: dict) -> pd.Series:
    target = spec.get("data", {}).get("target_column", "target")
    y = df[target]
    if spec.get("task_type") == "binary_classification":
        return (y == spec.get("data", {}).get("positive_label", 1)).astype(int)
    return y


def _prepare_xy(df: pd.DataFrame, spec: dict, tr_idx, te_idx):
    y = _target_series(df, spec)
    state = fit_feature_pipeline(df.iloc[tr_idx], spec)
    Xtr, _ = transform_with_state(df.iloc[tr_idx], spec, state)
    Xte, _ = transform_with_state(df.iloc[te_idx], spec, state)
    return Xtr, Xte, y.iloc[tr_idx], y.iloc[te_idx], state


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--data_path", default="")
    parser.add_argument("--project_id", default="")
    parser.add_argument("--experiment_id", default="")
    parser.add_argument("--task_spec", default="")
    parser.add_argument("--config_json", default="{}")
    args = parser.parse_args()
    cfg = json.loads(args.config_json or "{}")
    if args.dry_run:
        print("xgboost dry_run ok", cfg)
        return 0

    steps = tqdm(
        ["load", "split", "train", "eval", "save"],
        desc="XGBoost 基线",
        file=sys.stdout,
        mininterval=0.3,
    )
    spec_path = Path(args.task_spec)
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}

    fp_state = None
    for step in steps:
        if step == "load":
            report_progress(10, "加载数据")
            df = _read_frame(Path(args.data_path))
        elif step == "split":
            report_progress(25, "划分数据集")
            idx = np.arange(len(df))
            tr_idx, te_idx = train_test_split(
                idx,
                test_size=float(spec.get("test_size", 0.2)),
                random_state=int(spec.get("random_seed", 42)),
            )
            Xtr, Xte, ytr, yte, fp_state = _prepare_xy(df, spec, tr_idx, te_idx)
        elif step == "train":
            report_progress(40, "训练模型")
            try:
                import xgboost as xgb

                model = xgb.XGBClassifier(
                    max_depth=int(cfg.get("max_depth", 4))
                    if not isinstance(cfg.get("max_depth"), list)
                    else 4,
                    learning_rate=0.1,
                    n_estimators=int(cfg.get("n_estimators", 20)),
                    eval_metric="logloss",
                )
                model.fit(Xtr, ytr)
            except ImportError:
                from sklearn.linear_model import LogisticRegression

                log_line("xgboost 未安装，回退 LogisticRegression")
                model = LogisticRegression(max_iter=200)
                model.fit(Xtr, ytr)
            print("=" * 60, flush=True)
            print("模型结构 (ML 基线)", flush=True)
            print("=" * 60, flush=True)
            print(model, flush=True)
            print("=" * 60, flush=True)
        elif step == "eval":
            report_progress(75, "评估")
            pred = model.predict(Xte)
            metrics = evaluate_task_metrics(yte.to_numpy(), pred, spec)
            acc = float(metrics.get("accuracy", accuracy_score(yte, pred)))
            if "accuracy" not in metrics:
                metrics["accuracy"] = acc
        elif step == "save":
            report_progress(90, "保存模型与指标")
            import joblib

            joblib.dump(model, Path.cwd() / "model.pkl")
            if fp_state is not None:
                save_pipeline_state(Path.cwd() / "feature_pipeline.json", fp_state)
            Path("metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
            report_progress(100, "完成")
            print(f"eval/cost: {metrics.get('final_cost', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
# AI Generated End
