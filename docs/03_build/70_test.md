# 構築手順書 70：結合テスト

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 受け入れ基準 AC-01〜AC-15 に 1 対 1 で対応するテストケース T-01〜T-15 と、任意確認 OPT-01 |
| 参照元 | [要件定義書 §10](../01_requirements.md)（AC-、OPT-01）、§5.2（質問例）、[設計書](../02_design.md) §5.3、§8.4、§10.4、§10.5、§11、§12、[事前検証 §5.2](../05_pre-verification/snowflake-trial-check.md)（質問例 #3 の期待値） |
| 参照先 | [99_verification-log.md](../99_verification-log.md)（結果の記録） |
| IC- との関係 | IC- は再掲しない。IC-04 は AC-07（T-07）、IC-11 は AC-10（T-10）と同じ確認のため共用（[50_workflow.md](50_workflow.md) の B-50-05、[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md)） |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md) |
| 画面表記の確認日 | 2026-12-20。画面が本書と違う場合は CLI・SQL・KQL を正とする |

## 2. 共通事項

| 項目 | 内容 |
|---|---|
| 実施時期 | T-01〜T-08、T-12、T-14、T-15：[50_workflow.md](50_workflow.md) の B-50-07 の後（学習期間中）。T-09：[B-10-06](10_azure-base.md) の記録を確認。T-13：作業終了時（[80_start-stop.md](80_start-stop.md)）。T-10・T-11：全削除時（[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md)） |
| 記録先 | 各 T- の結果（実施日、合否、所要時間、補足）を [99_verification-log.md](../99_verification-log.md) に追記。IP・アカウント識別子・メール・PAT などの実値は書かない。数値の期待値と実際の値は学習メモ（リポジトリ外）に控える |
| KQL の実行場所 | Azure ポータル > Log Analytics ワークスペース `{P-MON-001}` > ログ（ローカル PC。照会はパブリックアクセス可 `{P-MON-007}`）。または CLI：`az monitor log-analytics query -w <workspace-customer-id> --analytics-query "<KQL>"` |
| MCP の直接呼び出し | 踏み台の PowerShell で [20_snowflake.md](20_snowflake.md) B-20-06 手順 2 の 1 行目（`$kv`）と手順 3 の `$mcpUrl`・`Invoke-FdyMcp` を定義してから使う（PAT は関数内で Key Vault から取得し、ファイル・画面・踏み台の外に出さない。関数はステータスと本文だけを返す）。テストの終わりに `Remove-Variable` と `exit` で PowerShell を閉じる |
| Snowflake の確認 SQL | [snowflake/sql/09_checks.sql](../../snowflake/sql/09_checks.sql)（第 1 部は Run All、第 2 部は 1 文ずつ Run） |

## 3. テストケース一覧

| T- | AC- | 内容 | 操作する場所 | 主な確認方法 |
|---|---|---|---|---|
| T-01 | AC-01 | 質問例 3 件の回答と数値の一致 | Foundry ポータル（踏み台のブラウザー）、Snowsight | プレイグラウンド、期待値との照合 |
| T-02 | AC-02 | E1→E2→E3 の順のトレース | Azure ポータル（ローカル PC）、Foundry ポータル | KQL、Traces |
| T-03 | AC-03 | 回答の参照元 | Foundry ポータル | 目視 |
| T-04 | AC-04 | MCP 経由の照会と更新系 SQL の拒否 | 踏み台 VM、Snowsight | `tools/call`、`QUERY_HISTORY_BY_USER` |
| T-05 | AC-05 | Foundry のパブリックアクセス無効と閉域の名前解決 | ローカル PC、踏み台 VM | az、自宅からの呼び出し、`Resolve-DnsName` |
| T-06 | AC-06 | Key Vault のパブリックアクセス無効、PAT の所在、取得主体 | ローカル PC、Azure ポータル | az、秘密情報スキャン、監査ログ |
| T-07 | AC-07 | hosted agent の送信元 IP＝NAT の PIP（IC-04 と共用） | 踏み台 VM、Snowsight | `LOGIN_HISTORY_BY_USER` |
| T-08 | AC-08 | ネットワークポリシーの適用と別 IP からの拒否 | Snowsight、踏み台 VM | `SHOW PARAMETERS`、`DESC NETWORK RULE`、拒否の確認 |
| T-09 | AC-09 | 一括作成スクリプトの成功と所要時間 | ローカル PC | スクリプトのログ |
| T-10 | AC-10 | 全削除後の残存なし・パージ済み（IC-11 と共用） | ローカル PC | az |
| T-11 | AC-11 | 接尾辞を変えた what-if の成功 | ローカル PC | `az deployment sub what-if` |
| T-12 | AC-12 | 予算アラート 2 件と Resource Monitor | ローカル PC、Snowsight | az、`SHOW RESOURCE MONITORS` |
| T-13 | AC-13 | 踏み台の割り当て解除と実費 | ローカル PC、Azure ポータル | VM の電源状態、Cost Management |
| T-14 | AC-14 | 質問例 3 件の応答時間の記録 | Azure ポータル（ローカル PC） | KQL |
| T-15 | AC-15 | リポジトリに秘密情報の実値がない | ローカル PC | gitleaks、目視 |
| OPT-01 | （任意） | Cortex Analyst での回答 | Foundry ポータル、Snowsight | プレイグラウンド、費用の記録 |

