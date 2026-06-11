# AI Generated Start
"""Per-experiment code snapshot and top-N weight retention."""

from pathlib import Path

from xagent.m8_sandbox.checkpoint_retention import prune_non_topn_weights, top_experiment_ids_by_score
from xagent.m8_sandbox.code_snapshot import (
    persist_experiment_code_snapshot,
    resolve_code_root,
    weights_present,
)
from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import Task


def test_persist_code_snapshot_and_prune_weights(project_env, monkeypatch):
    pid = "proj_snap01"
    (project_env / "projects" / pid).mkdir(parents=True, exist_ok=True)
    bundle = project_env / "projects" / pid / "code_bundle" / "test_nn"
    bundle.mkdir(parents=True)
    (bundle / "model.py").write_text("class GeneratedModel: pass\n", encoding="utf-8")
    (bundle / "train.py").write_text("# train\n", encoding="utf-8")
    (bundle / "model_structure.txt").write_text("structure v1\n", encoding="utf-8")

    store = ExperimentStore()
    scores = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4]
    eids: list[str] = []
    for i, sc in enumerate(scores):
        eid = f"exp-{i}"
        eids.append(eid)
        store.append_experiment(
            pid,
            {
                "experiment_id": eid,
                "runner_type": "nn",
                "status": "succeeded",
                "primary_score": sc,
                "params_json": {"code_bundle_path": str(bundle)},
            },
        )
        art = artifact_dir(pid, eid)
        art.mkdir(parents=True)
        task = Task(
            id=eid,
            experiment_id=eid,
            project_id=pid,
            runner_type="nn",
            code_bundle_path=str(bundle),
        )
        persist_experiment_code_snapshot(art, task, phase="post_train")
        (art / "model.pt").write_bytes(b"weights")
        (art / "model_bundle").mkdir()
        (art / "model_bundle" / "model.pt").write_bytes(b"weights")

    monkeypatch.setattr(
        "xagent.m8_sandbox.checkpoint_retention.keep_model_weights_top_n",
        lambda _p, **_: 2,
    )
    pruned = prune_non_topn_weights(pid, top_n=2)
    assert len(pruned) == 4
    keep = top_experiment_ids_by_score(pid, 2)
    assert keep == {"exp-0", "exp-1"}
    for eid in eids:
        art = artifact_dir(pid, eid)
        assert resolve_code_root(art) is not None
        assert (art / "code_snapshot" / "model.py").exists()
        if eid in keep:
            assert weights_present(art)
        else:
            assert not weights_present(art)
# AI Generated End
