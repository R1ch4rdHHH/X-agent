# AI Generated Start
import pytest

from xagent.shared.config import get_data_lake_path


@pytest.fixture
def project_env(tmp_path, monkeypatch):
    lake = tmp_path / "data_lake"
    lake.mkdir()
    monkeypatch.setenv("XAGENT_DATA_LAKE", str(lake))
    cfg = {
        "storage": {"data_lake_path": str(lake), "model_registry_path": str(tmp_path / "registry")},
        "embedding": {"dimension": 8},
        "search": {"budget_total": 50, "stagnation_rounds": 10},
        "execution": {
            "use_mock_executor": True,
            "conda_env_name": "gpt1",
            "sandbox_type": "conda",
            "max_task_timeout_seconds": 120,
        },
        "workflow": {"task_review_after_baseline": False},
    }
    _cfg = lambda *a, **k: cfg
    monkeypatch.setattr("xagent.shared.config.load_config", _cfg)
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.shared.stores.faiss_index.load_config", _cfg)
    monkeypatch.setattr("xagent.shared.stores.insight_store.load_config", _cfg)
    monkeypatch.setattr("xagent.shared.embedding.load_config", _cfg)
    for mod in (
        "xagent.m5_reflection.insights",
        "xagent.m6_loop.directive",
        "xagent.m11_workflow.engine",
        "xagent.m7_dispatch.runner",
    ):
        monkeypatch.setattr(f"{mod}.load_config", _cfg)
    return lake
# AI Generated End
