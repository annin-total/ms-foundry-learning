# F. Foundry 閉域の最小構成 裏取り調査（F-1〜F-5）

- 調査日：2026-12-20
- 目的：「必須＝Foundry 本体の閉域（PNA 無効＋PE＋エージェントの VNet 注入）」だけを満たす最小構成を特定し、任意項目（外向き制御、管理アクセス、BYO リソース）を比較できる材料をそろえる
- 前提資料：A_foundry.md、E_network_price.md（重複は参照のみ）
- 一次情報：Microsoft Learn、GitHub `microsoft-foundry/foundry-samples`（main を `gh api` で確認）、Azure Retail Prices API（JPY、`/private/tmp/claude-501/s/158306568466/scratchpad/prices2/*.json`）
- 表記：事実＝出典記載。【推測】＝出典からの推論。【要確認】＝裏取りできない点。PNA＝Public Network Access

## 主要出典（略称）

| 略称 | URL |
|---|---|
| [L-NETOPT] | https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options |
| [L-ENV] | https://learn.microsoft.com/azure/foundry/agents/environment-setup |
| [L-STD] | https://learn.microsoft.com/azure/foundry/agents/concepts/standard-agent-setup |
| [L-CAPHOST] | https://learn.microsoft.com/azure/foundry/agents/concepts/capability-hosts |
| [L-LIMIT] | https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions （Where Agent Service stores your data） |
| [L-VNET] | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| [L-DEEP] | https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive |
| [L-HOSTED] | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents |
| [L-YAML] | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference （network） |
| [L-PL] | https://learn.microsoft.com/azure/foundry/how-to/configure-private-link |
| [L-PUBVNET] | https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot-virtual-network |
| [L-DOA] | https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access |
| [L-VPNSKU] | https://learn.microsoft.com/azure/vpn-gateway/about-gateway-skus |
| [L-VPNP2S] | https://learn.microsoft.com/azure/vpn-gateway/point-to-site-about |
| [L-VPNPS] | https://learn.microsoft.com/azure/vpn-gateway/vpn-gateway-howto-point-to-site-rm-ps （作成所要時間） |
| [L-VPNDNS] | https://learn.microsoft.com/troubleshoot/azure/vpn-gateway/vpn-gateway-troubleshoot-vpn-point-to-site-connection-problems （P2S から Private DNS を解決できない） |
| [GH-10] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/10-private-network-basic |
| [GH-11] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| [GH-15] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/15-private-network-standard-agent-setup |
| [GH-18] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/18-managed-virtual-network |
| [GH-19] | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/19-private-network-agent-tools |

---

## 結論サマリー

| No | 結論 | 区分 |
|---|---|---|
| 1 | **VNet 注入に Standard 構成（BYO Cosmos／Storage／AI Search）は不要**。Basic 構成（Microsoft 管理ストレージ）＋BYO VNet 注入が公式にサポートされ、公式テンプレート `11-private-network-basic-vnet` がある | 事実 |
| 2 | **AI Search だけを省く Standard 構成は不可**（Standard は 3 リソースすべて必須）。AI Search を使わないなら **Basic 構成を選ぶ**のが唯一の公式ルート | 事実 |
| 3 | Basic＋VNet 注入の最小リソース＝VNet（エージェント用サブネット＋PE 用サブネット）、Foundry アカウント（PNA 無効・ネットワーク注入）、PE 1 個、Private DNS ゾーン 3 個、プロジェクト、モデルデプロイ。ACR はソースコードデプロイで不要 | 事実（[GH-11]） |
| 4 | エージェント用サブネットには **インターネット宛ての外向き（Entra ID 等）が必須**。「外向きゼロ」は不可。ただし外向き手段は Firewall でなくてもよく、**既定の送信アクセス（無料）／NAT Gateway／Firewall** から選べる | 事実＋【推測】 |
| 5 | ハブ＆スポークは不要。テンプレート 11 は **単一 VNet・2 サブネット**。Bastion Developer＋踏み台 VM も同一 VNet に置けば成立 | 事実＋設計判断 |
| 6 | 閉域 Foundry の操作は **Bastion Developer（無料）＋踏み台 VM が最も安く単純**。P2S VPN は DNS 解決に追加の仕組み（DNS Private Resolver 等）が要り、学習用途には不向き | 事実＋【推測】 |

