# 参考実装・デプロイ未検証・確認日 2026-12-20
import unittest

from workflow.config import ConfigError, WorkflowMode, load_settings

BASE = {
    "KEY_VAULT_URI": "https://kv-example.vault.azure.net/",
    "SNOWFLAKE_MCP_URL": "https://example.snowflakecomputing.com/api/v2/databases/D/schemas/S/mcp-servers/M",
    "FOUNDRY_PROJECT_ENDPOINT": "https://aif-example.services.ai.azure.com/api/projects/proj",
    "AZURE_AI_MODEL_DEPLOYMENT_NAME": "gpt-5.4-mini",
}


class LoadSettingsTest(unittest.TestCase):
    def test_defaults(self) -> None:
        s = load_settings(BASE)
        self.assertIs(s.mode, WorkflowMode.SQL)
        self.assertEqual((s.sql_max_rows, s.workflow_timeout_sec), (100, 240))
        self.assertEqual((s.pat_secret_name, s.mcp_sql_tool), ("snowflake-pat", "fdylab_sql"))

    def test_diag_does_not_need_model(self) -> None:
        env = {k: v for k, v in BASE.items() if not k.startswith(("FOUNDRY", "AZURE_AI"))}
        self.assertIs(load_settings({**env, "WORKFLOW_MODE": "diag"}).mode, WorkflowMode.DIAG)

    def test_errors(self) -> None:
        cases = [
            {**BASE, "WORKFLOW_MODE": "unknown"},
            {**BASE, "KEY_VAULT_URI": "http://insecure"},
            {k: v for k, v in BASE.items() if k != "SNOWFLAKE_MCP_URL"},
            {k: v for k, v in BASE.items() if k != "AZURE_AI_MODEL_DEPLOYMENT_NAME"},
            {**BASE, "SQL_MAX_ROWS": "0"},
            {**BASE, "WORKFLOW_TIMEOUT_SEC": "abc"},
            {**BASE, "WORKFLOW_TIMEOUT_SEC": "600"},
            {**BASE, "WORKFLOW_MODE": "cortex_analyst"},
        ]
        for env in cases:
            with self.subTest(env=env), self.assertRaises(ConfigError):
                load_settings(env)

    def test_cortex_requires_tool(self) -> None:
        env = {**BASE, "WORKFLOW_MODE": "cortex_analyst", "SNOWFLAKE_MCP_ANALYST_TOOL": "fdylab_analyst"}
        self.assertEqual(load_settings(env).mcp_analyst_tool, "fdylab_analyst")


if __name__ == "__main__":
    unittest.main()
