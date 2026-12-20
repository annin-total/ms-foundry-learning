# A. Foundry / Agent Service 裏取り調査（V-01 / V-02 / V-03 / V-12 ＋ 削除・パージ）

- 調査日：2026-12-20
- 調査範囲：CLAUDE.md §3 D-02/D-03/D-04、§4 アドレス案・通信経路、§5 層構成の前提となる Foundry 側仕様
- 一次情報：Microsoft Learn、GitHub `microsoft-foundry/foundry-samples`（main ブランチを `gh api` で確認）
- 表記：事実＝出典記載のもの。【推測】＝出典からの推論。【要確認】＝裏取りできない点

## 主要出典（以降は略称で参照）

| 略称 | URL |
|---|---|
| [L-VNET] | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| [L-NETOPT] | https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options |
| [L-DEEP] | https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive |
| [L-REGION] | https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions |
| [L-HOSTED] | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents |
| [L-MAF-HOST] | https://learn.microsoft.com/agent-framework/hosting/foundry-hosted-agent |
| [L-PL] | https://learn.microsoft.com/azure/foundry/how-to/configure-private-link |
| [L-CODE] | https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code |
| [L-ACR] | https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-private-azure-container-registry |
| [L-ACR-PE] | https://learn.microsoft.com/azure/container-registry/container-registry-private-endpoints |
| [L-CAPHOST] | https://learn.microsoft.com/azure/foundry/agents/concepts/capability-hosts |
| [L-CAPSET] | https://learn.microsoft.com/azure/foundry/how-to/configure-capability-settings |
| [L-PURGE] | https://learn.microsoft.com/azure/ai-services/recover-purge-resources |
| [L-TS-NET] | https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-hosted-agent-networking |
| [L-GUARD] | https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails |
| [L-PCA] | https://learn.microsoft.com/azure/foundry/agents/how-to/private-certificate-authority |
| [L-A365] | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent-365-data-collection |
| [L-TOOLBOX] | https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox-network-isolation |
| [L-DOA] | https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access |
| [GH-15] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/15-private-network-standard-agent-setup |
| [GH-19] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/19-private-network-agent-tools |

---

## V-01 hosted agent の提供状況

| 項目 | 内容 |
|---|---|
| ID | V-01 |
| 調査項目 | hosted agent の GA／プレビュー、Japan East 提供、プライベートネットワーク可否、ACR パブリック要否、デプロイ方法 |
| 結論 | ・hosted agent（マネージドホスティング）は **GA**。ただし Python の Foundry Hosting パッケージ（Responses / Invocations）は **RC（リリース候補）**、A2A パッケージは experimental<br>・**Japan East 提供あり**（hosted agent 対応 31 リージョンに含む。Japan West も可）。Japan East は Agents／Private VNet とも「Yes」。同時セッション既定上限 2,000<br>・**ネットワーク注入構成で利用可**。条件は Foundry アカウント作成時にネットワーク注入を設定すること（後付け不可）<br>・ACR：**2026-06-25 以降に作成したプロジェクトはプライベート ACR（PE＋パブリック無効）に対応**。ただし ACR の PE は **Premium SKU 限定**。Basic のままなら ACR はパブリック到達が必要<br>・**ソースコードデプロイ（zip アップロード）なら自前 ACR 不要**（Python/.NET。Python は `python_3_13`／`python_3_14`）<br>・デプロイ手段：azd（`azd ai agent init/up`、既定は code モード）、SDK（Python `azure-ai-projects` 2.3.0 以降でコードデプロイ）、REST、VS Code Foundry Toolkit |
| 根拠 URL | [L-MAF-HOST]（"Microsoft Foundry Hosted Agents, the managed hosting service, is generally available"）、[L-HOSTED]（Region availability、Private networking、ACR 注記）、[L-REGION]（Supported regions 表、Default service limits）、[L-VNET]（Limitations: Hosted agent virtual network injection / container registry behind a private network）、[L-ACR-PE]（Premium 限定）、[L-CODE]、[L-ACR] |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・D-03（hosted agent）は成立。Japan East で代替リージョン不要<br>・D-04（ACR Basic）は「PE 不可＝パブリック必須」が確定。**ソースコードデプロイを第一候補にし ACR を不要化**する案が有力（コスト・閉域性の両面で有利）<br>・閉域化後は azd／SDK を **VNet 内（踏み台 VM）から実行**する必要あり（データプレーンが PE 経由のみのため）<br>・ソースコードデプロイは VNet 構成時に `mcr.microsoft.com`、`*.login.microsoft.com` への外向き許可が必要 |
| 【要確認】の有無 | ・ソースコードデプロイ `remote_build` 時、依存解決（PyPI 取得）が sandbox 側の外向き通信（＝Firewall 経由）を要するか未記載 → `bundled` モードなら回避可能【推測】<br>・`configure-private-link` 本文に「hosted (preview) agents」という旧表記が残存（他ページは GA）。GA 判断は [L-MAF-HOST]／[L-HOSTED] を優先<br>・azd 拡張名の表記ゆれ（`azure.ai.agents` と `microsoft.foundry`）。手順書作成時に再確認 |

