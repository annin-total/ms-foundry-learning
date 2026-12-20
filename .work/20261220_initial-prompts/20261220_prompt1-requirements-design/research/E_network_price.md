# E_network_price：ネットワーク・価格の裏取り（V-08 / V-09 / V-13）

- 確認日：2026-12-20
- 価格の取得元：Azure Retail Prices API（`https://prices.azure.com/api/retail/prices`、`currencyCode=JPY`、`armRegionName=japaneast`）。取得 JSON は `/private/tmp/claude-501/s/158306568466/scratchpad/prices/*.json`（再取得用ヘルパー：同 `../q.sh`）
- 注意：API の JPY 値は Microsoft 側の為替で換算済み（【推測】約 159 円/USD。Firewall Basic 62.8425 円/h から逆算）。プロジェクト既定の 155 円/USD とは一致しない。設計書では USD 基準で再計算するか、API 値を「参考値（API 換算）」と明記する
- 凡例：【要確認】＝一次情報で未確定、【推測】＝根拠が間接的

---

## 1. V-08：Azure Firewall Basic

| 項目 | 内容 |
|---|---|
| ID | V-08 |
| 調査項目 | Firewall Basic の要件（管理用サブネット・管理用 PIP）、機能制約、deallocate による停止可否と停止中の課金 |
| 結論 | ①Basic は常に Management NIC 有効＝`AzureFirewallManagementSubnet`（/26 以上）＋管理用 Standard 静的パブリック IP が必須。②`AzureFirewallSubnet` は /26 以上、NSG・ルートテーブル付与不可。③Basic の機能は、アプリケーションルールの FQDN フィルタ（HTTP/HTTPS/MSSQL、SNI ベース）・5 タプルのネットワークルール・SNAT/DNAT に対応。ネットワークルールの FQDN 指定・DNS プロキシ・Web カテゴリは非対応（Standard 以上）。Threat Intelligence は Alert のみ。スループットは最大 250 Mbps。④PowerShell の `Deallocate()` ＋ `Set-AzFirewall` で停止でき、停止中は Firewall の時間課金が止まる（公式 FAQ）。⑤停止中も Standard 静的パブリック IP は存在する限り課金（PIP は別リソース）。⑥再開（Allocate）でプライベート IP が変わる可能性があり、UDR の次ホップ更新が必要になりうる。⑦`az` には deallocate 相当がない（`az network firewall ip-config delete` は PowerShell で deallocate 後の IP 削除用）。停止・起動スクリプトは PowerShell（または REST）が前提 |
| 根拠 URL | https://learn.microsoft.com/azure/firewall/choose-firewall-sku ／ https://learn.microsoft.com/azure/firewall/management-nic ／ https://learn.microsoft.com/azure/firewall/firewall-faq（「How can I stop and start Azure Firewall?」「/26」「Basic supports forced tunneling」）／ https://learn.microsoft.com/azure/virtual-network/ip-services/virtual-network-public-ip-address（Firewall の CLI 行）／ https://learn.microsoft.com/azure/virtual-network/ip-services/configure-public-ip-firewall（Standard SKU PIP のみ）／ https://learn.microsoft.com/azure/firewall/deploy-firewall-basic-portal-policy |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・hub に `AzureFirewallSubnet`（/26）と `AzureFirewallManagementSubnet`（/26）の 2 つが必要。hub の 10.0.0.0/22 に収まる（CLAUDE.md §4.1 の「要確認」は **必須と確定**）<br>・PIP は 2 本（データ用・管理用、Standard/静的）。Firewall を日次削除する運用でも PIP を残すと 1 本 0.7955 円/h × 730h ≒ 581 円/月（2 本で約 1,161 円/月）。**Firewall と同時に PIP も作成・削除する**方が安い（再作成で IP は変わる）<br>・停止（deallocate）方式では UDR の次ホップ（Firewall プライベート IP）が変わりうるため、起動スクリプトで Firewall IP を取得し直して UDR を更新する処理が必要。削除・再作成方式でも同様<br>・FQDN 指定のネットワークルールが使えない。Snowflake へは PE のプライベート IP 宛のため **IP ベースのネットワークルール**で足りる。外向き（Entra ID・`*.azureml.ms` 等）は FQDN 向けのアプリケーションルール（HTTPS）またはサービスタグで対応。HTTPS 以外の FQDN 宛通信があれば Basic では不可【要確認：実際の通信先の洗い出し（V-12 と連動）】<br>・DNS プロキシ非対応でも、Private DNS ゾーンを全 VNet にリンクする D-10 とは矛盾しない<br>・スループット 250 Mbps は学習用途で十分 |
| 【要確認】の有無 | あり：(a) deallocate 状態で `AzureFirewallManagementSubnet`/管理 PIP が課金・保持される範囲（PIP 課金は上記のとおり存在する限り発生。管理 PIP を外せない仕様）(b) Allocate 後のプライベート IP の変動頻度（「変わる可能性」とのみ記載）(c) Basic が Foundry Agent の外向き通信要件（FQDN/プロトコル）を満たすか |

