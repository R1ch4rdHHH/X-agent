# AI Generated Start
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from xagent.m1_task.datasource import list_configured_datasources, materialize_datasource
from xagent.web.app import create_app


@pytest.fixture
def datasource_config(tmp_path, monkeypatch):
    csv_src = Path(__file__).resolve().parents[1] / "fixtures" / "data" / "churn_small.csv"
    if not csv_src.exists():
        pytest.skip("churn_small.csv missing")
    cfg = {
        "storage": {"data_lake_path": str(tmp_path / "lake"), "model_registry_path": str(tmp_path / "reg")},
        "datasources": {
            "test_file": {
                "type": "file",
                "label": "Test CSV",
                "path": str(csv_src),
            }
        },
    }
    monkeypatch.setattr("xagent.m1_task.datasource.load_config", lambda *a, **k: cfg)
    monkeypatch.setattr("xagent.shared.config.load_config", lambda *a, **k: cfg)
    return cfg


def test_list_and_materialize_file(datasource_config):
    catalog = list_configured_datasources()
    assert len(catalog) == 1
    assert catalog[0]["type"] == "file"
    path, meta, kind = materialize_datasource("test_file")
    assert kind == "file"
    assert path.is_file()
    assert "datasource_path" in meta


def test_create_session_from_datasource(datasource_config, tmp_path, monkeypatch):
    lake = Path(datasource_config["storage"]["data_lake_path"])
    lake.mkdir(parents=True)
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.web.sessions.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})

    client = TestClient(create_app())
    r = client.post(
        "/api/sessions/from-datasource",
        json={"datasource_id": "test_file", "display_name": "ds test"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["session_id"].startswith("proj_")
# AI Generated End