---

## F-1 ネットワーク注入と Standard／Basic 構成、BYO リソースの要否

| 項目 | 内容 |
|---|---|
| ID | F-1 |
| 調査項目 | VNet 注入で Standard が必須か／Basic＋VNet 注入は可能か／AI Search・Cosmos・Storage を省略できるか |
| 結論 | ①**Standard は必須ではない**。[L-NETOPT]「With BYO virtual network, you choose how agent data resources are provided: Platform-managed data resources / Bring-your-own data resources」。[L-ENV]「a bring-your-own (BYO) virtual network requirement alone doesn't require standard setup. Basic setup with a virtual network works when Microsoft-managed storage is acceptable」<br>②公式テンプレート **`11-private-network-basic-vnet`**：VNet 注入（`networkInjections.scenario='agent'`）、PNA 無効、PE は Foundry アカウントのみ、BYO リソースなし、capability host はプラットフォーム管理（明示作成はオプトイン、既定 `createProjectCapabilityHost=false`）<br>③**Standard で AI Search だけ省略は不可**。[L-VNET] トラブルシュート「A secured standard setup requires an Azure Cosmos DB account, an Azure Storage account, and a Foundry IQ service」。Standard の 3 接続は一体<br>④Basic なら Cosmos・Storage・AI Search の **3 つとも不要**（エージェントのデータは Microsoft 管理ストレージ。会話は 60 日で自動削除）<br>⑤注意：**Azure ポータルの作成フローは VNet 注入時に BYO 3 リソースを要求**（[L-VNET]「If you're using virtual network injection, you must bring your own Storage, Foundry IQ, and Azure Cosmos DB」）。Basic＋VNet 注入は **Bicep（テンプレート 11）または azd** で作る |
| 根拠 URL | [L-NETOPT]（Networking options by scenario 表、BYO VNet requirements）、[L-ENV]（Compare setup options、Common private networking templates）、[GH-11] README、[L-VNET]（Portal 手順・Troubleshooting）、[L-LIMIT]（Basic/Standard のデータ保存先、保持 60 日）、[L-CAPHOST]（Default behavior） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・D-02（Standard＋BYO 3 リソース）は**必須ではなくなる**。Basic＋VNet 注入なら Cosmos DB・AI Search・（エージェント用）Storage とその PE・Private DNS ゾーン（4 個）・RBAC 設定がまるごと不要<br>・IaC のベースは **テンプレート 11**（19 は Standard 前提）<br>・R-F02 ①の用語集検索を AI Search 以外（例：用語集をコンテナー同梱、Snowflake のテーブル化）で行うなら、AI Search は構成から外せる<br>・テンプレート 11 は `enableContainerRegistry` 既定 **true（Premium ACR）** → **false に変更**（ソースコードデプロイ前提） |
| 【要確認】 | ・Basic＋VNet 注入で **Foundry の MCP ツール（データプロキシ経由）**が VNet から出るか。[L-DEEP] は「capability host flow では project capability host 作成後にデータプロキシ経由になる」と記載。Basic はプラットフォーム管理の capability host を使うため対象と【推測】。MAF コードから MCP を直接呼ぶ方式（エージェント自身の外向き＝委任サブネットから直接）ならこの論点は回避可<br>・[GH-15] README は「15 は VNet 内ツール非対応、19 を使え」とするが、11 には同種の記載なし。11 で Private MCP が動くかは実機確認が必要 |

補足（Standard と Basic の比較）

