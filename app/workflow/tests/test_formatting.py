# 参考実装・デプロイ未検証・確認日 2026-12-20
import json
import unittest

from workflow.answer import build_answer
from workflow.prompts import ModelOutputError, parse_sql_generation
from workflow.result_set import ResultParseError, parse_result_set, to_markdown_table

MCP_TEXT = json.dumps(
    {
        "result_set": {
            "data": [["AUTOMOBILE", "29752"], ["BUILDING", "30142"], ["FURNITURE", "29968"]],
            "resultSetMetaData": {"rowType": [{"name": "C_MKTSEGMENT"}, {"name": "CUSTOMERS"}]},
            "query_id": "q-1",
        }
    }
)


class ResultSetTest(unittest.TestCase):
    def test_parse_and_cap(self) -> None:
        rs = parse_result_set(MCP_TEXT, max_rows=2)
        self.assertEqual(rs.columns, ["C_MKTSEGMENT", "CUSTOMERS"])
        self.assertEqual(len(rs.rows), 2)
        self.assertTrue(rs.truncated)
        self.assertEqual(rs.query_id, "q-1")
        self.assertIn("| AUTOMOBILE | 29752 |", to_markdown_table(rs))

    def test_invalid(self) -> None:
        for text in ["not json", "[]", '{"result_set": {}}']:
            with self.subTest(text=text), self.assertRaises(ResultParseError):
                parse_result_set(text, 10)


class PromptsTest(unittest.TestCase):
    def test_parse_with_fence(self) -> None:
        gen = parse_sql_generation('```json\n{"sql": "SELECT 1"}\n```')
        self.assertEqual(gen.sql, "SELECT 1")

    def test_parse_invalid(self) -> None:
        for text in ["SELECT 1", '{"terms": []}']:
            with self.subTest(text=text), self.assertRaises(ModelOutputError):
                parse_sql_generation(text)


class AnswerTest(unittest.TestCase):
    def test_references(self) -> None:
        text = build_answer("本文", "| a |", ["売上高"], ["LINEITEM"], "SELECT 1")
        self.assertIn("### 参照元", text)
        self.assertIn("SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.LINEITEM", text)
        self.assertIn("SELECT 1", text)


if __name__ == "__main__":
    unittest.main()
