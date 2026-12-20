# 参考実装・デプロイ未検証・確認日 2026-12-20
"""E2 の再試行の状態機械（設計書 §8.2）。モデル・MCP の呼び出しは引数で受け取る（MAF に依存しない）。"""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .answer import (
    ACTION_CHECK_KEYVAULT,
    ACTION_CHECK_SNOWFLAKE,
    ACTION_NARROW,
    ACTION_REPHRASE,
    ACTION_RETRY_LATER,
)
from .errors import McpFailure
from .limits import MAX_RETRY, DeadlineExceeded
from .prompts import ModelOutputError, parse_sql_generation
from .result_set import ResultParseError, ResultSet
from .sql_guard import SqlRejected, validate_sql

logger = logging.getLogger(__name__)

# SQL の実行エラーをモデルに返すときの上限（再生成に必要な分だけ渡す）
TOOL_ERROR_FOR_MODEL_CHARS = 300

GenerateFn = Callable[[str | None], Awaitable[str]]
QueryFn = Callable[[str], Awaitable[ResultSet]]


@dataclass
class FlowResult:
    sql: str
    result: ResultSet | None = None
    error_reason: str | None = None
    error_action: str | None = None


async def run_query_flow(
    generate: GenerateFn, query: QueryFn, invalidate_pat: Callable[[], None], max_rows: int
) -> FlowResult:
    """SQL 生成（E2a）と照会（E2b）を、再生成・再実行それぞれ MAX_RETRY 回まで繰り返す。

    generate は前回の問題点（なければ None）を受け取りモデルの出力テキストを返す。DeadlineExceeded は呼び出し元へ送出。
    """
    gen_left = mcp_left = 1 + MAX_RETRY
    feedback: str | None = None
    gen_reason = ""
    last_failure: McpFailure | None = None
    last_sql = ""
    sql: str | None = None
    while True:
        if mcp_left == 0:
            return _after_mcp(last_sql, last_failure)
        if sql is None:
            if gen_left == 0:
                return FlowResult(last_sql, error_reason=f"SQL を生成できない（{gen_reason}）", error_action=ACTION_REPHRASE)
            gen_left -= 1
            try:
                generated = parse_sql_generation(await generate(feedback))
                last_sql = generated.sql
                sql = validate_sql(generated.sql, max_rows)
                last_sql = sql
            except DeadlineExceeded:
                raise
            except (ModelOutputError, SqlRejected) as exc:
                feedback = gen_reason = str(exc)
                continue
            except TimeoutError:
                feedback = gen_reason = "SQL 生成がタイムアウト"
                continue
            except Exception as exc:
                logger.warning("SQL generation failed (%s)", type(exc).__name__)
                return FlowResult(
                    last_sql,
                    error_reason=f"モデルの呼び出しに失敗（{type(exc).__name__}）",
                    error_action=ACTION_RETRY_LATER,
                )
        mcp_left -= 1
        try:
            return FlowResult(sql, result=await query(sql))
        except McpFailure as failure:
            last_failure = failure
            if failure.kind in ("secret", "connect"):
                invalidate_pat()
            elif failure.kind == "tool":
                detail = (failure.detail or str(failure))[:TOOL_ERROR_FOR_MODEL_CHARS]
                feedback, gen_reason, sql = f"SQL 実行エラー：{detail}", "SQL の実行エラーが続いた", None
        except ResultParseError as exc:
            logger.warning("result parse failed: %s", exc)
            return FlowResult(sql, error_reason="照会結果を解析できない（応答が大きく切り詰められた可能性）", error_action=ACTION_NARROW)


def _after_mcp(sql: str, failure: McpFailure | None) -> FlowResult:
    """再実行の上限に達したときのエラー応答。Snowflake のエラー本文は利用者に出さない。"""
    kind = failure.kind if failure else "connect"
    if kind == "tool":
        return FlowResult(sql, error_reason="SQL の実行に失敗（Snowflake がエラーを返した）", error_action=ACTION_REPHRASE)
    if kind == "timeout":
        return FlowResult(sql, error_reason=str(failure), error_action=ACTION_RETRY_LATER)
    if kind == "secret":
        return FlowResult(sql, error_reason=str(failure), error_action=ACTION_CHECK_KEYVAULT)
    return FlowResult(
        sql,
        error_reason="Snowflake への接続・認証に失敗（ネットワークポリシーによる遮断か PAT の失効・期限切れ）",
        error_action=ACTION_CHECK_SNOWFLAKE,
    )