補足：
- 旧プレビュー基盤（2026-04 以前の `azure-ai-agentserver-*`）は 2026-08-20 でサポート終了済み。サンプル・ブログ参照時は新モデル（`agent-framework-foundry-hosting-*`）か確認が必要（出典：https://learn.microsoft.com/azure/foundry/agents/how-to/migrate-hosted-agent-preview ）。
- 課金はセッション単位（割り当て CPU/メモリ × 稼働時間）。アイドルタイムアウト既定 15 分（2〜240 分）。学習用途ではタイムアウト短縮・明示停止が有効（[L-HOSTED] Pricing）。
- Foundry の「Workflow Agents」（宣言型ワークフロー）は **VNet 注入の外向き通信が未対応**（[L-PL] Foundry feature limitations）。本構成の「MAF ワークフローを hosted agent で動かす」方針（D-03）はこの制約の影響外。

## V-02 Standard 構成＋プライベートネットワークの公式手順・テンプレート

| 項目 | 内容 |
|---|---|
| ID | V-02 |
| 調査項目 | 公式手順・公式 Bicep、capability host 作成手順、作成後に変更できない項目 |
| 結論 | ・公式手順：[L-VNET]（Portal／テンプレート／azd の 3 経路）<br>・公式 Bicep：**`15-private-network-standard-agent-setup` は現存**。ただし README に「**VNet 内のツール（MCP／OpenAPI／Functions／A2A）は非対応**、その用途は **`19-private-network-agent-tools`** を使用」と明記。19 は Agent／PE／MCP の 3 サブネット構成＋Key Vault（PE 付き）を含む<br>・Learn 側は 19 を旧名 `19-hybrid-private-resources-agent-setup` で参照（リポジトリ上の実名は `19-private-network-agent-tools`）<br>・capability host：アカウント作成時に `networkInjections.scenario='agent'` を指定すると**アカウント capability host（`<account>@aml_aiagentservice`）が暗黙作成**。プロジェクト capability host は別途作成（Cosmos DB／Storage／AI Search の 3 接続が必須）。新 API（`2026-07-15-preview`）では「capability settings」でアカウント既定値＋プロジェクト上書きとして宣言する方式も提供<br>・**作成後に変更不可**：ネットワーク注入（後付け・変更・別サブネットへの付け替え不可）、委任サブネットのサイズ、capability host（更新不可・削除→再作成）、capability settings（更新不可・プロジェクト再作成）、BYO VNet→Managed VNet への移行不可 |
| 根拠 URL | [L-VNET]、[L-NETOPT]（Important：ネットワーク注入は作成時のみ）、[GH-15] README（Limitations 4、capability host 暗黙作成、作成所要 30〜35 分）、[GH-19] README、[L-CAPHOST]（One capability host per scope／You can't update）、[L-CAPSET]、[L-PL]（Changing or updating outbound networking） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・IaC のベースは **15 ではなく 19** を参照（Snowflake MCP を VNet 経由で呼ぶため）。ただし 19 は単一 VNet 前提の作り。本構成（ハブ＆スポーク、PE を別 VNet に置く可能性）へは改変が必要<br>・**ネットワーク注入付きアカウントの capability host 作成に約 30〜35 分**。日次作成削除層に Foundry アカウントを置くと毎回この待ちが発生<br>・プロジェクトレベル capability host が無いと外部ツール呼び出しが `name or host unknown` で失敗（[L-PL]）<br>・テンプレート 15/19 は ACR を **Premium** で作成する（`enableContainerRegistry` 既定 true）。D-04（Basic）と不整合 → パラメータで無効化するかコードデプロイに切替 |
| 【要確認】の有無 | ・capability settings（`2026-07-15-preview`）と旧 capability host フロー（テンプレート 15/19 が使用）のどちらを採用するか。preview API への依存可否は設計判断事項（ADR 候補）<br>・テンプレート 19 がハブ＆スポーク（PE が別 VNet、UDR 付きサブネット）でそのまま動くか。`existing*SubnetResourceId` で既存サブネット参照は可能（README 記載）だが、検証例は無い |

