# 全担当共通の前提（監督からの指示）

リポジトリ：本リポジトリのルート（ブランチ `docs/prompt2-build-guide-iac`。commit・push はしない。監督が行う）

## 必ず読む
- `CLAUDE.md`（共通前提。§7 記述ルール、§9 作業ルール）
- `.work/20261220_initial-prompts/prompt-2-build-guide-iac.md`（指示書）
- `.work/20261220_initial-prompts/20261220_prompt2-build-guide-iac/plan.md`（ユーザー承認済みの計画。**これが最優先**）
- 調査結果：同ディレクトリの `step0-consistency.md`、`research/R1_hosted-agent.md`、`research/R2_template-naming.md`、`research/template11/`

## 決定事項（ユーザー承認済み）
- `main.bicep` は `targetScope='subscription'`（RG・予算も作成）。what-if は `az deployment sub what-if`
- 最小エージェントは同じ app/workflow を `WORKFLOW_MODE=diag` でデプロイ（Key Vault から PAT 取得 → MCP で `SELECT CURRENT_IP_ADDRESS()`。LLM 呼び出しなし）
- `a365LoggingEnabled=false` は Bicep でアカウントの API を `2026-03-15-preview` にして設定
- 用語集：deploy-agent が `data/glossary/*.md` を `app/workflow/glossary/` にコピー（`.gitignore` 対象）
- ネットワークルールは `FDYLAB_DB.AGENT.FDYLAB_NR_NAT`（既存。構築時は ALTER で値を `<nat-pip>/32` に置換）
- 欠番：docs/03_build の 40・60
- Snowflake 認証ヘッダー：`Authorization: Bearer <pat>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN`。MCP ツールの SQL 引数名は `sql`
- 環境変数：`AZURE_AI_MODEL_DEPLOYMENT_NAME`（`MODEL_DEPLOYMENT_NAME` ではない）。`FOUNDRY_*`・`AGENT_*`・`APPLICATIONINSIGHTS_CONNECTION_STRING` は予約名で自分では設定しない
- 実行 ID はエージェント固有の Entra Agent ID（`azd ai agent show -o json` の `instance_identity.principal_id`）

## 守ること
- 応答・文書・コメントは日本語（コード識別子は英語）。文体は体言止め、表中心
- 秘密情報・個人情報（アカウント識別子、IP、メール、テナント ID、ユーザー名、ローカルパス、トークン）を書かない。`<...>` プレースホルダー
- 本文に修正の経緯を書かない（必要なら末尾の「改訂履歴」へ）。docs から `.work/` を参照しない
- `.env*`、`*.pem`、`*.key`、`secrets/` を読まない。パッケージをインストールしない（pip/npm/npx/brew 禁止。PyPI の JSON API の参照は可）
- Azure・Snowflake への実際の変更・デプロイをしない（`az` の読み取り系も不要）
- 記憶で API・SKU・名前を書かない。調査結果にないものは Microsoft Learn MCP（ToolSearch で `mcp__claude_ai_Microsoft_Learn__*` をロード）・公式 GitHub で確認し、確認できなければ【要確認：Q-xx】
- コードは YAGNI・KISS、1 ファイル 200 行目安、型注釈、例外を握り潰さない、docstring は 1 行、コメントは必要最小限。全ファイルの冒頭に「参考実装・デプロイ未検証・確認日 2026-12-20」をコメントで記載
- 担当外のファイルを編集しない。他担当との整合が必要な値は最終報告に「他担当への連絡事項」として書く
- 最終報告は 30 行以内：作成・変更したファイル、決めた値、未確認事項、他担当への連絡事項