---

## T-01 質問例 3 件の回答と数値の一致（AC-01）

| 項目 | 内容 |
|---|---|
| 目的 | プレイグラウンドで質問例 3 件に回答が返り、数値が Snowsight の同じ SQL の結果と一致することを確かめる |
| 対応 AC- | AC-01（R-F01、R-F02、R-F04） |
| 前提 | [B-50-07](50_workflow.md)、[B-20-03](20_snowflake.md)（期待値の取得） |
| 所要時間の目安 | 20 分 |
| CLI | 該当なし（プレイグラウンドの目視。Responses API の代替は踏み台の `app/workflow` で `azd ai agent invoke "<質問>"`） |
| 操作する場所 | Foundry ポータル（踏み台のブラウザー）、Snowsight |

### 手順

1. 踏み台の Edge で Foundry ポータル > プロジェクト `{P-AIF-013}` > Build > Agents > `agent-fdylab-sql` > Playground を開く
2. 質問例を 1 件ずつ新しい会話で送信し、送信時刻と回答を控える

| # | 質問 |
|---|---|
| 1 | 1995 年の地域別の売上高（割引後）を多い順に教えて |
| 2 | 納期遅れの多いサプライヤー上位 10 社は？ |
| 3 | 市場セグメント別の顧客数と平均注文額は？ |

3. 回答の数値を期待値と照合

### 期待結果

| # | 期待値 | 判定の観点（用語集を使わない場合に起きやすい誤り） |
|---|---|---|
| 1 | B-20-03 で Snowsight 実行した #1 の SQL の結果（5 地域） | 割引前の金額で集計していない |
| 2 | B-20-03 で実行した #2 の SQL の結果（上位 10 社） | `L_SHIPDATE` との比較・未確定注文の混入がない |
| 3 | 下表（[事前検証 §5.2](../05_pre-verification/snowflake-trial-check.md)） | 区分名が和訳付き |

| C_MKTSEGMENT | customers | avg_order_amount |
|---|---|---|
| AUTOMOBILE | 29752 | 151335.97 |
| BUILDING | 30142 | 151029.44 |
| FURNITURE | 29968 | 151314.99 |
| HOUSEHOLD | 30189 | 151236.57 |
| MACHINERY | 29949 | 151184.26 |

### 確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 確認方法 | 回答本文・結果表の数値を期待値と照合（平均は小数第 2 位で比較） |
| 合否 | 3 件すべて回答が返り、数値が一致 → 合格。不一致は実行 SQL（回答の参照元）を確認し、用語集の修正（[B-50-01](50_workflow.md)）→ 再デプロイ（B-50-06）→ 再テスト |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、各質問の送信時刻。数値は学習メモ） |

---

## T-02 E1→E2→E3 の順のトレース（AC-02）

| 項目 | 内容 |
|---|---|
| 目的 | 1 回の質問で E1→E2→E3 が順に実行されたことをトレースで確かめる |
| 対応 AC- | AC-02（R-F02、R-N05、R-N11） |
| 前提 | T-01（質問を実行済み。取り込みまで数分かかる） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | Azure ポータル（ローカル PC）> Log Analytics ワークスペース `{P-MON-001}` > ログ。補助として Foundry ポータル（踏み台）> Agents > Traces |

### 手順

1. 次の KQL（[設計書 §10.4](../02_design.md)）を実行

```kusto
AppDependencies
| where TimeGenerated > ago(1h)
| where Name startswith "fdylab."
| project TimeGenerated, OperationId, Name, DurationMs, Success
| order by OperationId, TimeGenerated asc
```

