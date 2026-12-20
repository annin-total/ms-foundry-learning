-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 02_service_user：サービスユーザー FDYLAB_AGENT_SVC（hosted agent 専用。パスワードなし）
-- 実行場所：Snowsight の SQL ワークシート（自宅 PC）。実行ロール：ACCOUNTADMIN
-- 前提：01_base.sql 実行済み（FDYLAB_READER、FDYLAB_WH）
-- 実行方法：Run All。確認結果は最後の SHOW USERS に表示される
-- 冪等：IF NOT EXISTS と ALTER。全削除（90_teardown.sql）で無効化したユーザーは SET DISABLED = FALSE で再有効化する
-- ネットワークポリシーの適用は 04_network_policy.sql

USE ROLE ACCOUNTADMIN;

CREATE USER IF NOT EXISTS FDYLAB_AGENT_SVC
  TYPE = SERVICE
  DEFAULT_ROLE = FDYLAB_READER
  DEFAULT_WAREHOUSE = FDYLAB_WH
  COMMENT = 'hosted agent service user (PAT only)';
ALTER USER FDYLAB_AGENT_SVC SET
  DEFAULT_ROLE = FDYLAB_READER
  DEFAULT_WAREHOUSE = FDYLAB_WH
  DISABLED = FALSE;
GRANT ROLE FDYLAB_READER TO USER FDYLAB_AGENT_SVC;

-- 期待：type=SERVICE、default_role=FDYLAB_READER、disabled=false
SHOW USERS LIKE 'FDYLAB_AGENT_SVC';
