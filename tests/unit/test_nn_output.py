# AI Generated Start
from pathlib import Path

import pandas as pd

from xagent.shared.nn_output import infer_nn_output_dim


def test_infer_multiclass_from_csv(project_env, tmp_path):
    csv = tmp_path / "raw.csv"
    pd.DataFrame({"species": [0, 1, 2, 0, 1], "a": [1, 2, 3, 4, 5]}).to_csv(csv, index=False)
    pid = "proj_nnout01"
    root = project_env / "projects" / pid
    (root / "uploads").mkdir(parents=True)
    csv.write_text(csv.read_text())
    spec = {"task_type": "multiclass", "data": {"target_column": "species"}}
    assert infer_nn_output_dim(spec, pid) == 3


def test_multiclass_default_without_project():
    assert infer_nn_output_dim({"task_type": "multiclass"}) == 3
# AI Generated End
