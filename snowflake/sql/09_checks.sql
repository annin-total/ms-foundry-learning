-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 09_checks：構築結果と受け入れ確認（AC-04、AC-07、AC-08、AC-12、IC-04）用の確認 SQL（読み取りのみ）
-- 実行場所：Snowsight の SQL ワークシート（自宅 PC または踏み台）。実行ロール：ACCOUNTADMIN
-- 前提：01〜04 実行済み。第 2 部は PAT 発行・hosted agent または踏み台からの MCP 呼び出し後
-- 実行方法：第 1 部は Run All（確認結果を 1 表にまとめる）。第 2 部は 1 文ずつ Run
-- 置換する値：<nat-pip>（第 2 部のみ。ワークシート上で置換し、本ファイルは変更しない）

USE ROLE ACCOUNTADMIN;

-- ===== 第 1 部：オブジェクトの存在と設定（AC-08 の適用確認、AC-12 の Resource Monitor） =====
SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';
SET q_rm = LAST_QUERY_ID();
SHOW WAREHOUSES LIKE 'FDYLAB_WH';
SET q_wh = LAST_QUERY_ID();
SHOW GRANTS TO ROLE FDYLAB_READER;
SET q_gr = LAST_QUERY_ID();
SHOW USERS LIKE 'FDYLAB_AGENT_SVC';
SET q_us = LAST_QUERY_ID();
SHOW MCP SERVERS IN SCHEMA FDYLAB_DB.AGENT;
SET q_mcp = LAST_QUERY_ID();
SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;
SET q_np = LAST_QUERY_ID();
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;
SET q_nr = LAST_QUERY_ID();
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;
SET q_pat = LAST_QUERY_ID();

SELECT 'RM（期待：quota=5、frequency=MONTHLY）' AS check_item, "name" || ' quota=' || "credit_quota" || ' frequency=' || "frequency" AS detail
  FROM TABLE(RESULT_SCAN($q_rm))
UNION ALL
SELECT 'WH（期待：auto_suspend=60、resource_monitor=FDYLAB_RM）', "name" || ' auto_suspend=' || "auto_suspend" || ' resource_monitor=' || "resource_monitor"
  FROM TABLE(RESULT_SCAN($q_wh))
UNION ALL
SELECT 'GRANT（期待：CORTEX_USER 系、MCP USAGE を含む）', "privilege" || ' on ' || "granted_on" || ' ' || "name"
  FROM TABLE(RESULT_SCAN($q_gr))
UNION ALL
SELECT 'USER（期待：type=SERVICE、disabled=false）', "name" || ' type=' || "type" || ' default_role=' || "default_role" || ' disabled=' || "disabled"
  FROM TABLE(RESULT_SCAN($q_us))
UNION ALL
SELECT 'MCP（期待：servers=1）', 'servers=' || COUNT(*)
  FROM TABLE(RESULT_SCAN($q_mcp))
UNION ALL
SELECT 'POLICY（期待：FDYLAB_NP_AGENT、level=USER）', "key" || '=' || "value" || ' level=' || "level"
  FROM TABLE(RESULT_SCAN($q_np))
UNION ALL
SELECT 'RULE（期待：<nat-pip>/32 のみ）', "name" || ' value_list=' || "value_list"
  FROM TABLE(RESULT_SCAN($q_nr))
UNION ALL
SELECT 'PAT（期待：role_restriction=FDYLAB_READER、status=ACTIVE）', "name" || ' role=' || "role_restriction" || ' expires_at=' || "expires_at" || ' status=' || "status"
  FROM TABLE(RESULT_SCAN($q_pat));

-- ===== 第 2 部：送信元 IP と実行 SQL（IC-04／AC-07／AC-08／AC-04）。1 文ずつ Run =====
-- INFORMATION_SCHEMA の関数はデータベースの指定が必要
USE DATABASE FDYLAB_DB;

-- ログイン履歴：CLIENT_IP が NAT の PIP のみ（hosted agent と踏み台はどちらも NAT 経由）。
-- 期待：FIRST_AUTHENTICATION_FACTOR=PROGRAMMATIC_ACCESS_TOKEN、IS_SUCCESS=TRUE。
-- 認証に失敗した PAT のログインは記録されない可能性がある【要確認：Q-35】
SELECT EVENT_TIMESTAMP, USER_NAME, CLIENT_IP, FIRST_AUTHENTICATION_FACTOR, IS_SUCCESS, ERROR_CODE, ERROR_MESSAGE
  FROM TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 50))
  ORDER BY EVENT_TIMESTAMP DESC;

-- AC-07／AC-08：NAT の PIP 以外の CLIENT_IP がないこと（期待：0 行）
SELECT DISTINCT CLIENT_IP
  FROM TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 1000))
  WHERE CLIENT_IP <> '<nat-pip>';

-- AC-04：MCP 経由の実行 SQL と更新系 SQL の拒否（期待：SELECT は SUCCESS、CREATE TABLE 等は FAIL でエラー 400109 または !399517!）
SELECT START_TIME, EXECUTION_STATUS, ERROR_CODE, ERROR_MESSAGE, LEFT(QUERY_TEXT, 200) AS query_text
  FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 50))
  ORDER BY START_TIME DESC;

-- AC-12：クレジット消費（Resource Monitor の used_credits、remaining_credits）
SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';
