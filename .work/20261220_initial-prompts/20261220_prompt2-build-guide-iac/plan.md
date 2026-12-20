# Step 1 計画案（ユーザー確認用）

入力：step0-consistency.md、research/R1_hosted-agent.md、research/R2_template-naming.md

## 1. 調査で確定・変更した前提

| 項目 | 結論 | 反映先 |
|---|---|---|
| Q-15 パッケージ | `agent-framework-foundry-hosting-responses==1.0.0rc2`、`agent-framework-foundry==2.1.0`、`agent-framework-core==1.29.0`、`azure-ai-projects>=2.3.0`（構築日に PyPI で再確認して固定） | requirements.txt、verification-log |
| Q-15 公開方法 | `ResponsesWorkflowHostServer(workflow=<リクエストごとのファクトリ>)`。`as_agent()` 方式・foundry-samples の旧サンプルは使わない | app/workflow、設計書 §8.1 |
| Q-15 定義ファイル | `azure.yaml` 1 本（`host: azure.ai.agent`、`codeConfiguration`）。`agent.yaml` は非推奨で作らない | app/workflow/azure.yaml |
| Q-15 azd | azd 1.37.0 以上、拡張 `azure.ai.agents`（`microsoft.foundry` メタパッケージ） | 10・50 の手順 |
| 環境変数 | `MODEL_DEPLOYMENT_NAME` → `AZURE_AI_MODEL_DEPLOYMENT_NAME`。`FOUNDRY_*`・`AGENT_*`・`APPLICATIONINSIGHTS_CONNECTION_STRING` は予約（App Insights はプラットフォームが接続から注入） | 設計書 §6.6 |
| MCP 呼び出し | `MCPStreamableHTTPTool(static_headers=...)`＋`call_tool(name, sql=...)`。ヘッダーは事前検証どおり Bearer＋`X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` | E2、設計書 §5.3・§7.5 |
| Q-19 実行 ID | エージェント固有の Entra Agent ID。`azd ai agent show -o json` の `instance_identity.principal_id`。モデル呼び出しのロールは不要 | deploy-agent、設計書 §5.1・§5.2 |
| Q-20 学習者のロール | プロジェクトスコープで Foundry Project Manager（デプロイ要件）、Key Vault Secrets Officer | rbac モジュール |
| Q-21 | PNA 無効でも ARM からシークレット作成可。ただし PAT は IaC に載せない。VM パスワードは既定どおりパスワードマネージャー | 設計書 §5.5 |
| Q-24 | `aif`。Key Vault 3〜24 文字 → `kv-fdylab-jpe-<sfx>` は `<sfx>` 最大 10 文字 | P- |
| Q-27 | `microsoft-foundry/foundry-samples`、MIT、commit `17cd7b5`（2026-11-18） | ADR-014、NOTICE |
| テンプレートとの差分 | テンプレートは App Insights の取り込みを AMPLS で閉域化 → D-18 に合わせて AMPLS は取り込まない。`a365LoggingEnabled` はテンプレートになく API `2026-03-15-preview` が必要 | §6.7 改変点 |
| 監視接続 | テンプレートのアカウント接続（`category: AppInsights`）を流用（プラットフォームの環境変数注入の条件） | foundry モジュール |

## 2. 手順 ID 一覧

（前版の表を維持。変更点のみ）

- B-50-03「最小エージェント」は別コードを作らず、同じ app/workflow を `WORKFLOW_MODE=diag` でデプロイ（Key Vault から PAT 取得 → MCP で `SELECT CURRENT_IP_ADDRESS()`。LLM を呼ばない）。IC-05・06・07・04 をこれで確認し、B-50-06 で `WORKFLOW_MODE=sql` に切り替え
- 「ローカル実行」（B-50-02）は踏み台 VM 上で実行（Foundry・Key Vault が PNA 無効のため）

## 3. IaC（infra/bicep/）