| 観点 | Basic＋VNet 注入（テンプレート 11） | Standard＋VNet 注入（テンプレート 15／19） |
|---|---|---|
| 追加リソース | なし | Cosmos DB（≥3000 RU/s 枠、サーバーレス可）、Storage、AI Search（Basic で 21.16 円/h）＋各 PE・DNS ゾーン |
| データ保存先 | Microsoft 管理（会話 60 日保持） | 自前の Cosmos／Storage／AI Search |
| 作成フロー | Bicep／azd のみ（ポータルは BYO 必須） | ポータル／Bicep／azd |
| RBAC 設定 | 最小（BYO 向けの割り当てなし） | プロジェクト MI に 3 リソース分のデータプレーンロール |
| 学習価値 | Foundry 本体の閉域・VNet 注入は同じく体験可能 | BYO の閉域化・capability host 接続まで体験できる |
| 失敗ポイント | 少ない | RU 不足、ロール不足、DNS リンク漏れで capability host 作成失敗（[L-VNET] Troubleshooting） |

---

## F-2 hosted agent と capability host・BYO リソース、ネットワーク注入なしの可否

| 項目 | 内容 |
|---|---|
| ID | F-2 |
| 調査項目 | hosted agent の状態保存先、最小リソース、VNet 注入なしで動くか、PNA 無効と両立するか |
| 結論 | ①hosted agent の状態は 3 層：**セッション（`$HOME`・`/files`）＝プラットフォーム管理のセッションストレージ**、**会話（Responses プロトコル）＝Foundry に保存**、**永続状態ストア**（Standard なら Cosmos の `state-storage-v1`）。Standard では会話が自前 Cosmos の `run-state-v1` に入り、Basic では Microsoft 管理<br>②**hosted agent だけを使う最小構成＝Foundry アカウント＋プロジェクト＋モデルデプロイ**（ソースコードデプロイなら ACR も不要）。[L-NETOPT] も「many hosted-agent scenarios」は platform-managed で足りると明記<br>③**VNet 注入なしでも hosted agent は動く**（公式クイックスタートは Public＋Microsoft 管理ストレージ）<br>④VNet 注入なし＋PNA 無効の組み合わせは 2 通り：<br>　(a) **Public egress＋PE（テンプレート 10）**：[L-NETOPT] は「PE で呼び出し元を絞り、エージェントの外向きは公開のまま」の構成として掲載。ただし hosted agent が PNA 無効のアカウントのモデルへ届く経路の明示記載はなし【要確認】<br>　(b) **Microsoft 管理 VNet（テンプレート 18／azd で `agentSubnet` を省略し `isolationMode` 指定）**：hosted agent は Microsoft 管理 VNet で動き、**自アカウント向けの outbound PE ルール（self-PE）が無いと `500(403: Public access is disabled)`**。テンプレート 18 は Standard（BYO 3 リソース）前提、post-deploy スクリプト必須、「Allow Only Approved Outbound」で FQDN ルールを作ると**マネージド Firewall が自動作成され課金** |
| 根拠 URL | [L-HOSTED]（Sessions, conversations, and the state store）、[L-STD]（Cosmos DB コンテナー一覧）、[L-LIMIT]、[L-NETOPT]、[L-YAML]（`agentSubnet`／`isolationMode`）、[L-VNET]（azd：omit agentSubnet to use Microsoft-managed egress）、[GH-10] README、[GH-18] README（Post-Deployment Steps、Limitations） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・ユーザー必須要件（PE＋VNet 注入）を満たす最小は **Basic＋BYO VNet 注入（テンプレート 11）**。Microsoft 管理 VNet（18）は Standard 前提・プレビュー扱いの記載あり・追加手順が多く、学習の単純化には不向き<br>・テンプレート 10（注入なし）は「エージェント外向きが公開」のため必須要件を満たさない。比較用の参考構成（F-5） |
| 【要確認】 | ・テンプレート 10 構成で hosted agent → モデル呼び出しが成立するか（公式記載なし）<br>・azd の `isolationMode`（Microsoft 管理 egress）が Basic 構成で使えるか（[L-YAML] に制約記載なし、[GH-18] は Standard 前提） |

---

