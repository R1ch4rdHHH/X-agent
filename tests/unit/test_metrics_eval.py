# AI Generated Start
import numpy as np

from xagent.shared.metrics_eval import evaluate_task_metrics


def test_expression_style_cost():
    spec = {
        "primary_metric": "custom_cost",
        "cost_function_definition": (
            "fp_cost = 5\nfn_cost = 2000\n"
            "fp = ((y_true == 0) & (y_pred == 1)).sum()\n"
            "fn = ((y_true == 1) & (y_pred == 0)).sum()\n"
            "fp * fp_cost + fn * fn_cost"
        ),
    }
    y_true = np.array([1, 0, 1, 0])
    y_pred = np.array([1, 1, 0, 0])
    m = evaluate_task_metrics(y_true, y_pred, spec)
    assert m["fp"] == 1
    assert m["fn"] == 1
    assert m["final_cost"] == 2005.0
    assert m["primary_score"] == -2005.0


def test_f1_macro_primary_metric():
    spec = {"primary_metric": "f1_macro", "cost_function_definition": "这不是 Python 代码"}
    y_true = np.array([0, 1, 2, 0, 1, 2])
    y_pred = np.array([0, 1, 2, 0, 2, 1])
    m = evaluate_task_metrics(y_true, y_pred, spec)
    assert "f1_macro" in m
    assert 0 <= m["primary_score"] <= 1


def test_function_style_cost():
    spec = {
        "primary_metric": "custom_cost",
        "cost_function_definition": (
            "def cost_function(y_true, y_pred):\n"
            "    fp = ((y_true == 0) & (y_pred == 1)).sum()\n"
            "    return fp * 10\n"
        ),
    }
    y_true = np.array([0, 0, 1])
    y_pred = np.array([1, 0, 1])
    m = evaluate_task_metrics(y_true, y_pred, spec)
    assert m["final_cost"] == 10.0
# AI Generated End
