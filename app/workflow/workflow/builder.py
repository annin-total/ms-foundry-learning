# 参考実装・デプロイ未検証・確認日 2026-12-20
"""WorkflowBuilder でのグラフ構築と、Responses 入力の解析。"""

from collections.abc import Callable

from agent_framework import Workflow, WorkflowBuilder
from agent_framework.foundry import InvalidHostedRequest, ResponsesRequest, WorkflowTurn

from .config import Settings, WorkflowMode
from .cortex import CortexAnalystExecutor
from .diag import DiagExecutor
from .executors import GlossaryExecutor, SqlQueryExecutor, SummaryExecutor
from .glossary import Glossary
from .snowflake_mcp import PatProvider

# チェックポイント復元のためワークフロー名と Executor ID は固定
WORKFLOW_NAMES = {
    WorkflowMode.SQL: "fdylab-sql-v1",
    WorkflowMode.CORTEX_ANALYST: "fdylab-cortex-analyst-v1",
    WorkflowMode.DIAG: "fdylab-diag-v1",
}
MAX_QUESTION_CHARS = 2000


def make_workflow_factory(
    settings: Settings, glossary: Glossary, pats: PatProvider
) -> Callable[[ResponsesRequest], Workflow]:
    """リクエストごとに新しいグラフと Executor を作るファクトリを返す。"""

    def build_workflow(request: ResponsesRequest) -> Workflow:
        name = WORKFLOW_NAMES[settings.mode]
        if settings.mode is WorkflowMode.DIAG:
            diag = DiagExecutor(settings, pats)
            return WorkflowBuilder(name=name, start_executor=diag, output_from=[diag]).build()
        e1 = GlossaryExecutor(glossary, settings)
        e2 = (
            CortexAnalystExecutor(settings, pats)
            if settings.mode is WorkflowMode.CORTEX_ANALYST
            else SqlQueryExecutor(glossary, settings, pats)
        )
        e3 = SummaryExecutor(settings)
        return (
            WorkflowBuilder(name=name, start_executor=e1, output_from=[e3])
            .add_edge(e1, e2)
            .add_edge(e2, e3)
            .build()
        )

    return build_workflow


def parse_input(request: ResponsesRequest) -> WorkflowTurn[str]:
    """このターンの入力テキストを質問として受け取る。"""
    question = (request.get_input_text() or "").strip()
    if not question:
        raise InvalidHostedRequest("質問を入力してください。")
    if len(question) > MAX_QUESTION_CHARS:
        raise InvalidHostedRequest(f"質問は {MAX_QUESTION_CHARS} 文字以内で入力してください。")
    return WorkflowTurn(input=question)