補足
- 時間料金（Retail Prices API・Japan East）：Basic Deployment 62.8425 円/h、Basic Data Processed 10.3412 円/GB。Standard は 198.8687 円/h、Premium は 278.4162 円/h。
- 停止（deallocate）なら 30h/月の稼働で 62.8425 × 30 ≒ 1,885 円（＋データ処理）。常時稼働なら 62.8425 × 730 ≒ 45,880 円で R-N04 を大幅超過。**Firewall は日次層に置くことが予算上ほぼ必須**。
- Firewall は同一 VNet に 1 つのみ（公式 management-nic ページの注記）。

---

## 2. V-09：Azure Bastion Developer SKU

| 項目 | 内容 |
|---|---|
| ID | V-09 |
| 調査項目 | Developer SKU の制約（ピアリング、サブネット、リージョン、料金）と代替 |
| 結論 | ①Developer は **同一 VNet 内の VM のみ接続可。ピアリング先 VM には接続不可**。②共有インフラのため `AzureBastionSubnet` もパブリック IP も不要。③1 VM・1 セッションずつ。④Japan East は対応リージョンに含まれる（Japan West も）。⑤料金は時間・データ転送ともに無料（Retail Prices API に Developer のメーターなし。公式 SKU 比較表も Free）。⑥Linux VM は SSH、Windows VM は RDP のみ（Linux への RDP・Windows への SSH は Standard 以上）。ネイティブクライアント・共有リンク・IP 接続は不可。⑦Basic SKU は Japan East で 30.2280 円/h（Gateway）＋ AzureBastionSubnet（/26 以上）＋ Standard PIP が必要 |
| 根拠 URL | https://learn.microsoft.com/azure/bastion/bastion-sku-comparison（機能比較表・リージョン表・コスト行）／ https://learn.microsoft.com/azure/bastion/bastion-overview ／ https://learn.microsoft.com/azure/bastion/vnet-peering ／ Retail Prices API（`serviceName eq 'Azure Bastion'`） |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・**踏み台 VM を hub に置けば D-07（Developer SKU＋hub の踏み台）は成立**（Bastion と VM が同一 VNet）。CLAUDE.md の構成のまま Developer SKU を採用できる<br>・spoke 内の VM へ Bastion から直接は入れない。spoke の PE や Foundry へは hub の踏み台 VM から VNet 経由で到達する前提で設計する<br>・hub に `AzureBastionSubnet` は不要（アドレス節約）<br>・踏み台 VM を spoke に置く案は Developer SKU では不可。置くなら Basic 以上<br>・Bastion は VM と同一 VNet・同一リージョンで作成（Japan East 可）<br>・代替料金（Basic）：30.2280 円/h × 30h ≒ 907 円/月（日次作成・削除の場合）。常時なら約 22,066 円/月 |
| 【要確認】の有無 | あり：(a) 踏み台 VM のサブネットに UDR（0.0.0.0/0→Firewall）を付けた場合に Developer SKU の接続が成立するか（公式 UDR 制約は専用 SKU の AzureBastionSubnet 向け記載のみ確認）。【推測】Developer は共有インフラ経由で VM のプライベート IP に到達するため UDR は直接影響しにくいが未検証。踏み台サブネットは UDR を付けない設計が安全 (b) Developer SKU の API・Bicep の最新パラメータ |

