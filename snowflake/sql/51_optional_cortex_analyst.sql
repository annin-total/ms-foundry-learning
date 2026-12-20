-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 51_optional_cortex_analyst：（任意。OPT-01、R-F06、D-19）semantic view と Cortex Analyst ツールの追加
-- 実行場所：Snowsight の SQL ワークシート（自宅 PC）。実行ロール：ACCOUNTADMIN
-- 前提：基本フロー（01〜05、AC-01〜AC-15）が完成していること。クレジットカード登録（トライアルの AI 機能の有効化）と
--       クロスリージョン推論の許容（R-N08）が済んでいること【要確認：Q-17】
-- 費用：Cortex Analyst は 67 クレジット／1,000 メッセージ（ウェアハウス費用は別）。Resource Monitor では監視できないため、
--       Snowsight の Budgets で上限を設定する
-- 実行方法：1 文ずつ Run し、直後の確認文で反映を確認
-- 冪等：semantic view は IF NOT EXISTS。MCP サーバーは CREATE OR REPLACE のため、直後に GRANT を再実行する
-- semantic view の列定義は構文確認済み（Snowflake Docs）。実行は未実施で、SELECT 付与の構文と Japan East での動作は【要確認：Q-17】

USE ROLE ACCOUNTADMIN;

-- 1. クロスリージョン推論の現在値（費用なし。Japan East はネイティブ提供がなくクロスリージョンが必要）
SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT;
-- 許容する場合のみ（値は Azure 向けの地域値。Japan East 向けの値の有無は【要確認：Q-17】）
-- ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';

-- 2. semantic view（TPC-H の顧客・注文。最小構成）
CREATE SEMANTIC VIEW IF NOT EXISTS FDYLAB_DB.AGENT.TPCH_SV
  TABLES (
    customers AS SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER PRIMARY KEY (c_custkey),
    orders AS SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS PRIMARY KEY (o_orderkey)
  )
  RELATIONSHIPS (
    order_customer AS orders (o_custkey) REFERENCES customers
  )
  FACTS (
    orders.order_amount AS o_totalprice
  )
  DIMENSIONS (
    customers.market_segment AS c_mktsegment WITH SYNONYMS ('segment'),
    orders.order_year AS YEAR(o_orderdate)
  )
  METRICS (
    customers.customer_count AS COUNT(DISTINCT c_custkey),
    orders.total_order_amount AS SUM(orders.order_amount),
    orders.avg_order_amount AS AVG(orders.order_amount)
  )
  COMMENT = 'TPC-H customers and orders for the fdylab learning environment';
SHOW SEMANTIC VIEWS IN SCHEMA FDYLAB_DB.AGENT;

-- 3. FDYLAB_READER に semantic view の SELECT を付与
GRANT SELECT ON SEMANTIC VIEW FDYLAB_DB.AGENT.TPCH_SV TO ROLE FDYLAB_READER;
SHOW GRANTS ON SEMANTIC VIEW FDYLAB_DB.AGENT.TPCH_SV;

-- 4. MCP サーバーに Cortex Analyst ツールを追加（置き換えるため、03_mcp_server.sql と同じ fdylab_sql を必ず含める）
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
      - title: "FDYLAB Cortex Analyst"
        name: "fdylab_analyst"
        type: "CORTEX_ANALYST_MESSAGE"
        identifier: "FDYLAB_DB.AGENT.TPCH_SV"
        description: "Answer natural-language questions about TPC-H customers and orders."
  $$;
GRANT USAGE ON MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP TO ROLE FDYLAB_READER;
DESC MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP;  -- 期待：ツール 2 個
