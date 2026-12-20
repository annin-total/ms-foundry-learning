-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 04_network_policy：NAT の PIP のみを許可するネットワークルール／ポリシーをサービスユーザーに適用
-- 実行場所：Snowsight の SQL ワークシート（自宅 PC）。実行ロール：ACCOUNTADMIN
-- 前提：02_service_user.sql 実行済み。Azure の NAT Gateway の PIP が確定していること
-- 置換する値：<nat-pip>（NAT の PIP。IPv4。2 か所のどちらか一方のみ使う）。ワークシート上で置換し、本ファイルは変更しない
-- 実行方法：A（新規）または B（既存ルールの値の置換）のどちらかを選び、1 文ずつ Run して直後の DESC で確認。
--           その後 C を実行
-- 注意：ポリシーが参照中のルールへの CREATE OR REPLACE は再実行可否が未確認（Q-36）のため使わない。
--       値の変更は ALTER NETWORK RULE ... SET VALUE_LIST（追加ではなく置換）
-- 注意：ポリシーは人の管理者ユーザーには適用しない（ロックアウト防止）

USE ROLE ACCOUNTADMIN;

-- A. 新規作成（ルールが存在しない場合。事前検証で作成済みなら B）
CREATE NETWORK RULE IF NOT EXISTS FDYLAB_DB.AGENT.FDYLAB_NR_NAT
  TYPE = IPV4
  MODE = INGRESS
  VALUE_LIST = ('<nat-pip>/32')
  COMMENT = 'allow NAT Gateway PIP only';

-- B. 既存ルールの値を <nat-pip>/32 に置換（事前検証のダミー IP からの切替）
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('<nat-pip>/32');

-- 期待：value_list が <nat-pip>/32 のみ
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;

-- C. ポリシーの作成とサービスユーザーへの適用
CREATE NETWORK POLICY IF NOT EXISTS FDYLAB_NP_AGENT
  ALLOWED_NETWORK_RULE_LIST = ('FDYLAB_DB.AGENT.FDYLAB_NR_NAT');
ALTER USER FDYLAB_AGENT_SVC SET NETWORK_POLICY = FDYLAB_NP_AGENT;

-- 期待：key=NETWORK_POLICY、value=FDYLAB_NP_AGENT、level=USER
SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;
DESC NETWORK POLICY FDYLAB_NP_AGENT;
