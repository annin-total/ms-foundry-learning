# 参考実装・デプロイ未検証・確認日 2026-12-20
"""WORKFLOW_MODE=diag：LLM を使わず、PAT 取得と Snowflake から見た送信元 IP を確認する。"""

from typing import Never

from agent_framework import Executor, WorkflowContext, handler

from .config import Settings
from .errors import McpFailure
from .limits import E2B_TIMEOUT_SEC
from .snowflake_mcp import PatProvider, call_mcp_tool, fetch_pat

DIAG_SQL = "SELECT CURRENT_IP_ADDRESS() AS CLIENT_IP"
# scripts/deploy-agent が反映待ちの判定に使う ASCII の目印
STATUS_PREFIX = "status: "


class DiagExecutor(Executor):
    """入力文は使わない。結果に PAT の値を一切含めない。"""

    def __init__(self, settings: Settings, pats: PatProvider) -> None:
        super().__init__(id="diag")
        self._settings = settings
        self._pats = pats

    @handler
    async def run(self, _question: str, ctx: WorkflowContext[Never, str]) -> None:
        lines = ["## 診断結果（WORKFLOW_MODE=diag）", ""]
        try:
            pat = await fetch_pat(self._pats)
        except McpFailure as failure:
            lines.append(f"- Key Vault からの PAT 取得：失敗（{failure}）")
            lines.append("- 次の操作：実行 ID への Key Vault Secrets User の付与と反映待ち、Key Vault の PE・DNS を確認")
            lines.append(f"- {STATUS_PREFIX}pat=ng mcp=skip")
            await ctx.yield_output("\n".join(lines))
            return
        lines.append("- Key Vault からの PAT 取得：成功")
        try:
            text = await call_mcp_tool(
                self._settings, pat, self._settings.mcp_sql_tool, E2B_TIMEOUT_SEC, sql=DIAG_SQL
            )
            lines.append(f"- MCP の `{DIAG_SQL}`：成功")
            lines.append("- 応答（`CLIENT_IP` が NAT の固定パブリック IP と一致すること）：")
            lines += ["", "```json", text, "```", "", f"- {STATUS_PREFIX}pat=ok mcp=ok"]
        except McpFailure as failure:
            lines.append(f"- MCP の照会：失敗（{failure.kind}：{failure}）")
            lines.append("- 次の操作：ネットワークルールの値、PAT の状態、LOGIN_HISTORY_BY_USER の CLIENT_IP を確認")
            lines.append(f"- {STATUS_PREFIX}pat=ok mcp=ng")
        await ctx.yield_output("\n".join(lines))
