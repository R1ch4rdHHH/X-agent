# AI Generated Start
"""Load tabular data from configured or inline database connections."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd

from xagent.shared.config import _resolve_env, load_config, project_root

_TABLE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)?$")
_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|merge|call|exec)\b",
    re.I,
)
_DIALECT_DRIVERS = {
    "mysql": "mysql+pymysql",
    "postgresql": "postgresql+psycopg2",
    "postgres": "postgresql+psycopg2",
    "sqlite": "sqlite",
}


def _normalize_entry(raw: dict[str, Any]) -> dict[str, Any]:
    out = dict(raw)
    for key in ("url", "user", "password", "host", "database", "path"):
        val = out.get(key)
        if isinstance(val, str):
            out[key] = _resolve_env(val)
    return out


def _resolve_data_path(path_str: str) -> Path:
    p = Path(path_str).expanduser()
    if not p.is_absolute():
        p = project_root() / p
    return p.resolve()


def get_datasource_entry(datasource_id: str) -> dict[str, Any]:
    cfg = load_config()
    block = cfg.get("datasources") or {}
    if datasource_id not in block or not isinstance(block[datasource_id], dict):
        raise ValueError(f"未找到数据源配置: {datasource_id}，请在 config.yaml 的 datasources 中添加")
    return _normalize_entry(block[datasource_id])


def list_configured_datasources() -> list[dict[str, Any]]:
    cfg = load_config()
    block = cfg.get("datasources") or {}
    catalog: list[dict[str, Any]] = []
    for ds_id, raw in block.items():
        if not isinstance(raw, dict):
            continue
        entry = _normalize_entry(raw)
        ds_type = (entry.get("type") or "database").lower()
        item: dict[str, Any] = {
            "id": str(ds_id),
            "label": str(raw.get("label") or ds_id),
            "type": ds_type,
            "default_table": entry.get("default_table"),
        }
        if ds_type == "file":
            path = entry.get("path") or ""
            item["path"] = str(_resolve_data_path(path)) if path else None
        else:
            item["dialect"] = entry.get("dialect") or "mysql"
            item["host"] = entry.get("host")
            item["port"] = entry.get("port")
            item["database"] = entry.get("database")
            item["has_url"] = bool(entry.get("url"))
        catalog.append(item)
    return catalog


def materialize_datasource(
    datasource_id: str,
    *,
    table: str | None = None,
    sql: str | None = None,
    row_limit: int = 500_000,
) -> tuple[Path, dict[str, Any], str]:
    """Return local dataset path, metadata, and kind: file | database."""
    entry = get_datasource_entry(datasource_id)
    ds_type = (entry.get("type") or "database").lower()
    if ds_type == "file":
        path_str = entry.get("path") or ""
        if not path_str:
            raise ValueError(f"数据源 {datasource_id} 未配置 path")
        path = _resolve_data_path(path_str)
        if not path.is_file():
            raise ValueError(f"数据源文件不存在: {path}")
        return path, {"datasource_path": str(path)}, "file"
    conn = dict(entry)
    tbl = (table or "").strip() or None
    q = (sql or "").strip() or None
    if not tbl and not q and entry.get("default_table"):
        tbl = str(entry["default_table"])
    if not tbl and not q:
        raise ValueError("请填写表名或 SELECT，或在 config.yaml 为该数据源设置 default_table")
    csv_path, meta = export_query_to_csv(conn, table=tbl, sql=q, row_limit=row_limit)
    return csv_path, meta, "database"


def resolve_connection_spec(
    *,
    datasource_id: str | None = None,
    url: str | None = None,
    dialect: str | None = None,
    host: str | None = None,
    port: int | None = None,
    database: str | None = None,
    user: str | None = None,
    password: str | None = None,
) -> dict[str, Any]:
    spec: dict[str, Any] = {}
    if datasource_id:
        cfg = load_config()
        block = cfg.get("datasources") or {}
        if datasource_id not in block or not isinstance(block[datasource_id], dict):
            raise ValueError(f"未找到数据源配置: {datasource_id}")
        spec = _normalize_entry(block[datasource_id])
    for key, val in (
        ("url", url),
        ("dialect", dialect),
        ("host", host),
        ("port", port),
        ("database", database),
        ("user", user),
        ("password", password),
    ):
        if val is not None and val != "":
            spec[key] = val
    if not spec.get("url") and not spec.get("host") and not spec.get("database"):
        raise ValueError("请配置数据源（config.yaml datasources）或填写连接信息")
    return spec


def build_connection_url(spec: dict[str, Any]) -> str:
    direct = (spec.get("url") or "").strip()
    if direct:
        return direct
    dialect = (spec.get("dialect") or "mysql").lower()
    driver = _DIALECT_DRIVERS.get(dialect)
    if not driver:
        raise ValueError(f"不支持的数据库类型: {dialect}")
    host = spec.get("host") or "127.0.0.1"
    port = spec.get("port")
    database = spec.get("database") or ""
    user = spec.get("user") or ""
    password = spec.get("password") or ""
    if dialect == "sqlite":
        return f"{driver}:///{database}"
    if port is None:
        port = 3306 if "mysql" in driver else 5432
    auth = f"{user}:{password}@" if user else ""
    return f"{driver}://{auth}{host}:{port}/{database}"


def _validate_table(table: str) -> str:
    name = table.strip()
    if not _TABLE_RE.match(name):
        raise ValueError("表名仅允许字母、数字、下划线，可选 schema.table")
    return name


def _validate_readonly_sql(sql: str) -> str:
    text = sql.strip().rstrip(";")
    low = text.lower()
    if not low.startswith("select"):
        raise ValueError("仅支持 SELECT 查询")
    if _FORBIDDEN_SQL.search(low):
        raise ValueError("SQL 包含不允许的关键字")
    if ";" in text:
        raise ValueError("不允许多条 SQL 语句")
    return text


def _build_query(*, table: str | None, sql: str | None, row_limit: int) -> str:
    if sql:
        base = _validate_readonly_sql(sql)
        low = base.lower()
        if "limit" not in low:
            return f"{base} LIMIT {int(row_limit)}"
        return base
    if not table:
        raise ValueError("请填写表名或 SELECT 语句")
    safe_table = _validate_table(table)
    return f"SELECT * FROM {safe_table} LIMIT {int(row_limit)}"


def export_query_to_csv(
    connection: dict[str, Any],
    *,
    table: str | None = None,
    sql: str | None = None,
    row_limit: int = 500_000,
) -> tuple[Path, dict[str, Any]]:
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:
        raise RuntimeError(
            "未安装数据库依赖，请执行: pip install 'xagent[db]' 或 pip install sqlalchemy pymysql"
        ) from exc

    query = _build_query(table=table, sql=sql, row_limit=row_limit)
    url = build_connection_url(connection)
    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)
    if len(df) > row_limit:
        df = df.head(row_limit)
    with tempfile.NamedTemporaryFile(prefix="xagent_db_", suffix=".csv", delete=False) as tmp:
        out = Path(tmp.name)
    df.to_csv(out, index=False)
    meta = {
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "query_preview": query[:500],
    }
    engine.dispose()
    return out, meta
# AI Generated End