- `main.bicep`：`targetScope = 'subscription'`。RG の作成、予算（サブスクリプションスコープ）、RG 内のモジュール呼び出し。what-if は `az deployment sub what-if`
- modules/：`network.bicep`（VNet・3 サブネット・NSG 2・NAT・PIP）、`dns.bicep`（ゾーン 4＋リンク）、`monitoring.bicep`（Log Analytics・App Insights）、`foundry.bicep`（アカウント・PE・プロジェクト・モデル・App Insights 接続）、`keyvault.bicep`（KV・PE）、`jumpbox.bicep`（VM・Bastion Developer）、`rbac.bicep`（学習者のロール）、`budget.bicep`
- params/：`main.bicepparam`（既定）。予備アドレスは同ファイルのコメントで切り替え方を示す（ファイルを増やさない）
- 実行時に渡す値（ファイルに書かない）：VM 管理者パスワード（`@secure()`）、学習者の objectId（スクリプトが `az ad signed-in-user show` で取得）、予算の通知先メール
- `NOTICE.md`：テンプレート 11 の出典・MIT・コミット・改変点

## 4. スクリプト（scripts/。.ps1 と .sh の両方）

| スクリプト | 実行場所 | 引数 | 流れ |
|---|---|---|---|
| deploy | ローカル PC | `-ParamFile`、`-Yes` | 前提確認（az・ログイン・プロバイダー登録）→ 秘密を対話入力 → what-if → 確認 → `az deployment sub create` → 出力（NAT の PIP 等）と所要時間を記録 |
| destroy | ローカル PC | `-ParamFile`、`-Yes` | 確認 → hosted agent 削除（踏み台からの実行を案内。ARM で消せる範囲は ARM）→ モデルデプロイ → プロジェクト → アカウント削除 → パージ → SAL 解放待ち（サブネット削除のリトライ、最大 30 分）→ Key Vault 削除・パージ → RG 削除 → 残存確認 |
| vm-start／vm-stop | ローカル PC | `-ParamFile` | 起動／割り当て解除と電源状態の確認 |
| deploy-agent | 踏み台 VM | `-Mode diag\|sql`、`-Build remote\|bundled` | 用語集のコピー → azd で デプロイ → 実行 ID の取得 → Key Vault Secrets User の付与（冪等）→ 反映待ち |

- 共通：`scripts/lib/common.(ps1|sh)`。値は `az bicep build-params` で bicepparam から読む。デプロイ結果は `az deployment sub show` の出力から取得
- Snowflake のアカウント URL は環境変数（または azd の環境値。リポジトリに残らない）

## 5. Snowflake（snowflake/sql/）

`01_base.sql`（WH・DB・スキーマ・ロール・RM）、`02_service_user.sql`、`03_mcp_server.sql`、`04_network_policy.sql`（ルールは `FDYLAB_DB.AGENT`、値の置換は ALTER）、`05_pat.sql`（踏み台で発行）、`09_checks.sql`、`90_teardown.sql`、`51_optional_cortex_analyst.sql`。すべて冪等（`IF NOT EXISTS`、既存オブジェクトを壊さない）

## 6. 用語集の同梱

deploy-agent が `data/glossary/*.md` を `app/workflow/glossary/` にコピーしてからデプロイ。コピー先は `.gitignore`。正本は `data/glossary/` のみ

## 7. ディレクトリ構成（CLAUDE.md §8 の更新案）

```
docs/03_build/00_overview.md 10_azure-base.md 20_snowflake.md 30_foundry.md 50_workflow.md 70_test.md 80_start-stop.md 90_teardown-troubleshooting.md
docs/04_parameters/parameter-sheet.csv parameter-sheet.md
infra/bicep/main.bicep modules/*.bicep params/main.bicepparam NOTICE.md
scripts/deploy|destroy|vm-start|vm-stop|deploy-agent .ps1/.sh、scripts/lib/
snowflake/sql/01〜09, 51, 90
app/workflow/azure.yaml main.py workflow/ requirements.txt README.md
data/glossary/glossary.md tables.md
```

## 8. 実行の段取り（担当）

| 段 | 内容 | 担当（モデル） |
|---|---|---|
| A | パラメータシート（正本） | W-P（opus） |
| B | 並行：IaC＋deploy/destroy/vm-*（W-I、opus）／app＋用語集＋deploy-agent（W-A、opus）／Snowflake SQL（W-S、sonnet） | 3 並列 |
| C | 構築手順書（コード確定後に執筆。00〜30／50〜90 の 2 並列、opus） | W-D1、W-D2 |
| D | 既存文書の更新（設計書・要件・ADR・verification-log・README・CLAUDE.md） | W-U（sonnet）＋監督 |
| E | 静的検証＋独立レビュー（code-reviewer、security-reviewer、整合性） | 独立エージェント |

- 指示書の順（手順書 → コード）を入れ替え、コマンドとファイル名を確定させてから手順書を書く（記述の食い違いを防ぐため）
