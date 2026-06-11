# AI Generated Start
"""Unified baseline = Model Zoo round-0."""

from xagent.m1_task.task_spec import write_task_spec
from xagent.m2_meta.baseline_strategy import build_baseline_entries, default_baseline_strategy
from xagent.m2_meta.baselines import ensure_baselines_for_project
from xagent.m2_meta.manifest import ensure_manifest_for_project
from xagent.m6_loop.directive import _coerce_action_for_baseline
from xagent.models.experiment_planner import PlanMode, build_baseline_model_config, plan_experiment_configs
from xagent.models.experiment_planner import make_baseline_directive
from xagent.models.template_resolve import resolve_template_id
from xagent.shared.stores import ExperimentStore
def test_causal_baseline_uses_dragonnet(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_bl_zoo_causal"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    ts = {
        "version": 1,
        "project_id": pid,
        "task_type": "binary_classification",
        "modeling_paradigm": "causal",
        "model": {"template_id": "dragonnet_v1"},
        "data": {"target_column": "target"},
        "causal": {"treatment_column": "t", "outcome_column": "target"},
        "primary_metric": "qini",
    }
    write_task_spec(pid, ts)
    from xagent.m2_meta.manifest import write_manifest
    from xagent.m2_meta.baseline_strategy import merge_baseline_strategy_into_manifest

    write_manifest(
        pid,
        merge_baseline_strategy_into_manifest(
            {
                "task_summary": "causal test",
                "modeling_bias": "nn_friendly",
                "nn_input_schema": {
                    "input_dim": 3,
                    "feature_columns": [],
                    "encoding_notes": "",
                    "input_dim_rationale": "t",
                },
            },
            pid,
            ts,
        ),
    )
    bl = ensure_baselines_for_project(pid)
    zoo = [b for b in bl if b.get("type") == "zoo"]
    assert zoo
    assert zoo[0]["template_id"] == "dragonnet_v1"
    assert not any(b.get("type") == "ml" for b in bl)


def test_csv_discriminative_has_xgboost_and_zoo(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_bl_zoo_csv"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "uploads").mkdir()
    (root / "uploads" / "raw.csv").write_text("a,b,target\n1,2,0\n", encoding="utf-8")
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
    ensure_manifest_for_project(pid)
    bl = ensure_baselines_for_project(pid)
    types = {b.get("type") for b in bl}
    assert "ml" in types
    assert "zoo" in types


def test_baseline_plan_no_mutations(project_env):
    ts = {
        "task_type": "binary_classification",
        "modeling_paradigm": "causal",
        "model": {"template_id": "dragonnet_v1"},
        "causal": {"treatment_column": "t", "outcome_column": "y"},
    }
    cfg = build_baseline_model_config(
        "dragonnet_v1",
        name="zoo_dragonnet_v1_baseline",
        input_dim=5,
        out_dim=1,
        task_spec=ts,
    )
    assert cfg.use_starter == "config_only"
    assert not (cfg.coding_brief or "").strip()
    directive = make_baseline_directive(template_id="dragonnet_v1")
    configs = plan_experiment_configs(
        "",
        ts,
        directive,
        input_dim=5,
        out_dim=1,
        plan_mode=PlanMode.BASELINE,
    )
    assert len(configs) == 1


def test_coerce_generate_initial_when_baseline_exists():
    assert _coerce_action_for_baseline("generate_initial", None, has_baseline=True) == "mutate"
    assert _coerce_action_for_baseline("generate_initial", "exp-1", has_baseline=True) == "generate_initial"


def test_find_baseline_experiment_id(project_env):
    from xagent.m2_meta.baseline_experiments import find_baseline_experiment_id

    pid = "proj_bl_find_exp"
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-bl-zoo",
            "runner_type": "nn",
            "status": "succeeded",
            "params_json": {
                "is_baseline": True,
                "baseline_name": "zoo_dragonnet_v1",
                "template_id": "dragonnet_v1",
            },
        },
    )
    assert find_baseline_experiment_id(pid) == "exp-bl-zoo"

# AI Generated End
