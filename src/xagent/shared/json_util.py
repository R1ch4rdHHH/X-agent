# AI Generated Start
"""JSON-safe conversion for pandas/numpy/datetime values."""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any


def sanitize_for_json(obj: Any) -> Any:
    """Recursively convert values to JSON-serializable types."""
    if obj is None:
        return None
    if isinstance(obj, (str, bool, int)):
        return obj
    if isinstance(obj, float):
        return None if math.isnan(obj) or math.isinf(obj) else obj

    try:
        import numpy as np
        import pandas as pd

        if isinstance(obj, pd.Timestamp):
            return obj.isoformat()
        if isinstance(obj, np.ndarray):
            return sanitize_for_json(obj.tolist())
        if isinstance(obj, pd.Series):
            return sanitize_for_json(obj.to_dict())
        if isinstance(obj, np.generic):
            val = obj.item()
            return sanitize_for_json(val)
    except ImportError:
        np = None  # type: ignore
        pd = None  # type: ignore

    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    # AI Generated Start
    if isinstance(obj, Path):
        return str(obj)
    # AI Generated End
    if isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(v) for v in obj]

    try:
        import pandas as pd

        if obj is pd.NA:
            return None
    except ImportError:
        pass

    return obj


def dumps_json(obj: Any, **kwargs: Any) -> str:
    return json.dumps(sanitize_for_json(obj), **kwargs)
# AI Generated End
