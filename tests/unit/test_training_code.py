# AI Generated Start
import uuid

from xagent.m4_codegen.compile import compile_and_validate
from xagent.shared.stores import ExperimentStore
from xagent.web.training_code import get_training_code_payload
from tests.unit.test_dsl_compile import _simple_mlp


def test_training_code_payload_nn(tmp_path):
    dsl = _simple_mlp()
    bundle = str(tmp_path / "bundle")
    compile_and_validate(dsl, {"task_type": "binary_classification"}, bundle)
    pid = "proj_traincode01"
    eid = str(uuid.uuid4())
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": eid,
            "runner_type": "nn",
            "status": "running",
            "params_json": {"code_bundle_path": bundle},
        },
    )
    payload = get_training_code_payload(pid, eid)
    assert payload["code_bundle_path"]
    assert "model.py" in payload["files"]
    assert "train.py" in payload["files"]
    assert "模型结构" in payload["model_structure"] or "test_mlp" in payload["model_structure"]
# AI Generated End