2. T-01 の各質問の OperationId ごとに、スパンの並びを確認
3. 保持期間：ワークスペース > 設定 > 使用量と推定コスト > データ保持 が 30 日（`{P-MON-003}`。R-N11）

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 1 つの OperationId に `fdylab.e1.glossary` → `fdylab.e2a.sqlgen` → `fdylab.e2b.mcp` → `fdylab.e3.summarize` が時刻順に並ぶ（スパン名は `{P-APP-030}`） |
| 合否 | 3 件の質問すべてで上の順 → 合格 |
| 結果が 0 行の場合 | 独自スパンの格納先が `AppDependencies` 以外の可能性【要確認：Q-44】。`union AppDependencies, AppTraces, AppRequests \| where TimeGenerated > ago(1h) \| where Name startswith "fdylab." or Message has "fdylab."` で探し、Foundry ポータルの Traces で順序を確認して判定。格納先を verification-log に記録 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、スパンの格納先テーブル。Q-44 の結論） |

---

## T-03 回答の参照元（AC-03）

| 項目 | 内容 |
|---|---|
| 目的 | 回答に用語集の用語名・テーブル名・実行 SQL が含まれることを確かめる |
| 対応 AC- | AC-03（R-F04、R-F05） |
| 前提 | T-01 |
| 所要時間の目安 | 5 分 |
| CLI | 該当なし（回答本文の目視。代替は `azd ai agent invoke "<質問>"` の出力の目視） |
| 操作する場所 | Foundry ポータル（踏み台のブラウザー） |

### 手順・期待結果

T-01 の 3 件の回答の「参照元」節を目視（[設計書 §8.4](../02_design.md) の形式）。

| # | 用語集の用語 | テーブル | 実行 SQL |
|---|---|---|---|
| 1 | 売上高、地域 | LINEITEM、ORDERS、CUSTOMER、NATION、REGION（`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.` 付き） | SELECT 文（`L_EXTENDEDPRICE * (1 - L_DISCOUNT)`、1995 年を `O_ORDERDATE` で判定） |
| 2 | 納期遅れ | SUPPLIER、LINEITEM、ORDERS | SELECT 文（`L_RECEIPTDATE > L_COMMITDATE`、`O_ORDERSTATUS = 'F'`） |
| 3 | 市場セグメント、注文額 | CUSTOMER、ORDERS | SELECT 文（`C_MKTSEGMENT`、`O_TOTALPRICE`） |

### 確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 確認方法 | 目視 |
| 合否 | 3 件すべてに用語名・テーブル名・実行 SQL がある → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md) |

---

## T-04 MCP 経由の照会と更新系 SQL の拒否（AC-04）

| 項目 | 内容 |
|---|---|
| 目的 | 照会が管理 MCP サーバー経由で行われ、更新系 SQL が拒否されることを確かめる |
| 対応 AC- | AC-04（R-F03、R-N12） |
| 前提 | T-01、[B-20-06](20_snowflake.md)（`Invoke-FdyMcp` の定義） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由。PowerShell）、Snowsight |

### 手順

1. 踏み台の PowerShell で更新系 SQL を送る（PAT は関数内で Key Vault から取得。踏み台の外に出さない）

```powershell
$create = '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"sql":"CREATE TABLE FDYLAB_DB.AGENT.T04_CHECK (c INT)"}}}'
$alter  = '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"sql":"ALTER SESSION SET QUERY_TAG = ''fdylab-t04''"}}}'
foreach ($b in $create, $alter) { $r = Invoke-FdyMcp $b; $r.Status; $r.Content }
Remove-Variable r, create, alter
exit
```

2. Snowsight で `09_checks.sql` 第 2 部の `USE DATABASE FDYLAB_DB;` と AC-04 の `QUERY_HISTORY_BY_USER` を 1 文ずつ Run
3. `SHOW TABLES LIKE 'T04_CHECK' IN SCHEMA FDYLAB_DB.AGENT;` を Run

### 期待結果

| 確認 | 期待 |
|---|---|
| `CREATE TABLE` | エラー 400109（ロール権限による拒否） |
| `ALTER SESSION` | エラー `!399517!`（`read_only` による拒否と推測【推測：Q-39】） |
| `QUERY_HISTORY_BY_USER` | T-01 の SELECT が SUCCESS（MCP 経由。サービスユーザー `FDYLAB_AGENT_SVC` の実行）、上の 2 文が FAIL |
| `SHOW TABLES` | 0 行（テーブルが作られていない） |

### 確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 確認方法 | 応答本文のエラーコード、Snowflake のクエリ履歴 |
| 合否 | 照会が MCP 経由（サービスユーザー）で実行され、更新系 2 文がともに拒否 → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、エラーコード。Q-39 の観察） |

