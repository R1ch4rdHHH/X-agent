# AI Generated Start
import pandas as pd

from xagent.web.progress import _baselines_settled, _baseline_progress


def test_baselines_settled_when_all_failed(project_env):
    pid = project_env
    manifest = {"baselines": [{"name": "b1", "type": "nn"}]}
    df = pd.DataFrame(
        [
            {
                "experiment_id": "e1",
                "status": "failed_error",
                "params_json": '{"is_baseline": true, "baseline_name": "b1"}',
            }
        ]
    )
    bl = _baseline_progress(pid, manifest, df)
    assert bl["done"] == 0
    assert _baselines_settled(pid, manifest, df)


def test_baselines_not_settled_when_pending(project_env):
    pid = project_env
    manifest = {"baselines": [{"name": "b1", "type": "nn"}]}
    df = pd.DataFrame()
    assert not _baselines_settled(pid, manifest, df)
# AI Generated End