補足（必要なリソースプロバイダー登録，[L-VNET]）：`Microsoft.KeyVault`、`Microsoft.CognitiveServices`、`Microsoft.Storage`、`Microsoft.MachineLearningServices`、`Microsoft.Search`、`Microsoft.Network`、`Microsoft.App`、`Microsoft.ContainerService`。`Microsoft.App`／`Microsoft.ContainerService` 未登録だとアカウントが Failed 状態で残り、クリーンアップが必要（[GH-15]）。プリフライトツール（`deployment-tools/preflight`）あり。

権限（[L-VNET] Permissions）：capability settings 経由ならデプロイ実行者に Storage Blob Data Contributor（Storage）と Cosmos DB Operator（Cosmos）。実行時はプロジェクト MI に各データプレーンロール。アカウント作成者は委任サブネットに `Microsoft.Network/virtualNetworks/subnets/join/action`（無いと `LinkedAuthorizationFailed`）。

## V-03 エージェント用サブネット・PE 用サブネットの要件

| 項目 | 内容 |
|---|---|
| ID | V-03 |
| 調査項目 | 最小サイズ、委任先、使用可能アドレス、NSG・UDR 制約、同一リージョン／サブスクリプション、PE サブネット要件 |
| 結論 | ・**最小 /27、本番相当は /24 以上推奨**。割り当て後のサイズ変更不可。/27 でも計画上 7,500 セッション（学習用途には十分）<br>・**委任先 `Microsoft.App/environments`**（専用。他リソースと共有不可）。1 Foundry アカウント＝1 委任サブネット（アカウント間共有不可）<br>・サブネット名 63 バイト以内<br>・アドレス：RFC1918（10/8、172.16/12、192.168/16）。**予約範囲 `172.30.0.0/16`、`172.31.0.0/16`、`169.254.0.0/16`、`192.0.2.0/24`、`100.100.0.0/17` 等と、自 VNet・ピアリング先 VNet（ハブ含む）が重複不可**。Japan East は「Private VNet＝Yes（Class A 10/8 対応）」<br>・hosted agent 固有：**PE を `192.168.0.0/24` に置かない**（sandbox 内部網と重複し `EHOSTUNREACH`）<br>・カスタム DNS サーバーを 10/8 に置くと到達不可の可能性<br>・**Foundry アカウントと VNet は同一リージョン・同一サブスクリプション必須**（RG は別可）。BYO の Cosmos／Storage／Search は別リージョン可<br>・NSG：適用可（必要な外向き許可が前提）。UDR：**必須ではないが適用可**。Firewall へ向ける場合はピアリング経路（PE 宛て）を上書きしないこと、`0.0.0.0/0` を Firewall へ向けるなら必須 FQDN／サービスタグを許可すること<br>・PE サブネット：委任不要。PE ネットワークポリシーは PE サブネット側の設定で、エージェント注入に影響しない |
| 根拠 URL | [L-VNET]（Limitations、FAQ：route table／peered VNet／RG）、[L-NETOPT]（Plan your subnet size）、[L-DEEP]（Subnet size and concurrent sessions、VNet peering and IP overlap、Quick reference）、[L-REGION]（Supported regions の Private VNet 列）、[GH-15] README（Agent subnet with UDR, NSG, or restricted egress） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・§4.1 案（hub 10.0.0.0/22、spoke-foundry 10.1.0.0/22、spoke-snowflake 10.2.0.0/24、snet-agent /24）は**全制約に適合**。予約範囲・192.168.0.0/24 とも非重複<br>・PE が spoke-foundry 以外（例：Snowflake PE は spoke-snowflake）にある場合、**Private DNS ゾーンを snet-agent の VNet（spoke-foundry）にリンク必須**（データプロキシ／sandbox は委任サブネットの VNet の DNS 設定で名前解決）。D-10（全 VNet リンク）で充足<br>・spoke-foundry と spoke-snowflake は直接ピアリングしない前提のため、snet-agent に **UDR（10.2.0.0/24 → Firewall）** が必要。ハブ・PE 宛てのピアリング経路は上書きしない設計とする |
| 【要確認】の有無 | ・**10.0.0.0/8 の扱いに公式記載の揺れあり**：Limitations は「全対応リージョンで 10/8 可」だが、トラブルシュートに「`Provided subnet must be ... in the range of 172 or 192`」エラー時は 172.16/12 か 192.168/16 へ変更せよとの記載あり。Japan East は表で Yes のため 10.x を採用可と判断するが、デプロイ時エラーの可能性を残課題として記録<br>・CGNAT（100.64/10）：[L-VNET] は可、[L-DEEP] は不可と記載が矛盾（本構成では不使用のため影響なし） |

