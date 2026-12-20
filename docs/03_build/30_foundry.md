# 構築手順書 30：Foundry

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 一括作成（[B-10-06](10_azure-base.md)）に含まれる Foundry 部分の確認と理解：Foundry アカウント（パブリックアクセス無効、ネットワーク注入、Agent 365 テレメトリ無効）、PE と名前解決、プロジェクト、監視接続、モデルデプロイ、プレイグラウンドでのモデル単体の確認 |
| 手順 ID | B-30-01〜B-30-05 |
| 関門 | IC-09（B-30-04） |
| 参照元 | [要件定義書](../01_requirements.md)（R-N01、R-N05、R-N08、R-N13、IC-09、AC-05）、[設計書](../02_design.md) §4.5〜§4.7、§6.1〜§6.5、§9.1、§10、[ADR-002](../adr/ADR-002-basic-setup-vnet-injection.md)、[ADR-010](../adr/ADR-010-private-dns-zones.md)、[ADR-014](../adr/ADR-014-iac-base-template-11.md)、[ADR-017](../adr/ADR-017-model-selection.md)、[ADR-018](../adr/ADR-018-monitoring-app-insights.md) |
| 参照先 | [50_workflow.md](50_workflow.md)、[70_test.md](70_test.md)（T-05） |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-AIF-NNN}`、`{P-DNS-NNN}`、`{P-MON-NNN}`、`{P-OUT-NNN}`） |
| 画面表記の確認日 | 2026-12-20。Azure ポータル・Foundry ポータルの画面・メニュー名は変わりやすい。画面が本書と違う場合は CLI（本書の「CLI」欄）を正とする |

## 2. 前提と凡例

| 項目 | 前提 |
|---|---|
| 作成手段 | Foundry アカウント・PE・プロジェクト・モデルデプロイ・App Insights 接続は `main.bicep`（`deploy` スクリプト、B-10-06）で作成済み。Basic 構成＋VNet 注入はポータルの作成フローで作れないため（BYO リソースを要求）、ポータルは **確認手段** としてのみ使う |
| 変更不可の設定 | ネットワーク注入・capability host はアカウント作成時のみ設定可能。誤りがあればアカウントの再作成（全削除→パラメータ修正→再作成） |
| 操作する場所 | 管理プレーン（ARM）の確認はローカル PC（az／Azure ポータル）。データプレーン（名前解決、Foundry ポータル、プレイグラウンド、モデル呼び出し）は踏み台 VM（Bastion 経由）から（R-N13） |
| 変数 | `<model-deployment-name>` はモデルのデプロイ名 `{P-AIF-015}`（既定 `gpt-5.4-mini`。`modelName` と同値）。以下のコマンドは `RG=rg-fdylab-jpe`（`{P-GEN-006}`）、`AIF=<foundry-account-name>`（`{P-AIF-001}`。`az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.aiAccountName.value -o tsv` で取得）を前提 |
| 課金 | Foundry アカウント・プロジェクトは無料。PE は時間課金（B-10-06 で開始）。モデルはトークン課金（B-30-05 で初回発生） |

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-30-01 | Foundry アカウントの設定確認 | ローカル PC（az）、Azure ポータル | B-10-07 | 5 分 | — | — |
| B-30-02 | PE と名前解決の確認 | ローカル PC（az）、踏み台 VM（Bastion 経由） | B-30-01、B-10-08 | 10 分 | — | — |
| B-30-03 | プロジェクトと監視接続の確認 | ローカル PC（az）、Azure ポータル | B-30-01 | 5 分 | — | — |
| B-30-04 | モデルデプロイとクォータの確認 | ローカル PC（az）、Azure ポータル | B-30-01 | 5 分 | IC-09 | — |
| B-30-05 | プレイグラウンドでのモデル単体の確認 | Foundry ポータル（踏み台のブラウザー） | B-30-02〜B-30-04 | 10 分 | — | 【課金開始】モデルのトークン課金 |

---

## B-30-01 Foundry アカウントの設定確認

| 項目 | 内容 |
|---|---|
| 目的 | アカウントがパブリックアクセス無効・ネットワーク注入（snet-agent）・Agent 365 テレメトリ無効で作成されたことの確認と理解 |
| 前提となる手順 | [B-10-07](10_azure-base.md)（一括作成の結果確認） |
| 所要時間の目安 | 5 分 |
| 操作する場所 | ローカル PC（az）、Azure ポータル |
| 関連 | R-N01、D-02、D-03、D-14、`{P-AIF-001}`〜`{P-AIF-012}`、[設計書 §6.1](../02_design.md) |

### ポータルでの操作（Azure ポータル）

1. Azure ポータル > リソースグループ > `{P-GEN-006}` > `{P-AIF-001}`（種類：Foundry）
2. 概要：状態が成功、場所が Japan East
3. リソース管理 > ネットワーク：パブリックネットワークアクセスが無効、プライベートエンドポイント接続に `{P-NET-028}` が「承認済み」
4. ネットワーク注入（`networkInjections`）と `a365LoggingEnabled` は画面に表示されない場合がある。その場合は CLI を正とする

### CLI で同じ操作をする場合（ローカル PC）

```bash
az cognitiveservices account show -g "$RG" -n "$AIF" \
  --query "{state:properties.provisioningState, kind:kind, sku:sku.name, pna:properties.publicNetworkAccess, acl:properties.networkAcls.defaultAction, injections:properties.networkInjections, a365:properties.a365LoggingEnabled, projectMgmt:properties.allowProjectManagement}" -o json