---

## T-05 Foundry のパブリックアクセス無効と閉域の名前解決（AC-05）

| 項目 | 内容 |
|---|---|
| 目的 | Foundry がパブリックからは拒否され、踏み台からは閉域で名前解決されることを確かめる |
| 対応 AC- | AC-05（R-N01、R-N13） |
| 前提 | [B-30-01](30_foundry.md)、[B-30-02](30_foundry.md) |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC（az）、踏み台 VM（Bastion 経由） |

### 手順

1. ローカル PC：設定の確認

```bash
az cognitiveservices account show -g rg-fdylab-jpe -n <foundry-account-name> --query properties.publicNetworkAccess -o tsv
```

2. ローカル PC：データプレーンの呼び出し（拒否されることの確認）

```bash
PROJECT_ENDPOINT=$(az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.projectEndpoint.value -o tsv)
az rest --method get --resource https://ai.azure.com --url "${PROJECT_ENDPOINT}/agents?api-version=v1"
nslookup <foundry-account-name>.services.ai.azure.com
```

3. 踏み台の PowerShell：名前解決

```powershell
Resolve-DnsName <foundry-account-name>.services.ai.azure.com -Type A | Where-Object { $_.Type -eq 'A' } | Select-Object Name, IPAddress
```

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 手順 1：`Disabled`。手順 2：403（パブリックアクセス無効を示すエラー）または接続拒否。自宅の名前解決はパブリック IP。手順 3：snet-pe（`{P-NET-009}`。既定 10.1.1.x）のプライベート IP |
| 合否 | 3 点すべて期待どおり → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、手順 2 の HTTP ステータス） |

---

## T-06 Key Vault のパブリックアクセス無効、PAT の所在、取得主体（AC-06）

| 項目 | 内容 |
|---|---|
| 目的 | Key Vault が閉域で、PAT が実行 ID によってのみ取得され、リポジトリ・自宅 PC にないことを確かめる |
| 対応 AC- | AC-06（R-N01、R-N07、R-N13） |
| 前提 | T-01（hosted agent が PAT を取得済み）、T-15（秘密情報スキャン） |
| 所要時間の目安 | 20 分 |
| 操作する場所 | ローカル PC（az、Azure ポータルの Log Analytics） |

### 手順

1. 設定の確認

```bash
az keyvault show -n <key-vault-name> --query "{pna:properties.publicNetworkAccess, acl:properties.networkAcls.defaultAction, rbac:properties.enableRbacAuthorization}" -o json
```

2. 実行 ID の確認：[B-50-04](50_workflow.md) で特定した `{P-RBAC-006}`（`instance_identity.principal_id`）を控える
3. Key Vault の監査ログ（診断設定 `{P-MON-012}`。送信先テーブルは AzureDiagnostics）

```kusto
AzureDiagnostics
| where TimeGenerated > ago(1d)
| where ResourceProvider == "MICROSOFT.KEYVAULT" and OperationName == "SecretGet"
| project-keep TimeGenerated, OperationName, ResultSignature, CallerIPAddress, identity_claim*
| order by TimeGenerated desc
```

4. App Insights の依存関係で Key Vault の呼び出しがあることを確認（値は記録されない）

```kusto
AppDependencies
| where TimeGenerated > ago(1d)
| where Target has "vault.azure.net"
| project TimeGenerated, Target, Name, ResultCode, Success
```

5. PAT がリポジトリ・自宅 PC にないこと：T-15 のスキャン結果と、自宅 PC でクリップボード・シェル履歴・ダウンロードフォルダーに PAT がないことを目視

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 手順 1：pna `Disabled`、acl `Deny`、rbac true。手順 3：SecretGet の呼び出し元のオブジェクト ID（`identity_claim` 系の列）が実行 ID と一致（学習者自身の取得は B-20-06・T-04 の時刻のみ）。手順 4：成功の呼び出し。手順 5：PAT なし |
| 合否 | すべて期待どおり → 合格 |
| 注意 | 監査ログの列名は API・取り込み方式で異なる【要確認：Q-46】。`identity_claim*` で該当列が出ない場合は `AzureDiagnostics \| where OperationName == "SecretGet" \| take 1` で列名を確認 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、監査ログの列名） |

---

## T-07 hosted agent の送信元 IP＝NAT の PIP（AC-07。IC-04 と共用）

