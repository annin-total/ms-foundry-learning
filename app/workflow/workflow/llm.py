# 参考実装・デプロイ未検証・確認日 2026-12-20
"""Foundry のモデル呼び出し（プロジェクトエンドポイント経由の Responses API）。"""

import asyncio

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential

from .config import Settings


async def ask_model(settings: Settings, name: str, instructions: str, prompt: str, timeout: float) -> str:
    """エージェントを 1 回だけ作って実行し、テキストを返す。資源は呼び出しごとに閉じる。"""
    credential = DefaultAzureCredential()
    try:
        client = FoundryChatClient(
            project_endpoint=settings.project_endpoint,
            model=settings.model_deployment,
            credential=credential,
        )
        try:
            agent = Agent(client=client, name=name, instructions=instructions, default_options={"store": False})
            async with agent:
                async with asyncio.timeout(timeout):
                    response = await agent.run(prompt)
        finally:
            await client.project_client.close()
    finally:
        credential.close()
    return response.text
