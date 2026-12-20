# 参考実装・デプロイ未検証・確認日 2026-12-20
"""hosted agent のエントリポイント。Responses プロトコルでネイティブ Workflow を公開する。"""

import logging
from pathlib import Path

from agent_framework.foundry import CheckpointStoreProvider, ResponsesWorkflowHostServer

from workflow.builder import make_workflow_factory, parse_input
from workflow.config import load_settings
from workflow.glossary import load_glossary
from workflow.messages import checkpoint_type_names
from workflow.snowflake_mcp import PatProvider

GLOSSARY_DIR = Path(__file__).resolve().parent / "glossary"

logger = logging.getLogger("fdylab")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    # 通信ライブラリの詳細ログ（URL・ヘッダーなど）を出さない
    for noisy in ("httpx", "httpcore", "mcp"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    settings = load_settings()
    # diag も起動時に用語集の同梱を確認する（デプロイ手順の検証を兼ねる）
    glossary = load_glossary(GLOSSARY_DIR)
    pats = PatProvider(settings.key_vault_uri, settings.pat_secret_name)
    logger.info("starting workflow host: mode=%s", settings.mode.value)
    ResponsesWorkflowHostServer(
        workflow=make_workflow_factory(settings, glossary, pats),
        parse_input=parse_input,
        checkpoint_store_provider=CheckpointStoreProvider(allowed_checkpoint_types=checkpoint_type_names()),
    ).run()


if __name__ == "__main__":
    main()