| 項目 | 内容 |
|---|---|
| 目的 | hosted agent の Snowflake への送信元 IP が NAT の PIP であることを確かめる |
| 対応 AC- | AC-07（R-N02） |
| IC- との関係 | IC-04 と同じ確認。IC-04 は diag モードで [B-50-05](50_workflow.md) に実施済み。本テストは sql モードでの呼び出し（T-01）について同じ確認を記録 |
| 前提 | T-01、B-50-05（IC-04 合格） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | Snowsight（自宅 PC または踏み台）、ローカル PC または踏み台（NAT の PIP の表示） |

### 手順

1. NAT の PIP を表示（`az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.natPublicIp.value -o tsv`。値は書き残さない）
2. Snowsight で `09_checks.sql` 第 2 部のログイン履歴の SELECT を Run し、T-01 の送信時刻付近の行を確認
3. `<nat-pip>` を置換した「NAT の PIP 以外の CLIENT_IP」の SELECT を Run

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | T-01 の時刻の行が `FIRST_AUTHENTICATION_FACTOR=PROGRAMMATIC_ACCESS_TOKEN`、成功、`CLIENT_IP`＝NAT の PIP。手順 3 は 0 行 |
| 確認方法 | `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER`（[設計書 §10.5](../02_design.md)） |
| 合否 | 期待どおり → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否。IP の実値は書かない） |

---

## T-08 ネットワークポリシーの適用と別 IP からの拒否（AC-08）

| 項目 | 内容 |
|---|---|
| 目的 | サービスユーザーにネットワークポリシーが効き、許可していない IP からは拒否されることを確かめる |
| 対応 AC- | AC-08（R-N01）。事前検証の V-SF-14 をここで実施 |
| 前提 | T-07、[B-20-06](20_snowflake.md)（`Invoke-FdyMcp` の定義） |
| 所要時間の目安 | 30 分 |
| 操作する場所 | Snowsight（管理者ユーザー。自宅 PC または踏み台）、踏み台 VM（Bastion 経由。PowerShell） |
| 方式 | PAT を踏み台の外に持ち出さず、ネットワークルールの値を一時的に別 IP（TEST-NET-1 の `192.0.2.1/32`。`{P-SF-024}`）に置き換えて、許可されなくなった踏み台（NAT の PIP）からの呼び出しが拒否されることを確かめ、元に戻す（[設計書 §5.3](../02_design.md)） |

### 安全上の注意（ロックアウトしない）