## V-12 エージェントの外向き通信の出口

| 項目 | 内容 |
|---|---|
| ID | V-12 |
| 調査項目 | hosted agent／MCP ツールの外向き通信の出口、UDR で Firewall へ強制トンネル可否、PE 経由 MCP サーバーへの到達可否 |
| 結論 | ・**hosted agent 自身の外向き通信**（コンテナー内コードからの直接 HTTPS。MAF の MCP クライアントを含む）＝**委任サブネット（snet-agent）から直接**出る（Micro VM が委任サブネットに接続）<br>・**ツール呼び出し**（Foundry の MCP ツール／toolbox／OpenAPI 等）＝**プロジェクト専用のデータプロキシ経由**。データプロキシも委任サブネットの IP を消費し、委任サブネットから出る<br>・いずれも委任サブネットのルートテーブル・NSG・Firewall の影響を受ける（トラブルシュート手順が agent subnet の route table／NSG／firewall 確認を指示）。**UDR で Firewall へ強制トンネル可**（`0.0.0.0/0` 時は必須宛先の許可が条件）<br>・**PE 経由の MCP サーバーへ到達可**（ネットワーク分離時のツール対応表で「MCP Tool (Private MCP)：Supported／Through your VNet subnet」）。名前解決は委任サブネットの VNet の DNS 設定に従い、公開 DNS レコード不要<br>・プラットフォームの egress プロキシが HTTPS を検査し独自 CA 証明書を提示する場合あり。sandbox には CA バンドルが環境変数（`SSL_CERT_FILE`、`REQUESTS_CA_BUNDLE` 等）で注入される。egress ポリシー適用時は **TCP 80/443 以外不可**<br>・Agent 365 テレメトリは新規 hosted agent セッションでは Microsoft 管理の egress を使用（VNet 不経由）。`a365LoggingEnabled=false` でオプトアウト可 |
| 根拠 URL | [L-DEEP]（Hosted agent path の表：Agent's own outbound traffic＝Direct, through the delegated subnet／Tool server calls＝Through the single-tenant data proxy、Egress to customer resources）、[L-PL]（Agent tools with network isolation、Firewall allowlisting）、[L-TOOLBOX]、[L-TS-NET]（Layer 2/4）、[L-GUARD]（Certificate handling、Limitations）、[L-PCA]（Connection path 表）、[L-A365]、[GH-15] README（UDR / Azure Firewall） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・§4.2 の「snet-agent → UDR → ハブ Firewall → spoke-snowflake の PE → Snowflake」は**公式記載と整合**。MCP を MAF コードから直接呼ぶ方式、Foundry の MCP ツール（データプロキシ）方式のどちらでも同経路<br>・**Firewall 許可リスト（snet-agent 発）**：`control-japaneast.identity.azure.net`、`japaneast.login.microsoft.com`、`login.microsoftonline.com`（または `AzureActiveDirectory` タグ）、ACA の Managed Identity 用 FQDN、コードデプロイ時は `mcr.microsoft.com`・`*.login.microsoft.com`、App Insights 利用時は `*.in.applicationinsights.azure.com` 等。§4.2 の「Teams サインイン用 `*.azureml.ms`」は今回の出典では確認できず（評価機能用に `*.dataproxy.{region}.api.azureml.ms` の記載はあり）<br>・Firewall で TLS インスペクションを行わない（公式注意事項。Firewall Basic はそもそも非対応【推測】）<br>・Snowflake は公開 CA 証明書のため Private CA 信頼設定は不要【推測】。MAF コードで `verify=certifi.where()` 等の CA 固定をしない実装規約が必要<br>・Key Vault の `secretRef`（egress ヘッダー注入）は**Key Vault パブリック端点が必須で PE 非対応**。Snowflake 認証情報はコード側で MI＋Key Vault（PE）から取得する方式とする |
| 【要確認】の有無 | ・hosted agent の Micro VM 発トラフィックに UDR が確実に適用されることの明示的な一文は無い（トラブルシュート手順・テンプレート README からの推論）【推測】→ 構築後に診断エージェント（foundry-samples の diagnostic-agent）で実測確認を推奨<br>・`0.0.0.0/0` を Firewall に向けない（Snowflake 宛てのみ UDR）場合、後述の「既定の送信アクセス廃止」によりプラットフォーム必須通信の出口が無くなる可能性 |

