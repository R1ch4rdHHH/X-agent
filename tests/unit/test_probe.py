# AI Generated Start
from pathlib import Path

from xagent.m1_task.probe import run_data_probe, run_probe

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def test_run_probe_churn():
    r = run_probe(FIX / "churn_small.csv")
    assert r["row_count"] == 20
    assert r["suggested_target"] == "churn"
    cols = {x["column"] for x in r["leakage_risks"]}
    assert "customer_id" in cols


def test_run_data_probe_persists(project_env):
    pid = "proj_probe01"
    run_data_probe(pid, FIX / "churn_small.csv")
    assert (project_env / "projects" / pid / "data_diagnostic.json").exists()
# AI Generated End