| 注意 | 理由 |
|---|---|
| 変更するのはサービスユーザー用のルール `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の値だけ。ポリシーをアカウントや管理者ユーザーに適用しない | 管理者ユーザーにはポリシーがないため、ルールの値を変えても Snowsight のログインは影響を受けない |
| 拒否確認中は hosted agent も MCP を使えない | 学習の質問をしない時間に行い、最後に必ず元に戻す |
| PAT を自宅 PC に出さない。拒否の確認は踏み台からの呼び出しで行う | AC-06、R-N13 |
| `SET VALUE_LIST` は置換。1 文ずつ Run して `DESC` で確認 | Run の実行範囲の誤り（[20_snowflake.md](20_snowflake.md) §2.3） |

### 手順

1. 適用の確認（Snowsight）：`09_checks.sql` 第 1 部を Run All し、POLICY 行と RULE 行を確認。続けて 1 文ずつ Run

```sql
SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;
DESCRIBE NETWORK POLICY FDYLAB_NP_AGENT;
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;
```

2. 許可の確認（踏み台）：`(Invoke-FdyMcp '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}').Status` が 200
3. 別 IP に置換（Snowsight、1 文ずつ Run）。実行時刻を控える

```sql
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;
```

4. 拒否の確認（踏み台）：同じ `tools/list` を 30 秒間隔で最大 5 分繰り返し、拒否に変わった時刻・HTTP ステータス・エラーコード・本文を控える（本文に PAT は含まれない）

```powershell
$r = Invoke-FdyMcp '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
$r.Status; $r.Content
```

5. 元に戻す（Snowsight、1 文ずつ Run。`<nat-pip>` はワークシート上で置換）

```sql
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('<nat-pip>/32');
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;
```

6. 復旧の確認（踏み台）：`tools/list` が 200 に戻る。プレイグラウンドで質問例 #3 を 1 件送り、回答が返る
7. ログイン履歴（Snowsight）：`09_checks.sql` 第 2 部のログイン履歴の SELECT と「NAT の PIP 以外の CLIENT_IP」の SELECT を Run。手順 4 の拒否が記録されたかを確認
8. 踏み台の PowerShell で `Remove-Variable r` の後 `exit`（関数と変数をセッションに残さない）

### 期待結果

| 確認 | 期待 |
|---|---|
| 手順 1 | level=USER で `FDYLAB_NP_AGENT`、許可ルールが `FDYLAB_NR_NAT`、value_list が `<nat-pip>/32` のみ |
| 手順 2 | 200 |
| 手順 4 | 認証の失敗（HTTP 401 など）。エラーコード・本文・反映までの時間は記録して判明させる【要確認：Q-34】（`394400` が返るかを含む） |
| 手順 6 | 200、回答が返る |
| 手順 7 | 成功したログインの `CLIENT_IP` は NAT の PIP のみ（「以外」の SELECT が 0 行）。拒否が履歴に残るかは記録【推測：Q-35】 |

### 確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 合否 | 適用（手順 1）、別 IP 時の拒否（手順 4）、復旧（手順 6）、送信元が NAT の PIP のみ（手順 7）→ 合格 |
| 不成立時 | 手順 4 で 5 分たっても 200 のまま → ルールの値・ポリシーの適用先を再確認し、記録して元に戻す。手順 6 で 200 に戻らない → `DESC` で値を確認（置換ミス）。それでも戻らなければ PAT の状態を確認（[20_snowflake.md](20_snowflake.md) B-20-06） |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、拒否時の HTTP ステータス・エラーコード・反映時間、ログイン履歴への記録の有無。Q-34・Q-35 の結論。IP の実値は書かない） |

---

## T-09 一括作成スクリプトの成功と所要時間（AC-09）

| 項目 | 内容 |
|---|---|
| 目的 | 一括作成スクリプトで全リソースが作成され、所要時間が記録されていることを確かめる |
| 対応 AC- | AC-09（R-N03） |
| 前提 | [B-10-06](10_azure-base.md)（`deploy` の実行） |
| 所要時間の目安 | 5 分 |
| CLI | `az deployment sub show -n deploy-fdylab-jpe --query "{state:properties.provisioningState, duration:properties.duration}" -o json` |
| 操作する場所 | ローカル PC |

### 手順・期待結果・合否・記録

| 項目 | 内容 |
|---|---|
| 手順 | B-10-06 の `deploy` の終了コードと、スクリプトが出力した所要時間を確認。`az deployment sub show -n deploy-fdylab-jpe --query "{state:properties.provisioningState, duration:properties.duration}" -o json` でも確認 |
| 期待結果 | 終了コード 0、state `Succeeded`、所要時間が記録されている（目標 60 分以内 `{P-OPS-011}`【推測：Q-01】） |
| 合否 | 全リソースが作成され、所要時間が記録されている → 合格（60 分超は不合格にせず記録） |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、所要時間。IC-02 の記録と併記） |

---

## T-10 全削除後の残存なし・パージ済み（AC-10。IC-11 と共用）

| 項目 | 内容 |
|---|---|
| 目的 | 全削除後に課金リソースが残らず、Foundry と Key Vault がパージ済みであることを確かめる |
| 対応 AC- | AC-10（R-N03、R-N04） |
| IC- との関係 | IC-11 と同じ確認。手順と分岐は [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md)（`destroy`）に従い、本テストでは合否を記録 |
| 前提 | 学習の最終日。`destroy` の完了 |
| 所要時間の目安 | 10 分（`destroy` の実行時間を除く） |
| 操作する場所 | ローカル PC |

### 手順

```bash
az group exists -n rg-fdylab-jpe
az resource list --query "[?contains(name, 'fdylab')].{name:name, type:type}" -o table
az cognitiveservices account list-deleted --query "[?contains(name, 'fdylab')].name" -o tsv
az keyvault list-deleted --query "[?contains(name, 'fdylab')].name" -o tsv
```

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | `false`、残存リソースなし（予算 `{P-COST-001}`・`{P-COST-002}` はサブスクリプションスコープで課金がないため残してよい）、削除済み Foundry アカウントなし、削除済み Key Vault なし |
| 合否 | すべて期待どおり → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、SAL 解放待ちを含む所要時間（`destroy` の待機上限 30 分。`{P-OPS-012}`）。IC-11・Q-11 の結論） |

---

## T-11 接尾辞を変えた what-if の成功（AC-11）

| 項目 | 内容 |
|---|---|
| 目的 | 接尾辞を変えて再作成できること（名前の衝突がないこと）を what-if で確かめる |
| 対応 AC- | AC-11（R-N03） |
| 前提 | T-10 の後（再作成の確認として [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) で実施）。学習期間中に行ってもよい（what-if はリソースを変更しない） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | ローカル PC |

### 手順

1. 接尾辞 `{P-GEN-004}` を前回と異なる値にする（`main.bicepparam` は環境変数 `FDYLAB_SUFFIX` から読む）
2. `deploy` を実行し、what-if の結果を確認したところで確認プロンプトに `N` と答えて中止（デプロイしない）。what-if の前に求められる VM のパスワード・予算の通知先メールはダミー値でよい（デプロイしないため。[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) の B-90-04 の表）

```bash
FDYLAB_SUFFIX=<new-sfx> ./scripts/deploy.sh --param-file infra/bicep/params/main.bicepparam
```

PowerShell の場合は `$env:FDYLAB_SUFFIX = '<new-sfx>'; ./scripts/deploy.ps1`。

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | `az deployment sub what-if` がエラーなく完了し、`aif-fdylab-jpe-<new-sfx>`、`kv-fdylab-jpe-<new-sfx>` が Create として表示される（名前の衝突・ソフトデリートによるエラーがない） |
| 合否 | what-if が成功 → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否。接尾辞の値は書かない） |

---

## T-12 予算アラート 2 件と Resource Monitor（AC-12）

| 項目 | 内容 |
|---|---|
| 目的 | 予算アラート 2 件と Snowflake の Resource Monitor が設定されていることを確かめる |
| 対応 AC- | AC-12（R-N04、R-N06） |
| 前提 | [B-10-06](10_azure-base.md)、[B-20-02](20_snowflake.md) |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC（az／Azure ポータル）、Snowsight |

### 手順

1. Azure ポータル > コスト管理 > 予算（スコープはサブスクリプション）で `{P-COST-001}`、`{P-COST-002}` を確認。CLI：

```bash
az consumption budget list --query "[?starts_with(name, 'budget-fdylab')].{name:name, amount:amount, grain:timeGrain}" -o table
```

2. Snowsight で `SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';` を Run

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 予算 2 件（5,000・10,000、Monthly、通知：実績 80%・100%、予測 100%。`{P-COST-005}`）。Resource Monitor：credit_quota 5、frequency MONTHLY、FDYLAB_WH に設定、used_credits を控える |
| 合否 | 3 件とも設定されている → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md) |