### 関連：既定の送信アクセス（Default outbound access）の変更

- **2026-03-31 以降にリリースされた API バージョンで作成する新規 VNet のサブネットは `defaultOutboundAccess=false`（プライベートサブネット）が既定**（[L-DOA]）。
- [GH-15] README：プライベートサブネットでは明示的な出口（NAT Gateway または UDR→Firewall）と必須宛先の許可が無いと**プロビジョニング失敗**。
- 設計への影響【推測】：新しい API で Bicep を書くと snet-agent／snet-jumpbox は既定でインターネットへ出られない。**snet-agent は `0.0.0.0/0 → Firewall` の UDR を前提**とするのが素直。その場合 Firewall が Foundry のプロビジョニング・実行の前提条件となり、日次層の起動順序は「Firewall → Foundry」となる。

## 補足：ソフトデリート・パージ、削除順序、日次作成削除の注意

| 項目 | 内容 | 出典 |
|---|---|---|
| ソフトデリート | Foundry（Cognitive Services）アカウントは削除後 **48 時間ソフトデリート**。期間中は同名で再作成不可（パージで解消）。復旧は 48 時間以内・未パージが条件。**プロジェクトはソフトデリート非対応** | [L-PURGE]、https://learn.microsoft.com/azure/foundry/how-to/high-availability-resiliency |
| パージ権限 | `Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts/delete`。Contributor で行う場合は**サブスクリプションスコープ**の割り当てが必要 | [L-PURGE] |
| パージ方法 | `az resource delete --ids /subscriptions/<sub>/providers/Microsoft.CognitiveServices/locations/<loc>/resourceGroups/<rg>/deletedAccounts/<name>` | [L-PURGE] |
| 削除順序 | プロジェクト capability host → アカウント capability host → アカウント削除 → **パージ** → サービス関連付けリンク（SAL：`legionservicelink`）の解放確認 → VNet／サブネット削除（**VNet は最後**） | [L-VNET] Delete network injection、[GH-15] Account Deletion Prerequisites |
| 解放待ち | パージ後、capability host と関連リソースの解除に**最大約 20 分**。SAL 削除は非同期 | [GH-15]、[L-VNET] Agent subnet remains in use after purge |
| 未パージ時の症状 | 同じサブネットで再作成すると `DelegatedSubnetInUse`。サブネット削除は `InUseSubnetCannotBeDeleted` | [L-VNET] Troubleshooting |
| ロック | サブネット（継承含む）に `CanNotDelete` ロックがあると SAL 削除が阻害される | [L-VNET] |
| 作成時間 | ネットワーク注入アカウントの capability host 作成は**約 30〜35 分**（ハングではない） | [GH-15] |
| 自動化ツール | `deployment-tools/cleanup`（project caphost → account caphost → purge → SAL 待ちを自動化）、`deleteCapHost.sh`、`createCapHost.sh` | [GH-15] |
| 復旧の副作用 | アカウント復旧では PE とロール割り当ては復元されない | https://learn.microsoft.com/azure/foundry/how-to/agent-service-operator-disaster-recovery |
| モデルデプロイ | プログラム的削除ではクォータがパージまで 48 時間解放されない。デプロイを先に削除してからアカウント削除 | https://learn.microsoft.com/azure/foundry/openai/how-to/quota |

