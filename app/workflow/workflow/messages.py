# 参考実装・デプロイ未検証・確認日 2026-12-20
"""Executor 間で受け渡すメッセージ（チェックポイントに保存されるため型を許可リストに登録する）。"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GlossaryContext:
    """E1 → E2 の受け渡し。deadline はワークフロー全体の期限（UNIX 時刻）。"""

    question: str
    term_names: list[str]
    excerpt: str
    deadline: float


@dataclass
class QueryOutcome:
    """E2 → E3 の受け渡し。error があれば E3 はエラー応答を返す。"""

    question: str
    term_names: list[str]
    excerpt: str
    deadline: float
    sql: str = ""
    columns: list[str] = field(default_factory=list)
    rows: list[list[Any]] = field(default_factory=list)
    error_reason: str | None = None
    error_action: str | None = None


MESSAGE_TYPES: tuple[type, ...] = (GlossaryContext, QueryOutcome)


def checkpoint_type_names() -> list[str]:
    """CheckpointStoreProvider に渡す `module:qualname` の一覧。"""
    return [f"{t.__module__}:{t.__qualname__}" for t in MESSAGE_TYPES]