## F-3 エージェント用サブネットの外向き通信

| 項目 | 内容 |
|---|---|
| ID | F-3 |
| 調査項目 | (a) Firewall、(b) NAT Gateway、(c) 外向きなし の可否、NAT Gateway 単価、既定の送信アクセス変更の正確な内容 |
| 結論 | ①**外向きゼロは不可**。エージェント用サブネットは Entra ID 等のインターネット宛て通信が必須：「`*.identity.azure.net`、`login.microsoftonline.com`、`*.login.microsoftonline.com`、`*.login.microsoft.com` or AAD service tag — Required for the Azure Container App delegation for Agent service」（[L-PL]）。ソースコードデプロイ時は `mcr.microsoft.com` 等も必要（A_foundry.md V-12）。Snowflake を PE だけで使っても Entra 宛ては残る<br>②[GH-15] README：委任サブネットが**プライベートサブネット（既定の送信アクセスなし）なら、NAT Gateway か UDR→Firewall の明示的な出口が無いとプロビジョニング失敗**。逆に言えば**プライベートサブネットでなければ既定の送信アクセスで足りる**【推測：README の文意から】<br>③**既定の送信アクセス変更の正確な内容**（[L-DOA]）：「For the API version released after March 31, 2026, subnets in new virtual networks have `defaultOutboundAccess` set to false by default」。**既存 VNet は変更なし**。**それ以前の API バージョンでのデプロイは従来どおり（既定で送信可）**。**Azure ポータルは既にプライベートサブネットが既定**。UDR の next hop=Internet はプライベートサブネットでは機能しない<br>④テンプレート 11 の VNet・サブネットは **API `2024-05-01`** で作成（`defaultOutboundAccess` 指定なし）→ **既定の送信アクセスあり**で動く前提の作り（コード確認）<br>⑤選択肢比較は下表 |
| 根拠 URL | [L-PL]（Limitations and considerations：Firewall allowlist 表）、[L-VNET]（Agent subnet egress firewall allow list）、[GH-15] README「Agent subnet with UDR, NSG, or restricted egress」、[L-DOA]、[GH-11] `modules-network-secured/vnet.bicep`・`subnet.bicep`（`@2024-05-01`）、Retail Prices API |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・R-N02（Foundry→Snowflake を Firewall 経由）は**閉域の必須条件ではない**。Firewall は「外向きを FQDN で絞る」学習をしたい場合の任意項目<br>・最小構成は「既定の送信アクセス」で成立する見込み。ただし**新しい API バージョンで Bicep を書く場合は `defaultOutboundAccess: true` を明示**するか、NAT Gateway を付ける必要あり【推測：プロパティで明示可能。[L-DOA] の「private subnet を設定する」手順の逆】<br>・Snowflake 側でネットワークポリシー（許可 IP）を使うなら、**固定の送信元 IP が得られる NAT Gateway が有利**（既定の送信アクセスの IP は「Microsoft 所有で予告なく変わる」[L-DOA]） |
| 【要確認】 | ・委任サブネット（`Microsoft.App/environments`）上のマイクロ VM・データプロキシが「既定の送信アクセス」を実際に使えるか（[L-DOA] は VM 前提の記述）。テンプレート 11 が旧 API で作る以上動くと【推測】。構築後に診断で確認<br>・`defaultOutboundAccess` は将来廃止方向（Retirement）。単発学習なら影響は小さいと【推測】 |

### 外向き手段の比較（エージェント用サブネット）

