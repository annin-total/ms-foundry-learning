<!-- 参考実装・デプロイ未検証・確認日 2026-12-20 -->
# app/workflow：MAF ワークフロー（hosted agent）

TPC-H（`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1`）への質問に、同梱した用語集と Snowflake 管理 MCP サーバーで回答する Microsoft Agent Framework（MAF）のワークフロー。Foundry の hosted agent（Responses プロトコル）としてソースコードデプロイする。設計は `docs/02_design.md` §6.6、§7.3、§8、§10。

- 状態：参考実装。デプロイ・実行は未検証（構築時に IC-05〜07 で確認）
- 実装言語：Python 3.13（ランタイム `python_3_13`）

## 1. 構成

| パス | 責務 |
|---|---|
| `main.py` | エントリポイント。設定・用語集を読み込み、`ResponsesWorkflowHostServer` にリクエストごとのワークフローファクトリを渡す |
| `azure.yaml` | azd のプロジェクト定義（`host: azure.ai.agent`、`codeConfiguration`、環境変数） |
| `requirements.txt` | 直接依存（版を固定） |
| `workflow/config.py` | 環境変数の読み込みとバリデーション |
| `workflow/glossary.py` | E1：用語集・データ定義の読み込みと、質問に関係する用語の抽出 |
| `workflow/executors.py` | E1（用語集参照）、E2（E2a SQL 生成＋E2b MCP 照会）、E3（要約）の Executor |
| `workflow/builder.py` | `WorkflowBuilder` でのグラフ構築（モード別）、Responses 入力の解析 |
| `workflow/snowflake_mcp.py` | Key Vault からの PAT 取得（`DefaultAzureCredential`）、MCP ツール呼び出し（`MCPStreamableHTTPTool`） |
| `workflow/sql_guard.py` | SQL の一次防御（SELECT／WITH のみ、単一文、参照先・関数の制限、行数の上限）。最終防御は MCP ツールの `read_only` とロール `FDYLAB_READER` の権限 |
| `workflow/query_flow.py`、`errors.py` | E2 の再試行の状態機械（MAF に依存しない）、Snowflake 呼び出しの失敗の分類 |
| `workflow/llm.py` | モデル呼び出し（`FoundryChatClient`。プロジェクトエンドポイント経由の Responses API） |
| `workflow/prompts.py`、`answer.py`、`result_set.py` | プロンプト、応答の組み立て（参照元つき）、MCP 応答の解析 |
| `workflow/limits.py`、`messages.py` | 時間予算・再試行回数・スパン名、Executor 間のメッセージ |
| `workflow/diag.py`、`cortex.py` | `WORKFLOW_MODE=diag`、`cortex_analyst`（任意） |
| `tests/` | 外部に依存しない関数のユニットテスト（標準ライブラリ unittest） |
| `glossary/` | デプロイ時に `data/glossary/*.md` からコピー（Git 管理外。正本は `data/glossary/`） |

ワークフロー（`WORKFLOW_MODE=sql`）：

| 順 | Executor | 処理 |
|---|---|---|
| E1 | `e1_glossary` | 質問に用語名・別名を含む用語の定義を抽出（該当なしなら全文）。モデルを使わない |
| E2 | `e2_query` | E2a：モデルで SQL を生成 → 安全策で検証。E2b：MCP の SQL ツールで照会。再生成・再実行は各 1 回まで。Snowflake のエラー本文は利用者の応答に出さない（ログと再生成用のモデル入力のみ） |
| E3 | `e3_summarize` | モデルで要約し、結果表（最大 20 行）と参照元（用語・テーブル・実行 SQL）を付けて出力 |

## 2. 環境変数

| 変数 | 必須 | 既定値 | 内容 |
|---|---|---|---|
| `WORKFLOW_MODE` | — | `sql` | `sql`／`diag`／`cortex_analyst` |
| `KEY_VAULT_URI` | ○ | — | `https://<key-vault-name>.vault.azure.net/` |
| `SNOWFLAKE_PAT_SECRET_NAME` | — | `snowflake-pat` | PAT を格納したシークレット名 |
| `SNOWFLAKE_MCP_URL` | ○ | — | `https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP` |
| `SNOWFLAKE_MCP_SQL_TOOL` | — | `fdylab_sql` | `SYSTEM_EXECUTE_SQL` のツール名 |
| `SNOWFLAKE_MCP_ANALYST_TOOL` | `cortex_analyst` のみ ○ | — | `CORTEX_ANALYST_MESSAGE` のツール名 |
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | `sql`・`cortex_analyst` で ○ | — | `gpt-5.4-mini` |
| `FOUNDRY_PROJECT_ENDPOINT` | `sql`・`cortex_analyst` で ○ | — | hosted ではプラットフォームが注入。ローカル実行時のみ手動で設定 |
| `SQL_MAX_ROWS` | — | `100` | 結果行数の上限（1〜1000） |
| `WORKFLOW_TIMEOUT_SEC` | — | `240` | ワークフロー全体の上限（30〜280 秒） |
| `ENABLE_SENSITIVE_DATA` | — | `false` | MAF がプロンプト・応答本文をトレースに記録するか |
| `PYTHONNOUSERSITE` | — | `1` | 公式推奨 |

- `FOUNDRY_*`・`AGENT_*`・`APPLICATIONINSIGHTS_CONNECTION_STRING` などは予約名。`azure.yaml` に書かない（App Insights の接続文字列はプロジェクトの App Insights 接続からプラットフォームが注入し、ホストが OpenTelemetry を自動構成）
- 設定エラーは起動時に一覧で表示して終了（Fail Fast）