補足：Basic の Data Transfer Out は 5GB/月まで無料、以降 12.7276〜19.0914 円/GB（リージョン帯別）。

---

## 3. V-13：Japan East の価格（Retail Prices API・JPY）

### 3.1 結論表

| 項目 | 内容 |
|---|---|
| ID | V-13 |
| 調査項目 | Japan East の主要リソース単価、Foundry hosted agent の実行課金 |
| 結論 | ①主要単価は 3.3 の一覧のとおり取得できた。②Foundry hosted agent の実行基盤は **Container Apps ではなく「Foundry Agents」の専用メーター**（Hosted vCPU 17.3954 円/h、Hosted Memory 2.0651 円/GiB-h）。セッション（サンドボックス）ごとに割当 CPU・メモリを課金し、アイドル待機（既定 15 分）も課金、サスペンド中は課金なし。③Agent Service 自体（Responses API のプロンプトエージェント）に追加料金なし。モデルトークン・ツール・依存リソースは別課金。④Cosmos DB サーバーレスは 45.3421 円/百万 RU。⑤gpt-5-mini の標準メーターは Japan East で未検出（3.3 の注記）。⑥Private Endpoint は 1.5909 円/h/個（Global 単価）＋ 1.5909 円/GB |
| 根拠 URL | https://prices.azure.com/api/retail/prices（条件は 3.3 の表）／ https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents#pricing ／ https://learn.microsoft.com/azure/foundry/concepts/billing-concepts ／ https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent-costs ／ https://azure.microsoft.com/pricing/details/foundry-agent-service/ |
| 確認日 | 2026-12-20 |
| 設計への影響 | ・hosted agent の最小サイズ（0.25 vCPU / 0.5 GiB）なら 0.25×17.3954＋0.5×2.0651 ≒ 5.38 円/h。1 vCPU/2 GiB で ≒ 21.5 円/h。月 30h・同時 1 セッションなら 0.25 vCPU 構成で約 160 円、1 vCPU 構成で約 645 円。アイドル 15 分分は上乗せ<br>・ACR Basic は 26.5052 円/日（≒ 795 円/月）で常設層の固定費。ACR を日次削除する案もあるが、イメージの再 push が必要<br>・hosted agent 用 VNet 注入は「Private VNet」列が Yes のリージョンのみ（Japan East の該当有無は本調査対象外で他担当の確認が必要）<br>・Foundry プロジェクトが 2026-06-25 以降の作成なら ACR を閉域化可能（D-04 のリスクは緩和される）。公式 hosted-agents ページの記載 |
| 【要確認】の有無 | あり：(a) gpt-5-mini / gpt-4.1-mini の Global Standard 単価のうち gpt-5-mini は API 上で標準メーターが見つからず（"5 mini pp" は 2 倍程度の価格のため Priority Processing と【推測】）。公式価格ページでの確認が必要 (b) Cosmos DB サーバーレスのストレージ単価（API では serverless 専用ストレージメーターが未検出。通常 RU の Data Stored 44.9443 円/GB/月と同額と【推測】）(c) hosted agent の課金が Public Preview 中も請求されるか（billing-concepts は「プレビュー中は Foundry ポータルのコスト表示に含まれない」と記載。請求自体は Cost Management で確認とされる）(d) Private DNS クエリ・PE データ処理など従量の実使用量 |

### 3.2 月額感のざっくり試算（学習 30h/月・参考。正式試算は別工程）

| 項目 | 前提 | 月額（円、API 換算） |
|---|---|---|
| Firewall Basic（日次作成削除） | 30h × 62.8425 | 約 1,885 |
| Firewall 用 PIP×2（Firewall と同時削除） | 2 × 0.7955 × 30h | 約 48 |
| AI Search Basic（日次） | 21.1596 × 30h | 約 635 |
| ACR Basic（常設） | 26.5052 × 30 日 | 約 795 |
| Private DNS ゾーン（約 10 ゾーン・25 ゾーンまで 79.5475 円/ゾーン/月） | 10 × 79.5475 | 約 795 |
| Bastion Developer | 無料 | 0 |
| 踏み台 VM（B2s、30h 稼働・停止時はディスクのみ） | 8.6548 × 30h ＋ E4 ディスク 381.8280 | 約 641 |
| PE（日次側 約 6 個 × 30h ＋ 常設側 約 3 個 × 730h） | 1.5909 × (6×30 ＋ 3×730) | 約 3,770 |
| Log Analytics 取り込み | 5GB/月まで無料、以降 531.3773 円/GB | 小規模なら 0〜数百 |
| 小計（Snowflake・モデル・Cosmos・Storage 除く） | | 約 8,600 前後 |

