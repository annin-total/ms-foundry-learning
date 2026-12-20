# 参考実装・デプロイ未検証・確認日 2026-12-20
import asyncio
import json
import time
import unittest
from typing import Any

from workflow.errors import McpFailure
from workflow.limits import DeadlineExceeded, step_timeout
from workflow.query_flow import FlowResult, run_query_flow
from workflow.result_set import ResultParseError, ResultSet

GOOD = json.dumps({"sql": "SELECT 1 FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.REGION LIMIT 5"})
BAD = json.dumps({"sql": "DELETE FROM x"})
RESULT = ResultSet(columns=["A"], rows=[[1]], total_rows=1)


class Stub:
    """generate・query の応答を順に返し、呼び出しを記録する。"""

    def __init__(self, generations: list[object], queries: list[object]) -> None:
        self.generations, self.queries = list(generations), list(queries)
        self.feedbacks: list[str | None] = []
        self.invalidated = 0

    async def generate(self, feedback: str | None) -> str:
        self.feedbacks.append(feedback)
        return self._next(self.generations)

    async def query(self, _sql: str) -> ResultSet:
        return self._next(self.queries)

    def invalidate(self) -> None:
        self.invalidated += 1

    @staticmethod
    def _next(items: list[object]) -> Any:
        item = items.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def run(stub: Stub) -> FlowResult:
    return asyncio.run(run_query_flow(stub.generate, stub.query, stub.invalidate, 100))


class QueryFlowTest(unittest.TestCase):
    def test_success(self) -> None:
        result = run(Stub([GOOD], [RESULT]))
        self.assertIs(result.result, RESULT)
        self.assertIsNone(result.error_reason)

    def test_tool_error_then_regenerate_success(self) -> None:
        stub = Stub([GOOD, GOOD], [McpFailure("tool", "Snowflake がエラーを返した", detail="invalid identifier X"), RESULT])
        result = run(stub)
        self.assertIs(result.result, RESULT)
        self.assertIn("invalid identifier X", stub.feedbacks[1] or "")

    def test_tool_error_twice_hides_detail(self) -> None:
        failure = McpFailure("tool", "Snowflake がエラーを返した", detail="secret detail")
        result = run(Stub([GOOD, GOOD], [failure, failure]))
        self.assertIsNotNone(result.error_reason)
        self.assertNotIn("secret detail", result.error_reason or "")

    def test_connect_failure_twice_invalidates_pat(self) -> None:
        failure = McpFailure("connect", "Snowflake MCP への接続・認証に失敗")
        stub = Stub([GOOD], [failure, failure])
        result = run(stub)
        self.assertEqual(stub.invalidated, 2)
        self.assertIn("接続・認証", result.error_reason or "")

    def test_rejected_sql_twice(self) -> None:
        result = run(Stub([BAD, BAD], []))
        self.assertIn("SQL を生成できない", result.error_reason or "")

    def test_model_exception_becomes_error(self) -> None:
        result = run(Stub([ConnectionError("x")], []))
        self.assertIn("ConnectionError", result.error_reason or "")

    def test_parse_error_suggests_narrowing(self) -> None:
        result = run(Stub([GOOD], [ResultParseError("broken")]))
        self.assertIn("絞って", result.error_action or "")

    def test_deadline_propagates(self) -> None:
        with self.assertRaises(DeadlineExceeded):
            run(Stub([GOOD], [DeadlineExceeded("x")]))

    def test_step_timeout(self) -> None:
        self.assertEqual(step_timeout(time.time() + 100, 30), 30)
        with self.assertRaises(DeadlineExceeded):
            step_timeout(time.time() - 1, 30)


if __name__ == "__main__":
    unittest.main()
