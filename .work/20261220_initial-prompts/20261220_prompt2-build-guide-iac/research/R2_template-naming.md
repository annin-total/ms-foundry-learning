# R2：テンプレート 11・命名・Bicep 実装調査

確認日：2026-12-20（全項目）。【事実】＝一次情報で確認、【推測】＝未確認の推論。
テンプレート原本：`research/template11/`（`gh api` で raw 取得。取得元コミット SHA は下記）。

## 1. Q-27：リポジトリ・ライセンス・コミット

| 項目 | 内容 |
|---|---|
| リポジトリ | `microsoft-foundry/foundry-samples`（既定ブランチ `main`）【事実】 |
| パス | `infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet` 【事実】 |
| URL | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| ライセンス | MIT（`gh api repos/microsoft-foundry/foundry-samples --jq .license.spdx_id`）【事実】 |
| 当該パスの最新コミット | `17cd7b5b39412c4afb6f5805fd6ecd7f6ee12629`（2026-11-18T17:32:40Z、「Samples inherit resource group instead of defaulting to eastus2 (#1183)」）【事実】 |
| metadata.json の dateUpdated | 2026-05-04 【事実】 |
| Q-27 結論 | 参照元 URL・MIT・SHA を ADR-014 に記録して解決。ライセンス表示（MIT の著作権表示）を IaC の LICENSE/NOTICE に残すのが無難【推測】 |

## 2. テンプレート 11 の構造

### 2.1 ファイル構成【事実】

| ファイル | 責務 |
|---|---|
| `main.bicep`（317 行） | オーケストレーション。uniqueSuffix 生成、各モジュール呼び出し、プロジェクト作成 |
| `main.bicepparam` | パラメーター例（location=eastus、モデル gpt-4.1） |
| `main.json` / `azuredeploy.json` | ARM 変換版（改変時は不要。取り込まない） |
| `modules-network-secured/network-agent-vnet.bicep` | 新規／既存 VNet の切り替えラッパー |
| `…/vnet.bicep` | VNet＋snet（agent：委任、pe）作成。API `2024-05-01`。既定 192.168.0.0/16 |
| `…/existing-vnet.bicep`、`subnet.bicep` | 既存 VNet 利用時用。改変では不要 |
| `…/ai-account-identity.bicep` | Foundry アカウント（AIServices）＋`networkInjections`＋モデルデプロイ |
| `…/private-endpoint-and-dns.bicep` | アカウントの PE＋Private DNS ゾーン 3 個＋VNet リンク＋ゾーングループ |
| `…/container-registry.bicep` | ACR Premium＋PE＋`privatelink.azurecr.io`（`enableContainerRegistry` で切替） |
| `…/application-insights.bicep` | Log Analytics＋App Insights＋Foundry アカウントの接続（category `AppInsights`） |
| `…/monitor-private-link-scope.bicep` | AMPLS＋PE＋Monitor 用ゾーン 4 個 |
| `…/add-project-capability-host.bicep` | プロジェクトの capability host（`createProjectCapabilityHost` 時のみ） |

### 2.2 主要パラメーター（main.bicep）【事実】

| 名前 | 既定 | 備考 |
|---|---|---|
| `location` | `resourceGroup().location` | `@allowed` に `japaneast` あり |
| `aiServices` | `aiservices` | アカウント名 = `toLower('${aiServices}${uniqueSuffix}')` |
| `modelName/Format/Version/SkuName/Capacity` | gpt-4.1／OpenAI／2025-04-14／GlobalStandard／30 | デプロイ名＝modelName |
| `firstProjectName` | `project` | プロジェクト名＝`toLower('${firstProjectName}${uniqueSuffix}')` |
| `vnetName` / `agentSubnetName` / `peSubnetName` | `agent-vnet-test` / `agent-subnet` / `pe-subnet` | |
| `vnetAddressPrefix` / `agentSubnetPrefix` / `peSubnetPrefix` | 空 → 192.168.0.0/16、/24×2（`cidrSubnet`） | |
| `enableContainerRegistry` | **true** | false で ACR 一式を作らない |
| `developerIpCidr` | 空 | ACR 用 |
| `existingDnsZones` / `existingMonitorDnsZones` | 空文字（＝新規作成） | |
| `createProjectCapabilityHost` / `projectCapHost` | **false** / `caphostproj` | false = プラットフォーム管理の host を使用 |
| `a365LoggingEnabled` | **存在しない** | 後述（差分 D-1） |

- uniqueSuffix：`substring(uniqueString(resourceGroup().id), 0, 4)`（RG ID 由来＝決定的。同名 RG 再作成でも同値になり、ソフトデリート済み名と衝突し得る【推測】）。

### 2.3 作成リソースと API バージョン【事実】

| リソース | API |
|---|---|
| `Microsoft.CognitiveServices/accounts`（kind `AIServices`、sku S0、SystemAssigned） | `2025-04-01-preview` |
| `…/accounts/deployments` | `2025-04-01-preview` |
| `…/accounts/projects`（SystemAssigned） | `2025-04-01-preview` |
| `…/accounts/projects/capabilityHosts`（kind `Agents`） | `2025-04-01-preview` |
| `…/accounts/connections`（AppInsights、ApiKey） | `2025-04-01-preview` |
| `Microsoft.Network/virtualNetworks`、`privateEndpoints`、`privateDnsZones/…/privateDnsZoneGroups` | `2024-05-01` |
| `Microsoft.Network/privateDnsZones` / `virtualNetworkLinks` | `2020-06-01` / `2024-06-01` |
| `Microsoft.OperationalInsights/workspaces` | `2023-09-01` |
| `Microsoft.Insights/components` / `privateLinkScopes` | `2020-02-02` / `2021-07-01-preview` |

### 2.4 `networkInjections` とアカウント設定（`ai-account-identity.bicep`）【事実】

```bicep
properties: {
  allowProjectManagement: true
  customSubDomainName: accountName
  networkAcls: { defaultAction: 'Deny', virtualNetworkRules: [], ipRules: [], bypass: 'AzureServices' }
  publicNetworkAccess: 'Disabled'
  networkInjections: [ { scenario: 'agent', subnetArmId: agentSubnetId, useMicrosoftManagedNetwork: false } ]
  disableLocalAuth: false
}
```
- 型定義が無いため `#disable-next-line BCP036` が付く。`disableLocalAuth: false`（キー認証許可）。
- モデルデプロイ：`accounts/deployments`（`sku:{name:'GlobalStandard', capacity:30}`、`properties.model:{name,format:'OpenAI',version}`）。

### 2.5 PE と Private DNS（`private-endpoint-and-dns.bicep`）【事実】

- PE 1 個：`${aiAccountName}-private-endpoint`、`groupIds: ['account']`。
- ゾーン 3 個：`privatelink.services.ai.azure.com`、`privatelink.openai.azure.com`、`privatelink.cognitiveservices.azure.com`（Learn の公式 DNS 表とも一致：https://learn.microsoft.com/azure/private-link/private-endpoint-dns ）。各ゾーンに VNet リンク（`registrationEnabled:false`）、1 つのゾーングループに 3 設定。
- Key Vault 用：`privatelink.vaultcore.azure.net`（同表）。groupId は `vault`。

### 2.6 main.bicep の流れ【事実】

vnet → aiAccount → privateEndpointAndDNS → acr（条件付き）→ applicationInsights → monitorPrivateLink → project（existing account 参照、`dependsOn` あり）→ capabilityHost（条件付き）。出力：accountId／accountName／projectName。

## 3. 設計との差分・注意点（重要）

| # | 内容 | 影響 |
|---|---|---|
| D-1 | **テンプレートに `a365LoggingEnabled` は無い**。プロパティは `Microsoft.CognitiveServices/accounts@2026-03-15-preview` で提供（Bicep 例あり。https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent-365-data-collection ）。 | アカウント API を `2026-03-15-preview` に上げて `a365LoggingEnabled: false` を追加するか、デプロイ後に `az resource update --api-version 2026-03-15-preview --set properties.a365LoggingEnabled=false`。他モジュール（deployments／projects）の API を揃えるか要検証【要確認】 |
| D-2 | **テンプレート 11 は既に App Insights＋AMPLS（PE＋Monitor ゾーン 4 個）まで作り、App Insights の `publicNetworkAccessForIngestion: 'Disabled'`**。設計 §D-18 は「AMPLS は使わず、取り込みはパブリック」。 | `application-insights.bicep` は流用し `disablePublicIngestion=false` を渡す、`monitor-private-link-scope.bicep` は呼ばない（改変点 #5 に追記）。接続（`connections` カテゴリ AppInsights、ApiKey 認証）は流用可。daily cap（0.2 GB/日）は `Microsoft.Insights/components` の `DailyCap` ではなく workspace の `workspaceCapping.dailyQuotaGb` で設定【推測】 |
| D-3 | 命名：テンプレートは `aiservices${suffix}`、`project${suffix}`、`law-tracing-*`、`appi-tracing-*`。設計は `aif-fdylab-jpe` 等。 | リソース名を全て変数／パラメーター化。CAF は Foundry アカウント `aif`、プロジェクト `proj`、AI Services マルチ `ais` |
| D-4 | `customSubDomainName` = アカウント名（グローバル一意）。再作成時は soft-delete 名と衝突。 | `<sfx>` 必須。パージ手順を厳守（8 章） |
| D-5 | vnet.bicep は API `2024-05-01`。2026-03-31 以降の API では新規 VNet のサブネットは `defaultOutboundAccess=false` 既定。 | 改変点 #8。NAT 関連付けと `defaultOutboundAccess: false` を明示（7 章） |
| D-6 | `existingDnsZones` 等のオブジェクトは「既存ゾーン再利用」用。単一 VNet 学習用途では不要。 | ACR・既存 VNet・既存ゾーン分岐を削除して簡素化（YAGNI）。ただし 200 行/ファイル目安に注意 |
| D-7 | project は `existing` の account 参照＋`dependsOn`。 | 参照順序（PE 完了後にプロジェクト作成）を維持 |
| D-8 | `agent subnet` 説明に「/24 推奨」。公式の最小は /27。10.1.0.0/24 は適合。 | 設計の /24 で問題なし |
| D-9 | `192.168.0.0/24` は hosted agent サンドボックス内部と重複するため PE を置くな（制限事項 3）。 | 10.1.0.0/22 採用は適切。予備案 172.16.0.0/22 も可 |
| D-10 | ACR 無効化は `enableContainerRegistry=false` で足りる（ACR 参照は `project.identity.principalId` のみ）。 | 改変点 #1 のとおり。モジュール自体削除で良い |

## 4. Q-24：命名規約・制約

### 4.1 CAF 略語（https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations ）【事実】

| リソース | 略語 | 例（`fdylab`、`jpe`） |
|---|---|---|
| Foundry アカウント（kind AIServices） | `aif` | `aif-fdylab-jpe` |
| Foundry アカウントのプロジェクト | `proj` | `proj-fdylab-jpe` |
| Foundry Tools（マルチサービス） | `ais` | 該当なし |
| Azure Bastion | `bas` | `bas-fdylab-jpe` |
| NAT Gateway | `ng` | `ng-fdylab-jpe` |
| パブリック IP | `pip` | `pip-ng-fdylab-jpe` |
| プライベート エンドポイント | `pep` | `pep-aif-fdylab-jpe` |
| Private DNS ゾーン | DNS ドメイン名そのもの | `privatelink.…` |
| VNet／サブネット／NSG／NIC | `vnet`／`snet`／`nsg`／`nic` | |
| Key Vault | `kv` | `kv-fdylab-jpe-<sfx>` |
| VM／OS ディスク | `vm`／`osdisk` | |
| Log Analytics／App Insights | `log`／`appi` | |
| リソースグループ | `rg` | |
| 予算 | CAF 表に無し【事実】 | `budget-fdylab-5000` 等 |

### 4.2 文字数・文字種（https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules ）【事実】

| 対象 | スコープ | 長さ | 文字 |
|---|---|---|---|
| `Microsoft.CognitiveServices/accounts` | RG | 2–64 | 英数字・ハイフン。先頭・末尾は英数字 |
| `customSubDomainName` | グローバル | （アカウント名と同値で運用） | テンプレートは name と同一値を使用【事実】。文字制約は accounts に準ずる【推測】 |
| `Microsoft.KeyVault/vaults` | グローバル | **3–24** | 英数字・ハイフン。先頭は英字、末尾は英数字、連続ハイフン不可 |
| `vaults/secrets` | Vault | 1–127 | 英数字・ハイフン |
| `Microsoft.Compute/virtualMachines` | RG | リソース名は最大 64。**Windows ホスト名（computerName）は 1–15** | Windows はピリオド不可、末尾ハイフン不可、`~ ! @ # $ % ^ & * ( ) = + _ [ ] { } \ | ; : . ' " , < > / ?` 不可 |
| `Microsoft.Consumption/budgets` | サブスク／RG | 1–63 | 英数字・ハイフン・アンダースコア |
| Foundry エージェントサブネット名 | — | **63 UTF-8 バイト以内**（制限事項 6） | |

- `kv-fdylab-jpe-<sfx>`：`kv-fdylab-jpe-`＝14 文字 → `<sfx>` は最大 10 文字（24 以内）。4〜6 文字推奨。
- VM リソース名 `vm-fdylab-jump-jpe`（18 文字）はリソース名として可（64 以内）。**computerName は別値が必須**（例 `jumpfdylab01`＝12 文字）。設計 §3.1 の注記と一致【事実】。
- Bicep：`osProfile.computerName` を明示しないとリソース名が使われ 15 文字超でエラー【推測：既定動作は Learn 注記「ポータルは同値を使う」から】。

## 5. Q-21：Key Vault（PNA 無効）への ARM でのシークレット作成

- 【事実】Key Vault のファイアウォール規則はデータプレーンのみに適用。ARM テンプレートによるシークレット／キーのデプロイは管理プレーン（`management.azure.com`）を経由し、規則の対象外（https://learn.microsoft.com/azure/key-vault/general/network-security ）。`Microsoft.KeyVault/vaults/secrets` は PNA 無効でも作成可能。
- 注意：`publicNetworkAccess: 'Disabled'` はデータプレーン（`az keyvault secret set` 等）を PE 経由のみに制限。呼び出しは踏み台から。
- 設計との整合：PAT は IaC に書かず踏み台から投入（設計 §5.3）。Q-21 の結論は「Bicep/ARM でも作れるが、秘密値を IaC に載せたくないので採用しない」。
- ソフトデリート：RG 削除後もコンテナー名は保持。**パージ保護を有効にするとパージ不可で名前が最大 90 日塞がる**（https://learn.microsoft.com/azure/key-vault/general/quick-create-template ）。本設計は `enablePurgeProtection` を **設定しない（省略）**（R-N03）【推測：未設定なら purge 可】。`enableRbacAuthorization: true`、`enableSoftDelete` は既定有効、`softDeleteRetentionInDays` は 7–90。
- パージ：`az keyvault purge --name <kv> --location japaneast`（https://learn.microsoft.com/cli/azure/keyvault ）。

## 6. Bastion Developer・VM

- 【事実】Bicep（API `2024-07-01` 以降で `virtualNetwork` あり）：`sku.name: 'Developer'`、`properties.virtualNetwork: { id: vnet.id }`（"required for Developer Bastion Host only"）。専用サブネット（AzureBastionSubnet）・PIP 不要。`networkAcls.ipRules` で接続元 IP 制限可。`scaleUnits` は Developer では不要【推測】。https://learn.microsoft.com/azure/templates/microsoft.network/2025-09-01/bastionhosts
- 【事実】制約：同時 1 VM／1 セッション、VNet ピアリング不可、無料、**Japan East は対応リージョン**（https://learn.microsoft.com/azure/bastion/bastion-sku-comparison ）。Windows は RDP のみ。
- 【事実】イメージ：`publisher MicrosoftWindowsServer / offer WindowsServer`。smalldisk SKU 例：`2022-datacenter-azure-edition-core-smalldisk`（Core）、`2022-datacenter-smalldisk-g2`（Desktop Experience、Gen2）、`2025-datacenter-azure-edition-smalldisk`（Hotpatch 表記載）。ブラウザー用途のため **Desktop Experience が必要**＝ `2022-datacenter-azure-edition-smalldisk` は Learn で直接確認できていないが、Azure Edition は Core のみ表記の表もあるため **`az vm image list --all --publisher MicrosoftWindowsServer --offer WindowsServer --sku 2022-datacenter-azure-edition-smalldisk` で存在を確認すること【要確認】**。確実なのは `2025-datacenter-azure-edition-smalldisk` と `2022-datacenter-smalldisk-g2`。
- 【事実】E4：Standard SSD 32 GiB。Bicep：`osDisk: { createOption:'FromImage', diskSizeGB: 32, managedDisk: { storageAccountType: 'StandardSSD_LRS' } }`（E4 は GiB 値で決まる。smalldisk の既定 OS ディスクは 32 GiB 相当【推測】）。https://learn.microsoft.com/azure/virtual-machines/disks-types#standard-ssds
- 自動シャットダウン不要（設計どおり。手動停止・割り当て解除＝スクリプト）。
- 【事実】プライベートサブネット（`defaultOutboundAccess:false`）では Windows アクティベーション／更新に明示的な外向き（NAT）が必要 → snet-jumpbox も NAT 関連付け（設計どおり）。

## 7. NAT Gateway・サブネット

- 【事実】サブネットの `natGateway: { id }`、`defaultOutboundAccess: false`、`delegations`、`networkSecurityGroup` は `Microsoft.Network/virtualNetworks/subnets` の最新 API（`2026-05-01`、`2026-03-01`、`2026-01-01` 等）にあり。Learn 掲載の最新は 2026-05-01（https://learn.microsoft.com/azure/templates/microsoft.network/virtualnetworks/subnets ）。
- 【事実】2026-03-31 以降にリリースされた API で新規 VNet のサブネットは `defaultOutboundAccess=false` が既定。旧 API は null（暗黙の外向きを許可）。https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access
- 【事実】Standard NAT Gateway は Standard PIP（または prefix）と組む。SKU Basic の PIP は不可。StandardV2 は StandardV2 PIP 必要（一部リージョン非対応）。https://learn.microsoft.com/azure/nat-gateway/nat-overview → 学習用途は **Standard SKU** を推奨【推測】。
- 【事実】委任サブネット `Microsoft.App/environments`：**最小 /27**、推奨 /24 以上（本番想定）。RFC1918／RFC6598 のみ。Foundry リソース 1 個につき専用（共有不可）。**サブネット名 63 バイト以内**。hosted agent は委任サブネットから直接外向き（NAT 経由）。NSG は適用可：外向きは PE サブネットと TCP 443、`AzureActiveDirectory` タグ等を許可する必要あり（アタッチするなら要検証）。UDR 使用時は FQDN 許可が必要。https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks 、https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options
- 設計は NSG 無し想定（ADR）。NSG を付けない選択は公式の制約に反しない【推測】。

## 8. 予算・パージ・what-if

- 【事実】予算：`targetScope = 'subscription'` の Bicep が公式例。`Microsoft.Consumption/budgets@2023-11-01`。`startDate` は**当月 1 日**（過去は timeGrain 期間内、未来は 3 か月以内）、`endDate` 省略可（既定 10 年）。通知は `notifications` オブジェクト（`operator: 'GreaterThan'`、`threshold`（%）、`contactEmails`、`thresholdType: 'Actual'|'Forecasted'`）。金額アラート 5,000／10,000 円は `amount` と threshold（%）の組み合わせで表現（例：amount=10000、threshold=50／100）。通貨はサブスクの請求通貨【推測】。https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep
- RG スコープの main.bicep から作る方法：①`module budget 'modules/budget.bicep' = { scope: subscription() ... }` ＋モジュール内 `targetScope = 'subscription'`（RG スコープのデプロイからサブスクスコープのモジュールを呼べる【事実：Bicep の一般仕様。この調査では Learn で個別確認していない】）。②RG スコープの `Microsoft.Consumption/budgets` を直接作る（Learn の「リソース名」表は「サブスクまたは RG」）。①は RG 削除後も予算が残り（再作成時の名前衝突に注意）、②は RG 削除で消える（学習の全削除と整合）。**推奨：②**（全削除で一緒に消え、RG フィルター不要）。ただし RG スコープ予算の Bicep 例は Learn で未確認【要確認】。
- 【事実】パージ：`az cognitiveservices account purge --name <aif> --resource-group <rg> --location japaneast`（必須：location／name／resource-group。https://learn.microsoft.com/cli/azure/cognitiveservices/account ）。テンプレート README：アカウントはパージしないと capability host の解放が走らない、解放まで最大約 20 分、**VNet は最後**。サブネットの service association link（SAL）消滅を確認。リソースロックがあれば削除前に外す。
- 【事実】Key Vault パージ：`az keyvault purge --name <kv> --location japaneast`。
- 【事実】what-if：`az deployment group what-if -g <rg> --template-file main.bicep --parameters ...`（`--result-format ResourceIdOnly`、`--no-pretty-print`、`--validation-level ProviderNoRbac`（CLI 2.76 以降）あり）。https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if 。サブスクスコープなら `az deployment sub what-if`。
- 【事実】ネットワーク注入はアカウント作成時のみ設定可、後から変更不可（https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options ）。

## 9. 未解決（Q 番号で追跡）

| 項目 | 状態 |
|---|---|
| `2022-datacenter-azure-edition-smalldisk` の存在確認 | 【要確認】CLI で確認、または `2025-datacenter-azure-edition-smalldisk` 採用 |
| アカウント API を `2026-03-15-preview` にした場合の他リソース（deployments／projects／connections）の互換 | 【要確認】`what-if`／`az bicep build` で検証（実デプロイ不可のため手順化） |
| RG スコープ予算の Bicep 例 | 【要確認】 |
| daily cap の Bicep プロパティ（workspaceCapping） | 【推測】 |
| NSG をエージェントサブネットに付けるか | 設計は付けない。付ける場合は公式の許可リストに従う |