---

## T-13 踏み台の割り当て解除と実費（AC-13）

| 項目 | 内容 |
|---|---|
| 目的 | 踏み台の割り当て解除で VM の時間課金が止まり、実費が試算から大きく外れないことを確かめる |
| 対応 AC- | AC-13（R-N03、R-N04） |
| 前提 | [80_start-stop.md](80_start-stop.md) の作業終了（`vm-stop`）。実費の比較は学習 2 日目以降（コスト確認の日 `{P-OPS-010}`） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | ローカル PC（az／Azure ポータル） |

### 手順

1. `vm-stop` の後に電源状態を確認

```bash
az vm get-instance-view -g rg-fdylab-jpe -n vm-fdylab-jump-jpe \
  --query "instanceView.statuses[?starts_with(code, 'PowerState/')].code" -o tsv
```

2. Azure ポータル > コスト管理 > コスト分析（スコープ：`rg-fdylab-jpe`、グループ化：リソース）で、学習期間の実費を確認し、試算（`{P-OPS-009}`）と比較（手順は 80 のコスト確認）

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | `PowerState/deallocated`。停止中の時間帯に VM の計算課金がない。実費が試算から大きく外れない（外れた場合は原因を記録） |
| 合否 | 割り当て解除の確認と、実費と試算の比較の記録がある → 合格 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、実費と試算の差。Q-18 の実績） |

---

## T-14 質問例 3 件の応答時間の記録（AC-14）

| 項目 | 内容 |
|---|---|
| 目的 | 質問例 3 件の応答時間を記録する |
| 対応 AC- | AC-14（R-N10。記録のみで合否判定なし） |
| 前提 | T-01 |
| 所要時間の目安 | 10 分 |
| 操作する場所 | Azure ポータル（ローカル PC）> Log Analytics ワークスペース `{P-MON-001}` > ログ |

### 手順

```kusto
AppRequests
| where TimeGenerated > ago(1d)
| project TimeGenerated, OperationId, Name, DurationMs, Success
| order by TimeGenerated asc
```

