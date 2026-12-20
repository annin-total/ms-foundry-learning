# 参考実装・デプロイ未検証・確認日 2026-12-20
"""Snowflake 呼び出しの失敗の分類（MAF に依存しない）。"""

from typing import Literal

FailureKind = Literal["secret", "connect", "tool", "timeout"]


class McpFailure(Exception):
    """kind で再試行の扱いを分ける。message は利用者に見せてよい定型文、detail はログ・モデル再入力用。"""

    def __init__(self, kind: FailureKind, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.kind = kind
        self.detail = detail
