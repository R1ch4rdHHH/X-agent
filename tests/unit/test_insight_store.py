# AI Generated Start
import pytest

faiss = pytest.importorskip("faiss")

from xagent.shared.stores import InsightStore


def test_insight_faiss(project_env):
    store = InsightStore(project_env)
    pid = "proj_ins"
    emb = [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    store.append_insight(
        pid,
        {"text": "batchnorm helps", "embedding": emb, "source": "modeling_reflection"},
    )
    hits = store.search_similar_insights(pid, emb, top_k=1)
    assert len(hits) == 1
    assert hits[0]["text"] == "batchnorm helps"


def test_embedding_required(project_env):
    store = InsightStore(project_env)
    with pytest.raises(ValueError):
        store.append_insight("p", {"text": "no vec"})
# AI Generated End
