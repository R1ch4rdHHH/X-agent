# AI Generated Start
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from xagent.web.app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    lake = tmp_path / "lake"
    lake.mkdir()
    cfg = {
        "storage": {"data_lake_path": str(lake), "model_registry_path": str(tmp_path / "reg")},
        "search": {"budget_total": 10},
    }
    _cfg = lambda *a, **k: cfg
    monkeypatch.setattr("xagent.shared.config.load_config", _cfg)
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.web.progress.load_config", _cfg)
    llm_task = '{"task_type":"binary_classification","target_column":"churn","positive_label":1,"primary_metric":"custom_cost","cost_function_definition":"fp*5+fn*2000"}'
    llm_intent = (
        '{"intent_summary":"测试","business_goal":"预测",'
        '"cost_matrix":{"false_positive":{"description":"fp","cost":5},'
        '"false_negative":{"description":"fn","cost":2000}},'
        '"deployment":"batch","constraints":[],"suggested_task_type":"binary_classification","confidence":0.9,"rationale":"ok"}'
    )
    monkeypatch.setattr("xagent.m1_task.task_spec.chat_completion", lambda m: llm_task)
    monkeypatch.setattr("xagent.m1_task.intent.chat_completion", lambda m: llm_intent)
    return TestClient(create_app())


def test_create_and_list_session(client, tmp_path):
    csv = tmp_path / "d.csv"
    csv.write_text("a,b\n1,0\n2,1\n3,0\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post("/api/sessions", files={"file": ("d.csv", f, "text/csv")})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    lst = client.get("/api/sessions").json()
    assert any(x["session_id"] == sid for x in lst["active"])
    detail = client.get(f"/api/sessions/{sid}").json()
    assert detail["workflow_state"] == "awaiting_intent"
    assert detail["intent_required"] is True
    assert detail["has_task_spec"] is False
    assert "activity_log" in detail

    ar = client.post(
        f"/api/sessions/{sid}/intent/analyze",
        json={
            "model_paradigm": "discriminative",
            "task_family": "classification",
            "business_goal_text": "预测目标列",
        },
    )
    assert ar.status_code == 200
    draft = ar.json()["draft"]
    client.put(f"/api/sessions/{sid}/intent", json={"profile": draft})
    gr = client.post(f"/api/sessions/{sid}/task-spec/generate")
    assert gr.status_code == 200
    detail2 = client.get(f"/api/sessions/{sid}").json()
    assert detail2["has_task_spec"] is True
    assert detail2["intent_completed"] is True
# AI Generated End
