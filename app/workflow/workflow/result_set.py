# 参考実装・デプロイ未検証・確認日 2026-12-20
"""SYSTEM_EXECUTE_SQL の応答（JSON テキスト）の解析と Markdown 表への変換。"""

import json
from dataclasses import dataclass
from typing import Any

DISPLAY_ROWS = 20


class ResultParseError(ValueError):
    """MCP の応答が想定の JSON でない。"""


@dataclass
class ResultSet:
    columns: list[str]
    rows: list[list[Any]]
    total_rows: int
    query_id: str | None = None
    truncated: bool = False


def parse_result_set(text: str, max_rows: int) -> ResultSet:
    """`result_set.data`（行の配列）と `resultSetMetaData.rowType[].name`（列名）を取り出す。"""
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ResultParseError(f"MCP の応答が JSON でない（先頭：{text[:80]!r}）") from exc
    if not isinstance(payload, dict):
        raise ResultParseError("MCP の応答がオブジェクトでない")
    result = payload.get("result_set", payload)
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        raise ResultParseError("MCP の応答に result_set.data がない")
    data: list[Any] = result["data"]
    meta = result.get("resultSetMetaData") or payload.get("resultSetMetaData") or {}
    columns = [str(c.get("name", "")) for c in meta.get("rowType", []) if isinstance(c, dict)]
    rows = [list(r) if isinstance(r, list) else [r] for r in data[:max_rows]]
    if not columns and rows:
        columns = [f"col{i + 1}" for i in range(len(rows[0]))]
    query_id = result.get("query_id") or payload.get("query_id")
    return ResultSet(
        columns=columns,
        rows=rows,
        total_rows=len(data),
        query_id=str(query_id) if query_id else None,
        truncated=len(data) > max_rows,
    )


def to_markdown_table(result: ResultSet, limit: int = DISPLAY_ROWS) -> str:
    """先頭 limit 行を Markdown の表にする。"""
    if not result.columns:
        return "（結果なし）"
    header = "| " + " | ".join(result.columns) + " |"
    divider = "|" + "---|" * len(result.columns)
    lines = [header, divider]
    for row in result.rows[:limit]:
        lines.append("| " + " | ".join(_cell(v) for v in row) + " |")
    if not result.rows:
        lines.append("| " + " | ".join("" for _ in result.columns) + " |")
    if len(result.rows) > limit:
        lines.append(f"\n（{len(result.rows)} 行のうち先頭 {limit} 行を表示）")
    return "\n".join(lines)


def to_prompt_json(result: ResultSet) -> str:
    """要約用にモデルへ渡す JSON。"""
    return json.dumps({"columns": result.columns, "rows": result.rows}, ensure_ascii=False, default=str)


def _cell(value: Any) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")