```

- `a365` が空で返る場合は、API 版を指定して確認：`az resource show --ids $(az cognitiveservices account show -g "$RG" -n "$AIF" --query id -o tsv) --api-version 2026-03-15-preview --query properties.a365LoggingEnabled`（`{P-AIF-004}`）

### 期待される結果と確認方法

| 項目 | 期待 | ParamID |
|---|---|---|
| state | Succeeded | — |
| kind・sku | AIServices、S0 | `{P-AIF-003}` |
| pna | Disabled | `{P-AIF-006}` |
| acl | Deny | `{P-AIF-007}` |
| injections | scenario `agent`、subnetArmId が `.../subnets/snet-agent`、useMicrosoftManagedNetwork false | `{P-AIF-008}` |
| a365 | false | `{P-AIF-009}` |
| projectMgmt | true | `{P-AIF-010}` |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| state が Failed のまま | `Microsoft.App`／`Microsoft.ContainerService` が未登録 | B-10-02 でプロバイダー登録を確認し、全削除（パージ含む）→再作成 |
| injections が空・サブネットが違う | パラメータの誤り。作成後は変更不可 | 全削除→パラメータ修正→接尾辞を変えて再作成（[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md)） |
| a365 が true | API 版の不一致でプロパティが無視された【要確認：Q-42】 | what-if と Bicep のログを確認し verification-log に記録。学習の成否には影響しないため続行可 |

---

## B-30-02 PE と名前解決の確認

| 項目 | 内容 |
|---|---|
| 目的 | Foundry と Key Vault の PE が承認済みで、踏み台から各 FQDN が snet-pe のプライベート IP に解決されることの確認（R-N01、R-N13、AC-05 の一部） |
| 前提となる手順 | B-30-01、[B-10-08](10_azure-base.md)（踏み台への接続） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC（az）、踏み台 VM（Bastion 経由。PowerShell） |
| 関連 | D-10、`{P-NET-009}`、`{P-NET-028}`、`{P-NET-029}`、`{P-DNS-001}`〜`{P-DNS-006}`、[設計書 §4.5〜§4.7](../02_design.md) |

### ポータルでの操作（Azure ポータル）

1. Azure ポータル > リソースグループ > `{P-GEN-006}` > `{P-NET-028}`（プライベートエンドポイント）> 概要：接続状態が Approved
2. 設定 > DNS の構成：`<account>.cognitiveservices.azure.com`、`<account>.openai.azure.com`、`<account>.services.ai.azure.com` がプライベート IP で登録
3. `{P-NET-029}`（Key Vault の PE）も同様に `<kv-name>.vault.azure.net` を確認
4. プライベート DNS ゾーン（`{P-DNS-001}`〜`{P-DNS-004}`）> 設定 > 仮想ネットワーク リンク：`{P-DNS-005}` が `vnet-fdylab-jpe` にリンク、自動登録は無効

### CLI で同じ操作をする場合

ローカル PC（ARM。登録内容の確認）：

```bash
az network private-endpoint list -g "$RG" \
  --query "[].{name:name, status:privateLinkServiceConnections[0].privateLinkServiceConnectionState.status}" -o table