## 3. ローカル実行（踏み台 VM 上）

Foundry と Key Vault はパブリックアクセス無効のため、PE に到達できる踏み台 VM で実行する。PowerShell の例。

```powershell
az login
cd <repo>\app\workflow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
New-Item -ItemType Directory -Force glossary | Out-Null
Copy-Item ..\..\data\glossary\*.md .\glossary\

$env:WORKFLOW_MODE = 'sql'
$env:FOUNDRY_PROJECT_ENDPOINT = 'https://<foundry-account>.services.ai.azure.com/api/projects/<project>'
$env:AZURE_AI_MODEL_DEPLOYMENT_NAME = 'gpt-5.4-mini'
$env:KEY_VAULT_URI = 'https://<key-vault-name>.vault.azure.net/'
$env:SNOWFLAKE_MCP_URL = 'https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP'
python main.py
```

- ローカルでは `DefaultAzureCredential` が `az login` の資格情報を使う。学習者に Key Vault のシークレット読み取り権限（Key Vault Secrets Officer など）が必要
- ローカル実行（`python main.py`）ではトレースは App Insights に送られない

別のターミナルから呼び出す（ポート 8088）：

```powershell
$body = @{ input = '市場セグメント別の顧客数と平均注文額は？'; store = $true } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8088/responses `
  -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

Bash（Git Bash など）の場合：

```bash
curl -s -X POST http://localhost:8088/responses -H "Content-Type: application/json" \
  -d '{"input": "市場セグメント別の顧客数と平均注文額は？", "store": true}'
```

## 4. diag モード

`WORKFLOW_MODE=diag` は LLM を呼ばず、次の 2 点だけを確認する（最小エージェント。構築手順書 B-50-03・B-50-04）。

| 確認 | 期待 |
|---|---|
| Key Vault からの PAT 取得（実行 ID の RBAC、Key Vault の PE・DNS） | `PAT 取得：成功`、`status: pat=ok` |
| MCP で `SELECT CURRENT_IP_ADDRESS()` | `CLIENT_IP` が NAT の固定パブリック IP と一致（`status: ... mcp=ok`） |

- 入力文の内容は使わない（任意の文字列で呼び出す）
- PAT の値は出力・ログに一切出さない

## 5. デプロイ

踏み台 VM で `scripts/deploy-agent.ps1`（または `scripts/deploy-agent.sh`）を実行する。用語集のコピー、azd の環境値の設定、`azd deploy`、実行 ID への Key Vault Secrets User の付与（スコープはシークレット `snowflake-pat` 単位。B-20-06 で投入済みが前提）までを行う。手順は `docs/03_build/` の 50 を参照。

```powershell
./scripts/deploy-agent.ps1 -Mode diag     # 最小エージェント
./scripts/deploy-agent.ps1 -Mode sql      # 本番ワークフロー
./scripts/deploy-agent.ps1 -Mode sql -Build bundled   # remote_build が失敗する場合
```

- 前提：az（Bicep CLI）、azd と拡張 `azure.ai.agents`、PowerShell 7.4 以上（Bash 版は jq）。値は `infra/bicep/params/main.bicepparam`（location、modelName）とデプロイ `deploy-fdylab-jpe` の出力（projectEndpoint、keyVaultName、keyVaultUri、keyVaultId）から読む
- 初回は実行前に `$env:SNOWFLAKE_ACCOUNT_URL = '<orgname>-<account_name>.snowflakecomputing.com'`（Bash は `export SNOWFLAKE_ACCOUNT_URL=...`）を設定する。スクリプトが azd 環境 `fdylab` を作成（または選択）し、この値を書き込む（リポジトリ外の `.azure/` に保存）。2 回目以降は省略可（azd 環境の値を使う）
- `cortex_analyst` を使う場合は `azure.yaml` の `SNOWFLAKE_MCP_ANALYST_TOOL` 行のコメントを外し、azd の環境値に設定

## 6. テスト

```bash
cd app/workflow
python3 -m unittest discover -s tests -t .
```

MAF をインストールしなくても実行できる範囲（`sql_guard`、`glossary`、`config`、`result_set`、`prompts`、`answer`、`query_flow`（モデル・MCP をスタブ化した再試行の検証））のみ。

## 7. 【要確認】

| 項目 | 確認時期 |
|---|---|
| `ResponsesWorkflowHostServer` で文字列入出力がプレイグラウンドに期待どおり表示されるか（Q-03） | IC-06 |
| `azure.yaml` の `endpoint`・`dependencyResolution`・`env` の値の中での `${VAR}` 展開 | 初回デプロイ |
| `SYSTEM_EXECUTE_SQL` の応答で列名が `resultSetMetaData.rowType[].name` にあるか（ない場合は `col1` などで表示） | 初回の sql 実行 |
| 認証失敗（ネットワークポリシーによる遮断・PAT 失効）が MCP の接続時に例外として現れるか（接続・認証失敗として扱う前提） | AC-08 |
| `bundled` で `packages/` がランタイムの import パスに入るか | `-Build bundled` 使用時 |
| 行数の上限で `SELECT * FROM (<SQL>) LIMIT n` と包んだとき、内側の ORDER BY の順序が保たれるか（Snowflake は保証しない。モデルには LIMIT を付けるよう指示し、付いていれば包まない） | 初回の sql 実行 |
| シークレット単位のロール割り当てで hosted agent が PAT を取得できるか | B-50-04 |
| ローカル実行時のチェックポイント保存先（既定の `CheckpointStoreProvider`）がプロジェクトに接続できるか | B-50-02 |
