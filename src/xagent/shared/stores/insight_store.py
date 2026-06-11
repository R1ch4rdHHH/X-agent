# AI Generated Start
"""M10 InsightStore + FAISS (ADR-011)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pandas as pd

from xagent.shared.config import get_data_lake_path, load_config
from xagent.shared.stores.faiss_index import FaissInsightIndex

COLS = ["insight_id", "project_id", "created_at", "text", "embedding", "source"]


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


class InsightStore:
    def __init__(self, base_path: str | Path | None = None) -> None:
        if base_path is None:
            base_path = get_data_lake_path(load_config())
        self.base_path = Path(base_path)

    def _insights_path(self, project_id: str) -> Path:
        return self.base_path / "projects" / project_id / "insights" / "insights.parquet"

    def _faiss(self, project_id: str) -> FaissInsightIndex:
        cfg = load_config()
        dim = int(cfg.get("embedding", {}).get("dimension", 384))
        return FaissInsightIndex(self._insights_path(project_id).parent, dimension=dim, config=cfg)

    def append_insight(self, project_id: str, insight: dict[str, Any]) -> str:
        if "embedding" not in insight or not insight["embedding"]:
            raise ValueError("insight.embedding required (ADR-011)")
        emb = [float(x) for x in insight["embedding"]]
        row = {
            "insight_id": insight.get("insight_id") or str(uuid.uuid4()),
            "project_id": project_id,
            "created_at": insight.get("created_at") or _now(),
            "text": insight["text"],
            "embedding": emb,
            "source": insight.get("source", "modeling_reflection"),
        }
        ts = pd.Timestamp(row["created_at"])
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        row["created_at"] = ts
        path = self._insights_path(project_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        new_df = pd.DataFrame([{c: row[c] for c in COLS}])
        if path.exists():
            out = pd.concat([pd.read_parquet(path), new_df], ignore_index=True)
        else:
            out = new_df
        out.to_parquet(path, index=False)
        self._faiss(project_id).rebuild(
            out["insight_id"].tolist(),
            out["embedding"].tolist(),
        )
        return str(row["insight_id"])

    def get_insights(self, project_id: str, top_k: int = 5) -> pd.DataFrame:
        path = self._insights_path(project_id)
        if not path.exists():
            return pd.DataFrame(columns=COLS)
        df = pd.read_parquet(path)
        return df.sort_values("created_at", ascending=False).head(top_k)

    def search_similar_insights(
        self, project_id: str, query_embedding: list[float], top_k: int = 3
    ) -> list[dict[str, Any]]:
        path = self._insights_path(project_id)
        if not path.exists():
            return []
        df = pd.read_parquet(path)
        hits = self._faiss(project_id).search(query_embedding, top_k=top_k)
        id_to_row = {r["insight_id"]: r for _, r in df.iterrows()}
        return [
            {"insight_id": iid, "score": score, **id_to_row[iid]}
            for iid, score in hits
            if iid in id_to_row
        ]
# AI Generated End
