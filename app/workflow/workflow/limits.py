# 参考実装・デプロイ未検証・確認日 2026-12-20
"""時間予算・再試行回数・独自スパン名（設計書 §8.2、§10.1。パラメータシート P-APP-023〜030）。"""

import time

KV_TIMEOUT_SEC = 10.0
E2A_TIMEOUT_SEC = 30.0
E2B_TIMEOUT_SEC = 50.0
E3_TIMEOUT_SEC = 30.0
MAX_RETRY = 1
CLOSE_TIMEOUT_SEC = 5.0
SPAN_NAMES = {
    "e1": "fdylab.e1.glossary",
    "e2a": "fdylab.e2a.sqlgen",
    "e2b": "fdylab.e2b.mcp",
    "e2c": "fdylab.e2c.cortex_analyst",
    "e3": "fdylab.e3.summarize",
}


class DeadlineExceeded(TimeoutError):
    """ワークフロー全体の上限（WORKFLOW_TIMEOUT_SEC）に達した。"""


def step_timeout(deadline: float, step_limit: float) -> float:
    """ステップの上限と全体の残り時間（deadline は UNIX 時刻）の小さい方。残りがなければ DeadlineExceeded。"""
    remaining = deadline - time.time()
    if remaining <= 0:
        raise DeadlineExceeded("ワークフロー全体の上限時間に達した")
    return min(step_limit, remaining)
