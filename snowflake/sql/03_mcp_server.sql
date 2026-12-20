-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 03_mcp_server：Snowflake 管理の MCP サーバー FDYLAB_DB.AGENT.FDYLAB_MCP（SYSTEM_EXECUTE_SQL、read_only）
-- 実行場所：Snowsight の SQL ワークシート（自宅 PC）。実行ロール：ACCOUNTADMIN
-- 前提：01_base.sql 実行済み
-- 実行方法：Run All。CREATE OR REPLACE と GRANT は必ず続けて実行する
-- 冪等：MCP サーバーの変更構文は CREATE OR REPLACE のみ（ALTER MCP SERVER は文書にない）。
--       置き換えると USAGE の付与が消えるため、直後に再 GRANT する
-- ツール名 fdylab_sql、query_timeout 45 秒はワークフローの時間予算（設計書 §8.2）と一致させる。
-- 変更する場合はアプリの設定と同時に変える

USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP
  FROM SPECIFICATION $$
    tools:
      - title: "FDYLAB SQL"
        name: "fdylab_sql"
        type: "SYSTEM_EXECUTE_SQL"
        description: "Execute read-only SQL against SNOWFLAKE_SAMPLE_DATA.TPCH_SF1."
        config:
          read_only: true
          query_timeout: 45
          warehouse: "FDYLAB_WH"
  $$;
GRANT USAGE ON MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP TO ROLE FDYLAB_READER;

-- 期待：サーバー 1 件、FDYLAB_READER への USAGE（SHOW GRANTS 上は CORTEX_AGENT_SERVER と表示され得る）
DESC MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP;
