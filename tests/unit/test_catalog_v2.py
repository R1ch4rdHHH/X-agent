# AI Generated Start
"""Unit tests for Model Zoo v2 catalog + model_config."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from xagent.models.catalog.bootstrap import bootstrap_all, ensure_bootstrapped
from xagent.models.catalog.loader import build_model_config_for_template, catalog_entry, list_catalog_templates
from xagent.models.deviation import check_deviation_budget, deviation_budget
from xagent.models.materialize import materialize_bundle
from xagent.models.model_config import ModelConfig
from xagent.shared.llm_coding.contract_verifier import TaskContractVerifier
from xagent.shared.llm_coding.types import RepairContext
from xagent.shared.metrics_eval import evaluate_task_metrics


def test_list_catalog_templates_includes_bootstrapped():
    bootstrap_all()
    templates = list_catalog_templates()
    assert "dragonnet_v1" in templates
    assert "tarnet_v1" in templates
    assert "pt_shards_mmoe_v1" in templates


def test_materialize_dragonnet_bundle(tmp_path: Path):
    mc = build_model_config_for_template(
        "dragonnet_v1",
        name="zoo_test_0",
        input_dim=3,
        out_dim=1,
    )
    out = materialize_bundle(mc, {"task_type": "binary_classification"}, tmp_path / "bundle")
    root = Path(out)
    assert (root / "model.py").exists()
    assert (root / "train.py").exists()
    assert (root / "model_config.yaml").exists()
    assert (root / "editable_manifest.json").exists()
    assert (root / "lineage.json").exists() or "lineage" in (root / "metadata.json").read_text()
    manifest = (root / "editable_manifest.json").read_text(encoding="utf-8")
    assert "_collect_eval" in manifest


@pytest.mark.parametrize("template_id", ["tarnet_v1", "wide_deep_v1", "slearner_v1"])
def test_bootstrap_and_materialize(tmp_path: Path, template_id: str):
    ensure_bootstrapped(template_id)
    mc = build_model_config_for_template(template_id, name="t", input_dim=4, out_dim=1)
    out = materialize_bundle(mc, {"task_type": "binary_classification"}, tmp_path / template_id)
    assert (Path(out) / "model.py").exists()


def test_catalog_entry_has_meta():
    bootstrap_all()
    card = catalog_entry("dragonnet_v1")
    assert card.get("has_starter")
    assert card.get("default_config")


def test_deviation_budget_reject_default():
    b = deviation_budget(baseline=False)
    assert b.on_exceed == "reject"


def test_deviation_budget_exceeded_raises():
    from xagent.models.deviation import DeviationExceeded

    with pytest.raises(DeviationExceeded):
        check_deviation_budget(
            lines_model=9999,
            lines_train=0,
            level="rewrite_model",
            rationale="test",
            baseline=True,
        )


def test_evaluate_qini_2d_y_true():
    import numpy as np

    y_true = np.array([[1.0, 0.0], [0.0, 6.0], [1.0, 6.0], [0.0, 0.0]])
    y_pred = np.array([0.9, 0.1, 0.8, 0.2])
    spec = {
        "primary_metric": "custom_cost",
        "cost_function_definition": (
            "import numpy as np\n"
            "def cost_function(y_true, y_pred):\n"
            "    y_true = np.array(y_true)\n"
            "    if y_true.ndim == 1 or y_true.shape[1] < 2:\n"
            "        return 0.0\n"
            "    return float(np.mean(y_pred))\n"
        ),
    }
    m = evaluate_task_metrics(y_true, y_pred, spec)
    assert m["primary_score"] != 0.0 or m["final_cost"] != 0.0


def test_task_contract_uplift_requires_causal(tmp_path: Path):
    mc = build_model_config_for_template("dragonnet_v1", name="x", input_dim=3)
    out = materialize_bundle(
        mc,
        {"task_type": "binary_classification", "cost_function_definition": "qini"},
        tmp_path / "b",
    )
    cfg = yaml.safe_load((Path(out) / "model_config.yaml").read_text(encoding="utf-8"))
    cfg.setdefault("evaluation", {})["uplift_score"] = "mu1_minus_mu0"
    (Path(out) / "model_config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    ctx = RepairContext(bundle_dir=out, task_spec={"project_id": "nonexistent_proj"}, project_id="nonexistent_proj")
    with pytest.raises(Exception):
        TaskContractVerifier().check(ctx)


def test_causal_training_loss():
    import torch
    from xagent.shared.causal_training import dragonnet_factual_loss

    out = {"mu0": torch.zeros(4, 1), "mu1": torch.ones(4, 1)}
    y = torch.zeros(4, 1)
    t = torch.tensor([[0.0], [1.0], [0.0], [1.0]])
    loss = dragonnet_factual_loss(out, y, t)
    assert float(loss.item()) >= 0.0
# AI Generated End
