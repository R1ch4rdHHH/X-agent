# AI Generated Start
from pathlib import Path

from xagent.shared.nn_input_dim import effective_input_dim, resolve_nn_input_dim
from xagent.web.job_records import ACTIVE_STATUSES


def test_active_statuses_imported_in_ui_state():
    import xagent.web.ui_state as ui_state

    assert ui_state.ACTIVE_STATUSES is ACTIVE_STATUSES


def test_resolve_nn_input_dim_for_tensor_project():
    pid = "proj_4b4b96bdb58e"
    root = Path(__file__).resolve().parents[2] / "data_lake" / "projects" / pid
    if not root.is_dir():
        return
    from xagent.m1_task.task_spec import load_task_spec
    from xagent.m2_meta.manifest import load_manifest

    task_spec = load_task_spec(pid) or {}
    manifest = load_manifest(pid) or {}
    dim = resolve_nn_input_dim(pid, task_spec, manifest)
    assert dim == 3


def test_effective_input_dim_prefers_upstream():
    assert (
        effective_input_dim(
            project_id="p",
            task_spec={},
            upstream_dim=7,
            spec_input_dim=3,
            default=8,
        )
        == 7
    )
    assert (
        effective_input_dim(
            project_id="p",
            task_spec={},
            spec_input_dim=5,
            default=8,
        )
        == 5
    )
# AI Generated End