for z in privatelink.cognitiveservices.azure.com privatelink.openai.azure.com privatelink.services.ai.azure.com privatelink.vaultcore.azure.net; do
  az network private-dns record-set a list -g "$RG" -z "$z" --query "[].{zone:'$z', name:name, ip:aRecords[0].ipv4Address}" -o table
  az network private-dns link vnet list -g "$RG" -z "$z" --query "[].{name:name, reg:registrationEnabled}" -o table
done
```

踏み台 VM（PowerShell。名前解決と到達性）：

```powershell
$aif = '<foundry-account-name>'   # {P-AIF-001}
$kvName = '<key-vault-name>'      # {P-KV-001}
foreach ($fqdn in "$aif.services.ai.azure.com", "$aif.cognitiveservices.azure.com", "$aif.openai.azure.com", "$kvName.vault.azure.net") {
    Resolve-DnsName $fqdn -Type A | Where-Object { $_.Type -eq 'A' } | Select-Object Name, IPAddress
    Test-NetConnection $fqdn -Port 443 | Select-Object ComputerName, RemoteAddress, TcpTestSucceeded
}
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| PE の status | 2 個とも Approved |
| A レコード | 4 ゾーンにそれぞれアカウント・Key Vault の A レコード（snet-pe `{P-NET-009}` の範囲。既定 10.1.1.x） |
| VNet リンク | 4 ゾーンとも `link-vnet-fdylab-jpe`、reg=false |
| 踏み台の名前解決 | 4 つの FQDN がすべて snet-pe の範囲のプライベート IP |
| 踏み台からの 443 | TcpTestSucceeded が True |

- 自宅 PC から同じ FQDN を引くとパブリック IP が返り、データプレーンは拒否される（AC-05。確認は [70_test.md](70_test.md) の T-05）

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 踏み台でパブリック IP が返る | VNet リンクがない、DNS ゾーングループがない、踏み台の DNS キャッシュ | VNet リンクとゾーングループを確認。踏み台で `Clear-DnsClientCache` |
| A レコードがない | PE の DNS ゾーングループ未作成 | `deploy` を再実行（冪等）し B-10-07 で確認 |
| 443 が False | `nsg-fdylab-pe-jpe` の規則（`{P-NET-019}`）、PE ネットワークポリシー【要確認：Q-29】 | NSG の有効な規則を確認（IC-02 と同じ観点） |

---

## B-30-03 プロジェクトと監視接続の確認

| 項目 | 内容 |
|---|---|
| 目的 | プロジェクト `proj-fdylab-jpe` とエンドポイント、hosted agent にトレース用の接続文字列を注入させるアカウントの App Insights 接続の確認（R-N05） |
| 前提となる手順 | B-30-01 |
| 所要時間の目安 | 5 分 |
| 操作する場所 | ローカル PC（az）、Azure ポータル |
| 関連 | D-18、`{P-AIF-013}`、`{P-AIF-014}`、`{P-OUT-004}`〜`{P-OUT-006}`、`{P-MON-001}`、`{P-MON-005}`、`{P-MON-008}`、`{P-MON-009}`、`{P-MON-010}`〜`{P-MON-012}`、[設計書 §6.2、§6.5、§10](../02_design.md) |

### ポータルでの操作（Azure ポータル）

1. Azure ポータル > `{P-AIF-001}` > リソース管理 > プロジェクト（または Foundry プロジェクトの一覧）：`{P-AIF-013}` が成功
2. `{P-AIF-001}` > 監視 > 診断設定：`{P-MON-010}` が `{P-MON-001}` に送信、カテゴリ `{P-MON-011}`
3. Key Vault `{P-KV-001}` > 監視 > 診断設定：`{P-MON-010}`、カテゴリ `{P-MON-012}`
4. App Insights 接続は Foundry ポータル（踏み台）の 管理センター > 接続されたリソース でも確認できるが、画面の場所が変わりやすいため CLI を正とする

### CLI で同じ操作をする場合（ローカル PC）