【推測】常設 PE の数は設計次第。PE を日次層に寄せると大きく下がる（PE は常設 1 個 ≒ 1,161 円/月）。この試算は目標 5,000〜10,000 円に対し、ネットワーク系だけでほぼ上限に達するため、常設 PE の絞り込み・Private DNS ゾーン数の精査が設計課題。

### 3.3 価格一覧表

条件の共通部分：`armRegionName eq 'japaneast'`（特記のものを除く）、`currencyCode='JPY'`、`priceType eq 'Consumption'`。数値は retailPrice（JPY）。

| サービス | meterName / skuName | 単位 | JPY 単価 | API クエリ条件（`$filter`） |
|---|---|---|---|---|
| Azure Firewall | Basic Deployment / Basic | 1 Hour | 62.8425 | `serviceName eq 'Azure Firewall'` |
| Azure Firewall | Basic Data Processed / Basic | 1 GB | 10.3412 | 同上 |
| Azure Firewall | Standard Deployment / Standard | 1 Hour | 198.8687 | 同上（比較用） |
| Azure Bastion | Developer（メーターなし＝無料） | — | 0 | `serviceName eq 'Azure Bastion'`（Developer の行は返らない。公式比較表で Free） |
| Azure Bastion | Basic Gateway / Basic | 1 Hour | 30.2280 | 同上 |
| Azure Bastion | Standard Gateway / Standard | 1 Hour | 46.1375 | 同上 |
| Virtual Machines | B1s / Virtual Machines BS Series（Linux） | 1 Hour | 2.1637 | `serviceName eq 'Virtual Machines' and armSkuName eq 'Standard_B1s'` |
| Virtual Machines | B2s / Virtual Machines BS Series（Linux） | 1 Hour | 8.6548 | 同上（`Standard_B2s`） |
| Virtual Machines | B2ats v2 / Basv2 Series（Linux） | 1 Hour | 1.9569 | 同上（`Standard_B2ats_v2`）。OS 種別の切り分けは productName で確認 |
| Managed Disks | E4 LRS Disk / Standard SSD（32GiB） | 1/Month | 381.8280 | `serviceName eq 'Storage' and skuName eq 'E4 LRS'` |
| Managed Disks | S4 LRS Disk / Standard HDD（32GiB） | 1/Month | 244.3699 | 同上（`S4 LRS`） |
| Public IP | Standard IPv4 Static Public IP | 1 Hour | 0.7955 | `serviceName eq 'Virtual Network' and contains(meterName,'IP')` |
| Private Link | Standard Private Endpoint（Global） | 1 Hour | 1.5909 | `serviceName eq 'Virtual Network' and contains(productName,'Private Link')`（armRegionName は `Global`） |
| Private Link | Standard Data Processed Ingress/Egress（Global、0〜100 万 GB 帯） | 1 GB | 1.5909 | 同上 |
| VNet ピアリング | Intra-Region Egress / Ingress（Global） | 1 GB | 1.5909（各方向） | `serviceName eq 'Virtual Network' and contains(productName,'Peering')`（同一リージョンは `Virtual Network Peering` / `Intra-Region`、armRegionName は `Global`） |
| Cosmos DB | Azure Cosmos DB serverless / RUs | 1M RUs | 45.3421 | `serviceName eq 'Azure Cosmos DB'`、`productName eq 'Azure Cosmos DB serverless'` |
| Cosmos DB | Data Stored / RUs（トランザクション。サーバーレス専用の行は未検出） | 1 GB/Month | 44.9443 | `serviceName eq 'Azure Cosmos DB'`、`productName eq 'Azure Cosmos DB'` 【推測：サーバーレスも同額】 |
| Azure AI Search | Basic Unit / Basic | 1 Hour | 21.1596 | `serviceName eq 'Azure Cognitive Search'` |
| Azure AI Search | Standard S1 Unit / Standard S1 | 1 Hour | 70.6382 | 同上（比較用） |
| Storage（Blob） | Hot LRS Data Stored（0〜50TB 帯） | 1 GB/Month | 3.1819 | `serviceName eq 'Storage' and skuName eq 'Hot LRS' and productName eq 'Blob Storage'` |
| Storage（Blob） | Hot LRS Write Operations | 10K | 7.9547 | 同上 |
| Storage（Blob） | Hot Read Operations / All Other Operations | 10K | 0.6364 | 同上 |
| Key Vault | Operations / Standard | 10K | 4.7728 | `serviceName eq 'Key Vault'` |
| Key Vault | Advanced Key Operations / Standard | 10K | 23.8642 | 同上 |
| Container Registry | Basic Registry Unit / Basic | 1/Day | 26.5052 | `serviceName eq 'Container Registry'` |
| Container Registry | Data Stored / Basic | 1 GB/Month | 15.9095 | 同上 |
| Log Analytics | Analytics Logs Data Ingestion（5GB/月 超過分） | 1 GB | 531.3773 | `serviceName eq 'Log Analytics'`（tierMinimumUnits 0 の行は 0 円＝無料枠） |
| Log Analytics | Analytics Logs Data Retention | 1 GB/Month | 23.8642 | 同上（無料保持期間超過分） |
| Application Insights（ワークスペース型） | Log Analytics の取り込み・保持に従う（独立メーターなし） | — | 上 2 行に同じ | 【推測】`serviceName eq 'Azure Monitor'` の Basic Logs 取り込みは 115.3439 円/GB |
| Azure DNS（Private） | Private Zone（1〜25 ゾーン） | 1/月 | 79.5475 | `serviceName eq 'Azure DNS'`（armRegionName `Zone 1`、tierMinimumUnits 0。26 ゾーン目以降 15.9095） |
| Azure DNS（Private） | Private Queries | 1M | 63.6380 | 同上 |
| Container Apps（参考：OSS MCP 切替時） | Standard vCPU Active / Memory Active / Requests | 1 Second / 1 GiB Second / 1M | 0.0038 / 0.0005 / 63.6380 | `serviceName eq 'Azure Container Apps'` |
| Container Apps 環境 | Environment Management Hour | 1 Hour | 15.9095 | 同上【推測：Dedicated 環境等の課金で、Consumption 専用環境では発生しない可能性】【要確認】 |
| **Foundry Agents（hosted）** | **Hosted vCPU Usage** | 1 Hour | **17.3954** | `serviceName eq 'Foundry Tools' and productName eq 'Foundry Agents'` |
| **Foundry Agents（hosted）** | **Hosted Memory Usage** | 1 Hour（GiB-hour） | **2.0651** | 同上 |
| Foundry Agents | Short/Long Term Memory・Memory Retrieval | 1K | 43.7511 / 43.7511 / 87.5022 | 同上（今回未使用の見込み） |
| Foundry Models（Azure OpenAI） | gpt-4o-mini-0718 Input / Output（Global） | 1K tokens | 0.0239 / 0.0955 | `serviceName eq 'Foundry Models' and productName eq 'Azure OpenAI'`、meterName に `gpt-4o-mini-0718-Inp-glbl` / `Outp-glbl` |
| Foundry Models | gpt-4.1-mini Input / Output（Global） | 1K tokens | 0.0636 / 0.2546 | 同上、`gpt 4.1 mini Inp glbl` / `Outp glbl` |
| Foundry Models | gpt-4.1 Input / Output（Global） | 1K tokens | 0.3182 / 1.2728 | 同上（比較用） |
| Foundry Models | gpt-5.4-mini Input / Output（Global） | 1M tokens | 119.3212 / 715.9275 | `productName eq 'Azure OpenAI GPT5'`、`5.4 mini Inp Gl` / `Opt Gl` |
| Foundry Models | gpt-5-mini（標準メーター） | — | 未検出 | `contains(meterName,'gpt-5-mini')` は 0 件。`5 mini pp Inp Gl` 71.5927 / `Opt Gl` 572.7420（1M tokens）は Priority 系と【推測】。公式価格ページで要確認 |
| Foundry Models | text-embedding-3-small（Global / Regional） | 1K tokens | 0.0032 / 0.0040 | `contains(meterName,'embedding-3-small')` |

