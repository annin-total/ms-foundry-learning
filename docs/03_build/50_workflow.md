# 構築手順書 50：ワークフロー（hosted agent）

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 用語集の確認と同梱、MAF ワークフローのローカル実行、最小エージェント（`WORKFLOW_MODE=diag`）のデプロイ、実行 ID への Key Vault Secrets User の付与、送信元 IP の確認、本番ワークフロー（`WORKFLOW_MODE=sql`）のデプロイ、プレイグラウンドでの確認 |
| 手順 ID | B-50-01〜B-50-07 |
| 関門 | IC-05・IC-06（B-50-03）、IC-07（B-50-04）、IC-04（B-50-05。[70_test.md](70_test.md) の T-07＝AC-07 と共用） |
| 参照元 | [要件定義書](../01_requirements.md)（R-F01〜R-F05、R-N02、R-N05、R-N07、R-N13、IC-04〜IC-07）、[設計書](../02_design.md) §5.1、§5.2、§6.6、§7.3、§8、§9.1、§10、§12.2、[ADR-003](../adr/ADR-003-hosted-agent-maf.md)、[ADR-004](../adr/ADR-004-source-code-deploy-without-acr.md)、[ADR-011](../adr/ADR-011-workflow-python-maf.md)、[ADR-015](../adr/ADR-015-glossary-bundled-markdown.md)、[ADR-016](../adr/ADR-016-snowflake-mcp-direct-call.md)、[ADR-020](../adr/ADR-020-key-vault-private-mi.md) |
| 参照先 | [70_test.md](70_test.md)（T-01〜T-07、T-14）、[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) |
| 使うファイル | [app/workflow/README.md](../../app/workflow/README.md)、[app/workflow/azure.yaml](../../app/workflow/azure.yaml)、[scripts/deploy-agent.ps1](../../scripts/deploy-agent.ps1)（Bash 版 [scripts/deploy-agent.sh](../../scripts/deploy-agent.sh)）、[data/glossary/](../../data/glossary/) |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-APP-NNN}`、`{P-RBAC-NNN}`、`{P-TOOL-NNN}`） |
| 画面表記の確認日 | 2026-12-20。Foundry ポータルの画面・メニュー名は変わりやすい。画面が本書と違う場合は CLI（本書の「CLI」欄）を正とする |

## 2. 前提と流れ

### 2.1 前提

| 項目 | 前提 |
|---|---|
| 操作する場所 | すべて踏み台 VM（Bastion 経由）。Foundry・Key Vault はパブリックアクセス無効のため、ローカル実行・デプロイ・呼び出しは PE に届く踏み台から行う（R-N13）。ロールの付与（ARM）だけはローカル PC からも可 |
| 踏み台の準備 | [B-10-08](10_azure-base.md) で、リポジトリの取得、Azure CLI（`{P-TOOL-001}`）、azd（`{P-TOOL-003}`）と拡張（`azd ext install microsoft.foundry`。`{P-TOOL-004}`、`{P-TOOL-005}`）、PowerShell 7（`{P-TOOL-006}`）、Python 3.13（`{P-TOOL-007}`）、`az login`、`azd auth login` が済んでいる |
| Snowflake | [20_snowflake.md](20_snowflake.md) の B-20-06 まで完了（Key Vault に `snowflake-pat`、ネットワークポリシー適用済み） |
| Foundry | [30_foundry.md](30_foundry.md) の B-30-05 まで完了（名前解決、モデルの応答） |
| `deploy-agent` の引数 | `-Mode diag\|sql\|cortex_analyst`（`{P-APP-019}`）、`-Build remote\|bundled`（`{P-APP-006}`）、`-ParamFile`（既定 `{P-GEN-008}`）、`-Yes`（確認の省略）。Bash 版は `--mode`、`--build`、`--param-file`、`--yes` |
| `deploy-agent` の処理 | 前提確認 → 用語集のコピー（`data/glossary/*.md` → `app/workflow/glossary/`。`{P-APP-031}`）→ azd 環境 `{P-APP-010}` の値の設定 → `azd deploy agent-fdylab-sql` → 実行 ID の取得 → Key Vault Secrets User の付与（冪等）→（diag のみ）PAT 取得の成功まで最大 `{P-RBAC-007}` 秒待機 |
| `azd down` | 既存プロジェクトに接続した azd 環境では何も削除しない。全削除は [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) の `destroy` |

### 2.2 流れ

| 順 | 手順 | モード | 確認すること |
|---|---|---|---|
| 1 | B-50-01 用語集の確認 | — | 正本 `data/glossary/` の内容 |
| 2 | B-50-02 ローカル実行 | sql | コードと設定（モデル・Key Vault・MCP）が踏み台で動くこと |
| 3 | B-50-03 最小エージェントのデプロイ | diag | IC-05（`remote_build`）、IC-06（プレイグラウンドの応答） |
| 4 | B-50-04 実行 ID と Key Vault Secrets User | diag | IC-07（実行 ID の特定、RBAC、PE 経由の PAT 取得） |
| 5 | B-50-05 送信元 IP | diag | IC-04（Snowflake から見た送信元＝NAT の PIP） |
| 6 | B-50-06 本番ワークフローのデプロイ | sql | 同じエージェントの新バージョン（実行 ID・ロールは引き継ぎ） |
| 7 | B-50-07 プレイグラウンドでの確認 | sql | 質問例への回答、参照元、トレース |

- diag モードは LLM を呼ばず、Key Vault からの PAT 取得と MCP での `SELECT CURRENT_IP_ADDRESS()` だけを行う（[README §4](../../app/workflow/README.md)）。ネットワーク・ID の関門（IC-04〜IC-07）をワークフロー本体の不具合と切り分けて確認するため、sql より先にデプロイする

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-50-01 | 用語集・データ定義の確認と同梱方式の理解 | 踏み台 VM（Bastion 経由） | B-10-08 | 10 分 | — | — |
| B-50-02 | ワークフローのローカル実行 | 踏み台 VM（Bastion 経由） | B-50-01、B-20-06、B-30-05 | 20 分 | — | モデルのトークン、WH（無償残高） |
| B-50-03 | 最小エージェント（diag）のデプロイとプレイグラウンドでの応答 | 踏み台 VM（Bastion 経由）、Foundry ポータル（踏み台のブラウザー） | B-50-02 | 20〜30 分 | IC-05、IC-06 | 【課金開始】hosted agent のセッション |
| B-50-04 | 実行 ID の特定と Key Vault Secrets User の付与・反映確認 | 踏み台 VM（Bastion 経由）（付与はローカル PC からも可） | B-50-03 | 5〜15 分 | IC-07 | — |
| B-50-05 | Snowflake から見た送信元 IP の確認 | 踏み台 VM（Bastion 経由）、Snowsight | B-50-04 | 10 分 | IC-04 | — |
| B-50-06 | 本番ワークフロー（sql）のデプロイ | 踏み台 VM（Bastion 経由） | B-50-05 | 15〜20 分 | — | — |
| B-50-07 | プレイグラウンドでの確認 | Foundry ポータル（踏み台のブラウザー） | B-50-06 | 15 分 | — | モデルのトークン、WH（無償残高） |

---

## B-50-01 用語集・データ定義の確認と同梱方式の理解

| 項目 | 内容 |
|---|---|
| 目的 | E1（用語集参照）が使う用語集・データ定義の内容と、hosted agent への同梱方式の確認 |
| 前提となる手順 | [B-10-08](10_azure-base.md)（踏み台にリポジトリを取得済み） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由） |
| 関連 | R-F02、R-F04、D-15、Q-22、`{P-APP-031}`、[設計書 §7.3](../02_design.md) |

### 操作

1. `data/glossary/glossary.md`（業務用語）と `data/glossary/tables.md`（TPCH_SF1 の 8 テーブルの列・結合キー・データ範囲）を開き、質問例（[要件定義書 §5.2](../01_requirements.md)）で効く用語（売上高、地域、納期遅れ、市場セグメント、注文額、返品率）があることを確認
2. 用語を追加・修正する場合は `data/glossary/` を編集（1 用語 1 見出し、「用語」「定義」「対応テーブル／列」「計算式」「例」の書式）。反映は再デプロイ（B-50-06）

### 同梱方式

| 項目 | 内容 |
|---|---|
| 正本 | `data/glossary/*.md` のみ |
| 同梱 | `deploy-agent` がデプロイの直前に `app/workflow/glossary/` へコピー（既存のコピー先は削除してから作り直す） |
| Git | コピー先（と bundled 用の `packages/`）はリポジトリ直下の `.gitignore` で Git 管理外。azd がデプロイの zip に含められるよう `app/workflow/.gitignore` には書かない。`app/workflow/glossary/` を直接編集しない |
| zip への同梱 | デプロイ後に zip の中身を確認（B-50-03 の関門 IC-05 の確認項目。azd が `.gitignore` などで除外しないことの確認【要確認：Q-49】） |
| 読み込み | hosted agent の起動時に 1 回読み込む。ファイルがなければ起動に失敗（diag も起動時に確認） |

### CLI で同じ操作をする場合（踏み台の PowerShell。コピーだけを手で行う場合）

```powershell
cd <repo-root>\app\workflow
New-Item -ItemType Directory -Force glossary | Out-Null
Copy-Item ..\..\data\glossary\*.md .\glossary\
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `data/glossary/` | `glossary.md`、`tables.md` の 2 ファイル |
| `git status` | `app/workflow/glossary/` が変更として表示されない |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `git status` にコピー先が出る | 直下の `.gitignore` にコピー先がない | コミットしない。直下の `.gitignore` に `app/workflow/glossary/` があるか確認 |
| 起動時に用語集のエラー | コピー漏れ（手動実行時）、またはデプロイの zip から除外された（Q-49） | ローカルは上のコピー手順。デプロイは `deploy-agent` を使い、B-50-03 の zip の確認を行う |

---

## B-50-02 ワークフローのローカル実行

| 項目 | 内容 |
|---|---|
| 目的 | デプロイ前に、踏み台上で sql モードのワークフローが動くこと（モデル、Key Vault、MCP、用語集）を確認し、デプロイ後の不具合と切り分ける |
| 前提となる手順 | B-50-01、[B-20-06](20_snowflake.md)、[B-30-05](30_foundry.md) |
| 所要時間の目安 | 20 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由。PowerShell 7 を 2 つ開く） |
| 関連 | R-F02〜R-F05、`{P-APP-012}`〜`{P-APP-018}`、`{P-TOOL-007}`〜`{P-TOOL-012}` |

### 操作（踏み台の PowerShell）

[app/workflow/README.md §3](../../app/workflow/README.md) の手順で実行する。値は次の表から設定（文書・ファイルに書き残さない）。

| 環境変数 | 値 | 取得元 |
|---|---|---|
| `WORKFLOW_MODE` | `sql` | `{P-APP-019}` |
| `FOUNDRY_PROJECT_ENDPOINT` | `{P-OUT-005}` | `az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.projectEndpoint.value -o tsv` |
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | モデルのデプロイ名 `{P-AIF-015}`（既定 `gpt-5.4-mini`） | `{P-APP-012}`（hosted agent では `deploy-agent` が `modelName` から自動設定） |
| `KEY_VAULT_URI` | `{P-OUT-008}` | `az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.keyVaultUri.value -o tsv` |
| `SNOWFLAKE_MCP_URL` | `{P-SF-020}` | B-20-01 のアカウント URL から組み立て |

ターミナル 1（起動。ポート 8088）：

```powershell
cd <repo-root>\app\workflow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# B-50-01 のコピー、上表の環境変数の設定（README §3）
python main.py
```

ターミナル 2（質問例 #3 を送信）：

```powershell
$body = @{ input = '市場セグメント別の顧客数と平均注文額は？'; store = $true } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8088/responses `
  -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

- ローカル実行の資格情報は学習者（`az login`）。Key Vault は学習者の Key Vault Secrets Officer で読める
- ローカル実行ではトレースは App Insights に送られない
- PyPI からの取得は踏み台の NAT 経由（`requirements.txt` の版は `{P-TOOL-008}`〜`{P-TOOL-012}`。RC を含むため構築日に PyPI で再確認）

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| 起動ログ | `starting workflow host: mode=sql`、設定エラーなし |
| 質問例 #3 の応答 | 5 区分の顧客数と平均注文額が [事前検証 §5.2](../05_pre-verification/snowflake-trial-check.md) と一致。区分名に和訳。参照元（用語「市場セグメント」「注文額」、テーブル CUSTOMER・ORDERS、実行 SQL）がある |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 起動時に設定エラーの一覧が出て終了 | 環境変数の不足・値の形式 | 表示された変数を上表のとおり設定（Fail Fast） |
| `pip install` が失敗 | 版が PyPI にない（RC の更新）、Python の版違い | `python --version` が 3.13 か確認。PyPI で版を再確認し `requirements.txt` を更新（verification-log に記録） |
| Key Vault で `Forbidden`・名前解決エラー | 学習者のロール、踏み台の DNS | [B-20-06](20_snowflake.md) の対処と同じ |
| モデル呼び出しが 401／403 | `FOUNDRY_PROJECT_ENDPOINT` の誤り、学習者のロール未反映 | プロジェクトエンドポイントを使う（アカウント端点ではない）。`{P-RBAC-002}` を確認 |
| MCP が 401 | PAT の失効・ネットワークルール | [B-20-06](20_snowflake.md) の対処 |
| チェックポイント保存のエラー | ローカル実行時の既定の保存先（`CheckpointStoreProvider`）がプロジェクトに接続できるか【要確認：Q-53】（README §7） | エラー内容を記録し、B-50-03 に進んでデプロイ後の動作で判断 |

---

## B-50-03 最小エージェント（diag）のデプロイとプレイグラウンドでの応答

| 項目 | 内容 |
|---|---|
| 目的 | 同じ `app/workflow` を `WORKFLOW_MODE=diag` でソースコードデプロイし、`remote_build` の成否（IC-05）とプレイグラウンドでの応答（IC-06）を確認 |
| 前提となる手順 | B-50-02（ローカル実行のターミナル 1 は Ctrl+C で停止） |
| 所要時間の目安 | 20〜30 分（RBAC の反映待ちを含む。`bundled` に切り替える場合は ＋15 分） |
| 操作する場所 | 踏み台 VM（Bastion 経由。PowerShell）、Foundry ポータル（踏み台のブラウザー） |
| 関連 | R-F01、D-03、D-04、D-15、Q-02、Q-03、Q-07、Q-40、Q-49、`{P-APP-001}`〜`{P-APP-011}`、`{P-APP-019}`〜`{P-APP-022}`、`{P-RBAC-002}` |
| 課金 | 【課金開始】hosted agent：呼び出しで開始したセッションの vCPU・メモリ × 時間（アイドル待機中も課金。`{P-APP-009}` の 15 分で自動終了） |

### 操作（踏み台の PowerShell）

```powershell
cd <repo-root>
$env:SNOWFLAKE_ACCOUNT_URL = '<snowflake-account-url>'   # {P-SF-003}。初回のみ。以後は azd 環境に保存される
./scripts/deploy-agent.ps1 -Mode diag
```

- 確認プロンプト（デプロイしてよいか）に `y`。スクリプトは diag のとき、PAT の取得に成功するまで最大 `{P-RBAC-007}` 秒、30 秒間隔で diag を呼び出して待つ（B-50-04 を含む）
- `azd deploy` の出力に Agent playground (portal) と Agent endpoint (responses) のリンクが表示される
- Bash の場合：`./scripts/deploy-agent.sh --mode diag`

### ポータルでの操作（Foundry ポータル、踏み台の Edge）

1. `https://ai.azure.com` > プロジェクト `{P-AIF-013}` > Build > Agents > `{P-APP-001}`（`agent-fdylab-sql`）を選び、Playground（または Open in playground）を開く（`azd deploy` の出力のリンクからも開ける）
2. 任意の文字列（例：`diag`）を送信

### CLI で同じ操作をする場合（踏み台の PowerShell）

| 操作 | コマンド |
|---|---|
| デプロイ（スクリプトを使わない場合の中核） | `cd app/workflow` で `azd env set WORKFLOW_MODE diag`、`azd env set DEPENDENCY_RESOLUTION remote_build`（ほかの値は `deploy-agent` の処理を参照）の後 `azd deploy agent-fdylab-sql --no-prompt` |
| 状態の確認 | `azd ai agent show -o json`（`app/workflow` で実行） |
| 呼び出し（プレイグラウンドの代替。IC-06 の分岐先） | `azd ai agent invoke "diag"`（`app/workflow` で実行）。または `azd env get-values` の `AGENT_..._RESPONSES_ENDPOINT` に `az rest --method post --resource https://ai.azure.com --url <endpoint> --body '{"input": "diag"}'` |
| コンテナーのログ | `azd ai agent monitor --follow` |

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `azd deploy` | 成功。エージェントのバージョンが active（`azd ai agent show` の状態） |
| デプロイした zip の中身 | `glossary/glossary.md`、`glossary/tables.md`、`main.py`、`requirements.txt`、`workflow/` を含む（bundled の場合は `packages/` も）。確認方法は下記 |
| スクリプトの最終行 | `diag：Key Vault から PAT を取得できた。…` |
| プレイグラウンドの応答 | `## 診断結果（WORKFLOW_MODE=diag）`、`Key Vault からの PAT 取得：成功`、`MCP の SELECT CURRENT_IP_ADDRESS() AS CLIENT_IP：成功`、JSON の応答、`status: pat=ok mcp=ok` |

デプロイした zip の中身の確認（踏み台の PowerShell。`app/workflow` で実行。出力先はリポジトリの外）：

```powershell
$zip = Join-Path $env:TEMP 'agent-fdylab-sql.zip'
azd ai agent code download agent-fdylab-sql --zip --dest $zip
Add-Type -AssemblyName System.IO.Compression.FileSystem
$names = [System.IO.Compression.ZipFile]::OpenRead($zip).Entries.FullName
$names | Where-Object { $_ -match '^(glossary/|packages/|main\.py$|requirements\.txt$)' } | Select-Object -First 20
Remove-Item $zip
```

### 関門 IC-05（ソースコードデプロイ）

| 項目 | 内容 |
|---|---|
| 確認内容 | `remote_build`（依存をプラットフォーム側で解決）のソースコードデプロイが、閉域構成（NAT 経由）で成功するか。あわせて、デプロイした zip に用語集（bundled なら `packages/`）が含まれるか |
| 解消する Q- | Q-07（あわせて Q-40：`azure.yaml` の `entryPoint` 表記と `endpoint: ${VAR}` の展開、Q-49：azd が `.gitignore` などで zip からファイルを除外するか） |
| 合否 | `azd deploy` が成功し、バージョンが active、かつ zip に `glossary/*.md`（bundled なら `packages/`）が含まれる → 合格 |
| 不成立時の分岐 | 10 分を超えて creating のまま、または pip の失敗で failed → `./scripts/deploy-agent.ps1 -Mode diag -Build bundled`（踏み台で Linux 用 wheel を `packages/` に同梱。`{P-APP-006}`）。`entryPoint` の受理エラー（Q-40）→ `azure.yaml` の `entryPoint: main.py`（文字列）を公式例の配列表記（`entryPoint:` の下に `- python`、`- main.py`）に変えて再デプロイ。それでも不可なら別フォルダーで `azd ai agent init --deploy-mode code --runtime python_3_13 --entry-point main.py` を実行して生成された表記に合わせる。`endpoint: ${VAR}` の展開エラー（Q-40）→ `azd env get-values` の `AZURE_AI_PROJECT_ENDPOINT` を確認し、展開されない場合は生成内容に合わせる。zip に用語集・`packages/` がない（Q-49。起動時に用語集の読み込みで失敗）→ azd の除外規則（`.gitignore` 以外の除外ファイルの有無）を確認し、コピー先・除外設定を見直す（例：コピー先をどの `.gitignore` の対象にもならない場所にする）。解決しない場合は SDK・REST で自作の zip をアップロードする方式（[設計書 §6.6](../02_design.md) のデプロイ手段）に切り替え |
| 記録 | 結果（日付、合否、ビルド方式、所要時間、zip の同梱の有無、受理された `entryPoint` の表記）を [99_verification-log.md](../99_verification-log.md) に追記し、Q-07・Q-40・Q-49 の種別を更新 |

### 関門 IC-06（プレイグラウンドでの応答）

| 項目 | 内容 |
|---|---|
| 確認内容 | 最小 MAF の hosted agent が、踏み台のブラウザーのプレイグラウンドで応答するか（Basic 構成＋VNet 注入＋hosted agent の組み合わせの実機確認を兼ねる） |
| 解消する Q- | Q-02、Q-03（あわせて Q-44：トレースの到達を B-50-07 で確認） |
| 合否 | プレイグラウンドに diag の結果が表示される → 合格 |
| 不成立時の分岐 | プレイグラウンドだけが不可 → Responses API（上表の `azd ai agent invoke`／`az rest`）で呼ぶ運用に切り替え（R-F01 の代替）。CLI でも応答しない・エージェントが起動しない → Basic＋VNet 注入＋hosted の組み合わせ不成立として Standard 構成（EXT-01。[設計書 §14](../02_design.md)）への切り替えを判断（アカウント再作成） |
| 記録 | 結果を [99_verification-log.md](../99_verification-log.md) に追記し、Q-02・Q-03 の種別を更新（IC-01 の結論も併記） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `azd 拡張 azure.ai.agents が未導入` | B-10-08 の拡張の導入漏れ | `azd ext install microsoft.foundry` |
| `SNOWFLAKE_ACCOUNT_URL が未設定` | 環境変数・azd 環境値がない | 上の `$env:SNOWFLAKE_ACCOUNT_URL` を設定して再実行 |
| `azd deploy` が 403・接続エラー | 自宅 PC で実行、踏み台の名前解決、学習者のロール未反映 | 踏み台で実行。[B-30-02](30_foundry.md) を確認。`{P-RBAC-002}` を確認 |
| バージョン作成が失敗（環境変数） | 予約名（`FOUNDRY_*`、`AGENT_*` など。`{P-APP-022}`）を設定した | `azure.yaml` の `env` から予約名を外す |
| diag の応答が `pat=ng` | 実行 ID へのロール未付与・未反映、Key Vault の PE・DNS | B-50-04 |
| diag の応答が `pat=ok mcp=ng` | ネットワークルールの値、PAT の失効、送信元が NAT の PIP でない | B-50-05、[B-20-05](20_snowflake.md)、[B-20-06](20_snowflake.md) |
| プレイグラウンドで応答がない・エラー | 起動失敗（用語集の欠落、依存の不足） | `azd ai agent monitor --follow` でログを確認 |

---

## B-50-04 実行 ID の特定と Key Vault Secrets User の付与・反映確認

| 項目 | 内容 |
|---|---|
| 目的 | hosted agent の実行 ID（エージェント固有の Entra Agent ID）を特定し、Key Vault Secrets User を付与して、PE 経由で PAT を取得できることを確認（IC-07） |
| 前提となる手順 | B-50-03（`deploy-agent` が付与まで実施済み。本手順はその確認と、手動で行う場合の方法） |
| 所要時間の目安 | 5 分（反映待ちが必要な場合は最大 15 分） |
| 操作する場所 | 踏み台 VM（Bastion 経由）。ロールの付与（ARM）はローカル PC からも可 |
| 関連 | R-N07、D-20、Q-08、Q-41、`{P-RBAC-005}`〜`{P-RBAC-008}`、`{P-OUT-009}`、[設計書 §5.1、§5.2](../02_design.md) |

### ポータルでの操作（Azure ポータル）

1. Azure ポータル > Key Vault `{P-KV-001}` > アクセス制御 (IAM) > ロールの割り当て
2. Key Vault Secrets User に、エージェントの実行 ID（種類：サービスプリンシパル。表示名はエージェントに対応する名前）があること

### CLI で同じ操作をする場合（踏み台の PowerShell。`app/workflow` で実行）

```powershell
cd <repo-root>\app\workflow
$principal = (azd ai agent show -o json | ConvertFrom-Json).instance_identity.principal_id   # {P-RBAC-006}
$kvId = az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.keyVaultId.value -o tsv   # {P-OUT-009}
az role assignment list --scope $kvId --assignee $principal --query "[].roleDefinitionName" -o tsv
# 付与されていない場合のみ（冪等。deploy-agent と同じ）
az role assignment create --assignee-object-id $principal --assignee-principal-type ServicePrincipal `
  --role 4633458b-17de-408a-b874-0445c86b69e6 --scope $kvId -o none
```

- 実行 ID は新しいバージョン（B-50-06 の sql への切り替え）でも同じ。エージェントを削除・再作成すると新しい ID になり再付与が必要【推測：Q-41】
- モデル呼び出しのロールは付与しない（`{P-RBAC-008}`。プロジェクトエンドポイントの Responses API は暗黙アクセス）

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `role assignment list` | `Key Vault Secrets User` |
| diag の応答（プレイグラウンドまたは `azd ai agent invoke "diag"`） | `Key Vault からの PAT 取得：成功`、`status: pat=ok` |
| Key Vault の監査ログ（任意。[70_test.md](70_test.md) の T-06 で実施） | SecretGet の呼び出し元が実行 ID |

### 関門 IC-07

| 項目 | 内容 |
|---|---|
| 確認内容 | 実行 ID を `instance_identity.principal_id` で特定し、デプロイ後に Key Vault Secrets User を付与して、hosted agent が Key Vault（PE 経由）から PAT を取得できるか |
| 解消する Q- | Q-08（あわせて Q-41 の観察：再デプロイで ID が変わらないこと） |
| 合否 | ロールが付与され、diag が `pat=ok` → 合格 |
| 不成立時の分岐 | 下表の順に確認。結果を [99_verification-log.md](../99_verification-log.md) に追記 |

| 確認 | 内容 |
|---|---|
| 付与先 | `principal_id` がエージェントの実行 ID か（プロジェクトの MI に付与していないか） |
| 反映待ち | 付与から 5〜10 分待って diag を再実行（`deploy-agent` は最大 `{P-RBAC-007}` 秒待機） |
| DNS リンク・PE | `privatelink.vaultcore.azure.net` の VNet リンクと A レコード（[B-30-02](30_foundry.md)）。hosted agent は VNet 注入のため同じ Private DNS ゾーンを使う |
| 取得失敗の種類 | diag の応答の例外名（`ClientAuthenticationError` 系は ID・ロール、接続・名前解決系は PE・DNS） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `azd ai agent show` が失敗 | `app/workflow` 以外で実行、azd 環境が未選択 | `app/workflow` で `azd env select fdylab` の後に再実行（`deploy-agent` は REST での取得も試みる） |
| `deploy-agent` が `600 秒以内に PAT を取得できない` で終了 | 反映の遅れ、付与先の誤り、DNS | 上の分岐表。反映待ちだけなら数分後に diag を再呼び出し |
| `az role assignment create` が権限エラー | 学習者がサブスクリプションの Owner でない | `{P-RBAC-004}` を確認 |

---

## B-50-05 Snowflake から見た送信元 IP の確認

| 項目 | 内容 |
|---|---|
| 目的 | hosted agent（委任サブネット）から Snowflake への送信元 IP が NAT の PIP であることの確認（IC-04。AC-07 と共用） |
| 前提となる手順 | B-50-04（diag が `pat=ok mcp=ok`） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由）、Snowsight（自宅 PC または踏み台） |
| 関連 | R-N02、R-N01、D-12、Q-06、`{P-OUT-001}`、`{P-SF-023}`、[設計書 §10.5](../02_design.md) |
| 使うファイル | [snowflake/sql/09_checks.sql](../../snowflake/sql/09_checks.sql) 第 2 部 |

### 操作

1. 踏み台で diag を呼び出し、応答の JSON の `CLIENT_IP` を画面で確認（プレイグラウンド、または `app/workflow` で `azd ai agent invoke "diag"`）。呼び出した時刻を控える
2. 同じ踏み台で NAT の PIP を表示して照合（値は文書・ファイルに書かない）

   ```powershell
   az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.natPublicIp.value -o tsv
   ```

3. Snowsight で `09_checks.sql` 第 2 部の `USE DATABASE FDYLAB_DB;` とログイン履歴の SELECT を 1 文ずつ Run し、手順 1 の時刻の行の `CLIENT_IP`・`FIRST_AUTHENTICATION_FACTOR` を確認。続けて `<nat-pip>` をワークシート上で置換した「NAT の PIP 以外の CLIENT_IP」の SELECT を Run

### CLI で同じ操作をする場合

上記のコマンドと `09_checks.sql` 第 2 部（SQL）。

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| diag の `CLIENT_IP` | NAT の PIP（`{P-OUT-001}`）と一致 |
| ログイン履歴（手順 1 の時刻） | `FIRST_AUTHENTICATION_FACTOR=PROGRAMMATIC_ACCESS_TOKEN`、`IS_SUCCESS` が成功、`CLIENT_IP` が NAT の PIP |
| NAT の PIP 以外の CLIENT_IP | 0 行 |

- 踏み台も同じ NAT から出るため、ログイン履歴だけでは hosted agent と踏み台を区別できない。判定は diag の応答（hosted agent 自身が Snowflake から受け取った送信元）を主とし、ログイン履歴は時刻で補強する

### 関門 IC-04（AC-07 と共用）

| 項目 | 内容 |
|---|---|
| 確認内容 | hosted agent の Snowflake への送信元 IP が NAT の PIP か |
| 解消する Q- | Q-06 |
| 合否 | 上表 3 行が期待どおり → 合格（[70_test.md](70_test.md) の T-07 は sql モードでの同じ確認を記録） |
| 不成立時の分岐 | 出口 IP の調査：diag の `CLIENT_IP` を一時的に控え、Azure のどの出口か（NAT の PIP 以外の Microsoft 管理の出口か）を確認。snet-agent への NAT の関連付け（`{P-NET-025}`）と既定の送信アクセス（`{P-NET-015}`。Q-13）を確認。原因が特定できるまでネットワークルールに別 IP を追加しない（追加する場合は一時的とし、IP は文書に書かない） |
| 記録 | 結果（日付、合否。IP の実値は書かない）を [99_verification-log.md](../99_verification-log.md) に追記し、Q-06 の種別を更新 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| ログイン履歴の関数がエラー | データベースが未指定 | `USE DATABASE FDYLAB_DB;` を先に Run |
| diag が `mcp=ng`（401） | ポリシーで遮断（送信元が NAT の PIP でない可能性）、PAT の失効 | ルールの値と PAT の状態を確認。送信元が NAT でない場合は上の分岐 |

---

## B-50-06 本番ワークフロー（sql）のデプロイ

| 項目 | 内容 |
|---|---|
| 目的 | 同じエージェントに `WORKFLOW_MODE=sql` の新バージョンをデプロイ（E1→E2→E3 のワークフロー） |
| 前提となる手順 | B-50-05（IC-04〜IC-07 合格） |
| 所要時間の目安 | 15〜20 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由。PowerShell） |
| 関連 | R-F02、R-F03、D-11、D-16、`{P-APP-012}`〜`{P-APP-020}`、`{P-APP-023}`〜`{P-APP-030}` |

### 操作（踏み台の PowerShell）

```powershell
cd <repo-root>
./scripts/deploy-agent.ps1 -Mode sql                    # IC-05 で bundled に切り替えた場合は -Build bundled
```

- 実行 ID とロールは引き継がれる（スクリプトは付与済みを検出して skip）
- 用語集を修正した場合も同じコマンドで再デプロイ
- Bash の場合：`./scripts/deploy-agent.sh --mode sql`

### CLI で同じ操作をする場合（`app/workflow` で実行）

```powershell
azd env set WORKFLOW_MODE sql
azd deploy agent-fdylab-sql --no-prompt
azd ai agent show -o json
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| スクリプトの出力 | `Key Vault Secrets User は付与済み（skip）`、完了メッセージ |
| `azd ai agent show` | 新しいバージョンが active、`instance_identity.principal_id` が B-50-04 と同じ |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 実行 ID が変わった | エージェントの削除・再作成 | B-50-04 で再付与【推測：Q-41】 |
| 新しいバージョンができない | zip の内容と定義が同じ（内容アドレス型） | `WORKFLOW_MODE` などの値が変わっているか `azd env get-values` で確認 |

---

## B-50-07 プレイグラウンドでの確認

| 項目 | 内容 |
|---|---|
| 目的 | 踏み台のブラウザーのプレイグラウンドで質問し、用語集を反映した回答と参照元が返ること、トレースが届くことの確認（受け入れテストの前の動作確認） |
| 前提となる手順 | B-50-06 |
| 所要時間の目安 | 15 分 |
| 操作する場所 | Foundry ポータル（踏み台のブラウザー） |
| 関連 | R-F01〜R-F05、R-N05、R-N10、Q-03、Q-25、Q-44、`{P-APP-029}`、`{P-APP-030}`、[設計書 §8.4、§9.1、§10](../02_design.md) |

### ポータルでの操作（Foundry ポータル、踏み台の Edge）

1. `https://ai.azure.com` > プロジェクト `{P-AIF-013}` > Build > Agents > `agent-fdylab-sql` > Playground
2. 質問例 #3「市場セグメント別の顧客数と平均注文額は？」を送信
3. Agents > Traces（またはプレイグラウンド横の Traces タブ）で、該当の呼び出しのトレースを開き、`fdylab.e1.glossary`→`fdylab.e2a.sqlgen`→`fdylab.e2b.mcp`→`fdylab.e3.summarize` の順のスパンを確認

### CLI で同じ操作をする場合（踏み台、`app/workflow` で実行）

```powershell
azd ai agent invoke "市場セグメント別の顧客数と平均注文額は？"
azd ai agent monitor --follow      # 別のターミナルでログを確認
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| 回答 | 日本語の本文、結果表（最大 20 行）、「参照元」節（用語「市場セグメント」「注文額」、テーブル `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER`・`ORDERS`、実行 SQL） |
| 数値 | [事前検証 §5.2](../05_pre-verification/snowflake-trial-check.md) と一致 |
| 応答時間 | 目安 60 秒以内（R-N10。記録のみ【推測：Q-25】） |
| トレース | Traces に E1〜E3 のスパンが表示される（App Insights 接続による注入の確認。【要確認：Q-44】） |

- 質問例 3 件の正式な判定、KQL での確認、応答時間の記録は [70_test.md](70_test.md)（T-01〜T-03、T-14）

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 約 5 分でタイムアウト | ワークフロー全体の上限（`{P-APP-018}` 240 秒）超過、`proxy_timeout`（約 300 秒）【推測：Q-25】 | Traces・`azd ai agent monitor` でどのステップが遅いか確認。ウェアハウスの再開待ち、モデルの 429 |
| SQL の誤り（割引前の金額など） | 用語集の該当用語が抽出されない | 質問の表現と用語の別名を確認し、`data/glossary/` を修正して B-50-06 を再実行 |
| 回答に「接続・認証失敗」 | MCP の 401（PAT の失効、ポリシーの遮断） | [B-20-06](20_snowflake.md) の対処。PAT を再発行したら B-50-06 の再デプロイは不要（実行時に Key Vault から取得。401 時に 1 回再取得） |
| Traces に何も出ない | App Insights 接続による注入がない【要確認：Q-44】 | [B-30-03](30_foundry.md) で接続を確認。KQL（[70_test.md](70_test.md) の T-02）でも確認し、結果を verification-log に記録 |

---

## 4. 拡張との関係

- M365 Copilot Chat・Teams への公開（EXT-02）、自作 Web（EXT-07）、Foundry の MCP ツール（EXT-06）など拡張の手順は作らない。[設計書 §14](../02_design.md) を参照
- Cortex Analyst（任意。R-F06）は [20_snowflake.md](20_snowflake.md) の B-20-07 と [70_test.md](70_test.md) の OPT-01

## セルフチェック（完了条件チェックリストのうち本書の分）

| 観点 | 結果 |
|---|---|
| 全手順に操作場所と確認方法がある | 済（B-50-01〜B-50-07。データプレーンの操作はすべて踏み台） |
| IC-04〜IC-07 が B- の関門として組み込まれ、不成立時の分岐先がある | 済（IC-05・IC-06：B-50-03、IC-07：B-50-04、IC-04：B-50-05） |
| diag で関門を確認してから sql に切り替える流れ | 済（B-50-03〜B-50-06） |
| 値・コマンドが正本（パラメータシート、`deploy-agent`、`azure.yaml`、README）と一致 | 済（引数 `-Mode`・`-Build`・`-ParamFile`・`-Yes`、azd 環境名、エージェント名、環境変数名） |
| 拡張の手順を作っていない | 済（§4） |
| 秘密情報の実値 | なし（PAT は踏み台の Key Vault から実行時に取得、識別子は `<...>`） |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
