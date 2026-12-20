# 参考実装・デプロイ未検証・確認日 2026-12-20
import unittest

from workflow.sql_guard import SqlRejected, extract_tables, validate_sql

T = "SNOWFLAKE_SAMPLE_DATA.TPCH_SF1"


class ValidateSqlTest(unittest.TestCase):
    def test_appends_limit(self) -> None:
        self.assertEqual(validate_sql(f"SELECT 1 FROM {T}.REGION", 100), f"SELECT * FROM (\nSELECT 1 FROM {T}.REGION\n) LIMIT 100")

    def test_keeps_smaller_limit_and_strips_semicolon(self) -> None:
        self.assertEqual(validate_sql("select * from x limit 10;", 100), "select * from x limit 10")

    def test_wraps_when_limit_is_larger_or_paged(self) -> None:
        for sql in ["SELECT * FROM x LIMIT 5000", "SELECT * FROM x LIMIT 10 OFFSET 20", "SELECT * FROM x FETCH FIRST 10 ROWS ONLY"]:
            with self.subTest(sql=sql):
                self.assertEqual(validate_sql(sql, 100), f"SELECT * FROM (\n{sql}\n) LIMIT 100")

    def test_accepts_with(self) -> None:
        self.assertTrue(validate_sql("WITH a AS (SELECT 1) SELECT * FROM a", 10).endswith(") LIMIT 10"))

    def test_keyword_inside_literal_is_allowed(self) -> None:
        validate_sql("SELECT * FROM x WHERE c = 'DROP; DELETE'", 10)

    def test_rejects(self) -> None:
        cases = [
            "",
            "DELETE FROM x",
            "SELECT 1; DROP TABLE x",
            "SELECT * FROM x -- comment",
            "SELECT * FROM x /* c */",
            "CREATE TABLE t AS SELECT 1",
            "SHOW TABLES",
            "ALTER SESSION SET QUERY_TAG = 'x'",
            "SELECT * FROM x WHERE a IN (SELECT 1); INSERT INTO z VALUES (1)",
            "SELECT 'a\\''; DROP TABLE x; SELECT ''",
            "SELECT SNOWFLAKE.CORTEX.COMPLETE('m', 'p')",
            "SELECT * FROM snowflake.account_usage.login_history",
            "SELECT SYSTEM$WHITELIST()",
            "SELECT * FROM SNOWFLAKE_SAMPLE_DATA.INFORMATION_SCHEMA.TABLES",
            "SELECT * FROM TABLE(GENERATOR(ROWCOUNT => 1000000000))",
            "SELECT * FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))",
            "SELECT GET_PRESIGNED_URL(@s, 'f')",
            'SELECT * FROM "SNOWFLAKE"."ACCOUNT_USAGE"."LOGIN_HISTORY"',
            "SELECT * FROM IDENTIFIER('SNOWFLAKE.ACCOUNT_USAGE.LOGIN_HISTORY')",
            "SELECT * FROM x // comment",
            "SELECT $$'$$; DROP TABLE x; SELECT $$'$$",
            "SELECT AI_COMPLETE('m', 'p')",
            "SELECT ai_classify(C_COMMENT, ['a', 'b']) FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER",
            "SELECT PROMPT('x {0}', 1)",
            "SELECT COMPLETE('m', 'p')",
            "SELECT summarize(C_COMMENT) FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER",
            "SELECT EMBED_TEXT_768('m', 'x')",
        ]
        for sql in cases:
            with self.subTest(sql=sql), self.assertRaises(SqlRejected):
                validate_sql(sql, 100)


class ExtractTablesTest(unittest.TestCase):
    def test_unique_in_order(self) -> None:
        sql = f"SELECT * FROM {T}.LINEITEM l JOIN {T}.orders o ON 1=1 JOIN {T}.LINEITEM x ON 1=1"
        self.assertEqual(extract_tables(sql), ["LINEITEM", "ORDERS"])


if __name__ == "__main__":
    unittest.main()
