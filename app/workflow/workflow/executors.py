# 参考実装・デプロイ未検証・確認日 2026-12-20
"""E1（用語集参照）・E2（SQL 生成と MCP 照会）・E3（要約）の Executor。"""

import hashlib
import logging
import time
from typing import Never

from agent_framework import Executor, WorkflowContext, handler
from agent_framework.observability import get_tracer

from . import answer, prompts
from .answer import ACTION_RETRY_LATER
from .config import Settings
from .glossary import Glossary, match_terms
from .llm import ask_model
from .limits import (
    E2A_TIMEOUT_SEC,
    E2B_TIMEOUT_SEC,
    E3_TIMEOUT_SEC,
    MAX_RETRY,
    SPAN_NAMES,
    DeadlineExceeded,
    step_timeout,
)
from .messages import GlossaryContext, QueryOutcome
from .query_flow import run_query_flow
from .result_set import ResultSet, parse_result_set, to_markdown_table, to_prompt_json
from .snowflake_mcp import PatProvider, call_mcp_tool, fetch_pat
from .sql_guard import extract_tables

logger = logging.getLogger(__name__)


def _sql_hash(sql: str) -> str:
    return hashlib.sha256(sql.encode("utf-8")).hexdigest()[:16]


class GlossaryExecutor(Executor):
    """E1：同梱した用語集から質問に関係する定義を抜き出す（モデルを使わない）。"""

    def __init__(self, glossary: Glossary, settings: Settings) -> None:
        super().__init__(id="e1_glossary")
        self._glossary = glossary
        self._settings = settings

    @handler
    async def run(self, question: str, ctx: WorkflowContext[GlossaryContext]) -> None:
        with get_tracer().start_as_current_span(SPAN_NAMES["e1"]) as span:
            matched = match_terms(self._glossary, question)
            span.set_attribute("fdylab.terms", ",".join(matched.term_names))
        await ctx.send_message(
            GlossaryContext(
                question=question,
                term_names=matched.term_names,
                excerpt=matched.excerpt,
                deadline=time.time() + self._settings.workflow_timeout_sec,
            )
        )


class SqlQueryExecutor(Executor):
    """E2：SQL を生成・検証し（E2a）、MCP で照会する（E2b）。再試行の制御は query_flow。"""

    def __init__(self, glossary: Glossary, settings: Settings, pats: PatProvider) -> None:
        super().__init__(id="e2_query")
        self._glossary = glossary
        self._settings = settings
        self._pats = pats

    @handler
    async def run(self, context: GlossaryContext, ctx: WorkflowContext[QueryOutcome]) -> None:
        out = QueryOutcome(context.question, context.term_names, context.excerpt, context.deadline)
        try:
            flow = await run_query_flow(
                lambda feedback: self._generate(context, feedback),
                lambda sql: self._query(sql, context.deadline),
                self._pats.invalidate,
                self._settings.sql_max_rows,
            )
            out.sql, out.error_reason, out.error_action = flow.sql, flow.error_reason, flow.error_action
            if flow.result is not None:
                out.columns, out.rows = flow.result.columns, flow.result.rows
        except DeadlineExceeded:
            out.error_reason, out.error_action = "ワークフロー全体の上限時間に達した", ACTION_RETRY_LATER
        await ctx.send_message(out)

    async def _generate(self, context: GlossaryContext, feedback: str | None) -> str:
        with get_tracer().start_as_current_span(SPAN_NAMES["e2a"]):
            return await ask_model(
                self._settings,
                "sqlgen",
                prompts.sql_gen_instructions(self._settings.sql_max_rows),
                prompts.sql_gen_prompt(context.question, context.excerpt, self._glossary.tables_text, feedback),
                step_timeout(context.deadline, E2A_TIMEOUT_SEC),
            )

    async def _query(self, sql: str, deadline: float) -> ResultSet:
        with get_tracer().start_as_current_span(SPAN_NAMES["e2b"]) as span:
            span.set_attribute("fdylab.sql_hash", _sql_hash(sql))
            pat = await fetch_pat(self._pats)
            timeout = step_timeout(deadline, E2B_TIMEOUT_SEC)
            text = await call_mcp_tool(self._settings, pat, self._settings.mcp_sql_tool, timeout, sql=sql)
            result = parse_result_set(text, self._settings.sql_max_rows)
            span.set_attribute("fdylab.row_count", result.total_rows)
            return result


class SummaryExecutor(Executor):
    """E3：結果を要約し、結果表と参照元を付けて出力する。失敗時は結果表をそのまま返す。"""

    def __init__(self, settings: Settings) -> None:
        super().__init__(id="e3_summarize")
        self._settings = settings

    @handler
    async def run(self, outcome: QueryOutcome, ctx: WorkflowContext[Never, str]) -> None:
        if outcome.error_reason:
            await ctx.yield_output(
                answer.build_error_answer(outcome.error_reason, outcome.error_action or "", outcome.sql or None)
            )
            return
        result = ResultSet(columns=outcome.columns, rows=outcome.rows, total_rows=len(outcome.rows))
        body = await self._summarize(outcome, result)
        await ctx.yield_output(
            answer.build_answer(
                body, to_markdown_table(result), outcome.term_names, extract_tables(outcome.sql), outcome.sql
            )
        )

    async def _summarize(self, outcome: QueryOutcome, result: ResultSet) -> str:
        prompt = prompts.summary_prompt(outcome.question, outcome.excerpt, outcome.sql, to_prompt_json(result))
        with get_tracer().start_as_current_span(SPAN_NAMES["e3"]) as span:
            span.set_attribute("fdylab.row_count", len(result.rows))
            for _ in range(1 + MAX_RETRY):
                try:
                    timeout = step_timeout(outcome.deadline, E3_TIMEOUT_SEC)
                    return await ask_model(self._settings, "summarize", prompts.SUMMARY_INSTRUCTIONS, prompt, timeout)
                except DeadlineExceeded:
                    break
                except Exception as exc:
                    logger.warning("summary failed (%s)", type(exc).__name__)
                    span.record_exception(exc)
        return "要約を生成できなかったため、照会結果をそのまま示す。"
