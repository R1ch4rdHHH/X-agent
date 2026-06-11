# AI Generated Start
import json

from xagent.m5_reflection.search_summary import generate_search_summary, load_search_summary, summary_path
from xagent.shared.llm_trace import append_llm_trace
from xagent.web.sessions import write_session_meta


def test_generate_search_summary_without_llm(project_env, monkeypatch):
    pid = "proj_summary01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    write_session_meta(pid, dataset_name="demo.csv", source="upload")
    append_llm_trace(
        pid,
        module="m6",
        label="propose",
        messages=[{"role": "user", "content": "test prompt"}],
        response="test response",
    )

    def _fake_chat(*_a, **_k):
        return "## 总结\n\n测试总结正文。"

    monkeypatch.setattr("xagent.shared.llm_client.chat_completion", _fake_chat)
    doc = generate_search_summary(pid, force=True)
    assert doc["status"] == "ready"
    assert "总结" in doc["markdown"]
    assert load_search_summary(pid) is not None
    assert summary_path(pid).is_file()


def test_load_missing_summary_returns_none(project_env):
    assert load_search_summary("proj_no_summary_xyz") is None


def test_api_search_summary_missing_returns_200(project_env):
    from fastapi.testclient import TestClient

    from xagent.web.app import create_app

    pid = "proj_summary_api01"
    (project_env / "projects" / pid).mkdir(parents=True)
    client = TestClient(create_app())
    res = client.get(f"/api/projects/{pid}/search-summary")
    assert res.status_code == 200
    body = res.json()
    assert body["generated"] is False
    assert body["summary"] is None
# AI Generated End
