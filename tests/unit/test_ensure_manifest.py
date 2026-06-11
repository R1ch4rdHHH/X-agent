# AI Generated Start
from pathlib import Path

from xagent.m11_workflow.engine import get_project_state
from xagent.m1_task.task_spec import write_task_spec
from xagent.m2_meta.manifest import ensure_manifest_for_project, load_manifest
from xagent.shared.types import ProjectState
from xagent.m11_workflow.engine import transition


def test_ensure_manifest_creates_file(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_ensure_man01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "uploads").mkdir()
    (root / "uploads" / "raw.csv").write_text("a,b,target\n1,2,0\n3,4,1\n", encoding="utf-8")
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"target_column": "target"},
            "primary_metric": "custom_cost",
            "cost_function_definition": "0",
        },
    )
    transition(pid, ProjectState.TASK_DEFINE, "test")
    assert load_manifest(pid) is None
    m = ensure_manifest_for_project(pid)
    assert m is not None
    assert "baselines" not in m
    assert (root / "initial_search_manifest.yaml").exists()
    from xagent.m2_meta.baselines import ensure_baselines_for_project, load_baselines_list

    bl = ensure_baselines_for_project(pid)
    assert len(bl) >= 2
    assert len(load_baselines_list(pid)) >= 2


def test_ensure_manifest_multiclass_nn_output_dim(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_ensure_man_multi"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "uploads").mkdir()
    (root / "uploads" / "raw.csv").write_text(
        "a,b,target\n1,2,0\n3,4,1\n5,6,2\n",
        encoding="utf-8",
    )
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "multiclass",
            "data": {"target_column": "target"},
            "primary_metric": "f1_macro",
            "cost_function_definition": "0",
        },
    )
    transition(pid, ProjectState.TASK_DEFINE, "test")
    ensure_manifest_for_project(pid)
    from xagent.m2_meta.baselines import ensure_baselines_for_project

    bl = ensure_baselines_for_project(pid)
    zoo = next(b for b in bl if b.get("type") == "zoo")
    assert zoo.get("template_id")
    from xagent.shared.nn_output import infer_nn_output_dim
    from xagent.m1_task.task_spec import load_task_spec

    assert infer_nn_output_dim(load_task_spec(pid) or {}, pid) >= 2
# AI Generated End