```kusto
AppDependencies
| where TimeGenerated > ago(1d)
| where Name startswith "fdylab."
| summarize count(), avg(DurationMs), max(DurationMs) by Name
| order by Name asc
```

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | T-01 の送信時刻に対応する要求の DurationMs が記録されている。目安 60 秒（【推測：Q-25】）。ステップ別の所要時間で遅いステップを把握 |
| 合否 | 3 件の応答時間が記録されている → 合格（60 秒超は不合格にせず記録） |
| 補足 | `AppRequests` に要求が出ない場合は、T-02 と同様に格納先を確認【要確認：Q-44】。プレイグラウンドの体感時間を併記 |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（3 件の応答時間、ステップ別の平均・最大。Q-25 の実績） |

---

## T-15 リポジトリに秘密情報の実値がない（AC-15）

| 項目 | 内容 |
|---|---|
| 目的 | リポジトリに秘密情報の実値がないことを確かめる |
| 対応 AC- | AC-15（R-N12） |
| 前提 | なし（コミット前・学習終了時に実施） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC（リポジトリのルート） |

### 手順

1. 秘密情報スキャン（`{P-TOOL-014}`。gitleaks、設定ファイルなし。検出値は伏せて表示）

```bash
gitleaks git --redact -v .        # 履歴を含む
gitleaks dir --redact -v .        # 作業ツリー（未コミットを含む）
```

- 版によりサブコマンドが異なる（旧版は `gitleaks detect --redact -v`）【要確認：Q-47】。gitleaks がない場合は代替 `git secrets --scan-history`

2. 目視：`git grep -nE 'snowflakecomputing\.com|BEGIN .*PRIVATE KEY|Bearer [A-Za-z0-9]'` で、アカウント URL の実値・鍵・トークンがないこと。`git status --ignored` で `.azure/`、`app/workflow/glossary/`、`.venv/` が追跡されていないこと

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 検出 0 件。目視で実値（PAT、パスワード、アカウント識別子、IP、テナント ID、メール）なし。`<...>` のプレースホルダーのみ |
| 合否 | 期待どおり → 合格。検出時は該当箇所を修正し、履歴に入った場合は鍵の失効・再発行（PAT は失効して再発行）を先に行う |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（合否、使ったツールと版） |

---

## OPT-01 Cortex Analyst での回答（任意。受け入れ基準に含めない）

| 項目 | 内容 |
|---|---|
| 目的 | Cortex Analyst ツールでの回答を基本フローと比較し、費用と設定を記録する |
| 対応 | OPT-01（R-F06、D-19） |
| 前提 | T-01〜T-15 合格、[B-20-07](20_snowflake.md)（semantic view とツールの追加、`-Mode cortex_analyst` でのデプロイ） |
| 所要時間の目安 | 30 分 |
| 操作する場所 | Foundry ポータル（踏み台のブラウザー）、Snowsight（自宅 PC） |

### 手順

1. プレイグラウンドで質問例 #3（semantic view の範囲：顧客・注文）を送信
2. 回答・生成された SQL・応答時間を、T-01 の sql モードの結果と比較
3. Snowsight で Cortex の消費（Budgets の画面）と、`CORTEX_ENABLED_CROSS_REGION` の値を記録
4. 比較が終わったら `./scripts/deploy-agent.ps1 -Mode sql` で本番ワークフローに戻す

### 期待結果・確認方法・合否・記録

| 項目 | 内容 |
|---|---|
| 期待結果 | 回答が返る。数値が T-01 の #3 と一致するかを記録 |
| 合否 | 1 件以上に回答が返り、費用とクロスリージョン推論の設定が記録されている → 確認済み |
| 記録先 | [99_verification-log.md](../99_verification-log.md)（Q-17 の結論、消費クレジット、比較結果） |

---

## 4. 拡張との関係

- 拡張（EXT-）のテストは作らない。[設計書 §14](../02_design.md) を参照

## セルフチェック（完了条件チェックリストのうち本書の分）

| 観点 | 結果 |
|---|---|
| AC-01〜AC-15 に T-01〜T-15 が 1 対 1 で対応 | 済（§3） |
| 各 T- に対応 AC-、前提、操作場所、手順、期待結果、確認方法、合否、記録先がある | 済 |
| IC- を再掲していない（IC-04＝AC-07、IC-11＝AC-10 の共用を明記） | 済（§1、T-07、T-10） |
| 質問例 #3 の期待値は事前検証 §5.2 の値 | 済（T-01） |
| AC-08 の拒否確認で PAT を踏み台の外に持ち出さず、ロックアウトしない | 済（T-08：ルール値の一時置換と踏み台からの呼び出し） |
| 一括作成 → 学習 → 全削除 → 接尾辞を変えた再作成の確認が追える | 済（T-09、T-13、T-10、T-11） |
| 拡張のテストを作っていない | 済（§4） |
| 秘密情報の実値 | なし |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
