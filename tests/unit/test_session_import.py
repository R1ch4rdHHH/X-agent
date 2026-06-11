# AI Generated Start
"""Session import API helpers."""

import json
from pathlib import Path

import yaml

from xagent.m1_task.intent import confirm_business_intent, save_intent_draft
from xagent.m1_task.task_spec import write_task_spec
from xagent.m11_workflow.engine import get_project_state
from xagent.shared.types import ProjectState
from xagent.web.session_import import create_session_from_import, list_importable_sessions
from xagent.web.sessions import write_session_meta


def test_list_importable_includes_intent_with_manifest(project_env):
    pid_ok = "proj_import_ok"
    pid_manifest = "proj_import_manifest"
    root_ok = project_env / "projects" / pid_ok
    root_manifest = project_env / "projects" / pid_manifest
    root_ok.mkdir(parents=True)
    root_manifest.mkdir(parents=True)
    (root_ok / "uploads").mkdir()
    (root_ok / "uploads" / "raw.csv").write_text("a,b,target\n1,2,0\n", encoding="utf-8")
    (root_manifest / "uploads").mkdir()
    (root_manifest / "uploads" / "raw.csv").write_text("a,b,target\n1,2,0\n", encoding="utf-8")

    draft = {
        "model_paradigm": "discriminative",
        "task_family": "classification",
        "business_goal": "test goal",
        "business_goal_original": "test goal",
    }
    save_intent_draft(pid_ok, draft)
    confirm_business_intent(pid_ok, draft)
    save_intent_draft(pid_manifest, draft)
    confirm_business_intent(pid_manifest, draft)

    write_session_meta(
        pid_ok,
        dataset_name="ok",
        source="upload",
        dataset_path=str((root_ok / "uploads" / "raw.csv").resolve()),
    )
    write_session_meta(
        pid_manifest,
        dataset_name="manifest",
        source="upload",
        dataset_path=str((root_manifest / "uploads" / "raw.csv").resolve()),
    )
    (root_manifest / "initial_search_manifest.yaml").write_text(
        "task_summary: x\nmodeling_bias: hybrid\nnn_input_schema:\n  input_dim: 2\n",
        encoding="utf-8",
    )

    ids = {s["session_id"] for s in list_importable_sessions()}
    assert pid_ok in ids
    assert pid_manifest in ids


def test_create_session_from_import_intent_only(project_env):
    pid_src = "proj_import_src"
    root = project_env / "projects" / pid_src
    root.mkdir(parents=True)
    csv = root / "uploads" / "raw.csv"
    csv.parent.mkdir(parents=True)
    csv.write_text("a,b,target\n1,2,0\n3,4,1\n", encoding="utf-8")
    draft = {
        "model_paradigm": "causal",
        "task_family": "classification",
        "business_goal": "uplift test",
        "business_goal_original": "uplift test",
        "preferred_template_id": "dragonnet_v1",
    }
    save_intent_draft(pid_src, draft)
    confirm_business_intent(pid_src, draft)
    write_session_meta(
        pid_src,
        dataset_name="src",
        source="upload",
        dataset_path=str(csv.resolve()),
    )

    detail = create_session_from_import(pid_src, display_name="cloned run")
    new_id = str(detail.get("session_id") or detail.get("project_id"))
    assert new_id != pid_src
    assert detail.get("skip_to_task_spec") is True
    assert detail.get("skip_to_manifest") is False
    assert (project_env / "projects" / new_id / "business_intent.json").is_file()
    intent = json.loads((project_env / "projects" / new_id / "business_intent.json").read_text(encoding="utf-8"))
    assert intent.get("intent_completed") is True
    assert intent.get("model_paradigm") == "causal"
    assert not (project_env / "projects" / new_id / "initial_search_manifest.yaml").exists()
    assert get_project_state(new_id) == ProjectState.TASK_DEFINE


def test_create_session_from_import_with_task_spec(project_env):
    pid_src = "proj_import_spec_src"
    root = project_env / "projects" / pid_src
    root.mkdir(parents=True)
    csv = root / "uploads" / "raw.csv"
    csv.parent.mkdir(parents=True)
    csv.write_text("a,b,target\n1,2,0\n", encoding="utf-8")
    draft = {
        "model_paradigm": "discriminative",
        "task_family": "classification",
        "business_goal": "spec import",
        "business_goal_original": "spec import",
    }
    save_intent_draft(pid_src, draft)
    confirm_business_intent(pid_src, draft)
    write_session_meta(
        pid_src,
        dataset_name="src",
        source="upload",
        dataset_path=str(csv.resolve()),
    )
    write_task_spec(pid_src, {"project_id": pid_src, "version": 1, "task_type": "binary_classification"})
    (root / "initial_search_manifest.yaml").write_text(
        "task_summary: old\nmodeling_bias: hybrid\nnn_input_schema:\n  input_dim: 2\n",
        encoding="utf-8",
    )

    detail = create_session_from_import(pid_src)
    new_id = str(detail.get("session_id") or detail.get("project_id"))
    assert detail.get("skip_to_manifest") is True
    assert get_project_state(new_id) == ProjectState.MANIFEST_READY
    spec = yaml.safe_load((project_env / "projects" / new_id / "task_spec.yaml").read_text(encoding="utf-8"))
    assert spec.get("task_type") == "binary_classification"
    assert not (project_env / "projects" / new_id / "initial_search_manifest.yaml").exists()

# AI Generated End
