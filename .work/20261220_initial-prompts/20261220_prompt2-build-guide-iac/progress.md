# 進捗管理：プロンプト2（構築手順書・パラメータシート・IaC）

- ブランチ：`docs/prompt2-build-guide-iac`
- 開始日：2026-12-20
- 指示書：`.work/20261220_initial-prompts/prompt-2-build-guide-iac.md`／前提：`CLAUDE.md`
- 制約：Azure・Snowflake・M365 への実変更なし。秘密情報は `<...>`。docs から `.work/` を参照しない

## ワークフロー

| # | ステップ | 担当 | 状態 | 成果物 |
|---|---|---|---|---|
| 0a | 整合性チェック（Q-／IC-／矛盾の一覧、事前検証の照合） | サブエージェント S0（opus） | 完了 | step0-consistency.md |
| 0b | 版依存事項の調査（hosted agent・MAF・azd、実行 ID、RBAC） | サブエージェント R1（opus） | 実行中 | research/R1_hosted-agent.md |
| 0c | 版依存事項の調査（テンプレート 11、CAF 略語、KV PNA と ARM） | サブエージェント R2（sonnet） | 完了 | research/R2_template-naming.md |
| 1 | 手順構成案・IaC 構成・スクリプト・ディレクトリ案の提示 → **ユーザー確認** | 監督 | 完了 | plan.md |
| 2 | パラメータシート | W-P（opus） | 完了 | docs/04_parameters/ |
| 3 | 構築手順書 | W-D1（20/30/50/70）・W-D2（00/10/80/90）opus | 完了 | docs/03_build/ |
| 4 | IaC＋deploy/destroy/vm-*（W-I opus、W-P 後）／app・用語集・deploy-agent（W-A opus）／SQL（W-S sonnet） | 3 担当 | 完了 | infra/, scripts/, snowflake/, app/, data/ |
| 5 | 静的検証・独立レビュー | 監督＋code-reviewer×2・security-reviewer・opus | 完了（指摘は全担当で反映） | review.md |
| 6 | 既存文書の更新（設計書・要件・ADR・verification-log・README・CLAUDE.md）・PR | W-U（sonnet）＋監督 | 完了 | — |

## 決定事項

| 項目 | 決定 | 日付 |
|---|---|---|
| 計画 | plan.md を承認（sub スコープの main.bicep、diag モード、コード先行→手順書、引き継ぎ §4 の 7 項目は案どおり） | 2026-12-20 |
| docs 修正範囲 | 矛盾 17 件・解消 Q- のマーカー除去を本 PR で実施（改訂履歴に記録） | 2026-12-20 |
| a365LoggingEnabled | Bicep でアカウントの API を 2026-03-15-preview に上げて設定 | 2026-12-20 |
| template11 原本 | research/template11/ はコミットから外し手元に残す（出典は infra/bicep/NOTICE.md・ADR-014） | 2026-12-20 |
| 静的検証ツール | Bicep CLI、PowerShell、sqlfluff（scratch venv）の導入を承認 | 2026-12-20 |

## ログ

