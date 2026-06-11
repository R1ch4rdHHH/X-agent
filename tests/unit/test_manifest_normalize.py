# AI Generated Start
import pandas as pd

from xagent.m2_meta.manifest import (
    MANIFEST_SYSTEM_PROMPT,
    build_manifest_llm_messages,
    default_baselines,
    ensure_manifest_normalized,
    is_executable_baseline,
    normalize_manifest,
)


def test_manifest_llm_prompt_includes_contract():
    spec = {
        "task_type": "binary_classification",
        "data": {"target_column": "churn"},
        "constraints": {"forbidden_features": ["customer_id"]},
    }
    df = pd.DataFrame({"age": [1, 2], "churn": [0, 1]})
    msgs = build_manifest_llm_messages(spec, df, diagnostic={}, input_dim=1)
    assert msgs[0]["role"] == "system"
    assert "baselines" not in MANIFEST_SYSTEM_PROMPT or "不要输出 baselines" in MANIFEST_SYSTEM_PROMPT
    user = msgs[1]["content"]
    assert "output_contract" in user
    assert "example_baselines" in user
    assert "architecture_dsl_contract" in user
    assert "model_name" in user


def test_reject_llm_style_baselines():
    from xagent.m2_meta.baselines import normalize_baselines

    raw = [
        {"model_name": "LogisticRegression", "rationale": "x"},
        {"model_name": "DecisionTree", "rationale": "y"},
    ]
    fixed = normalize_baselines(raw, input_dim=2)
    assert len(fixed) >= 2
    assert all(is_executable_baseline(b) for b in fixed)
    names = {b["name"] for b in fixed}
    assert "xgboost_baseline" in names
    assert any(n.startswith("zoo_") for n in names)


def test_ensure_manifest_normalized_writes(tmp_path, monkeypatch):
    pid = "proj_manifest_norm"
    lake = tmp_path / "lake"
    root = lake / "projects" / pid
    root.mkdir(parents=True)
    (root / "initial_search_manifest.yaml").write_text(
        "baselines:\n- model_name: A\n- model_name: B\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: lake)
    monkeypatch.setattr("xagent.shared.paths.get_data_lake_path", lambda *a, **k: lake)
    m, changed = ensure_manifest_normalized(pid)
    assert changed is True
    assert m is not None
    assert "baselines" not in m
    from xagent.m2_meta.baselines import load_baselines_list

    bl = load_baselines_list(pid)
    assert any(n.startswith("zoo_") or n == "xgboost_baseline" for n in {b["name"] for b in bl})
# AI Generated End
