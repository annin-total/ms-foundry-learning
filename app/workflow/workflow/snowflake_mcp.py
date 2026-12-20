# 参考実装・デプロイ未検証・確認日 2026-12-20
"""Key Vault からの PAT 取得と、Snowflake 管理 MCP サーバーのツール呼び出し（E2b・E2'・diag）。"""

import asyncio
import logging
import math
from typing import Any

from agent_framework import MCPStreamableHTTPTool
from agent_framework.exceptions import ToolExecutionException
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

from .config import Settings
from .errors import McpFailure
from .limits import CLOSE_TIMEOUT_SEC, KV_TIMEOUT_SEC

logger = logging.getLogger(__name__)

MCP_TOOL_NAME = "snowflake"
# 事前検証で成功した組み合わせ。値の {pat} を実行時に置換する
MCP_AUTH_HEADERS = {
    "Authorization": "Bearer {pat}",
    "X-Snowflake-Authorization-Token-Type": "PROGRAMMATIC_ACCESS_TOKEN",
}
class PatProvider:
    """PAT をプロセス内にキャッシュし、認証・接続失敗時に invalidate() で再取得させる。"""

    def __init__(self, vault_uri: str, secret_name: str) -> None:
        self._vault_uri = vault_uri
        self._secret_name = secret_name
        self._cached: str | None = None
        self._lock = asyncio.Lock()

    async def get(self, timeout: float = KV_TIMEOUT_SEC) -> str:
        async with self._lock:
            if self._cached is None:
                async with asyncio.timeout(timeout):
                    self._cached = await asyncio.to_thread(self._fetch)
            return self._cached

    def invalidate(self) -> None:
        self._cached = None

    def _fetch(self) -> str:
        credential = DefaultAzureCredential()
        try:
            client = SecretClient(vault_url=self._vault_uri, credential=credential)
            with client:
                value = client.get_secret(self._secret_name).value
        finally:
            credential.close()
        if not value:
            raise ValueError(f"Key Vault のシークレット {self._secret_name} が空")
        return value


def _auth_headers(pat: str) -> dict[str, str]:
    return {name: value.format(pat=pat) for name, value in MCP_AUTH_HEADERS.items()}


async def fetch_pat(pats: PatProvider) -> str:
    """PAT を取得する。失敗は McpFailure("secret")（型名だけを記録）。"""
    try:
        return await pats.get()
    except Exception as exc:
        logger.warning("PAT fetch failed (%s)", type(exc).__name__)
        raise McpFailure("secret", "Key Vault から PAT を取得できない") from exc


async def call_mcp_tool(settings: Settings, pat: str, tool_name: str, timeout: float, **arguments: Any) -> str:
    """MCP ツールを 1 回呼び、テキスト応答を返す。接続はリクエストごとに作って閉じる。"""
    tool = MCPStreamableHTTPTool(
        name=MCP_TOOL_NAME,
        url=settings.mcp_url,
        static_headers=_auth_headers(pat),
        load_prompts=False,
        allowed_tools=[tool_name],
        request_timeout=math.ceil(timeout),
    )
    try:
        async with asyncio.timeout(timeout):
            try:
                await tool.connect()
            except Exception as exc:
                logger.warning("MCP connect failed (%s)", type(exc).__name__)
                raise McpFailure("connect", "Snowflake MCP への接続・認証に失敗") from exc
            try:
                parsed = await tool.call_tool(tool_name, **arguments)
            except ToolExecutionException as exc:
                logger.warning("MCP tool error: %s", exc)
                raise McpFailure("tool", "Snowflake がエラーを返した", detail=str(exc)) from exc
            except Exception as exc:
                logger.warning("MCP call failed (%s)", type(exc).__name__)
                raise McpFailure("tool", f"Snowflake MCP の呼び出しに失敗（{type(exc).__name__}）") from exc
    except TimeoutError as exc:
        raise McpFailure("timeout", f"Snowflake MCP の応答が {timeout:.0f} 秒以内に返らない") from exc
    finally:
        await _close_quietly(tool)
    if isinstance(parsed, str):
        return parsed
    return "\n".join(c.text for c in parsed if c.type == "text" and c.text)


async def _close_quietly(tool: MCPStreamableHTTPTool) -> None:
    """切断に上限を設ける。切断の失敗は結果に影響させずログに残す。"""
    try:
        await asyncio.wait_for(tool.close(), CLOSE_TIMEOUT_SEC)
    except Exception as exc:
        logger.warning("MCP close failed (%s)", type(exc).__name__)