```bash
AIF_ID=$(az cognitiveservices account show -g "$RG" -n "$AIF" --query id -o tsv)
# プロジェクト（子リソースの API 版は {P-AIF-005}）
az rest --method get --url "https://management.azure.com${AIF_ID}/projects/proj-fdylab-jpe?api-version=2025-04-01-preview" \
  --query "{state:properties.provisioningState, endpoints:properties.endpoints}" -o json
# App Insights 接続（資格情報は表示しない）
az rest --method get --url "https://management.azure.com${AIF_ID}/connections?api-version=2025-04-01-preview" \
  --query "value[].{name:name, category:properties.category, authType:properties.authType, shared:properties.isSharedToAll}" -o table
# デプロイ出力（後続の手順で使う値）
az deployment sub show -n deploy-fdylab-jpe \
  --query "properties.outputs.{projectEndpoint:projectEndpoint.value, projectResourceId:projectResourceId.value}" -o json
# 診断設定
az monitor diagnostic-settings list --resource "$AIF_ID" --query "[].{name:name, logs:logs[].category}" -o json
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| プロジェクトの state | Succeeded |
| projectEndpoint（`{P-OUT-005}`） | `https://<account>.services.ai.azure.com/api/projects/proj-fdylab-jpe` |
| 接続 | `{P-MON-008}`：category AppInsights、authType ApiKey、shared true |
| 診断設定 | Foundry：Audit、RequestResponse。Key Vault：AuditEvent |
| プロジェクト capability host | 作成しない（`{P-AIF-014}`）。アカウント capability host はプラットフォームが暗黙作成 |

- 学習者の RBAC（`{P-RBAC-002}`：プロジェクトスコープの Foundry Project Manager）は B-10-07 で確認済み。プロジェクト作成時に Foundry User が自動付与されるかは【要確認：Q-43】（重複していても動作に影響なし）

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `az rest` が 404 | `api-version` の誤り、プロジェクト名の誤り | `{P-AIF-005}`、`{P-AIF-013}` を確認 |
| 接続がない | `deploy` の一部失敗 | `deploy` を再実行（冪等）。接続がないと hosted agent のトレースが App Insights に届かない【要確認：Q-44】 |

---

## B-30-04 モデルデプロイとクォータの確認

| 項目 | 内容 |
|---|---|
| 目的 | gpt-5.4-mini（Global Standard）のデプロイ成功とクォータの確認（IC-09） |
| 前提となる手順 | B-30-01（クォータの事前確認は [B-10-04](10_azure-base.md)） |
| 所要時間の目安 | 5 分 |
| 操作する場所 | ローカル PC（az）、Azure ポータル |
| 関連 | R-F02、R-N08、D-17、Q-14、`{P-AIF-015}`〜`{P-AIF-021}`、[設計書 §6.4](../02_design.md)、[ADR-017](../adr/ADR-017-model-selection.md) |

### ポータルでの操作

1. Foundry ポータル（踏み台の Edge で `https://ai.azure.com`）> プロジェクト `{P-AIF-013}` > Build > Models：デプロイ `{P-AIF-015}` が一覧にあり、状態が成功
2. または Azure ポータル > `{P-AIF-001}` > リソース管理 > モデルのデプロイ（Foundry ポータルへの遷移を求められた場合は踏み台から開く）

### CLI で同じ操作をする場合（ローカル PC）

```bash
az cognitiveservices account deployment show -g "$RG" -n "$AIF" --deployment-name <model-deployment-name> \
  --query "{model:properties.model.name, version:properties.model.version, format:properties.model.format, sku:sku.name, capacity:sku.capacity, state:properties.provisioningState}" -o json
az cognitiveservices usage list -l japaneast -o table   # クォータの使用状況（モデル・SKU 別の行を確認）
```

### 期待される結果と確認方法

| 項目 | 期待 | ParamID |
|---|---|---|
| model・version・format | gpt-5.4-mini、2026-03-17、OpenAI | `{P-AIF-016}`〜`{P-AIF-018}` |
| sku・capacity | GlobalStandard、30 | `{P-AIF-019}`、`{P-AIF-020}` |
| state | Succeeded | — |

### 関門 IC-09

| 項目 | 内容 |
|---|---|
| 確認内容 | gpt-5.4-mini（Global Standard）が新規サブスクリプションでデプロイでき、容量 `{P-AIF-020}` のクォータがあるか |
| 解消する Q- | Q-14 |
| 合否 | 上表がすべて期待どおり → 合格 |
| 不成立時の分岐 | 下表。結果（日付・合否・使ったモデルと容量）を [99_verification-log.md](../99_verification-log.md) に追記 |

