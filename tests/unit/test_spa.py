# AI Generated Start
from pathlib import Path

from fastapi.testclient import TestClient

from xagent.web.app import create_app, _STATIC_DIR


def test_spa_static_files():
    assert (_STATIC_DIR / "index.html").exists()
    assert (_STATIC_DIR / "js" / "main.js").exists()
    client = TestClient(create_app())
    r = client.get("/")
    assert r.status_code == 200
    assert "X-Agent" in r.text
    assert "工作区" in r.text
    assert "本地上传" in r.text
    r2 = client.get("/static/styles.css")
    assert r2.status_code == 200


def test_project_progress(tmp_path, monkeypatch):
    from xagent.m1_task.project import create_project
    from xagent.shared.config import get_data_lake_path, load_config

    csv = tmp_path / "data.csv"
    csv.write_text("a,b\n1,0\n", encoding="utf-8")
    lake = tmp_path / "lake"
    lake.mkdir()
    cfg = {
        "storage": {"data_lake_path": str(lake), "model_registry_path": str(tmp_path / "reg")},
        "search": {"budget_total": 10},
    }
    monkeypatch.setattr("xagent.shared.config.load_config", lambda *a, **k: cfg)
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.web.progress.load_config", lambda *a, **k: cfg)
    pid = create_project([], str(csv))
    client = TestClient(create_app())
    r = client.get(f"/api/projects/{pid}/progress")
    assert r.status_code == 200
    body = r.json()
    assert body["project_id"] == pid
    assert "workflow" in body and "experiments" in body


def test_create_project_from_path(tmp_path):
    csv = tmp_path / "tiny.csv"
    csv.write_text("a,b\n1,0\n2,1\n", encoding="utf-8")
    client = TestClient(create_app())
    r = client.post("/api/projects/from-path", json={"dataset_path": str(csv)})
    assert r.status_code == 200
    assert r.json()["project_id"].startswith("proj_")
# AI Generated End
