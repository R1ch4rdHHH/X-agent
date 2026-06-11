# AI Generated Start
"""Short-TTL cache for experiment parquet reads (P2 experiment index lite)."""

from __future__ import annotations

import pandas as pd

from xagent.shared.stores import ExperimentStore
from xagent.web.read_cache import cached_get, invalidate


def _experiment_ttl_sec() -> float:
    from xagent.shared.config import load_config

    return float((load_config().get("web") or {}).get("experiment_cache_ttl_sec") or 3.0)


def get_experiments_df(project_id: str, *, ttl_sec: float | None = None) -> pd.DataFrame:
    ttl = _experiment_ttl_sec() if ttl_sec is None else ttl_sec
    key = f"exp_df:{project_id}"
    df = cached_get(key, ttl, lambda: ExperimentStore().get_experiments(project_id))
    return df.copy()


def invalidate_experiments(project_id: str) -> None:
    invalidate(f"exp_df:{project_id}")
# AI Generated End