| 選択肢 | 技術的に成立 | 月額目安（学習 30h、API 換算・JPY） | 常設時（730h） | 外向き制御 | 固定送信元 IP | 難易度 | 推奨度 |
|---|---|---|---|---|---|---|---|
| (c) 外向きなし | **不可**（Entra ID 等が必須） | — | — | — | — | — | ✕ |
| (c') 既定の送信アクセス（サブネットを非プライベートに） | 可（テンプレート 11 と同じ） | 0 | 0 | なし（NSG で宛先を絞ることは可） | なし（変動） | 最も簡単 | ◎（最小構成） |
| (b) NAT Gateway（Standard）＋Standard PIP | 可（[GH-15] が明示） | 7.1593×30＋0.7955×30 ≒ **約 239**＋データ 7.1593 円/GB | 約 5,808（NAT 5,226＋PIP 581） | なし（L4 のみ。NSG と併用） | **あり** | 簡単（サブネットに関連付けるだけ） | ○（Snowflake を IP 許可で守るなら） |
| (a) Azure Firewall Basic＋PIP×2（UDR 0.0.0.0/0） | 可（必須 FQDN の許可が前提） | 62.8425×30＋0.7955×2×30 ≒ **約 1,933**＋データ 10.3412 円/GB | 約 47,000 | **FQDN（HTTP/S）・IP で許可制** | あり | 高い（管理用サブネット、UDR、許可リスト、停止時の IP 変動） | △（外向き制御を学ぶ場合のみ） |
| (d) Microsoft 管理 VNet（テンプレート 18） | 可（Standard 前提） | 承認制モードはマネージド Firewall 課金【要確認：単価】 | 同左 | あり（ルール方式） | — | 中〜高（post-deploy 必須） | △ |

価格の出典：NAT Gateway `serviceName eq 'NAT Gateway'`（armRegionName=Global、Standard Gateway 7.1593 円/h、Standard Data Processed 7.1593 円/GB）／Public IP Standard Static 0.7955 円/h（japaneast）／Firewall Basic は E_network_price.md。JSON：`/private/tmp/claude-501/s/158306568466/scratchpad/prices2/natg.json`、`pip.json`。

---

## F-4 閉域 Foundry を操作する手段

| 項目 | 内容 |
|---|---|
| ID | F-4 |
| 調査項目 | (a) Bastion Developer＋踏み台、(b) P2S VPN、(c) PNA「選択したネットワーク」＋PE 併用、ポータル（ai.azure.com）をプライベート構成で使う条件 |
| 結論 | ①公式が挙げる手段は **VPN Gateway（P2S/S2S）、ExpressRoute、Azure Bastion＋踏み台 VM** の 3 つ（[L-PL]「Choose a secure connection method」、[L-VNET]「Access your secured agents」）<br>②**PNA 無効後は azd／SDK のデータプレーン操作を VNet 内から実行**する必要あり（ARM は届くがデータプレーンは 403／接続拒否。[L-VNET] azd 編）<br>③**ポータル利用条件**：エンドポイントを PE の IP に名前解決でき到達できるクライアントのブラウザーから使う（エージェントのプレイグラウンドは可）。ただし **Preview Web アプリは PNA 無効時に 403（仕様）**、**ポータルからの M365 公開も 403** → REST API を VNet 内クライアントから実行（[L-PL] Troubleshooting、[L-PUBVNET]、troubleshoot-publish-copilot）<br>④(c) PNA「Enabled from selected IP addresses」は公式の設定値として存在（[L-PL]）。ただし **パブリックエンドポイントを自分の IP に開く構成であり閉域ではない**。[L-NETOPT] は「egress を VNet に閉じる場合、inbound も PE 経由」と整理しており、VNet 注入との併用可否は明示なし【要確認】。Microsoft Q&A（非公式）に「選択したネットワーク時、新ポータルの Agents 画面が 403」の報告あり → ポータル利用の観点でも確実ではない |
| 根拠 URL | [L-PL]、[L-VNET]、[L-PUBVNET]、https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-publish-copilot 、Q&A（参考・非公式）https://learn.microsoft.com/answers/a/12669406 、[L-VPNSKU]、[L-VPNP2S]、[L-VPNPS]、[L-VPNDNS]、https://learn.microsoft.com/azure/bastion/bastion-sku-comparison 、Retail Prices API |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・**(a) Bastion Developer（無料）＋踏み台 VM を推奨**。ポータル操作にブラウザーが要るため **Windows VM（B2s Windows 9.9275 円/h）か、デスクトップ入り Linux** が現実的。Bastion Developer は**同一 VNet の VM のみ**接続可（E_network_price.md V-09）→ 単一 VNet 構成なら同じ VNet に `snet-jumpbox` を置く<br>・(b) P2S VPN は **P2S クライアントが Private DNS ゾーンを解決できない**（168.63.129.16 は Azure 内からのみ）。DNS Private Resolver の受信エンドポイント（約 28,637 円/月相当の単価）か、hosts ファイル手書きが必要 → 学習用途では非推奨<br>・(c) は閉域の学習目的と矛盾。採用しない（踏み台のブラウザーで足りる） |
| 【要確認】 | ・PNA「選択した IP」と VNet 注入の併用可否、その状態で Copilot 公開（`enable_m365_public_endpoint`）が機能するか<br>・DNS Private Resolver の課金単位（API は単位「1」・28,637.1 円。月額と【推測】） |

### 管理アクセス手段の比較

| 選択肢 | 閉域性 | 月額目安（30h、JPY） | 作成時間 | 追加で必要なもの | 主な制約 | 推奨度 |
|---|---|---|---|---|---|---|
| (a) Bastion Developer＋踏み台 VM（Windows B2s） | 閉域（VNet 内から操作） | Bastion 0 ＋ VM 9.9275×30 ≒ 298 ＋ ディスク（E4 約 382/月） ≒ **約 680** | 数分 | 踏み台用サブネット | 同一 VNet の VM のみ、1 セッション、Windows は RDP のみ | ◎ |
| (b-1) P2S VPN Basic SKU | 閉域 | GW 5.7274×30 ≒ 172 ＋ PIP 24 ＋ P2S 接続 1.5909/h ＋ **DNS 対策** | **45 分以上** | GatewaySubnet、証明書、DNS Private Resolver（約 28,637 相当）または hosts 手書き | Basic は IKEv2＋証明書認証のみ、OpenVPN・Entra 認証・RADIUS 不可、**ポータル不可（CLI/PowerShell のみ）** | △ |
| (b-2) P2S VPN VpnGw1 | 閉域 | GW 30.228×30 ≒ 907 ＋ 上記 | 45 分以上 | 同上 | Entra 認証可（OpenVPN） | △ |
| (c) PNA「選択した IP」＋PE 併用 | **閉域ではない**（パブリック端点を自 IP に開放） | 0 | 即時 | なし | VNet 注入との併用可否【要確認】、ポータル Agents 画面 403 報告（非公式） | ✕（閉域学習の目的に反する） |

価格：VPN Gateway `serviceName eq 'VPN Gateway'`（japaneast：Basic Gateway 5.7274、VpnGw1 30.2280、P2S Connection 1.5909 円/h）、VM B2s Windows 9.9275／Linux 8.6548 円/h、DNS Private Resolver Inbound Endpoint 28,637.1（Zone 1）。JSON：`prices2/vpngw.json`、`vmb2s.json`、`dnsr2.json`。

---

## F-5 比較用：VNet 注入なしの最小構成（テンプレート 10）

| 項目 | 内容 |
|---|---|
| ID | F-5 |
| 調査項目 | PNA 無効＋PE のみ（VNet 注入なし）と、VNet 注入ありの違い |
| 結論 | テンプレート 10 は「PNA 無効の Foundry アカウント＋PE」のみ。下表のとおり、**受信だけ閉域**でエージェントの外向きは公開 |
| 根拠 URL | [GH-10] README、[GH-11] README（Compared to Other Templates）、[L-NETOPT]（Public egress 行：「adding a private endpoint secures only the inbound path」）、[L-PL]（Changing or updating outbound networking） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ユーザー必須要件（VNet 注入）を満たさないため本番候補外。「モデルだけ閉域で試す」前段の学習ステップとしては有効 |
| 【要確認】 | テンプレート 10 で hosted agent がモデルを呼べるか（F-2 参照） |

| 観点 | 10：PE のみ（注入なし） | 11：Basic＋VNet 注入（最小の必須構成） | 15/19：Standard＋VNet 注入（叩き台） |
|---|---|---|---|
| 受信（Foundry エンドポイント） | PE（閉域） | PE（閉域） | PE（閉域） |
| エージェントの外向き | **公開**（Microsoft 側から出る） | 自分の委任サブネットから | 自分の委任サブネットから |
| Snowflake PE 等の閉域リソースへエージェントが届くか | 届かない【推測】 | 届く（DNS リンク前提） | 届く |
| 委任サブネット | 不要 | 必要（/27 以上、`Microsoft.App/environments`） | 必要 |
| capability host 作成待ち | なし | あり（プラットフォーム管理。所要時間は【要確認】、15 は 30〜35 分） | 30〜35 分 |
| 削除時のパージ・SAL 解放待ち | パージのみ（サブネット問題なし） | **必要**（最大約 20 分、未完了だと `DelegatedSubnetInUse`） | 必要 |
| 外向き手段（Firewall/NAT） | 不要 | 既定の送信アクセス or NAT or Firewall（F-3） | 同左 |
| BYO リソース | なし | なし | Cosmos・Storage・AI Search |
| 後から VNet 注入を追加 | **不可**（アカウント再作成） | — | — |

---

## CLAUDE.md の叩き台への影響（設計判断の材料）

| No | 対象 | 変更案 | 区分 |
|---|---|---|---|
| 1 | D-02（Standard＋BYO） | **Basic＋BYO VNet 注入（テンプレート 11）を第一候補**として ADR で比較。Cosmos DB・AI Search・エージェント用 Storage を削除可能 | 事実（[L-ENV]、[GH-11]） |
| 2 | R-N01（Cosmos／Storage／AI Search／Key Vault を閉域） | Basic 採用時は Cosmos・AI Search が消える。Storage・Key Vault は用途（用語集置き場、Snowflake 秘密情報）次第で任意 | 設計判断 |
| 3 | R-N02・§4（ハブ＆スポーク、Firewall 経由） | 必須要件ではない。**単一 VNet（snet-agent／snet-pe／snet-jumpbox）**＋外向きは既定の送信アクセス or NAT を最小案として並記 | 事実＋設計判断 |
| 4 | D-07（Bastion Developer＋ハブの踏み台） | 維持。ただし置き場所は「Bastion と同じ VNet」（単一 VNet なら同 VNet）。ポータル操作用に Windows VM を推奨 | 事実＋【推測】 |
| 5 | V-02 参照テンプレート | 19 ではなく **11 を基点**。MCP をデータプロキシ（Foundry MCP ツール）経由で呼ぶ場合の動作は要実機確認。MAF コードから直接呼ぶ方式なら影響なし | 事実＋【要確認】 |
| 6 | 新規 VNet の API バージョン | Bicep を新 API で書く場合、`defaultOutboundAccess` の扱いを明示（true か NAT 付与）。未指定だとプロビジョニング失敗の恐れ | 事実（[L-DOA]、[GH-15]） |
| 7 | M365 公開 | PNA 無効時はポータルから公開不可（403）。踏み台から REST で `enable_m365_public_endpoint=true` を設定 | 事実（[L-PUBVNET]） |

---

## セルフチェック

| 観点 | 結果 |
|---|---|
| F-1〜F-5 に根拠 URL・確認日 | 済 |
| 事実／推測の区別 | 【推測】【要確認】で明示。Q&A は非公式として扱い、結論の根拠にしていない |
| 公式記載の不整合 | ポータル作成フロー（VNet 注入は BYO 必須）と Networking options／テンプレート 11（Basic＋注入可）の差を明記 |
| 価格 | Retail Prices API（JPY・API 換算値）。NAT Gateway は armRegionName=Global の単価 |
| 秘密情報 | 実値なし |
| 未調査 | Basic＋注入で Foundry MCP ツール（データプロキシ）が動くか、テンプレート 11 の作成所要時間、マネージド Firewall（テンプレート 18）の単価 |
