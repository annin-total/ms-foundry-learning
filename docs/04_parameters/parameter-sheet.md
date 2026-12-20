# パラメータシート：閉域 Microsoft Foundry 体験学習環境

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 文書名 | パラメータシート（全パラメータの唯一の正） |
| 版 | 1.0 |
| 作成日 | 2026-12-20 |
| 対の文書 | [parameter-sheet.csv](parameter-sheet.csv)（本書の表と同一内容。機械処理用） |
| 参照元 | [01_requirements.md](../01_requirements.md)（R-、AC-、IC-、Q-）、[02_design.md](../02_design.md)、[adr/](../adr/)（D-） |
| 参照先 | [03_build/](../03_build/)（B-。手順は `{P-xxx-NNN}` で値を参照）、`infra/bicep/`、`scripts/`、`snowflake/sql/`、`app/workflow/` |
| 確認日 | 根拠 URL はすべて 2026-12-20 に確認 |
| パラメータ数 | 231 |

## 2. 読み方

| 列 | 意味 |
|---|---|
| ParamID | `P-<カテゴリ>-NNN`。手順書・コードのコメントから `{P-NET-002}` の形で参照 |
| カテゴリ／リソース種別／項目 | §3 のカテゴリ、対象の Azure リソース種別や Snowflake オブジェクト、設定項目 |
| 値（既定値） | 既定値。`<...>` はプレースホルダー（実値は書かない）。「実行時入力」はスクリプトが対話入力で受け取る値 |
| 値の決め方・制約 | 根拠、制約（文字数・範囲）、代替値、【要確認：Q-xx】【推測：Q-xx】 |
| 層 | 学習期間常設＝学習開始時に作成し終了時に削除。作業外停止＝作業時間外は割り当て解除。—＝リソースの層に該当しない設定・運用値 |
| 参照する手順 ID | 値を入力・確認する構築手順（B-） |
| IaC の変数名 | §4 の接頭辞付き。IaC・スクリプト・SQL・アプリはこの名前をそのまま使う。—＝IaC で扱わない |
| 機密 | Y＝値を書かず、Key Vault のシークレット名か「実行時入力」を記載。N＝秘密情報ではない（識別子はプレースホルダー） |
| 根拠 URL | 一次情報の URL、またはリポジトリ内の文書の節。—＝デプロイ時に決まる値など根拠を要しないもの |

- 予備アドレス（172.16.x）は別の ParamID で定義し、`main.bicepparam` のコメント行と差し替えて使う（IC-02 の分岐）
- `<sfx>`（P-GEN-004）は既定値を持たない。構築ごとに環境変数 `FDYLAB_SUFFIX` で指定し（`main.bicepparam` が `readEnvironmentVariable` で読む）、再作成時は変更する

## 3. カテゴリ

| 略号 | カテゴリ | 対象 | 件数 |
|---|---|---|---|
| P-GEN | 共通 | プレフィックス、リージョン、接尾辞、RG、デプロイ名、スクリプト共通引数 | 12 |
| P-NET | ネットワーク | VNet、サブネット、NSG、NAT Gateway、パブリック IP、PE | 30 |
| P-DNS | DNS | Private DNS ゾーン 4 個と VNet リンク | 6 |
| P-MON | 監視 | Log Analytics、Application Insights、App Insights 接続、診断設定 | 12 |
| P-AIF | Foundry | Foundry アカウント、プロジェクト、モデルデプロイ | 21 |
| P-KV | Key Vault | Key Vault とシークレット | 8 |
| P-VM | 踏み台・Bastion | 踏み台 VM、ディスク、NIC、Bastion Developer | 11 |
| P-RBAC | RBAC | 学習者と hosted agent の実行 ID のロール割り当て | 8 |
| P-COST | コスト | Azure の予算アラート | 7 |
| P-SF | Snowflake | トライアル、WH、DB、ロール、サービスユーザー、MCP サーバー、ネットワークルール・ポリシー、Resource Monitor、PAT、任意の Cortex Analyst | 36 |
| P-APP | アプリ | hosted agent の定義（azure.yaml）、azd、環境変数、コード定数 | 40 |
| P-OPS | 運用・試算 | 学習期間・作業時間・為替などの試算前提、運用の待機時間 | 15 |
| P-TOOL | ツール | CLI・azd 拡張・Python パッケージの版 | 15 |
| P-OUT | デプロイ出力 | main.bicep の出力（後続手順が参照する値） | 10 |

## 4. IaC の変数名の規約

| 接頭辞 | 置き場所 | 値の渡し方 |
|---|---|---|
| `param:` | `main.bicep` の `param` | `infra/bicep/params/main.bicepparam` に記載 |
| `rtparam:` | `main.bicep` の `param`（秘密・個人の値） | `main.bicepparam` に書かず、deploy スクリプトが実行時に `--parameters` で渡す（パスワード・メールは対話入力、objectId は自動取得） |
| `var:` | `main.bicep`／`modules/*.bicep` の `var` またはリソース定義の固定値 | 変更はコード修正。名前は `param:prefix`・`param:regionAbbr`・`param:suffix` から導出 |
| `api:` | リソース宣言の API 版 | `<type>@<api-version>` |
| `output:` | `main.bicep` の `output` | スクリプトが `az deployment sub show` の出力から取得 |
| `script:` | `scripts/*.ps1`／`*.sh` の引数（`-Name` 形式。Bash は `--name`）または定数 | 引数またはスクリプト内の定数 |
| `yaml:` | `app/workflow/azure.yaml` のキー | ファイルに記載 |
| `env:` | hosted agent の環境変数（`azure.yaml` の `env`） | `azure.yaml` に記載。値の一部は azd の環境値から展開 |
| `azdenv:` | azd の環境値（`azd env set`） | 踏み台で設定（リポジトリに残らない） |
| `code:` | `app/workflow/` のコード定数 | コードに記載 |
| `sql:` | `snowflake/sql/*.sql` の識別子・設定値 | SQL に記載。`<...>` は実行時に Snowsight 上で置換 |
| `requirements.txt` | `app/workflow/requirements.txt` | 版を固定（`==`） |

## 5. 機密の扱い

| 対象 | ParamID | 扱い |
|---|---|---|
| Snowflake PAT | P-KV-008、P-SF-032 | Key Vault のシークレット `snowflake-pat`。踏み台で発行・投入し、文書・ファイル・自宅 PC に置かない |
| 踏み台の管理者パスワード | P-VM-008 | 実行時入力（`@secure()`）。学習者のパスワードマネージャーに保存 |
| 予算の通知先メール | P-COST-006 | 実行時入力 |
| 識別子（サブスクリプション ID、objectId、Agent ID、アカウント URL、NAT の PIP、リソース ID） | P-GEN-005、P-RBAC-001、P-RBAC-006、P-SF-003、P-OUT-001 ほか | 秘密ではないが文書・リポジトリに書かない。`<...>` で表記し、実行時に取得 |

## 6. パラメータ一覧

### 6.1 P-GEN：共通

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-GEN-001 | 共通 | 命名 | 名前のプレフィックス | fdylab | 英小文字・数字。Key Vault 名（len(prefix)+len(suffix)≦16）と VM のコンピューター名（vm＋prefix＋jump≦15 文字）の制約から 6 文字以内を推奨 | — | B-10-05 | param:prefix | N | CLAUDE.md §7; https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-GEN-002 | 共通 | リージョン | デプロイ先リージョン | japaneast | hosted agent と Private VNet の両方に対応するリージョン。Foundry アカウントと VNet は同一リージョン・同一サブスクリプションが必須 | — | B-10-05、B-10-06 | param:location | N | https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions |
| P-GEN-003 | 共通 | 命名 | リージョン略称 | jpe | 命名にのみ使用（Azure の値ではない） | — | B-10-05 | param:regionAbbr | N | CLAUDE.md §7 |
| P-GEN-004 | 共通 | 命名 | 名前の接尾辞 <sfx> | <sfx>（既定値なし。例：k7q2） | 英小文字・数字 1〜10 文字（Key Vault 名 3〜24 文字から逆算。kv-fdylab-jpe- が 14 文字）。推奨 4〜6 文字。グローバル一意名（Foundry アカウント、Key Vault）にのみ付与。パージ漏れに備え再作成ごとに変更（AC-11）。環境変数 FDYLAB_SUFFIX で指定（main.bicepparam は readEnvironmentVariable('FDYLAB_SUFFIX', '')）し、deploy が ^[a-z0-9]{1,10}$ で検証 | — | B-10-05、B-90-04 | param:suffix（script:FDYLAB_SUFFIX） | N | https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules |
| P-GEN-005 | 共通 | サブスクリプション | サブスクリプション ID | <subscription-id> | 実行時に az account show から取得し、文書・ファイルに書かない | — | B-10-02 | script:SUBSCRIPTION_ID | N | docs/02_design.md §5.2 |
| P-GEN-006 | 共通 | リソースグループ | リソースグループ名 | rg-fdylab-jpe | rg-<prefix>-<regionAbbr>。main.bicep（targetScope=subscription）で作成。全リソースを単一 RG に格納。destroy はタグ P-GEN-012 が一致する RG だけを削除し、RG 削除の前に Log Analytics ワークスペースを --force で完全削除 | 学習期間常設 | B-10-06、B-90-02 | var:resourceGroupName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-GEN-007 | 共通 | デプロイ | サブスクリプションスコープのデプロイ名 | deploy-fdylab-jpe | 固定名。出力は az deployment sub show -n <名前> で取得。what-if は az deployment sub what-if | — | B-10-06、B-10-07 | script:DEPLOYMENT_NAME | N | https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if |
| P-GEN-008 | 共通 | スクリプト | パラメータファイル | infra/bicep/params/main.bicepparam | deploy／destroy／vm-start／vm-stop の -ParamFile（Bash は --param-file）の既定。値は az bicep build-params で読む | — | B-10-05、B-10-06、B-80-01、B-80-02、B-90-02 | script:-ParamFile | N | — |
| P-GEN-009 | 共通 | スクリプト | 確認プロンプトの省略 | false（省略しない） | -Yes（Bash は --yes）指定時のみ実行前の確認を省略 | — | B-10-06、B-90-02 | script:-Yes | N | — |
| P-GEN-010 | 共通 | サブスクリプション | 事前登録するリソースプロバイダー | Microsoft.CognitiveServices、Microsoft.KeyVault、Microsoft.Network、Microsoft.App、Microsoft.ContainerService、Microsoft.MachineLearningServices、Microsoft.Compute、Microsoft.OperationalInsights、Microsoft.Insights、Microsoft.Consumption | 前 6 個は設計書 §6.1（Microsoft.App・Microsoft.ContainerService が未登録だと Foundry アカウントが Failed のまま残る）。後 4 個は本構成のリソース種別から追加。deploy が未登録なら登録して完了を待つ | — | B-10-02 | script:REQUIRED_PROVIDERS | N | docs/02_design.md §6.1 |
| P-GEN-011 | 共通 | スクリプト | deploy のログ | <repo-root>/.local/logs/deploy-<日時>.log | 所要時間（AC-09）と出力を記録。.local/ はリポジトリ管理外 | — | B-10-06 | script:LOG_DIR | N | — |
| P-GEN-012 | 共通 | リソースグループ | リソースグループのタグ | managedBy＝fdylab（P-GEN-001 の値） | destroy が削除前に検証し、このスクリプトで作った RG 以外を削除しない | 学習期間常設 | B-10-07、B-90-02 | var:resourceGroupTags、script:RG_TAG_KEY | N | — |

