# AI Generated Start
import pandas as pd

from xagent.shared.feature_pipeline import fit_transform_features, normalize_feature_pipeline


def test_default_scale_numeric_only():
    df = pd.DataFrame(
        {
            "species": [0, 1, 2, 0, 1, 2],
            "sepal_length": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "sepal_width": [0.5, 1.5, 2.5, 3.5, 4.5, 5.5],
        }
    )
    spec = {
        "task_type": "multiclass",
        "data": {"target_column": "species"},
        "constraints": {"forbidden_features": []},
        "feature_pipeline": normalize_feature_pipeline(None, has_categorical=False),
    }
    X, _, names = fit_transform_features(df, spec)
    assert X.shape[0] == 6
    assert len(names) == 2


def test_interaction_pairs():
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6], "c": [0, 1, 0]})
    spec = {
        "task_type": "regression",
        "data": {"target_column": "c"},
        "feature_pipeline": {
            "version": 1,
            "steps": [
                {"op": "interaction", "pairs": [["a", "b"]]},
                {"op": "scale", "columns": "auto", "method": "standard"},
            ],
        },
    }
    X, _, names = fit_transform_features(df, spec)
    assert "a_x_b" in names
# AI Generated End