| 状況 | 分岐 |
|---|---|
| クォータ不足 | `main.bicepparam` の `modelCapacity` を 10 に下げて `deploy` を再実行（`{P-AIF-020}`） |
| モデルが使えない・退役 | 代替モデル `{P-AIF-021}`（gpt-5.4-nano）。`modelName`・`modelVersion` をクォータ確認時に取得した値にして `deploy` を再実行。デプロイ名はモデル名と同値（`{P-AIF-015}`）。hosted agent の `AZURE_AI_MODEL_DEPLOYMENT_NAME`（`{P-APP-012}`）は `deploy-agent` がパラメータファイルの `modelName` から自動で設定するため追加作業は不要。ローカル実行（[B-50-02](50_workflow.md)）の環境変数だけ新しい名前にする |
| 登録・申請が必要 | 申請の要否を記録し、承認まで代替モデルで進める |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `InsufficientQuota` | 新規サブスクリプションの既定クォータ | 上表の分岐 |
| `DeploymentModelNotSupported` 等 | リージョン・SKU・版の組み合わせが不可、退役 | [モデルの退役スケジュール](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) を確認し代替モデル |

---

## B-30-05 プレイグラウンドでのモデル単体の確認

| 項目 | 内容 |
|---|---|
| 目的 | 踏み台のブラウザーから閉域の Foundry ポータルに入り、モデル単体が応答することの確認（hosted agent の前段の切り分け） |
| 前提となる手順 | B-30-02、B-30-03、B-30-04、[B-10-08](10_azure-base.md) |
| 所要時間の目安 | 10 分 |
| 操作する場所 | Foundry ポータル（踏み台のブラウザー）。代替は踏み台 VM の PowerShell |
| 関連 | R-F01、R-N13、D-06、`{P-AIF-015}`、`{P-OUT-005}`、[設計書 §9.1](../02_design.md) |
| 課金 | 【課金開始】モデルのトークン課金（使った分のみ） |

### ポータルでの操作（Foundry ポータル、踏み台の Edge）

1. `https://ai.azure.com` に学習者でサインインし、プロジェクト `{P-AIF-013}` を開く（新しい Foundry ポータル）
2. Build > Models > `{P-AIF-015}` を選び、プレイグラウンドを開く
3. 「こんにちは。1 文で自己紹介して」などを送信し、応答を確認

### CLI で同じ操作をする場合（踏み台の PowerShell。プロジェクトエンドポイントの Responses API）

```powershell
$projectEndpoint = az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.projectEndpoint.value -o tsv
az rest --method post --resource https://ai.azure.com --url "$projectEndpoint/openai/v1/responses" `
  --body '{"model": "<model-deployment-name>", "input": "Reply with one short sentence."}' --query "output[-1].content[0].text" -o tsv
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| プレイグラウンド | 数秒で応答が返る |
| CLI | 応答文が表示される（HTTP エラーにならない） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| ポータルでプロジェクトが開けない、403 | 自宅 PC のブラウザーで開いている、踏み台の名前解決がパブリック | 踏み台の Edge で開く。B-30-02 の名前解決を確認 |
| 403（権限） | 学習者のプロジェクトのロールが未反映 | `{P-RBAC-002}` を確認し数分待つ |
| 429 | 容量不足 | 時間をおく。継続するなら B-30-04 の分岐 |
| Preview Web アプリが 403 | パブリックアクセス無効時の仕様 | 使わない（プレイグラウンドを使う） |

---

## 4. 拡張との関係

- Standard 構成（EXT-01）、M365 公開（EXT-02）、Foundry の MCP ツール（EXT-06）など拡張の手順は作らない。[設計書 §14](../02_design.md) を参照

## セルフチェック（完了条件チェックリストのうち本書の分）

| 観点 | 結果 |
|---|---|
| 設計書 §6.1〜§6.5 の Foundry のリソース・設定が手順 ID とパラメータ ID に対応 | 済（アカウント B-30-01、PE・DNS B-30-02、プロジェクト・接続・診断設定 B-30-03、モデル B-30-04） |
| 全手順に操作場所と確認方法がある | 済 |
| IC-09 が B- の関門として組み込まれ、不成立時の分岐先がある | 済（B-30-04） |
| ポータルで作成できないものは IaC を正とし、ポータルは確認手段 | 済（§2） |
| 拡張の手順を作っていない | 済（§4） |
| 秘密情報の実値 | なし |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