- 2026-12-20：ブランチ作成。指示書・要件 §9・設計書 §3/§5/§6/§7/§12・事前検証 §5〜7 を監督が確認。Step 0 と調査 2 件を並行で開始
- 2026-12-20：R2 完了。Q-27（MIT、commit 17cd7b5、2026-11-18）、Q-24（aif 等）、Q-21（ARM で作成可）解消。差分：a365LoggingEnabled はテンプレートに無く API 2026-03-15-preview、テンプレートは AMPLS で取り込み閉域化（D-18 と衝突→流用時に外す）、smalldisk SKU 名・RG スコープ予算は要確認
- 2026-12-20：S0 完了。解消 Q-04/05/30/32/33、一部 Q-06/18、Q-17 残。新 Q- 案 Q-34〜39、更新案 U-01〜25、矛盾 17 件（C-01 遮断時コード、C-02 追加ヘッダー、C-03 §12.2 手順0、C-04 期限、C-05/06 ルール置き場・LOGIN_HISTORY）。未決 22 件。BL-07（docs 修正範囲）はユーザー確認
- 2026-12-20：R1 完了（Q-15/19/20 解消、ResponsesWorkflowHostServer、azure.yaml 1 本、Agent ID）。Step 1 をユーザーが承認。W-P・W-A・W-S・W-U を並行で開始、ツール導入
- 2026-12-20：検証ツール導入：Bicep CLI 0.50.24（~/.azure/bin）、PowerShell 7.7.1（brew formula。cask は廃止）＋PSScriptAnalyzer 1.25.0、sqlfluff 4.6.1（scratchpad の venv-sqlfluff）
- 2026-12-20：W-S 完了（snowflake/sql 8 本、ツール fdylab_sql、query_timeout 45、RM 5 クレジット、PAT 名 FDYLAB_AGENT_PAT・日数推奨 7 ※設計書は既定 15 日→W-P と要調整）。sqlfluff parse：01〜04 は OK、05/09/51/90 は PAT・semantic view 構文が sqlfluff 未対応で unparsable（SHOW USER PROGRAMMATIC ACCESS TOKENS は事前検証で実行成功）
- 2026-12-20：W-U 完了（docs 13 ファイル、要件・設計 v1.2、V-23〜25、Q-34〜44 追加、リンク切れ 0）。残：CLAUDE.md の D-05/§2（Enterprise）・§8 と 00_README は監督。P-／B- 参照は 03/04 作成後に追記。予算は sub スコープ（RG 削除で残る）→ W-I に伝達。NOTICE.md を W-I が作成
- 2026-12-20：W-P 完了（216 パラメータ、CSV/md 一致を検証。生成スクリプトは scratchpad/wp）。PAT 7 日で確定し設計書 §5.3・05_pat.sql を監督が修正。CLAUDE.md の D-05/§1.2/§6 を監督が修正。W-I を起動、W-A に出力名を連絡
- 2026-12-20：W-A 完了（glossary 16 用語、app/workflow 14 モジュール、unittest 20 件 OK、shellcheck 0、deploy-agent 両版）。シート追記が必要：env SNOWFLAKE_MCP_ANALYST_TOOL、azd 環境値（KEY_VAULT_URI、AZURE_AI_MODEL_DEPLOYMENT_NAME、WORKFLOW_MODE、DEPENDENCY_RESOLUTION、AZURE_SUBSCRIPTION_ID、AZURE_LOCATION）、script 定数（AGENT_SERVICE、MODEL_DEPLOYMENT_NAME、RBAC_WAIT_INTERVAL_SEC=30、FOUNDRY_RESOURCE、DIAG_OK_MARKER）、SPAN fdylab.e2c.cortex_analyst → W-I 完了後にまとめてシート修正
- 2026-12-20：W-I 完了（infra/bicep main＋8 modules＋bicepparam＋NOTICE、deploy/destroy/vm-* 両版＋lib/common。bicep build/lint 警告 0（a365 は BCP037 抑止 1 か所）、shellcheck 0、PSSA 0、偽 az で通し確認）。suffix は環境変数 FDYLAB_SUFFIX。監督が設計書 §12.4 のパージを az cognitiveservices account purge に修正。W-P（シート差分）・W-A（ps1 警告）を再開、W-D2（00/10/80/90）を起動。W-D1（20/30/50/70）実行中
- 2026-12-20：W-D1 完了（20/30/50/70、計 1,951 行、リンク切れ 0、未定義 P- 0）。指摘 5 件：P-OUT-006→W-P、gitignore は誤認（app/workflow/.gitignore で除外済み）、deploy-agent のモデル名固定・README §5 の azd env 順→W-A、設計書 §9.1 ロール→監督修正済み。新【要確認】4 件（Bastion クリップボード、KV 監査ログ列名、gitleaks サブコマンド、Snowsight メニュー名）→ 要件 §9.2 に Q-45〜48 として監督が追加予定。W-D2 に所要時間・課金・IC 分岐を連絡
- 2026-12-20：W-P 追記完了（224 行、P-OUT-006・P-APP-012/035 修正）。W-A 追加修正完了（モデル名は modelName から導出、SNOWFLAKE_ACCOUNT_URL の流れ、#Requires 7.4）。監督が W-I の ps1 4 本に #Requires -Version 7.4 を追加。要件 §9.2 に Q-45〜48 を追加。再検証：PSSA 0 件、ps1 構文 6/6 OK、shellcheck -x 0 件
- 2026-12-20：W-D2 完了（00/10/80/90）。監督：シート §2 の sfx 指定方法を修正、CLAUDE.md §8・00_README（03/04 行、ID 体系、改訂 1.3）を更新、brief-common.md のローカルパスを除去。Step 5 独立レビュー 4 本（IaC/app/security/docs）を起動
- 2026-12-20：レビュー（app）完了：高 1（deploy-agent.ps1:83 初回 azd 環境なしで URL 未設定扱い）、中 6（sql_guard のバックスラッシュ回避・参照先制限なし、E2a のモデル例外未捕捉、MCP の汎用例外、cortex/diag の pats.get 例外、テスト不足、返品率の注記）、低 8。MAF API の使い方は python-1.29.0 ソースで正しいと確認
- 2026-12-20：セキュリティレビュー完了：高 0、実値混入なし。中 3（SQL ガードの \' 回避、CORTEX 関数等の呼び出し、PAT が az keyvault secret set --value の argv に出る）、低 9（$r に PAT 残存、平文文字列・クリップボード、SQL 版 PAT 発行、Windows 一時ファイルの ACL、disableLocalAuth=false、踏み台 NSG に snet-agent 拒否なし、RG の所有確認、エラー本文の露出、エージェントのロールのスコープ）
- 2026-12-20：レビュー（IaC）完了：確実に止める誤りなし。中 3（LA ワークスペースのソフトデリートで同名再作成、PE とモデルの並列作成、SAL 待ちが全失敗を 30 分リトライ）、低 6。W-I に IaC 指摘＋セキュリティ #7/#9/#10、W-A にアプリ指摘＋セキュリティ #1/#2/#11/#12 の修正を依頼。文書レビュー待ち（その後 W-D1/W-D2 に文書修正＋セキュリティ #3〜#6）
- 2026-12-20：文書レビュー完了（review.md、19 件：高 1／中 11／低 7。完了条件 #9 未、#2・#3・#10 一部）。H-01 対応として glossary/・packages/ の除外を app/workflow/.gitignore から直下 .gitignore へ移動（監督）。W-D1（20/30/50/70＋セキュリティ #3〜#6）、W-D2（00/10/80/90）に修正依頼。Q- 採番：Q-49 azd zip の除外、Q-50 予算 startDate、Q-51 a365 拒否、Q-52 capability host の削除ブロック、W-D1 は Q-53〜56、W-D2 は Q-57〜60
- 2026-12-20：W-D2 修正完了（Q-57〜59 新設、destroy 改修を反映）。Q- 追加分は pending-q.md に集約
- 2026-12-20：W-A 修正完了（unittest 29、ガード強化、query_flow/errors 分割、ロールをシークレット単位）。W-D1 修正完了（PAT を REST PUT で投入、zip 確認、Q-53）。監督：質問例相当 SQL 3 件がガード通過を確認、プロンプトに引用符識別子・バックスラッシュ禁止を追記。W-I 待ち
- 2026-12-20：W-I 修正完了（LA 完全削除、PE をモデル後、DNS 設定名、NSG Deny-Agent-Inbound、RG タグ managedBy の検証、SAL 由来のみ再試行、大文字小文字無視、Windows 一時ファイル ACL）。通し確認で W-I が .local/ を削除（作業前は存在せず）。監督が全静的検証を再実行：bicep build/lint/build-params 警告 0、py_compile OK、unittest 29 OK、shellcheck 0、PSSA 0、ps1 構文 OK、sqlfluff 01〜04 OK・05/09/51/90 は各 2 か所未対応構文。W-P（シート最終）・W-U（docs 最終・V-26 静的検証）を再開
- 2026-12-20：W-P・W-U 最終更新完了（シート 231 行、Q-01〜59、V-26 静的検証）。監督：設計書 §12.4・図に hosted agent の事前削除（手順 0）を追加。最終機械検査：リンク切れ 0、未定義 P- 0、未定義 Q- は欠番注記のみ、番号なし【要確認】は見出し・凡例のみ、docs→.work 参照 0、経緯表現 0、秘密情報なし、コード冒頭注記あり。コミット・PR へ
