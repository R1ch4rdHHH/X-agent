# AI Generated Start
import numpy as np
import pytest

from xagent.shared.training_loss import (
    build_torch_loss,
    default_training_loss,
    normalize_training_loss,
)

torch = pytest.importorskip("torch")


def test_default_binary_bce_auto():
    tl = default_training_loss("binary_classification", fp_cost=5, fn_cost=2000)
    assert tl["kind"] == "bce"
    assert tl["pos_weight"] == "auto"


def test_normalize_rejects_bce_for_multiclass():
    tl = normalize_training_loss(
        "multiclass",
        {"kind": "bce", "class_weight": [1, 2, 3]},
        fp_cost=1,
        fn_cost=1,
    )
    assert tl["kind"] == "cross_entropy"


def test_build_binary_pos_weight_from_cost():
    spec = {
        "task_type": "binary_classification",
        "training_loss": {"kind": "bce", "pos_weight": "auto"},
        "cost_matrix": {
            "false_positive": {"cost": 5},
            "false_negative": {"cost": 2000},
        },
    }
    loss_fn = build_torch_loss(spec)
    logits = torch.randn(8, 1)
    y = torch.randint(0, 2, (8, 1)).float()
    loss = loss_fn(logits, y)
    assert float(loss) >= 0


def test_build_multiclass_cross_entropy_auto_weights():
    spec = {
        "task_type": "multiclass",
        "training_loss": {"kind": "cross_entropy", "class_weight": "auto"},
        "cost_matrix": {
            "false_positive": {"cost": 1},
            "false_negative": {"cost": 1},
        },
    }
    y_train = np.array([0, 0, 0, 1, 2, 2])
    loss_fn = build_torch_loss(spec, y_train=y_train, n_classes=3)
    logits = torch.randn(6, 3)
    y = torch.tensor([0, 0, 0, 1, 2, 2], dtype=torch.long)
    loss = loss_fn(logits, y)
    assert float(loss) >= 0
# AI Generated End