日次作成削除の所要時間【推測】：作成 30〜35 分＋削除・パージ・SAL 解放 最大 20 分 ≒ **1 日あたり約 1 時間の待ち**。月 30 時間の学習時間（R-N04 仮定）に対して無視できない。

---

## CLAUDE.md の叩き台（§3〜§5）を覆す・修正すべき点

| No | 対象 | 変更案 | 理由（事実／推測） |
|---|---|---|---|
| 1 | §5 層構成（Foundry を日次作成削除層） | **Foundry アカウント・プロジェクト・capability host を常設層へ移す案を ADR で比較**。日次層はモデルデプロイ（必要なら）、hosted agent セッション、AI Search、Firewall、PE などの時間課金リソースに限定 | 事実：capability host 作成 30〜35 分、削除後パージ＋SAL 解放最大 20 分、48 時間同名不可、未パージで `DelegatedSubnetInUse`。【推測】Foundry アカウント・capability host 自体には固定費が無く、課金は従量（トークン、hosted agent セッション）。固定費の有無は V-13 担当で価格裏取りが必要 |
| 2 | §5（AI Search を日次層） | AI Search を日次削除するなら、**同名・同設定で再作成した場合にプロジェクト capability host（vectorStoreConnections）が継続利用できるか**を検証項目に追加。不可なら capability host（＝プロジェクト）の再作成が必要 | 事実：capability host は更新不可・削除→再作成のみ。Standard 構成は Cosmos／Storage／Search の 3 接続が必須。継続利用可否は【要確認】 |
| 3 | D-04（ACR Basic） | **ソースコードデプロイ（zip、`python_3_13`）を第一候補とし ACR を作らない**。コンテナーイメージが必要な場合のみ ACR Basic（パブリック到達、リスク明記）か Premium（PE、費用増）を選択 | 事実：コードデプロイは自前 ACR 不要。ACR PE は Premium 限定。2026-06-25 以降作成のプロジェクトはプライベート ACR 対応だが Premium 前提。公式テンプレート 15/19 も ACR を Premium で作成 |
| 4 | §5 常設層の ACR | No.3 採用時は常設層から ACR を削除 | 同上 |
| 5 | V-02 参照テンプレート | IaC 参照元を **`19-private-network-agent-tools`** に変更（15 は VNet 内ツール非対応） | 事実：[GH-15] README Limitations 4 |
| 6 | §4.1 snet-agent | /24 を維持（/27 でも可だがサイズ変更不可のため余裕を持つ）。名前は 63 バイト以内。**10.x 帯で `Provided subnet must be ... 172 or 192` エラーが出た場合の代替アドレス案（例：172.16.0.0/22 の spoke-foundry）を ADR に予備案として記載** | 事実：公式記載の揺れ（V-03 要確認）。Japan East は表上 10/8 対応 |
| 7 | §4.2 通信経路・UDR | snet-agent の UDR は **`0.0.0.0/0 → Firewall`（強制トンネル）** を基本とし、Firewall に Entra ID・Managed Identity・MCR・App Insights・Snowflake PE 宛てを許可。ハブ・spoke-foundry 内 PE 宛てのピアリング経路は上書きしない | 事実：新規 VNet は既定でプライベートサブネット（2026-03-31 以降の API）。プライベートサブネットでは明示的出口が無いとプロビジョニング失敗。【推測】Snowflake 宛てのみの UDR では Entra 等への出口が無くなる |
| 8 | §4.2 許可 FQDN 例 | 「Teams サインイン用 `*.azureml.ms`」を削除または【要確認】へ格下げ。代わりに公式記載の `control-japaneast.identity.azure.net`、`japaneast.login.microsoft.com`、`login.microsoftonline.com`／`AzureActiveDirectory` タグ、`mcr.microsoft.com` を記載 | 事実：[L-VNET] Agent subnet egress firewall allow list、[L-CODE]、[L-PL] Firewall allowlisting。`*.azureml.ms` は評価機能用途の記載のみ確認 |
| 9 | 層の起動順序（§5・R-N03） | 日次層の起動順序を「Firewall → （Foundry を日次化する場合）Foundry アカウント／capability host → hosted agent」と明記。Firewall 停止中は hosted agent が動作しない前提を文書化 | No.7 の帰結【推測】 |
| 10 | Agent 365 テレメトリ | Foundry アカウントに `a365LoggingEnabled=false` を設定（Agent 365 ライセンス無しのため不要な外向き通信と Firewall ログの抑止） | 事実：[L-A365]、[L-PL] Impact of blocking optional endpoints。【推測】個人テナントは Agent 365 未契約 |
| 11 | 運用手段（D-07 補強） | 閉域化後の azd／SDK デプロイは**踏み台 VM（VNet 内）から実行**することを手順の前提に明記 | 事実：[L-VNET] azd 編「Run azd up from inside the VNet」 |
| 12 | MAF 実装規約（D-11 補強） | TLS 検証は有効のまま、CA を固定しない（`SSL_CERT_FILE`／`REQUESTS_CA_BUNDLE` を尊重）。Snowflake 認証情報は MI＋Key Vault（PE）からコードで取得し、egress `secretRef` は使わない | 事実：[L-GUARD] Certificate handling、`secretRef` は Key Vault パブリック端点必須（https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-secret-references ） |
| 13 | ツール選択の注意 | Foundry の「Workflow Agents」（宣言型）は使わず、MAF ワークフローを hosted agent として動かす方針（D-03）を維持する旨を明記 | 事実：Workflow Agents は VNet 注入の外向き通信が未対応（[L-PL]） |

覆らなかった前提（確認済み）：D-02（Standard＋BYO VNet）、D-03（hosted agent、ネットワーク注入はアカウント作成時）、R-N08（Japan East で全機能提供）、§4.1 のアドレス帯（予約範囲と非重複）、D-10（Private DNS ゾーンを全 VNet にリンク。特に snet-agent の VNet へのリンクが必須）。

---

## セルフチェック

| 観点 | 結果 |
|---|---|
| 各 V- に根拠 URL と確認日を付記 | 済（V-01／V-02／V-03／V-12＋削除・パージ） |
| 事実と推測の区別 | 推測は【推測】、未確定は【要確認】で明示 |
| 公式記載の矛盾の扱い | 10/8 可否、CGNAT 可否、hosted agent の preview 表記残存を【要確認】として記録 |
| 秘密情報 | 実値なし（`<sub>` 等のプレースホルダーのみ） |
| 未調査（他担当範囲） | 価格（V-13）、Cosmos サーバーレス可否（V-04）、M365 公開（V-05）、Firewall Basic 仕様（V-08）、Snowflake MCP（V-06） |