### 3.4 取得上の注意

- API はレート制限あり（"Too many requests" が頻発）。ヘルパーは 4 秒間隔・リトライ付き。
- Private Link・VNet ピアリング・Azure DNS は `armRegionName` が `japaneast` ではなく `Global`／`Zone 1` で登録されている。リージョン絞り込みでは 0 件になるので注意。
- Application Insights（ワークスペース型）は独立したメーターがなく、Log Analytics の取り込み・保持料金が適用される。
- モデルは世代が速く入れ替わる。使用モデルの提供状況・退役日は V-11 の別担当で確認。

---

## 4. CLAUDE.md の叩き台を覆す・修正すべき点

| # | 現在の記述 | 修正案 | 根拠・区分 |
|---|---|---|---|
| 1 | §4.1「AzureFirewallManagementSubnet（Firewall Basic で必須かは要確認）」 | **必須と確定**。`AzureFirewallManagementSubnet`（/26）＋管理用 Standard PIP を hub に必ず作成。PIP は計 2 本 | 事実（公式 management-nic ほか） |
| 2 | §5 日次層の「Azure Firewall」とパブリック IP の扱い（記載なし） | Firewall の PIP（データ用・管理用）も日次層に含める。deallocate でも PIP は課金継続のため、常設化すると約 1,161 円/月の固定費 | 事実（FinOps 公式・Retail API） |
| 3 | §5「Firewall＝日次作成削除」の手段 | 削除・再作成か deallocate/allocate かは設計判断。deallocate は PowerShell のみ（az に相当コマンドなし）。いずれも再開後に Firewall プライベート IP が変わりうるので UDR 更新手順が必要 | 事実（FAQ）＋設計判断 |
| 4 | D-07「Bastion Developer＋hub の踏み台 VM」 | **維持可**。ただし踏み台 VM は Bastion と同一 VNet（hub）に置くこと。spoke の VM には接続不可。踏み台サブネットに UDR を付けるかは要検証 | 事実（SKU 比較表）。UDR は【要確認】 |
| 5 | §4.1 hub に Bastion 用サブネットの記載はないが念のため | Developer SKU は `AzureBastionSubnet` 不要。Basic 以上へ切替時のみ /26 を追加 | 事実 |
| 6 | §4.2 「外向きは最小限だけ Firewall で許可（FQDN 前提）」 | Basic ではネットワークルールで FQDN を指定できない。FQDN 許可は HTTP/HTTPS/MSSQL のアプリケーションルールに限られる。許可対象の通信がこの範囲に収まるか確認する。収まらなければ Standard（198.8687 円/h、30h で約 5,966 円/月）へ引き上げ | 事実（SKU 比較）。通信先は V-12 と連動【要確認】 |
| 7 | D-04「ACR：パブリック到達が必要な場合はリスク」 | 2026-06-25 以降に作成した Foundry プロジェクトは private ACR 対応との記載あり。リスクを緩和できる可能性。他調査（V-01/V-02）で裏取りを推奨 | 公式 hosted-agents ページの記載。詳細【要確認】 |
| 8 | §5 常設層（PE・Private DNS・ACR など） | 月額試算（3.2）で、常設 PE と ACR・Private DNS ゾーンだけで目標上限に近づく。PE は可能な限り日次層へ。Private DNS ゾーンは必要数だけ作成し、ゾーン月額 79.5475 円（1〜25 ゾーン）を設計に織り込む | 事実（単価）＋【推測】（個数） |
| 9 | hosted agent の実行基盤（D-03、R-N03） | 課金は Container Apps 環境ではなく Foundry の hosted vCPU／メモリ（セッション単位）。月 30h なら数百円規模で小さい。R-F03 の OSS MCP を Container Apps で動かす場合のみ Container Apps 課金が追加 | 事実（Learn・Retail API） |
| 10 | R-N04・円換算 | API の JPY は Microsoft の月次為替換算値で、プロジェクト既定の 155 円/USD と一致しない。試算書は USD 基準で再計算する、または API 値を参考値と明記 | 事実（API 仕様）、換算率は【推測】 |
