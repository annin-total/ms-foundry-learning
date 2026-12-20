# 参考実装・デプロイ未検証・確認日 2026-12-20
"""環境変数の読み込みとバリデーション。"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlparse

DEFAULT_PAT_SECRET_NAME = "snowflake-pat"
DEFAULT_SQL_TOOL = "fdylab_sql"
DEFAULT_SQL_MAX_ROWS = 100
DEFAULT_WORKFLOW_TIMEOUT_SEC = 240
SQL_MAX_ROWS_RANGE = (1, 1000)
# hosted agent の proxy_timeout（約 300 秒）未満に収める
WORKFLOW_TIMEOUT_RANGE = (30, 280)


class WorkflowMode(StrEnum):
    SQL = "sql"
    DIAG = "diag"
    CORTEX_ANALYST = "cortex_analyst"


class ConfigError(ValueError):
    """環境変数の不足・不正。"""


@dataclass(frozen=True)
class Settings:
    mode: WorkflowMode
    key_vault_uri: str
    pat_secret_name: str
    mcp_url: str
    mcp_sql_tool: str
    mcp_analyst_tool: str | None
    project_endpoint: str | None
    model_deployment: str | None
    sql_max_rows: int
    workflow_timeout_sec: int


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """環境変数から Settings を作る。不足・不正は ConfigError。"""
    src = os.environ if env is None else env
    errors: list[str] = []

    mode_raw = _get(src, "WORKFLOW_MODE") or WorkflowMode.SQL.value
    try:
        mode = WorkflowMode(mode_raw)
    except ValueError:
        errors.append(f"WORKFLOW_MODE は {[m.value for m in WorkflowMode]} のいずれか（値：{mode_raw}）")
        mode = WorkflowMode.SQL

    key_vault_uri = _require_https(src, "KEY_VAULT_URI", errors)
    mcp_url = _require_https(src, "SNOWFLAKE_MCP_URL", errors)
    analyst_tool = _get(src, "SNOWFLAKE_MCP_ANALYST_TOOL")
    if mode is WorkflowMode.CORTEX_ANALYST and not analyst_tool:
        errors.append(
            "WORKFLOW_MODE=cortex_analyst には SNOWFLAKE_MCP_ANALYST_TOOL（MCP サーバーの "
            "CORTEX_ANALYST_MESSAGE ツール名）が必要"
        )

    project_endpoint = _get(src, "FOUNDRY_PROJECT_ENDPOINT")
    model = _get(src, "AZURE_AI_MODEL_DEPLOYMENT_NAME")
    if mode is not WorkflowMode.DIAG:
        if not project_endpoint:
            errors.append("FOUNDRY_PROJECT_ENDPOINT が未設定（hosted では自動注入。ローカルでは手動設定）")
        if not model:
            errors.append("AZURE_AI_MODEL_DEPLOYMENT_NAME が未設定")

    max_rows = _int_in_range(src, "SQL_MAX_ROWS", DEFAULT_SQL_MAX_ROWS, SQL_MAX_ROWS_RANGE, errors)
    timeout = _int_in_range(
        src, "WORKFLOW_TIMEOUT_SEC", DEFAULT_WORKFLOW_TIMEOUT_SEC, WORKFLOW_TIMEOUT_RANGE, errors
    )

    if errors:
        raise ConfigError("環境変数の設定エラー：\n- " + "\n- ".join(errors))
    return Settings(
        mode=mode,
        key_vault_uri=key_vault_uri,
        pat_secret_name=_get(src, "SNOWFLAKE_PAT_SECRET_NAME") or DEFAULT_PAT_SECRET_NAME,
        mcp_url=mcp_url,
        mcp_sql_tool=_get(src, "SNOWFLAKE_MCP_SQL_TOOL") or DEFAULT_SQL_TOOL,
        mcp_analyst_tool=analyst_tool,
        project_endpoint=project_endpoint,
        model_deployment=model,
        sql_max_rows=max_rows,
        workflow_timeout_sec=timeout,
    )


def _get(src: Mapping[str, str], name: str) -> str | None:
    value = src.get(name, "").strip()
    return value or None


def _require_https(src: Mapping[str, str], name: str, errors: list[str]) -> str:
    value = _get(src, name)
    if not value:
        errors.append(f"{name} が未設定")
        return ""
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        errors.append(f"{name} は https:// で始まる URL")
    return value


def _int_in_range(
    src: Mapping[str, str], name: str, default: int, bounds: tuple[int, int], errors: list[str]
) -> int:
    raw = _get(src, name)
    if raw is None:
        return default
    low, high = bounds
    try:
        value = int(raw)
    except ValueError:
        errors.append(f"{name} は整数（値：{raw}）")
        return default
    if not low <= value <= high:
        errors.append(f"{name} は {low}〜{high}（値：{value}）")
    return value
