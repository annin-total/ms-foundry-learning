-- 参考実装・デプロイ未検証・確認日 2026-12-20
-- 05_pat：サービスユーザー FDYLAB_AGENT_SVC の PAT（Programmatic Access Token）の発行前確認・状況確認・失効
-- 実行場所：踏み台 VM の Edge で開いた Snowsight（PAT の値を自宅 PC に出さない。設計書 §5.3、§5.4）
-- 実行ロール：ACCOUNTADMIN（管理者ユーザー、MFA）
-- 前提：04_network_policy.sql 実行済み（サービスユーザーの PAT はネットワークポリシーなしでは発行・使用できない）
-- 実行方法：1 文ずつ Run
--
-- 値の扱い（最重要）
--   - PAT の値は発行時にのみ表示され、後から再表示できない。値をファイル・チャット・メモ・Git に残さない
--   - 発行は Snowsight の画面（Users & roles → FDYLAB_AGENT_SVC → Programmatic access tokens → Generate new token）を推奨。
--     Name=FDYLAB_AGENT_PAT、Role restriction=FDYLAB_READER、Expires in=<pat-days>（日）
--     SQL の ADD は非推奨：token_secret 列の値がクエリ結果のキャッシュ・ワークシートの履歴に残る
--   - 発行後は同じ踏み台の PowerShell で Key Vault に投入し、変数とクリップボードを消去する（手順書 B-20-06）
--   - 有効期限は発行後に変更できない（変更は失効して再発行）。既定 15 日、最大 365 日
--   - 同一ユーザーの PAT は最大 15 件（無効化分を含む）

USE ROLE ACCOUNTADMIN;

-- 発行前の確認：ポリシーが適用済み（level=USER）
SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;

-- （非推奨の代替）SQL で発行する場合。token_secret が結果表に表示され、結果のキャッシュ・履歴に残る。画面で発行できない場合に限る。<pat-days> は学習日数＋4 日（既定 7。P-SF-031）
-- ALTER USER FDYLAB_AGENT_SVC ADD PROGRAMMATIC ACCESS TOKEN FDYLAB_AGENT_PAT
--   ROLE_RESTRICTION = 'FDYLAB_READER'
--   DAYS_TO_EXPIRY = <pat-days>
--   COMMENT = 'hosted agent PAT';

-- 発行後の確認：name、role_restriction=FDYLAB_READER、expires_at、status=ACTIVE（値は表示されない）
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;

-- 失効（再発行時の旧 PAT、全削除時。PAT で認証したセッションからは実行できない）
-- ALTER USER FDYLAB_AGENT_SVC REMOVE PROGRAMMATIC ACCESS TOKEN FDYLAB_AGENT_PAT;