### 6.2 P-NET：ネットワーク

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-NET-001 | ネットワーク | VNet | VNet 名 | vnet-fdylab-jpe | vnet-<prefix>-<regionAbbr>。削除は最後（委任サブネットの SAL 解放後） | 学習期間常設 | B-10-06、B-90-02 | var:vnetName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-NET-002 | ネットワーク | VNet | VNet アドレス空間 | 10.1.0.0/22 | RFC1918。予約範囲（172.30.0.0/16、172.31.0.0/16、192.0.2.0/24 等）と非重複。10.1.2.32〜10.1.3.255 は拡張用の空き | 学習期間常設 | B-10-05、B-10-07 | param:vnetAddressPrefix | N | docs/02_design.md §4.1; https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| P-NET-003 | ネットワーク | VNet | VNet アドレス空間（予備） | 172.16.0.0/22 | IC-02 で「172 or 192」系のアドレスエラーが出た場合に、main.bicepparam のコメント行と差し替え（P-NET-006・010・014 も同時に）【要確認：Q-12】 | 学習期間常設 | B-10-06 | param:vnetAddressPrefix（予備値） | N | docs/02_design.md §4.1 |
| P-NET-004 | ネットワーク | サブネット | エージェント用サブネット名 | snet-agent | VNet 内でのみ一意のため用途名のみ。63 UTF-8 バイト以内 | 学習期間常設 | B-10-06 | var:agentSubnetName | N | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| P-NET-005 | ネットワーク | サブネット | snet-agent のアドレス | 10.1.0.0/24 | 最小 /27。作成後のサイズ変更不可のため /24。Foundry アカウント 1 個に専用 | 学習期間常設 | B-10-05 | param:agentSubnetPrefix | N | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| P-NET-006 | ネットワーク | サブネット | snet-agent のアドレス（予備） | 172.16.0.0/24 | P-NET-003 と同時に切り替え | 学習期間常設 | B-10-06 | param:agentSubnetPrefix（予備値） | N | docs/02_design.md §4.1 |
| P-NET-007 | ネットワーク | サブネット | snet-agent の委任 | Microsoft.App/environments | ネットワーク注入の必須条件。テンプレート 11 の値 | 学習期間常設 | B-10-06、B-30-01 | var:agentSubnetDelegation | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-NET-008 | ネットワーク | サブネット | PE 用サブネット名 | snet-pe | 用途名のみ | 学習期間常設 | B-10-06 | var:peSubnetName | N | docs/02_design.md §4.2 |
| P-NET-009 | ネットワーク | サブネット | snet-pe のアドレス | 10.1.1.0/24 | 192.168.0.0/24 は hosted agent のサンドボックス内部網と重複するため不可。拡張時の PE も収容 | 学習期間常設 | B-10-05 | param:peSubnetPrefix | N | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| P-NET-010 | ネットワーク | サブネット | snet-pe のアドレス（予備） | 172.16.1.0/24 | P-NET-003 と同時に切り替え | 学習期間常設 | B-10-06 | param:peSubnetPrefix（予備値） | N | docs/02_design.md §4.1 |
| P-NET-011 | ネットワーク | サブネット | snet-pe の PE ネットワークポリシー | Enabled | nsg-fdylab-pe-jpe を PE に効かせるため有効化。テンプレート 11 は未指定（API 既定値）【要確認：Q-29】（IC-02 で PE の有効規則を確認） | 学習期間常設 | B-10-07 | var:peSubnetPrivateEndpointNetworkPolicies | N | https://learn.microsoft.com/azure/private-link/disable-private-endpoint-network-policy |
| P-NET-012 | ネットワーク | サブネット | 踏み台用サブネット名 | snet-jumpbox | 用途名のみ | 学習期間常設 | B-10-06 | var:jumpboxSubnetName | N | docs/02_design.md §4.2 |
| P-NET-013 | ネットワーク | サブネット | snet-jumpbox のアドレス | 10.1.2.0/27 | 踏み台 VM 1 台 | 学習期間常設 | B-10-05 | param:jumpboxSubnetPrefix | N | docs/02_design.md §4.1 |
| P-NET-014 | ネットワーク | サブネット | snet-jumpbox のアドレス（予備） | 172.16.2.0/27 | P-NET-003 と同時に切り替え | 学習期間常設 | B-10-06 | param:jumpboxSubnetPrefix（予備値） | N | docs/02_design.md §4.1 |
| P-NET-015 | ネットワーク | サブネット | 既定の送信アクセス（3 サブネット共通） | false | 送信元 IP を NAT の PIP に固定するため明示的に無効化（使用する API 2025-05-01 では未指定時に無効にならないため明示が必須）。委任サブネットで無効でもプロビジョニングが通るかは【要確認：Q-13】 | 学習期間常設 | B-10-06、B-10-07 | var:defaultOutboundAccess | N | https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access |
| P-NET-016 | ネットワーク | NSG | 踏み台サブネットの NSG 名 | nsg-fdylab-jumpbox-jpe | snet-jumpbox に関連付け | 学習期間常設 | B-10-06 | var:jumpboxNsgName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-NET-017 | ネットワーク | NSG | nsg-fdylab-jumpbox-jpe の規則 | Deny-Agent-Inbound：優先度 100、受信、Any、送信元 snet-agent のアドレス（P-NET-005）、宛先 *、ポート *、拒否 | エージェントのサンドボックスから踏み台への横移動を防ぐ。ほかは既定規則のまま（インターネットからの受信許可を作らない）。Bastion Developer 経由の RDP に明示規則が要るかは【要確認：Q-12】（IC-02、B-10-08 で接続確認） | 学習期間常設 | B-10-07、B-10-08 | var:jumpboxNsgRules | N | docs/02_design.md §4.3 |
| P-NET-018 | ネットワーク | NSG | PE サブネットの NSG 名 | nsg-fdylab-pe-jpe | snet-pe に関連付け | 学習期間常設 | B-10-06 | var:peNsgName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-NET-019 | ネットワーク | NSG | nsg-fdylab-pe-jpe 規則 1 | Allow-Vnet-Https：優先度 100、受信、TCP、送信元 VirtualNetwork、宛先 VirtualNetwork、ポート 443、許可 | 踏み台・エージェントから PE への HTTPS | 学習期間常設 | B-10-07、B-30-02 | var:peNsgRules | N | docs/02_design.md §4.3 |
| P-NET-020 | ネットワーク | NSG | nsg-fdylab-pe-jpe 規則 2 | Deny-All-Inbound：優先度 4000、受信、Any、送信元 *、宛先 *、ポート *、拒否 | 規則 1 以外の受信を拒否 | 学習期間常設 | B-10-07 | var:peNsgRules | N | docs/02_design.md §4.3 |
| P-NET-021 | ネットワーク | NSG | snet-agent の NSG | なし | 既定の外向き（Entra ID 等の必須宛先）を妨げないため付けない。付与可否は【要確認：Q-12】 | 学習期間常設 | B-10-07 | — | N | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks |
| P-NET-022 | ネットワーク | NAT Gateway | NAT Gateway 名 | ng-fdylab-jpe | ng-<prefix>-<regionAbbr> | 学習期間常設 | B-10-06、B-90-02 | var:natGatewayName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-NET-023 | ネットワーク | NAT Gateway | NAT Gateway の SKU | Standard | Standard PIP と組む（Basic PIP 不可。StandardV2 は StandardV2 PIP が必要） | 学習期間常設 | B-10-06 | var:natGatewaySku | N | https://learn.microsoft.com/azure/nat-gateway/nat-overview |
| P-NET-024 | ネットワーク | NAT Gateway | TCP アイドルタイムアウト | 4（分） | 既定値。範囲 4〜120 分。延長は SNAT ポート枯渇の恐れがあり非推奨 | 学習期間常設 | B-10-06 | var:natIdleTimeoutMinutes | N | https://learn.microsoft.com/azure/nat-gateway/nat-gateway-resource#timers |
| P-NET-025 | ネットワーク | NAT Gateway | NAT の関連付け先 | snet-agent、snet-jumpbox | snet-pe は外向き不要のため関連付けない。UDR は作らない | 学習期間常設 | B-10-06、B-10-07 | var:natGatewayName（サブネットの natGateway） | N | docs/02_design.md §4.4 |
| P-NET-026 | ネットワーク | パブリック IP | NAT 用パブリック IP 名 | pip-fdylab-ng-jpe | Snowflake のネットワークルールに登録する固定送信元 IP（値は P-OUT-001） | 学習期間常設 | B-10-06、B-20-05 | var:natPublicIpName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-NET-027 | ネットワーク | パブリック IP | NAT 用パブリック IP の設定 | Standard、Static、IPv4、ゾーン指定なし | NAT Gateway（Standard）と同じくゾーン指定なし。削除まで値は変わらない | 学習期間常設 | B-10-06 | var:natPublicIpSku | N | https://learn.microsoft.com/azure/nat-gateway/nat-overview |
| P-NET-028 | ネットワーク | プライベートエンドポイント | Foundry 用 PE 名 | pep-fdylab-aif-jpe | サブリソース（groupId）account。DNS ゾーン 3 個（P-DNS-001〜003）を 1 つのゾーングループで登録 | 学習期間常設 | B-10-06、B-30-02 | var:aiAccountPeName | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-NET-029 | ネットワーク | プライベートエンドポイント | Key Vault 用 PE 名 | pep-fdylab-kv-jpe | サブリソース（groupId）vault。DNS ゾーン P-DNS-004 | 学習期間常設 | B-10-06、B-30-02 | var:keyVaultPeName | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-NET-030 | ネットワーク | API 版 | Microsoft.Network 系リソースの API 版 | 2025-05-01 | VNet・サブネット・NSG・NAT Gateway・パブリック IP・PE・ゾーングループ・NIC・Bastion（Bastion Developer の要件 2024-07-01 以降を満たす）。Private DNS ゾーンとリンクは 2024-06-01 | 学習期間常設 | B-10-06 | api:Microsoft.Network/*@2025-05-01 | N | https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access |

### 6.3 P-DNS：DNS

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-DNS-001 | DNS | Private DNS ゾーン | Foundry（cognitiveservices） | privatelink.cognitiveservices.azure.com | Foundry アカウント。テンプレート 11 の 3 ゾーンの 1 つ | 学習期間常設 | B-10-06、B-30-02 | var:privateDnsZoneNames | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-DNS-002 | DNS | Private DNS ゾーン | Foundry（OpenAI 互換） | privatelink.openai.azure.com | Foundry アカウントの OpenAI 互換端点 | 学習期間常設 | B-10-06、B-30-02 | var:privateDnsZoneNames | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-DNS-003 | DNS | Private DNS ゾーン | Foundry（services.ai） | privatelink.services.ai.azure.com | <account>.services.ai.azure.com（ポータル・プロジェクト端点） | 学習期間常設 | B-10-06、B-30-02 | var:privateDnsZoneNames | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-DNS-004 | DNS | Private DNS ゾーン | Key Vault | privatelink.vaultcore.azure.net | Key Vault の PE | 学習期間常設 | B-10-06、B-30-02 | var:privateDnsZoneNames | N | https://learn.microsoft.com/azure/private-link/private-endpoint-dns |
| P-DNS-005 | DNS | VNet リンク | VNet リンク名（4 ゾーン共通） | link-vnet-fdylab-jpe | link-<vnetName>。各ゾーン内で一意。DNS Private Resolver は使わない | 学習期間常設 | B-10-06 | var:dnsVnetLinkName | N | docs/02_design.md §4.6 |
| P-DNS-006 | DNS | VNet リンク | 自動登録 | false | PE の A レコードはゾーングループで登録するため不要 | 学習期間常設 | B-10-06 | var:dnsRegistrationEnabled | N | docs/02_design.md §4.6 |

### 6.4 P-MON：監視

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-MON-001 | 監視 | Log Analytics | ワークスペース名 | log-fdylab-jpe | log-<prefix>-<regionAbbr> | 学習期間常設 | B-10-06、B-30-03 | var:logAnalyticsName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-MON-002 | 監視 | Log Analytics | 価格レベル | PerGB2018 | テンプレート 11 の値（従量課金。5 GB/月まで無料） | 学習期間常設 | B-10-06 | var:logAnalyticsSku | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-MON-003 | 監視 | Log Analytics | 保持期間 | 30（日） | R-N11。テンプレート 11 の値と同じ | 学習期間常設 | B-10-06 | param:logRetentionDays | N | docs/01_requirements.md §7 |
| P-MON-004 | 監視 | Log Analytics | 日次上限（daily cap） | 0.2（GB/日） | 無料枠 5 GB/月以内に収める目安。bicepparam では文字列 '0.2' で受け、json() で数値に変換して workspaceCapping.dailyQuotaGb に設定。上限到達後も若干超過し得る | 学習期間常設 | B-10-06 | param:logDailyQuotaGb | N | https://learn.microsoft.com/azure/azure-monitor/logs/daily-cap |
| P-MON-005 | 監視 | Application Insights | コンポーネント名 | appi-fdylab-jpe | ワークスペースベース（WorkspaceResourceId＝log-fdylab-jpe） | 学習期間常設 | B-10-06、B-30-03 | var:appInsightsName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-MON-006 | 監視 | Application Insights | 種類 | kind web、Application_Type web | テンプレート 11 の値 | 学習期間常設 | B-10-06 | var:appInsightsKind | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-MON-007 | 監視 | Application Insights | 取り込み・照会のパブリックアクセス | Enabled（取り込み）、Enabled（照会） | D-18：AMPLS は使わず取り込みはパブリック。テンプレート 11 の disablePublicIngestion（既定は閉域化）を false で使い、monitor-private-link-scope は取り込まない | 学習期間常設 | B-10-06 | var:appInsightsPublicIngestion | N | docs/02_design.md §10.1 |
| P-MON-008 | 監視 | Foundry 接続 | App Insights 接続名 | aif-fdylab-jpe-<sfx>-appinsights | <aiAccountName>-appinsights（テンプレート 11 の命名）。アカウント接続、category AppInsights、isSharedToAll true。この接続があるとプラットフォームが APPLICATIONINSIGHTS_CONNECTION_STRING を hosted agent に注入 | 学習期間常設 | B-10-06、B-30-03 | var:appInsightsConnectionName | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-telemetry |
| P-MON-009 | 監視 | Foundry 接続 | App Insights 接続の認証方式 | ApiKey（接続文字列） | テンプレート 11 の値。ProjectManagedIdentity にすると Agent ID とプロジェクト MI に Monitoring Metrics Publisher が追加で必要になるため採らない | 学習期間常設 | B-10-06 | var:appInsightsConnectionAuthType | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-telemetry |
| P-MON-010 | 監視 | 診断設定 | 診断設定名（共通） | diag-fdylab-jpe | 送信先 log-fdylab-jpe | 学習期間常設 | B-10-06 | var:diagnosticSettingName | N | docs/02_design.md §10.2 |
| P-MON-011 | 監視 | 診断設定 | Foundry アカウントのログカテゴリ | Audit、RequestResponse | 設計書 §10.2 の監査・要求ログ。カテゴリ名は Azure Monitor の supported logs 表の値 | 学習期間常設 | B-10-06 | var:aiAccountDiagCategories | N | https://learn.microsoft.com/azure/azure-monitor/reference/supported-logs/microsoft-cognitiveservices-accounts-logs |
| P-MON-012 | 監視 | 診断設定 | Key Vault のログカテゴリ | AuditEvent | シークレット取得の主体確認（AC-06） | 学習期間常設 | B-10-06 | var:keyVaultDiagCategories | N | https://learn.microsoft.com/azure/azure-monitor/reference/supported-logs/microsoft-keyvault-vaults-logs |

### 6.5 P-AIF：Foundry

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-AIF-001 | Foundry | Foundry アカウント | アカウント名 | aif-fdylab-jpe-<sfx> | aif-<prefix>-<regionAbbr>-<suffix>。CAF 略語 aif。2〜64 文字、英数字・ハイフン。グローバル一意 | 学習期間常設 | B-10-06、B-30-01、B-90-02 | var:aiAccountName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations; https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules |
| P-AIF-002 | Foundry | Foundry アカウント | customSubDomainName | aif-fdylab-jpe-<sfx> | アカウント名と同値（テンプレート 11）。ソフトデリート中は同名で再作成不可 | 学習期間常設 | B-10-06 | var:aiAccountName | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-003 | Foundry | Foundry アカウント | kind・SKU | AIServices、S0 | テンプレート 11 の値 | 学習期間常設 | B-10-06 | var:aiAccountKind、var:aiAccountSku | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-004 | Foundry | Foundry アカウント | アカウントの API 版 | 2026-03-15-preview | a365LoggingEnabled を設定するため、テンプレート 11（2025-04-01-preview）から引き上げ | 学習期間常設 | B-10-06 | api:Microsoft.CognitiveServices/accounts@2026-03-15-preview | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent-365-data-collection |
| P-AIF-005 | Foundry | Foundry アカウント | 子リソースの API 版（deployments・projects・connections） | 2025-04-01-preview | テンプレート 11 の値を維持。アカウントの API 版と混在して通るかは what-if と作成時に確認【要確認：Q-01】 | 学習期間常設 | B-10-06、B-10-07 | api:accounts/deployments・projects・connections@2025-04-01-preview | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-006 | Foundry | Foundry アカウント | パブリックネットワークアクセス | Disabled | R-N01。データプレーンは PE 経由のみ | 学習期間常設 | B-10-06、B-30-01 | var:aiAccountPublicNetworkAccess | N | docs/02_design.md §6.1 |
| P-AIF-007 | Foundry | Foundry アカウント | networkAcls | defaultAction Deny、bypass AzureServices、ipRules・virtualNetworkRules なし | テンプレート 11 の値 | 学習期間常設 | B-10-06 | var:aiAccountNetworkAcls | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-008 | Foundry | Foundry アカウント | networkInjections | scenario agent、subnetArmId＝snet-agent、useMicrosoftManagedNetwork false | アカウント作成時のみ設定可。後付け・変更不可 | 学習期間常設 | B-10-06、B-30-01 | var:aiAccountNetworkInjections | N | https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options |
| P-AIF-009 | Foundry | Foundry アカウント | a365LoggingEnabled | false | Agent 365 を使わない（D-01）。不要な外向きを抑止 | 学習期間常設 | B-10-06、B-30-01 | var:a365LoggingEnabled | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent-365-data-collection |
| P-AIF-010 | Foundry | Foundry アカウント | allowProjectManagement | true | プロジェクトの作成に必要（テンプレート 11 の値） | 学習期間常設 | B-10-06 | var:allowProjectManagement | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-011 | Foundry | Foundry アカウント | disableLocalAuth | false | テンプレート 11 の値を維持（改変点を増やさない） | 学習期間常設 | B-10-06 | var:disableLocalAuth | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-012 | Foundry | Foundry アカウント | マネージド ID | SystemAssigned | アカウント・プロジェクトとも。現行で追加のロール付与なし | 学習期間常設 | B-10-06 | var:aiAccountIdentityType | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-013 | Foundry | Foundry プロジェクト | プロジェクト名 | proj-fdylab-jpe | proj-<prefix>-<regionAbbr>（CAF 略語 proj）。RG 内一意のため接尾辞なし。ソフトデリート非対応 | 学習期間常設 | B-10-06、B-30-03 | var:projectName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-AIF-014 | Foundry | Foundry プロジェクト | プロジェクト capability host | 作らない（createProjectCapabilityHost false 相当） | Basic 構成。アカウント capability host はプラットフォームが暗黙作成 | 学習期間常設 | B-30-01 | — | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-015 | Foundry | モデルデプロイ | デプロイ名 | gpt-5.4-mini | モデル名と同値（テンプレート 11 と同じ扱い）。hosted agent の AZURE_AI_MODEL_DEPLOYMENT_NAME に渡す | 学習期間常設 | B-30-04、B-50-03 | var:modelDeploymentName | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-016 | Foundry | モデルデプロイ | モデル名 | gpt-5.4-mini | D-17。代替は P-AIF-021 | 学習期間常設 | B-10-05、B-30-04 | param:modelName | N | https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule |
| P-AIF-017 | Foundry | モデルデプロイ | モデル形式 | OpenAI | テンプレート 11 の値 | 学習期間常設 | B-30-04 | param:modelFormat | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-018 | Foundry | モデルデプロイ | モデルの版 | 2026-03-17 | 退役日 2027-09-21。構築前に退役スケジュールを再確認 | 学習期間常設 | B-10-04、B-30-04 | param:modelVersion | N | https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule |
| P-AIF-019 | Foundry | モデルデプロイ | デプロイ種別（SKU） | GlobalStandard | 推論の処理地は国外になり得る（R-N08） | 学習期間常設 | B-30-04 | param:modelSkuName | N | docs/02_design.md §6.4 |
| P-AIF-020 | Foundry | モデルデプロイ | 容量 | 30（千 TPM） | テンプレート 11 の既定値。1 質問で 2 回（E2a・E3、計約 9K トークン）を連続実行しても余裕がある。課金はトークン量のみで容量に依存しない。クォータ不足時は 10 に下げる【要確認：Q-14】（IC-09） | 学習期間常設 | B-10-04、B-30-04 | param:modelCapacity | N | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| P-AIF-021 | Foundry | モデルデプロイ | 代替モデル | gpt-5.4-nano | 退役・クォータ不足時（IC-09 不成立）。版はクォータ確認時に取得（ADR-017） | — | B-30-04 | — | N | https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule |

### 6.6 P-KV：Key Vault

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-KV-001 | Key Vault | Key Vault | Key Vault 名 | kv-fdylab-jpe-<sfx> | kv-<prefix>-<regionAbbr>-<suffix>。3〜24 文字、英数字・ハイフン、先頭英字、連続ハイフン不可。グローバル一意 | 学習期間常設 | B-10-06、B-20-06、B-90-02 | var:keyVaultName | N | https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules |
| P-KV-002 | Key Vault | Key Vault | SKU | standard | HSM 不要 | 学習期間常設 | B-10-06 | var:keyVaultSku | N | https://learn.microsoft.com/azure/key-vault/general/quick-create-template |
| P-KV-003 | Key Vault | Key Vault | 認可モデル | RBAC（enableRbacAuthorization true） | アクセスポリシーは使わない | 学習期間常設 | B-10-06 | var:keyVaultEnableRbac | N | https://learn.microsoft.com/azure/key-vault/general/quick-create-template |
| P-KV-004 | Key Vault | Key Vault | パブリックネットワークアクセス | Disabled | R-N01。データプレーンは PE 経由のみ（シークレット投入は踏み台から） | 学習期間常設 | B-10-06、B-20-06 | var:keyVaultPublicNetworkAccess | N | https://learn.microsoft.com/azure/key-vault/general/network-security |
| P-KV-005 | Key Vault | Key Vault | networkAcls | defaultAction Deny、bypass None | 信頼済みサービスの例外も設けない | 学習期間常設 | B-10-06 | var:keyVaultNetworkAcls | N | https://learn.microsoft.com/azure/key-vault/general/network-security |
| P-KV-006 | Key Vault | Key Vault | ソフトデリート保持日数 | 7（日） | 設定可能な最小値（7〜90）。パージ漏れ時の名前の塞がりを最短にする | 学習期間常設 | B-10-06、B-90-02 | param:keyVaultSoftDeleteRetentionDays | N | https://learn.microsoft.com/azure/key-vault/general/soft-delete-overview |
| P-KV-007 | Key Vault | Key Vault | 消去保護 | 無効（enablePurgeProtection を指定しない） | 有効にするとパージ不可で名前が保持期間中塞がる（R-N03）。false を明示せずプロパティごと省略 | 学習期間常設 | B-10-06、B-90-02 | var:keyVaultEnablePurgeProtection（省略） | N | https://learn.microsoft.com/azure/key-vault/general/quick-create-template |
| P-KV-008 | Key Vault | シークレット | Snowflake PAT | snowflake-pat（Key Vault のシークレット名） | 値は書かない。踏み台で発行から投入まで完結（B-20-06）。投入は踏み台の PowerShell から Key Vault REST の PUT {vaultUri}secrets/snowflake-pat?api-version=7.4（本文 value・attributes.exp＝P-SF-031 の日数後の UNIX 時刻、トークンは https://vault.azure.net）。az keyvault secret set --value はプロセス引数に値が出るため使わない。投入後に長さ＞128・ドット 2 個を値を表示せず確認 | 学習期間常設 | B-20-06、B-50-04 | env:SNOWFLAKE_PAT_SECRET_NAME | Y | docs/02_design.md §5.4 |

### 6.7 P-VM：踏み台・Bastion

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-VM-001 | 踏み台・Bastion | 仮想マシン | VM 名 | vm-fdylab-jump-jpe | vm-<prefix>-jump-<regionAbbr>。リソース名は 64 文字以内 | 作業外停止 | B-10-06、B-80-01、B-80-02 | var:vmName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-VM-002 | 踏み台・Bastion | 仮想マシン | Windows コンピューター名 | vmfdylabjump | vm<prefix>jump（12 文字）。Windows は 1〜15 文字、ピリオド・アンダースコア不可。osProfile.computerName に明示（省略するとリソース名が使われ 15 文字超でエラー） | 作業外停止 | B-10-06 | var:vmComputerName | N | https://learn.microsoft.com/azure/azure-resource-manager/management/resource-name-rules |
| P-VM-003 | 踏み台・Bastion | 仮想マシン | VM サイズ | Standard_B2s | D-07。2 vCPU／4 GiB でブラウザー・az・azd・Python を実行 | 作業外停止 | B-10-05、B-10-06 | param:vmSize | N | https://prices.azure.com/api/retail/prices |
| P-VM-004 | 踏み台・Bastion | 仮想マシン | イメージ | MicrosoftWindowsServer／WindowsServer／2022-datacenter-smalldisk-g2／latest | ブラウザー利用のため Desktop Experience。smalldisk で OS ディスク 32 GiB（E4）に収める。存在は構築前に az vm image list で確認【要確認：Q-10】（IC-08。不成立時は 127 GiB の非 smalldisk） | 作業外停止 | B-10-04、B-10-06 | param:vmImageSku（publisher・offer・version は var:vmImageReference） | N | https://learn.microsoft.com/azure/virtual-machines/windows/cli-ps-findimage |
| P-VM-005 | 踏み台・Bastion | マネージドディスク | OS ディスク | osdisk-fdylab-jump-jpe、StandardSSD_LRS、32 GiB（E4）、deleteOption Delete | 割り当て解除中も課金（学習期間常設）。VM 削除と同時に削除 | 学習期間常設 | B-10-06、B-90-02 | var:vmOsDiskName | N | https://learn.microsoft.com/azure/virtual-machines/disks-types#standard-ssds |
| P-VM-006 | 踏み台・Bastion | NIC | NIC | nic-fdylab-jump-jpe、snet-jumpbox、プライベート IP 動的、パブリック IP なし、deleteOption Delete | 受信は Bastion Developer 経由のみ | 学習期間常設 | B-10-06 | var:vmNicName | N | docs/02_design.md §4.8 |
| P-VM-007 | 踏み台・Bastion | 仮想マシン | ローカル管理者ユーザー名 | fdylabadmin | 秘密情報ではないため main.bicepparam に記載。administrator・admin 等の予約名は不可 | 作業外停止 | B-10-05、B-10-08 | param:vmAdminUsername | N | https://learn.microsoft.com/azure/virtual-machines/windows/faq |
| P-VM-008 | 踏み台・Bastion | 仮想マシン | ローカル管理者パスワード | 実行時入力 | @secure()。deploy スクリプトが対話入力し、権限 600 の一時 JSON（終了時に削除）を後ろの --parameters @<file> で渡して main.bicepparam の空値を上書き。パラメータファイル・リポジトリ・Key Vault に保存せず、学習者のパスワードマネージャーに保存。12〜123 文字、複雑性要件あり | 作業外停止 | B-10-06、B-10-08 | rtparam:vmAdminPassword | Y | https://learn.microsoft.com/azure/virtual-machines/windows/faq |
| P-VM-009 | 踏み台・Bastion | 仮想マシン | 自動シャットダウン | 使わない | 作業終了時に vm-stop で割り当て解除（停止のみでは課金継続） | 作業外停止 | B-80-02 | — | N | docs/02_design.md §12.3 |
| P-VM-010 | 踏み台・Bastion | Azure Bastion | Bastion 名 | bas-fdylab-jpe | CAF 略語 bas | 学習期間常設 | B-10-06、B-10-08 | var:bastionName | N | https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations |
| P-VM-011 | 踏み台・Bastion | Azure Bastion | Bastion の SKU・接続先 | Developer、virtualNetwork＝vnet-fdylab-jpe | 専用サブネット・PIP 不要、無料、同時 1 セッション。API 2024-07-01 以降（virtualNetwork プロパティ） | 学習期間常設 | B-10-06、B-10-08 | var:bastionSku | N | https://learn.microsoft.com/azure/bastion/bastion-sku-comparison; https://learn.microsoft.com/azure/templates/microsoft.network/2025-09-01/bastionhosts |

### 6.8 P-RBAC：RBAC

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-RBAC-001 | RBAC | Entra ユーザー | 学習者の objectId | <learner-object-id>（実行時に自動取得） | deploy スクリプトが az ad signed-in-user show --query id で取得し、P-VM-008 と同じ一時 JSON で渡す（main.bicepparam は空値）。文書・ファイルに書かない | — | B-10-06 | rtparam:learnerObjectId | N | https://learn.microsoft.com/azure/key-vault/general/quick-create-template |
| P-RBAC-002 | RBAC | ロール割り当て | 学習者 → Foundry プロジェクト | Foundry Project Manager（eadc314b-1a2d-4efa-be10-5d325db5065e）、スコープ proj-fdylab-jpe、principalType User | hosted agent のデプロイに公式が求めるロール（旧 Azure AI Project Manager）。Owner はデータアクションを含まないため別途必要 | 学習期間常設 | B-10-06、B-50-03 | var:roleIdFoundryProjectManager | N | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-permissions; https://learn.microsoft.com/azure/role-based-access-control/built-in-roles |
| P-RBAC-003 | RBAC | ロール割り当て | 学習者 → Key Vault | Key Vault Secrets Officer（b86a8fe4-44ce-4948-aee5-eccb2c155cd7）、スコープ kv-fdylab-jpe-<sfx>、principalType User | 踏み台から PAT を投入 | 学習期間常設 | B-10-06、B-20-06 | var:roleIdKeyVaultSecretsOfficer | N | https://learn.microsoft.com/azure/role-based-access-control/built-in-roles |
| P-RBAC-004 | RBAC | ロール割り当て | 学習者 → サブスクリプション | Owner（既存。IaC で作らない） | リソース作成・削除、委任サブネットの join、Foundry のパージ、予算、ロール割り当て | — | B-10-02 | — | N | docs/02_design.md §5.2 |
| P-RBAC-005 | RBAC | ロール割り当て | hosted agent の実行 ID → Key Vault | Key Vault Secrets User（4633458b-17de-408a-b874-0445c86b69e6）、スコープ シークレット単位 <keyVaultId>/secrets/snowflake-pat、principalType ServicePrincipal | 読み取りを PAT のシークレットだけに絞る。エージェント作成時に生成される Entra Agent ID のため Bicep で事前付与できない。deploy-agent が az role assignment create --assignee-object-id で冪等に付与。後続バージョンでも同じ ID | 学習期間常設 | B-50-04 | script:KV_SECRETS_USER_ROLE、script:PAT_SECRET_NAME | N | https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#retrieve-the-agent-identity-for-role-assignments; https://learn.microsoft.com/azure/role-based-access-control/built-in-roles |
| P-RBAC-006 | RBAC | Entra Agent ID | hosted agent の実行 ID | <agent-principal-id>（実行時に自動取得） | azd ai agent show -o json の instance_identity.principal_id。エージェントを削除・再作成すると変わる【推測：Q-19】 | — | B-50-04 | script:AGENT_PRINCIPAL_ID | N | https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#retrieve-the-agent-identity-for-role-assignments |
| P-RBAC-007 | RBAC | ロール割り当て | ロール反映の待機上限 | 600（秒） | 反映に 5〜10 分見込む。deploy-agent は 30 秒間隔（RBAC_WAIT_INTERVAL_SEC）で確認し、上限で失敗終了 | — | B-50-04 | script:RBAC_WAIT_MAX_SEC、script:RBAC_WAIT_INTERVAL_SEC | N | https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#retrieve-the-agent-identity-for-role-assignments |
| P-RBAC-008 | RBAC | ロール割り当て | 実行 ID のモデル呼び出しロール | 付与しない | プロジェクトエンドポイント経由の Responses API（FoundryChatClient）は暗黙アクセスでロール不要 | — | B-50-04 | — | N | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-permissions |

### 6.9 P-COST：コスト

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-COST-001 | コスト | 予算 | 予算 1 | budget-fdylab-5000、5000（円／月） | budget-<prefix>-<金額>。R-N06。予算は通知のみで自動停止しない | 学習期間常設 | B-10-06、B-80-04 | param:budgetAmounts（var:budgetNames） | N | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |
| P-COST-002 | コスト | 予算 | 予算 2 | budget-fdylab-10000、10000（円／月） | 同上 | 学習期間常設 | B-10-06、B-80-04 | param:budgetAmounts（var:budgetNames） | N | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |
| P-COST-003 | コスト | 予算 | スコープ・期間 | サブスクリプション、Monthly | main.bicep（targetScope=subscription）で作成。RG 削除では消えない（残してよい。課金なし） | 学習期間常設 | B-10-06、B-90-01 | var:budgetTimeGrain | N | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |
| P-COST-004 | コスト | 予算 | 開始日 | 当月 1 日（utcNow の既定値で自動） | startDate は当月 1 日である必要がある。endDate は省略（既定 10 年） | 学習期間常設 | B-10-06 | param:budgetStartDate | N | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |
| P-COST-005 | コスト | 予算 | 通知の閾値 | 実績 80%、実績 100%、予測 100% | operator GreaterThan。2 予算共通 | 学習期間常設 | B-10-06 | var:budgetNotifications | N | docs/02_design.md §11.1 |
| P-COST-006 | コスト | 予算 | 通知先メールアドレス | 実行時入力 | deploy スクリプトが対話入力（形式を検証）し、P-VM-008 と同じ一時 JSON で渡す（main.bicepparam は空配列）。文書・ファイルに書かない | — | B-10-06 | rtparam:budgetContactEmails | Y | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |
| P-COST-007 | コスト | 予算 | 通貨 | サブスクリプションの請求通貨（JPY を前提） | amount の単位は請求通貨。JPY 以外なら金額を換算【要確認：Q-18】 | — | B-80-04 | — | N | https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep |

### 6.10 P-SF：Snowflake

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-SF-001 | Snowflake | アカウント | エディション | Enterprise | 事前検証で作成済み（V-SF-01）。BC 限定機能は不要 | — | B-20-01 | — | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-002 | Snowflake | アカウント | クラウド・リージョン | Azure Japan East | 作成後変更不可 | — | B-20-01 | — | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-003 | Snowflake | アカウント | アカウント URL | <snowflake-account-url> | <orgname>-<account_name>.snowflakecomputing.com（アンダースコアはハイフンに置換）。秘密情報ではないがリポジトリに書かず azd の環境値で渡す | — | B-20-01、B-50-03 | azdenv:SNOWFLAKE_ACCOUNT_URL | N | docs/05_pre-verification/snowflake-trial-check.md §2.1 |
| P-SF-004 | Snowflake | ユーザー | 管理者ユーザー | <snowflake-admin-user> | トライアル作成時の管理者。Snowsight＋MFA。ネットワークポリシーは適用しない | — | B-20-02、B-20-06 | — | N | docs/02_design.md §5.3 |
| P-SF-005 | Snowflake | トライアル | トライアル期限 | <trial-expiry>（事前検証で作成したトライアルは 2027-01-19） | サインアップ日から 30 日。学習最終日 ≦ 期限（IC-03）。期限切れ時は新トライアルかカード登録 | — | B-20-01 | — | N | docs/05_pre-verification/snowflake-trial-check.md §5.1; https://docs.snowflake.com/en/user-guide/admin-trial-account |
| P-SF-006 | Snowflake | トライアル | 無償残高 | 400（USD） | 事前検証で確認（V-SF-02） | — | B-20-01、B-80-04 | — | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-007 | Snowflake | ウェアハウス | ウェアハウス名 | FDYLAB_WH | 設計書 §7.4 | 学習期間常設 | B-20-02 | sql:FDYLAB_WH | N | docs/02_design.md §7.4 |
| P-SF-008 | Snowflake | ウェアハウス | サイズ | XSMALL | 1 クレジット/時 | 学習期間常設 | B-20-02 | sql:WAREHOUSE_SIZE | N | https://docs.snowflake.com/en/sql-reference/sql/create-warehouse |
| P-SF-009 | Snowflake | ウェアハウス | AUTO_SUSPEND・AUTO_RESUME | 60（秒）、TRUE | 再開時は最低 1 分課金 | 学習期間常設 | B-20-02 | sql:AUTO_SUSPEND、sql:AUTO_RESUME | N | https://docs.snowflake.com/en/sql-reference/sql/create-warehouse |
| P-SF-010 | Snowflake | データベース | データベース／スキーマ | FDYLAB_DB／FDYLAB_DB.AGENT | MCP サーバー・ネットワークルール・（任意）semantic view の置き場 | 学習期間常設 | B-20-02 | sql:FDYLAB_DB、sql:AGENT | N | docs/02_design.md §7.4 |
| P-SF-011 | Snowflake | ロール | 照会ロール | FDYLAB_READER | サンプルデータの IMPORTED PRIVILEGES、WH・DB・スキーマ・MCP サーバーの USAGE | 学習期間常設 | B-20-02 | sql:FDYLAB_READER | N | docs/02_design.md §5.3 |
| P-SF-012 | Snowflake | ロール | データベースロール | SNOWFLAKE.CORTEX_USER | SYSTEM_EXECUTE_SQL の呼び出しに必要。トライアル（カード未登録）で付与可を確認済み。付与失敗時の代替は SNOWFLAKE.CORTEX_AGENT_USER | 学習期間常設 | B-20-02 | sql:SNOWFLAKE.CORTEX_USER | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| P-SF-013 | Snowflake | サンプルデータ | 照会対象 | SNOWFLAKE_SAMPLE_DATA.TPCH_SF1 | 既定で存在（8 テーブル、O_ORDERDATE 1992-01-01〜1998-08-02） | 学習期間常設 | B-20-03 | sql:SNOWFLAKE_SAMPLE_DATA.TPCH_SF1 | N | https://docs.snowflake.com/en/user-guide/sample-data-tpch |
| P-SF-014 | Snowflake | ユーザー | サービスユーザー | FDYLAB_AGENT_SVC（TYPE=SERVICE、DEFAULT_ROLE=FDYLAB_READER、DEFAULT_WAREHOUSE=FDYLAB_WH、パスワードなし） | hosted agent 専用の主体 | 学習期間常設 | B-20-02 | sql:FDYLAB_AGENT_SVC | N | https://docs.snowflake.com/en/sql-reference/sql/create-user |
| P-SF-015 | Snowflake | MCP サーバー | MCP サーバー名 | FDYLAB_DB.AGENT.FDYLAB_MCP | ALTER がないため仕様変更は CREATE OR REPLACE で再定義し、直後に GRANT USAGE を再実行 | 学習期間常設 | B-20-04 | sql:FDYLAB_DB.AGENT.FDYLAB_MCP | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| P-SF-016 | Snowflake | MCP サーバー | SQL ツール名 | fdylab_sql | 事前検証で作成済み。hosted agent の SNOWFLAKE_MCP_SQL_TOOL と一致させる | 学習期間常設 | B-20-04、B-50-03 | sql:fdylab_sql、env:SNOWFLAKE_MCP_SQL_TOOL | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-017 | Snowflake | MCP サーバー | ツール種別・read_only | SYSTEM_EXECUTE_SQL、true | ロール権限と二重の防御（AC-04） | 学習期間常設 | B-20-04 | sql:read_only | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| P-SF-018 | Snowflake | MCP サーバー | query_timeout | 45（秒） | 設計書 §8.2 の時間予算（E2b 50 秒＝45 秒＋通信 5 秒）から算出。Snowflake 側の既定値に依存せず明示 | 学習期間常設 | B-20-04 | sql:query_timeout | N | docs/02_design.md §8.2 |
| P-SF-019 | Snowflake | MCP サーバー | ツールの SQL 引数名 | sql | 事前検証で確認（string）。call_tool(name, sql=...) で渡す | — | B-50-02 | — | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-020 | Snowflake | MCP サーバー | MCP サーバー URL | https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP | P-SF-003 から組み立て。tools/list は initialize なしで HTTP 200 | — | B-20-06、B-50-03 | env:SNOWFLAKE_MCP_URL | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| P-SF-021 | Snowflake | MCP サーバー | 認証ヘッダー | Authorization: Bearer <pat>、X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN | 事前検証で成功した組み合わせを既定にする。2 つ目のヘッダーの要否は【要確認：Q-38】。ヘッダーをログに出さない | — | B-20-06、B-50-02 | code:MCP_AUTH_HEADERS | N | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-022 | Snowflake | ネットワークルール | ネットワークルール名・種別 | FDYLAB_DB.AGENT.FDYLAB_NR_NAT（TYPE=IPV4、MODE=INGRESS） | 事前検証で作成済み。ポリシーから参照中のため CREATE OR REPLACE ではなく ALTER で値を置換 | 学習期間常設 | B-20-05 | sql:FDYLAB_DB.AGENT.FDYLAB_NR_NAT | N | https://docs.snowflake.com/en/sql-reference/sql/create-network-rule |
| P-SF-023 | Snowflake | ネットワークルール | ルールの値（学習期間中） | <nat-pip>/32 | P-OUT-001（NAT の PIP）。ALTER NETWORK RULE ... SET VALUE_LIST = ('<nat-pip>/32')。DESC NETWORK RULE の value_list で確認 | 学習期間常設 | B-20-05、B-90-04 | sql:<nat-pip> | N | https://docs.snowflake.com/en/sql-reference/sql/create-network-rule |
| P-SF-024 | Snowflake | ネットワークルール | ルールの値（学習期間外） | 192.0.2.1/32 | TEST-NET-1 のダミー IP。全削除後に戻し、サービスユーザーをどこからも使えない状態にする | — | B-90-03 | — | N | docs/05_pre-verification/snowflake-trial-check.md §2.2 |
| P-SF-025 | Snowflake | ネットワークポリシー | ネットワークポリシー名・適用先 | FDYLAB_NP_AGENT、FDYLAB_AGENT_SVC にのみ適用 | アカウントには適用しない（管理者の締め出し防止）。SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC で level=USER を確認 | 学習期間常設 | B-20-05 | sql:FDYLAB_NP_AGENT | N | https://docs.snowflake.com/en/user-guide/network-policies |
| P-SF-026 | Snowflake | Resource Monitor | Resource Monitor 名・対象 | FDYLAB_RM、FDYLAB_WH | 作成は ACCOUNTADMIN のみ。再実行で使用量をリセットしない書き方にする | 学習期間常設 | B-20-02 | sql:FDYLAB_RM | N | https://docs.snowflake.com/en/sql-reference/sql/create-resource-monitor |
| P-SF-027 | Snowflake | Resource Monitor | クレジット上限・周期 | 5（クレジット）、MONTHLY | FREQUENCY 省略時の既定は MONTHLY。学習期間の見込み 1.5 クレジットの約 3 倍 | 学習期間常設 | B-20-02 | sql:CREDIT_QUOTA | N | https://docs.snowflake.com/en/sql-reference/sql/create-resource-monitor |
| P-SF-028 | Snowflake | Resource Monitor | トリガー | 50% NOTIFY、80% NOTIFY、100% SUSPEND、110% SUSPEND_IMMEDIATE | NOTIFY_USERS は指定しない（メール検証済みユーザーが必要） | 学習期間常設 | B-20-02 | sql:TRIGGERS | N | https://docs.snowflake.com/en/sql-reference/sql/create-resource-monitor |
| P-SF-029 | Snowflake | PAT | PAT 名 | FDYLAB_AGENT_PAT | FDYLAB_AGENT_SVC の PAT。踏み台の Snowsight で発行 | 学習期間常設 | B-20-06、B-90-03 | sql:FDYLAB_AGENT_PAT | N | https://docs.snowflake.com/en/user-guide/programmatic-access-tokens |
| P-SF-030 | Snowflake | PAT | ROLE_RESTRICTION | FDYLAB_READER | サービスユーザーの PAT は必須 | 学習期間常設 | B-20-06 | sql:FDYLAB_READER | N | https://docs.snowflake.com/en/user-guide/programmatic-access-tokens |
| P-SF-031 | Snowflake | PAT | 有効期限（日数） | 7（日） | 学習日数（P-OPS-001）＋4 日。PAT は Azure 構築後（B-20-06）に発行するため構築前の遅延は影響しない。4 日の余裕で学習の中断・延長を吸収し、漏えい時の影響期間を短く保つ。期限切れ・延長時は B-20-06 の再実行（数分）で再発行。上限 365 日 | 学習期間常設 | B-20-06 | sql:<pat-days> | N | https://docs.snowflake.com/en/user-guide/programmatic-access-tokens |
| P-SF-032 | Snowflake | PAT | PAT の値 | snowflake-pat（Key Vault のシークレット名） | 値は発行ダイアログでのみ表示（再表示不可）。JWT 形式で 128 文字超。自宅 PC・ファイル・シェル履歴に残さない | 学習期間常設 | B-20-06 | env:SNOWFLAKE_PAT_SECRET_NAME | Y | docs/05_pre-verification/snowflake-trial-check.md §5.1 |
| P-SF-033 | Snowflake | Cortex Analyst（任意） | semantic view | FDYLAB_DB.AGENT.TPCH_SV | OPT-01 実施時のみ。FDYLAB_READER に SELECT を付与 | 学習期間常設 | B-20-07 | sql:FDYLAB_DB.AGENT.TPCH_SV | N | docs/02_design.md §8.6 |
| P-SF-034 | Snowflake | Cortex Analyst（任意） | Cortex Analyst ツール名・種別 | fdylab_analyst、CORTEX_ANALYST_MESSAGE | 同じ MCP サーバーに追加（CREATE OR REPLACE＋GRANT 再実行） | 学習期間常設 | B-20-07 | sql:fdylab_analyst | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| P-SF-035 | Snowflake | Cortex Analyst（任意） | CORTEX_ENABLED_CROSS_REGION | ANY_REGION | Japan East はネイティブ提供なし。推論の処理地は国外になり得る（R-N08）。Azure 向けの地域値で足りるかと、カード登録の要否・既定値は【要確認：Q-17】（SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT から開始） | — | B-20-07 | sql:CORTEX_ENABLED_CROSS_REGION | N | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cross-region-inference |
| P-SF-036 | Snowflake | Cortex Analyst（任意） | Snowflake Budgets の上限 | 10（クレジット／月） | Cortex 使用時のみ（Resource Monitor は WH のみが対象）。100 メッセージ＝6.7 クレジット（約 4,465 円）に余裕を持たせた値【推測：Q-18】 | — | B-20-07 | — | N | https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf |

### 6.11 P-APP：アプリ

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-APP-001 | アプリ | hosted agent | エージェント名 | agent-fdylab-sql | Foundry 内のオブジェクトのため CAF 略語の対象外 | 学習期間常設 | B-50-03、B-50-06、B-90-02 | yaml:services.agent-fdylab-sql.name | N | docs/02_design.md §6.6 |
| P-APP-002 | アプリ | azure.yaml | azd のサービスキー | agent-fdylab-sql（エージェント）、ai-project（既存プロジェクト） | ai-project は host azure.ai.project、endpoint で Bicep 作成済みプロジェクトに接続（新規作成しない） | — | B-50-03 | yaml:services | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-003 | アプリ | hosted agent | kind・host | hosted、azure.ai.agent | azure.yaml 1 本に集約（agent.yaml は作らない） | — | B-50-03 | yaml:kind、yaml:host | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-004 | アプリ | hosted agent | ランタイム | python_3_13 | ソースコードデプロイ（D-04） | — | B-50-03 | yaml:codeConfiguration.runtime | N | https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code |
| P-APP-005 | アプリ | hosted agent | エントリポイント | main.py | 文字列か配列（[python, main.py]）かの受理形式は azd 拡張の版で確認【要確認：Q-15】 | — | B-50-03 | yaml:codeConfiguration.entryPoint | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-006 | アプリ | hosted agent | ビルド方式 | remote_build（不成立時 bundled） | IC-05：10 分超 creating のままなら bundled に切り替え。deploy-agent の -Build remote\|bundled を azd の環境値 DEPENDENCY_RESOLUTION（remote_build\|bundled）に変換 | — | B-50-03、B-50-06 | yaml:codeConfiguration.dependencyResolution、azdenv:DEPENDENCY_RESOLUTION、script:-Build | N | https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code |
| P-APP-007 | アプリ | hosted agent | プロトコル | responses 2.0.0 | プレイグラウンド・Responses API から呼び出し | — | B-50-03 | yaml:protocols | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-008 | アプリ | hosted agent | CPU・メモリ | 1（vCPU）、2Gi | 固定の組み合わせ（0.25/0.5Gi〜）から選択。0.5/1Gi に縮小すると費用減・応答遅延の可能性 | 学習期間常設 | B-50-03 | yaml:container.resources.cpu、yaml:container.resources.memory | N | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents |
| P-APP-009 | アプリ | hosted agent | アイドルタイムアウト | 900（秒） | 既定 15 分。範囲 120〜14,400 秒。アイドル待機中も課金 | 学習期間常設 | B-50-03 | yaml:sessionConfiguration.idleTimeoutSeconds | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-010 | アプリ | azd | azd 環境名 | fdylab | 踏み台で azd env new。値はリポジトリ外（.azure/）に保存 | — | B-50-03 | script:AZD_ENV_NAME | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-011 | アプリ | azd | プロジェクトエンドポイント | https://aif-fdylab-jpe-<sfx>.services.ai.azure.com/api/projects/proj-fdylab-jpe | P-OUT-005 から設定。PE 経由でのみ到達 | — | B-50-03 | azdenv:AZURE_AI_PROJECT_ENDPOINT | N | docs/02_design.md §6.2 |
| P-APP-012 | アプリ | 環境変数 | モデルのデプロイ名 | gpt-5.4-mini | P-AIF-015 と同値（deploy-agent がパラメータファイルの modelName（P-AIF-016）から導出して azd の環境値に設定）。Foundry はモデル名を注入しない。azure.yaml は azd の環境値から展開 | — | B-50-03 | env:AZURE_AI_MODEL_DEPLOYMENT_NAME、azdenv:AZURE_AI_MODEL_DEPLOYMENT_NAME | N | https://learn.microsoft.com/agent-framework/hosting/foundry-hosted-agent |
| P-APP-013 | アプリ | 環境変数 | Key Vault の URI | https://kv-fdylab-jpe-<sfx>.vault.azure.net/ | P-OUT-008。azure.yaml は azd の環境値から展開 | — | B-50-03 | env:KEY_VAULT_URI、azdenv:KEY_VAULT_URI | N | docs/02_design.md §6.6 |
| P-APP-014 | アプリ | 環境変数 | PAT のシークレット名 | snowflake-pat | P-KV-008。名前のみで値ではない | — | B-50-03 | env:SNOWFLAKE_PAT_SECRET_NAME | N | docs/02_design.md §6.6 |
| P-APP-015 | アプリ | 環境変数 | MCP サーバー URL | P-SF-020 の値 | azure.yaml で https://${SNOWFLAKE_ACCOUNT_URL}/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP と組み立てる（SNOWFLAKE_ACCOUNT_URL は P-APP-033） | — | B-50-03 | env:SNOWFLAKE_MCP_URL | N | docs/02_design.md §6.6 |
| P-APP-016 | アプリ | 環境変数 | MCP の SQL ツール名 | fdylab_sql | P-SF-016 | — | B-50-03 | env:SNOWFLAKE_MCP_SQL_TOOL | N | docs/02_design.md §6.6 |
| P-APP-017 | アプリ | 環境変数 | 結果行数の上限 | 100 | SQL に LIMIT を付与。応答は 250 KB で切り詰められる前提 | — | B-50-03 | env:SQL_MAX_ROWS | N | docs/02_design.md §8.5 |
| P-APP-018 | アプリ | 環境変数 | ワークフロー全体の上限 | 240（秒） | 時間予算の最悪値の合計。proxy_timeout（P-APP-029）に対し 60 秒の余裕。コードの許容範囲は 30〜280 秒（範囲外は起動時に設定エラー） | — | B-50-03 | env:WORKFLOW_TIMEOUT_SEC | N | docs/02_design.md §8.2 |
| P-APP-019 | アプリ | 環境変数 | ワークフローのモード | sql（B-50-03 では diag、任意で cortex_analyst） | diag：Key Vault から PAT を取得し MCP で SELECT CURRENT_IP_ADDRESS() のみ（LLM なし）。deploy-agent の -Mode で切り替え、azd の環境値 WORKFLOW_MODE 経由で渡す | — | B-50-03、B-50-06、B-20-07 | env:WORKFLOW_MODE、azdenv:WORKFLOW_MODE、script:-Mode | N | docs/02_design.md §8.6 |
| P-APP-020 | アプリ | 環境変数 | 機微データの記録 | false | プロンプト・応答本文をトレースに記録しない | — | B-50-03 | env:ENABLE_SENSITIVE_DATA | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-telemetry |
| P-APP-021 | アプリ | 環境変数 | ユーザー site-packages の無効化 | 1 | 公式推奨（新規サンドボックスでも強制される） | — | B-50-03 | env:PYTHONNOUSERSITE | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-env-variables |
| P-APP-022 | アプリ | 環境変数 | 予約名（設定しない） | FOUNDRY_*、AGENT_*、APPLICATIONINSIGHTS_CONNECTION_STRING、APPLICATIONINSIGHTS_AUTH_MODE、PORT、HOME、SSE_KEEPALIVE_INTERVAL、WS_KEEPALIVE_INTERVAL、SSL_CERT_FILE、REQUESTS_CA_BUNDLE | プラットフォームが注入（FOUNDRY_PROJECT_ENDPOINT 等）。設定するとバージョン作成が失敗し得る | — | B-50-03 | — | N | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-env-variables |
| P-APP-023 | アプリ | コード定数 | Key Vault からの PAT 取得タイムアウト | 10（秒） | 最大 2 回（初回＋401 時の再取得） | — | B-50-02 | code:KV_TIMEOUT_SEC | N | docs/02_design.md §8.2 |
| P-APP-024 | アプリ | コード定数 | E2a SQL 生成のタイムアウト | 30（秒） | 再生成は理由を問わず合計 1 回 | — | B-50-02 | code:E2A_TIMEOUT_SEC | N | docs/02_design.md §8.2 |
| P-APP-025 | アプリ | コード定数 | E2b MCP 照会のタイムアウト | 50（秒） | query_timeout 45 秒＋通信 5 秒。MCPStreamableHTTPTool の request_timeout。再実行は合計 1 回 | — | B-50-02 | code:E2B_TIMEOUT_SEC | N | docs/02_design.md §8.2 |
| P-APP-026 | アプリ | コード定数 | E3 要約のタイムアウト | 30（秒） | 再試行 1 回、失敗時は結果表をそのまま返す | — | B-50-02 | code:E3_TIMEOUT_SEC | N | docs/02_design.md §8.2 |
| P-APP-027 | アプリ | コード定数 | 再生成・再実行の上限 | 1（回） | E2a・E2b・E3 それぞれ | — | B-50-02 | code:MAX_RETRY | N | docs/02_design.md §8.2 |
| P-APP-028 | アプリ | コード定数 | 回答に載せる結果表の行数 | 20（行） | 設計書 §8.4 の応答形式 | — | B-50-02 | code:DISPLAY_ROWS | N | docs/02_design.md §8.4 |
| P-APP-029 | アプリ | hosted agent | proxy_timeout（参考） | 約 300（秒） | プラットフォームの値で設定不可。一次情報は未再確認【推測：Q-25】 | — | B-50-07 | — | N | docs/02_design.md §8.2 |
| P-APP-030 | アプリ | コード定数 | 独自スパン名 | fdylab.e1.glossary、fdylab.e2a.sqlgen、fdylab.e2b.mcp、fdylab.e2c.cortex_analyst（任意）、fdylab.e3.summarize | KQL（AppDependencies の Name startswith fdylab.）で AC-02・AC-14 を確認 | — | B-50-07 | code:SPAN_NAMES | N | docs/02_design.md §10.1 |
| P-APP-031 | アプリ | 用語集 | 用語集のコピー元・先 | data/glossary/*.md → app/workflow/glossary/ | deploy-agent がデプロイ直前にコピー。コピー先は .gitignore。正本は data/glossary/ のみ | — | B-50-01、B-50-03 | script:GLOSSARY_SRC、script:GLOSSARY_DST | N | docs/02_design.md §7.3 |
| P-APP-032 | アプリ | 環境変数 | Cortex Analyst のツール名（任意） | fdylab_analyst | WORKFLOW_MODE=cortex_analyst のときのみ必須（未設定なら起動時に設定エラー）。azure.yaml ではコメントアウトしておき、OPT-01 で有効化。P-SF-034 と一致 | — | B-20-07 | env:SNOWFLAKE_MCP_ANALYST_TOOL、azdenv:SNOWFLAKE_MCP_ANALYST_TOOL | N | docs/02_design.md §8.6 |
| P-APP-033 | アプリ | azd | azd の環境値（deploy-agent が設定） | AZURE_SUBSCRIPTION_ID、AZURE_LOCATION、AZURE_AI_PROJECT_ENDPOINT、AZURE_AI_MODEL_DEPLOYMENT_NAME、KEY_VAULT_URI、WORKFLOW_MODE、DEPENDENCY_RESOLUTION、SNOWFLAKE_ACCOUNT_URL | 環境名 fdylab（P-APP-010）。SNOWFLAKE_ACCOUNT_URL だけは学習者が事前に azd env set で設定（未設定なら deploy-agent が停止）。それ以外は deploy-agent がデプロイ出力・引数から設定。値は .azure/ に保存されリポジトリに残らない | — | B-50-03 | azdenv:AZURE_SUBSCRIPTION_ID ほか | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-APP-034 | アプリ | スクリプト | deploy-agent の引数 | -Mode diag\|sql\|cortex_analyst（既定 sql）、-Build remote\|bundled（既定 remote）、-ParamFile、-Yes | Bash は --mode、--build、--param-file、--yes | — | B-50-03、B-50-06 | script:-Mode、script:-Build、script:-ParamFile、script:-Yes | N | — |
| P-APP-035 | アプリ | スクリプト | deploy-agent の定数 | AGENT_SERVICE=agent-fdylab-sql、FOUNDRY_RESOURCE=https://ai.azure.com | AGENT_SERVICE は P-APP-001 と一致させる。FOUNDRY_RESOURCE は実行 ID 取得時のトークンのリソース。モデルのデプロイ名は定数にせず、パラメータファイルの modelName（P-AIF-016）から導出 | — | B-50-03、B-50-04 | script:AGENT_SERVICE、script:FOUNDRY_RESOURCE | N | https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#retrieve-the-agent-identity-for-role-assignments |
| P-APP-036 | アプリ | スクリプト | diag 成功の目印 | status: pat=ok | WORKFLOW_MODE=diag の応答にこの文字列があれば Key Vault からの PAT 取得に成功（IC-07） | — | B-50-03、B-50-04 | script:DIAG_OK_MARKER | N | — |
| P-APP-037 | アプリ | コード定数 | MCP 接続の切断タイムアウト | 5（秒） | 切断の待ちで時間予算を食わない | — | B-50-02 | code:CLOSE_TIMEOUT_SEC | N | — |
| P-APP-038 | アプリ | コード定数 | モデルに返す SQL エラー文の長さ | 300（文字） | 再生成時に E2a へ渡すエラー文を切り詰める | — | B-50-02 | code:TOOL_ERROR_FOR_MODEL_CHARS | N | docs/02_design.md §8.2 |
| P-APP-039 | アプリ | コード定数 | 結果を解析できないときの案内 | 列・行を絞って（集計や上位 N 件にして）再質問 | 応答が 250 KB で切り詰められた可能性があるときの利用者向けの次の操作 | — | B-50-07 | code:ACTION_NARROW | N | docs/02_design.md §8.5 |
| P-APP-040 | アプリ | スクリプト | deploy-agent の定数（PAT・ログ） | PAT_SECRET_NAME=snowflake-pat、FAILURE_PREVIEW_CHARS=300 | PAT_SECRET_NAME は P-KV-008 と一致（P-RBAC-005 のスコープに使用）。FAILURE_PREVIEW_CHARS は diag 待ちが失敗したときに表示する最後の応答の長さ | — | B-50-04 | script:PAT_SECRET_NAME、script:FAILURE_PREVIEW_CHARS | N | — |

### 6.12 P-OPS：運用・試算

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-OPS-001 | 運用・試算 | 学習期間 | 学習期間の日数（基準） | 3（日） | 費用試算の基準。PAT 有効期限（P-SF-031）の算出元 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-002 | 運用・試算 | 学習期間 | 学習期間の日数（最短） | 1（日） | 全リソース 8 時間（構築 2＋作業 5＋削除 1）【推測：Q-18】 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-003 | 運用・試算 | 学習期間 | 1 日の作業時間 | 5（時間） | hosted agent の稼働時間（3 日で 15 時間）にも使用 | — | B-80-01、B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-004 | 運用・試算 | 学習期間 | 踏み台の起動・停止の余裕 | 0.5（時間／日） | 踏み台の稼働＝(5＋0.5)×3＝16.5 時間【推測：Q-18】 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-005 | 運用・試算 | 為替 | 為替レート | 155（円／USD） | Snowflake など USD 建ての換算。Azure は Retail Prices API の JPY 単価を直接使用（API 内部レートとは別） | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-006 | 運用・試算 | 試算 | モデル呼び出し回数 | 20（回／時） | 【推測：Q-18】 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-007 | 運用・試算 | 試算 | 1 回あたりのトークン数 | 入力 4K、出力 0.5K | 3 日で入力 1.2M・出力 0.15M【推測：Q-18】 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-008 | 運用・試算 | 試算 | Snowflake の稼働時間 | 1.5（時間／3 日）、0.5（時間／1 日） | X-Small 1 クレジット/時【推測：Q-18】 | — | B-80-04 | — | N | docs/01_requirements.md §8.1 |
| P-OPS-009 | 運用・試算 | 試算 | 費用の試算値（Azure） | 約 1,907 円（3 日）、約 694 円（1 日） | 目標は月 5,000〜10,000 円（上限ではない）。実費は B-80-04 で比較 | — | B-80-04 | — | N | docs/01_requirements.md §8.2 |
| P-OPS-010 | 運用・試算 | 運用 | コスト確認の日 | 学習 2 日目 | IC-10（Private DNS ゾーンの日割り課金）を Cost Management で確認 | — | B-80-04 | — | N | docs/01_requirements.md §9.3 |
| P-OPS-011 | 運用・試算 | 運用 | 一括作成の目標時間 | 60（分）以内 | deploy が所要時間を記録（AC-09）【推測：Q-01】 | — | B-10-06 | — | N | docs/02_design.md §12.2 |
| P-OPS-012 | 運用・試算 | 全削除 | SAL 解放待ちの上限・間隔 | 30（分）、60（秒） | パージ後、サブネット削除をリトライ。解放は最大約 20 分。エラー文が SAL 由来（P-OPS-014）のときだけ再試行し、それ以外は即停止 | — | B-90-02 | script:SAL_WAIT_MAX_MIN、script:SAL_RETRY_INTERVAL_SEC | N | https://learn.microsoft.com/azure/ai-services/recover-purge-resources |
| P-OPS-013 | 運用・試算 | 全削除 | パージのリージョン | japaneast | az cognitiveservices account purge -g <rg> -n <account> -l <location>、az keyvault purge -n <kv> -l <location> | — | B-90-02 | script:LOCATION（P-GEN-002 から取得） | N | https://learn.microsoft.com/azure/ai-services/recover-purge-resources |
| P-OPS-014 | 運用・試算 | 全削除 | SAL 由来と判定するエラーのパターン | InUseSubnetCannotBeDeleted\|ServiceAssociationLink\|legionservicelink（大文字小文字を無視） | サブネット削除のエラー文がこれに一致すれば SAL 解放待ちとしてリトライ（P-OPS-012） | — | B-90-02 | script:SAL_ERROR_PATTERN | N | https://learn.microsoft.com/azure/ai-services/recover-purge-resources |
| P-OPS-015 | 運用・試算 | 全削除 | Log Analytics の完全削除 | az monitor log-analytics workspace delete --force --yes | RG 削除の前に実行。ソフトデリート（14 日）に残すと同名ワークスペースの再作成時に復元扱いになるため | — | B-90-02 | — | N | https://learn.microsoft.com/azure/azure-monitor/logs/delete-workspace |

### 6.13 P-TOOL：ツール

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-TOOL-001 | ツール | CLI | Azure CLI | 2.76 以上 | what-if の --validation-level に必要。ローカル PC と踏み台 | — | B-10-01、B-10-08 | — | N | https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if |
| P-TOOL-002 | ツール | CLI | Bicep CLI | 最新（az bicep install／az bicep upgrade） | ローカル PC と踏み台（deploy-agent が az bicep build-params でパラメータファイルを読む） | — | B-10-01、B-10-08 | — | N | https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if |
| P-TOOL-003 | ツール | CLI | Azure Developer CLI（azd） | 1.37.0 以上 | 踏み台。azure.yaml の requiredVersions.azd と一致 | — | B-10-08 | yaml:requiredVersions.azd | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-TOOL-004 | ツール | azd 拡張 | azure.ai.agents | 1.0.0-beta.22 以上 | azd ai agent。まとめて入れる場合は azd ext install microsoft.foundry（メタパッケージ） | — | B-10-08 | yaml:requiredVersions.extensions | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-TOOL-005 | ツール | azd 拡張 | azure.ai.projects | 1.0.0-beta.15 以上 | host azure.ai.project | — | B-10-08 | yaml:requiredVersions.extensions | N | https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference |
| P-TOOL-006 | ツール | シェル | PowerShell | 7.4 以上 | ローカル PC（.ps1 を使う場合）と踏み台。Bash 版はローカル PC の bash で実行 | — | B-10-01、B-10-08 | — | N | — |
| P-TOOL-007 | ツール | 言語 | Python | 3.13 | 踏み台でのローカル実行（B-50-02）と bundled の依存作成。ランタイム python_3_13 と一致 | — | B-10-08、B-50-02 | — | N | https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code |
| P-TOOL-008 | ツール | Python パッケージ | agent-framework-core | 1.29.0 | Workflow／Executor／MCPStreamableHTTPTool。構築日に PyPI で再確認して固定 | — | B-50-02 | requirements.txt | N | https://pypi.org/project/agent-framework-core/ |
| P-TOOL-009 | ツール | Python パッケージ | agent-framework-foundry | 2.1.0 | FoundryChatClient | — | B-50-02 | requirements.txt | N | https://pypi.org/project/agent-framework-foundry/ |
| P-TOOL-010 | ツール | Python パッケージ | agent-framework-foundry-hosting-responses | 1.0.0rc2 | ResponsesWorkflowHostServer。RC のため構築日に再確認（RK-08） | — | B-50-02 | requirements.txt | N | https://pypi.org/project/agent-framework-foundry-hosting-responses/ |
| P-TOOL-011 | ツール | Python パッケージ | azure-identity | 1.27.1 | DefaultAzureCredential（Agent ID のトークン取得） | — | B-50-02 | requirements.txt | N | https://pypi.org/project/azure-identity/ |
| P-TOOL-012 | ツール | Python パッケージ | azure-keyvault-secrets | 4.12.0 | PAT の取得 | — | B-50-02 | requirements.txt | N | https://pypi.org/project/azure-keyvault-secrets/ |
| P-TOOL-013 | ツール | Python パッケージ | azure-ai-projects | 2.3.0 以上（2026-12-20 時点の最新 2.12.1） | SDK でデプロイ・Responses API を呼ぶ代替経路のみ。ワークフロー本体には不要 | — | B-50-07 | — | N | https://pypi.org/project/azure-ai-projects/ |
| P-TOOL-014 | ツール | 検査 | 秘密情報スキャン | gitleaks（最新、設定ファイルなし） | AC-15。代替は git secrets | — | B-90-01 | — | N | https://github.com/gitleaks/gitleaks |
| P-TOOL-015 | ツール | CLI | jq | 最新 | Bash 版スクリプト（scripts/*.sh）で JSON を処理。ローカル PC と、Bash 版を使う場合の踏み台 | — | B-10-01、B-10-08 | — | N | https://jqlang.org/ |

### 6.14 P-OUT：デプロイ出力

| ParamID | カテゴリ | リソース種別 | 項目 | 値（既定値） | 値の決め方・制約 | 層 | 参照する手順 ID | IaC の変数名 | 機密 | 根拠 URL |
|---|---|---|---|---|---|---|---|---|---|---|
| P-OUT-001 | デプロイ出力 | パブリック IP | NAT の PIP | <nat-pip> | Snowflake のネットワークルール（P-SF-023）に登録。値は文書に書かない | 学習期間常設 | B-10-07、B-20-05 | output:natPublicIp | N | — |
| P-OUT-002 | デプロイ出力 | リソースグループ | リソースグループ名 | rg-fdylab-jpe | P-GEN-006 | 学習期間常設 | B-10-07 | output:resourceGroupName | N | — |
| P-OUT-003 | デプロイ出力 | Foundry アカウント | アカウント名 | aif-fdylab-jpe-<sfx> | P-AIF-001。パージ対象 | 学習期間常設 | B-10-07、B-90-02 | output:aiAccountName | N | — |
| P-OUT-004 | デプロイ出力 | Foundry プロジェクト | プロジェクト名 | proj-fdylab-jpe | P-AIF-013 | 学習期間常設 | B-10-07 | output:projectName | N | — |
| P-OUT-005 | デプロイ出力 | Foundry プロジェクト | プロジェクトエンドポイント | https://aif-fdylab-jpe-<sfx>.services.ai.azure.com/api/projects/proj-fdylab-jpe | P-APP-011 に設定 | 学習期間常設 | B-10-07、B-50-03 | output:projectEndpoint | N | docs/02_design.md §6.2 |
| P-OUT-006 | デプロイ出力 | Foundry プロジェクト | プロジェクトのリソース ID | <project-resource-id> | ポータル・az での確認用。deploy-agent は使わない（azd ai agent init は実行せず、azure.yaml の endpoint＝azd の環境値 AZURE_AI_PROJECT_ENDPOINT で既存プロジェクトに接続） | 学習期間常設 | B-30-03 | output:projectResourceId | N | — |
| P-OUT-007 | デプロイ出力 | Key Vault | Key Vault 名 | kv-fdylab-jpe-<sfx> | P-KV-001。パージ対象 | 学習期間常設 | B-10-07、B-20-06、B-90-02 | output:keyVaultName | N | — |
| P-OUT-008 | デプロイ出力 | Key Vault | Key Vault の URI | https://kv-fdylab-jpe-<sfx>.vault.azure.net/ | P-APP-013 に設定 | 学習期間常設 | B-50-03 | output:keyVaultUri | N | — |
| P-OUT-009 | デプロイ出力 | Key Vault | Key Vault のリソース ID | <key-vault-resource-id> | P-RBAC-005 のスコープ | 学習期間常設 | B-50-04 | output:keyVaultId | N | — |
| P-OUT-010 | デプロイ出力 | 仮想マシン | VM 名 | vm-fdylab-jump-jpe | vm-start／vm-stop の対象 | 作業外停止 | B-80-01、B-80-02 | output:vmName | N | — |

## 7. 未確定の値（【要確認】【推測】）

| ParamID | 項目 | 区分 | 確認する手順 |
|---|---|---|---|
| P-NET-003 | VNet アドレス空間（予備） | 要確認：Q-12 | B-10-06 |
| P-NET-011 | snet-pe の PE ネットワークポリシー | 要確認：Q-29 | B-10-07 |
| P-NET-015 | 既定の送信アクセス（3 サブネット共通） | 要確認：Q-13 | B-10-06、B-10-07 |
| P-NET-017 | nsg-fdylab-jumpbox-jpe の規則 | 要確認：Q-12 | B-10-07、B-10-08 |
| P-NET-021 | snet-agent の NSG | 要確認：Q-12 | B-10-07 |
| P-AIF-005 | 子リソースの API 版（deployments・projects・connections） | 要確認：Q-01 | B-10-06、B-10-07 |
| P-AIF-020 | 容量 | 要確認：Q-14 | B-10-04、B-30-04 |
| P-VM-004 | イメージ | 要確認：Q-10 | B-10-04、B-10-06 |
| P-RBAC-006 | hosted agent の実行 ID | 推測：Q-19 | B-50-04 |
| P-COST-007 | 通貨 | 要確認：Q-18 | B-80-04 |
| P-SF-021 | 認証ヘッダー | 要確認：Q-38 | B-20-06、B-50-02 |
| P-SF-035 | CORTEX_ENABLED_CROSS_REGION | 要確認：Q-17 | B-20-07 |
| P-SF-036 | Snowflake Budgets の上限 | 推測：Q-18 | B-20-07 |
| P-APP-005 | エントリポイント | 要確認：Q-15 | B-50-03 |
| P-APP-029 | proxy_timeout（参考） | 推測：Q-25 | B-50-07 |
| P-OPS-002 | 学習期間の日数（最短） | 推測：Q-18 | B-80-04 |
| P-OPS-004 | 踏み台の起動・停止の余裕 | 推測：Q-18 | B-80-04 |
| P-OPS-006 | モデル呼び出し回数 | 推測：Q-18 | B-80-04 |
| P-OPS-007 | 1 回あたりのトークン数 | 推測：Q-18 | B-80-04 |
| P-OPS-008 | Snowflake の稼働時間 | 推測：Q-18 | B-80-04 |
| P-OPS-011 | 一括作成の目標時間 | 推測：Q-01 | B-10-06 |

## セルフチェック

| 観点 | 結果 | 補足 |
|---|---|---|
| CSV と本書 §6 の表の一致 | 済 | python3 のスクリプトで全行・全列を比較し一致（231 行、11 列）。ParamID の重複・書式も検査 |
| 設計書のリソース・設定が ParamID に対応 | 済 | 設計書 §3.1 の全リソース、§4（アドレス・NSG・NAT・PE・DNS）、§5（RBAC・Snowflake・Key Vault・VM パスワード）、§6（Foundry・モデル・hosted agent・環境変数）、§7.4〜7.5、§8.2 の時間予算、§10、§11、§12.4 の待機を収録 |
| 指示書の必須項目 | 済 | プレフィックス、リージョン、`<sfx>`、予備アドレス、学習期間の日数・作業時間、為替、モデル名・版・容量を含む |
| 手順 ID の妥当性 | 済 | 参照する B- がすべて構築手順の ID 一覧（B-10-01〜B-90-04）に存在することをスクリプトで検査 |
| 機密の扱い | 済 | 機密 Y の 4 行は値を書かず、シークレット名または「実行時入力」 |
| 秘密情報の実値 | なし | IP は設計上のプライベートアドレス、予約範囲、TEST-NET-1（192.0.2.1）のみ。識別子は `<...>` |
| 【要確認】【推測】 | 済 | すべて Q- 番号付き（§7 に自動抽出）。Q-38 は要件定義書 §9.2 への追加分 |
| 体言止め・表中心 | 済 | — |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
