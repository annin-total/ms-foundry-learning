# 参考実装・デプロイ未検証・確認日 2026-12-20
"""WORKFLOW_MODE=cortex_analyst（任意。設計書 §8.6）：E2a・E2b の代わりに Cortex Analyst ツールを呼ぶ（E2'）。"""


from agent_framework import Executor, WorkflowContext, handler
from agent_framework.observability import get_tracer

from .config import Settings
from .limits import E2B_TIMEOUT_SEC, SPAN_NAMES, DeadlineExceeded, step_timeout
from .errors import McpFailure
from .messages import GlossaryContext, QueryOutcome
from .snowflake_mcp import PatProvider, call_mcp_tool, fetch_pat

ANALYST_COLUMN = "cortex_analyst_response"
ANALYST_SQL_NOTE = "-- 実行 SQL は Cortex Analyst の応答（結果表）内に記載"


class CortexAnalystExecutor(Executor):
    """CORTEX_ANALYST_MESSAGE ツールに質問文を `message` で渡し、応答テキストを E3 に渡す。"""

    def __init__(self, settings: Settings, pats: PatProvider) -> None:
        super().__init__(id="e2_cortex")
        self._settings = settings
        self._pats = pats

    @handler
    async def run(self, context: GlossaryContext, ctx: WorkflowContext[QueryOutcome]) -> None:
        out = QueryOutcome(context.question, context.term_names, context.excerpt, context.deadline)
        out.sql = ANALYST_SQL_NOTE
        tool_name = self._settings.mcp_analyst_tool
        if not tool_name:
            raise RuntimeError("SNOWFLAKE_MCP_ANALYST_TOOL が未設定（config の検証漏れ）")
        with get_tracer().start_as_current_span(SPAN_NAMES["e2c"]) as span:
            try:
                pat = await fetch_pat(self._pats)
                timeout = step_timeout(context.deadline, E2B_TIMEOUT_SEC)
                text = await call_mcp_tool(self._settings, pat, tool_name, timeout, message=context.question)
                out.columns, out.rows = [ANALYST_COLUMN], [[text]]
            except (McpFailure, DeadlineExceeded) as exc:
                span.record_exception(exc)
                out.error_reason = f"Cortex Analyst の呼び出しに失敗（{exc}）"
                out.error_action = "MCP サーバーに CORTEX_ANALYST_MESSAGE ツールがあるか、semantic view の権限を確認"
        await ctx.send_message(out)
