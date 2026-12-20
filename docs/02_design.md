# 設計書：閉域 Microsoft Foundry 体験学習環境

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 文書名 | 設計書（基本設計と主要な詳細設計） |
| 版 | 1.3 |
| 作成日 | 2026-12-20 |
| 対象読者 | 本人（学習者） |
| 位置づけ | 要件（R-）を満たす構成・設定・手順の設計。構築手順（B-）、パラメータ（P-）、テスト（T-）の入力 |
| 関連文書 | [01_requirements.md](01_requirements.md)（要件 R-、受け入れ基準 AC-、構築初日の確認項目 IC-、【要確認】一覧 Q-）、[adr/](adr/)（設計判断 D- の記録）、[99_verification-log.md](99_verification-log.md)（裏取りの根拠 URL・確認日） |
| 凡例 | 【推測：Q-xx】＝根拠からの推論、【要確認：Q-xx】＝一次情報で未確定（一覧は 01_requirements §9.2）。「現行構成」＝本書で採用する構成、「拡張（EXT-）」＝将来の拡張ポイント（§14） |
| 改訂履歴 | 末尾の「改訂履歴」章 |

---

## 2. 全体アーキテクチャ

### 2.1 構成方針

| 観点 | 方針 | 関連 |
|---|---|---|
| 必須の閉域 | Foundry アカウントのパブリックネットワークアクセス（PNA）無効＋プライベートエンドポイント（PE）＋Private DNS＋エージェントの VNet 注入 | R-N01、D-02、D-03 |
| 構成の簡素化 | Foundry 本体の閉域以外は最小化：Basic 構成（Cosmos DB・Storage・AI Search なし）、単一 VNet、NAT Gateway、ACR なし、利用画面はプレイグラウンド | D-02、D-04、D-06、D-12、D-13 |
| 秘密情報 | Snowflake の PAT は Key Vault（PNA 無効＋PE）に格納し、hosted agent がマネージド ID（MI）で取得 | R-N07、D-20 |
| 操作経路 | 管理プレーン（ARM）は自宅 PC から、閉域リソースのデータプレーンは Bastion Developer 経由の踏み台 VM から | R-N13、D-07 |
| ライフサイクル | 学習期間中は常設、終了時に全削除（パージ含む）。踏み台 VM のみ作業外は割り当て解除 | R-N03、D-09 |

パブリックになるもの・閉域のままのもの：

| 区分 | 対象 | 方向 | 保護策 |
|---|---|---|---|
| パブリック | Snowflake のエンドポイント | 受信（Snowflake 側） | サービスユーザー単位のネットワークポリシー（NAT の PIP のみ許可）、PAT の最小権限・短期限、人のユーザーは Snowsight＋MFA |
| パブリック | NAT Gateway の送信元 IP | 外向きのみ（受信なし） | 受信用の規則なし |
| パブリック | ARM 管理プレーン | 受信（Azure 側） | Entra ID 認証・RBAC（Azure の仕様。閉域化の対象外） |
| パブリック | Application Insights の取り込み端点 | 外向きのみ | 機密値をログに出さない（§10、§13） |
| 閉域 | Foundry のデータプレーン（エージェント、モデル、プレイグラウンド、デプロイ） | 受信 | PNA 無効＋PE |
| 閉域 | Key Vault | 受信 | PNA 無効＋PE |
| 閉域 | 踏み台 VM | 受信 | パブリック IP なし、Bastion Developer 経由のみ |

### 2.2 論理構成図（F-01）

```mermaid
flowchart LR
  learner["学習者"]
  subgraph azure["Azure Japan East"]
    subgraph foundry["Foundry アカウント PNA 無効"]
      subgraph project["Foundry プロジェクト"]
        agent["hosted agent<br/>MAF ワークフロー<br/>E1 用語集 → E2 照会 → E3 要約"]
        glossary["同梱の用語集<br/>Markdown"]
        playground["プレイグラウンド"]
      end
      model["モデルデプロイ<br/>gpt-5.4-mini Global Standard"]
      caphost["capability host<br/>プラットフォーム管理"]
    end
    kv["Key Vault PNA 無効<br/>snowflake-pat"]
    subgraph monitor["監視"]
      appi["Application Insights"]
      law["Log Analytics"]
    end
    vm["踏み台 VM<br/>Windows ブラウザー"]
  end
  subgraph snowflake["Snowflake トライアル Std/Ent"]
    mcp["管理 MCP サーバー<br/>SYSTEM_EXECUTE_SQL read_only"]
    wh["ウェアハウス FDYLAB_WH"]
    sample["SNOWFLAKE_SAMPLE_DATA.TPCH_SF1"]
  end
  learner -->|"Bastion Developer"| vm
  vm --> playground
  playground --> agent
  agent --> glossary
  agent -->|"推論"| model
  agent -->|"MI でシークレット取得"| kv
  agent -->|"MCP over HTTPS + PAT"| mcp
  mcp --> wh
  wh --> sample
  agent -.->|"トレース"| appi
  appi --> law
```

### 2.3 ネットワーク構成図（F-02）

- 実線＝閉域（VNet・PE 経由）、点線＝パブリック経由

```mermaid
flowchart LR
  pc["自宅 PC"]
  arm["Azure Resource Manager<br/>管理プレーン パブリック"]
  portal["Azure ポータル"]
  sf["Snowflake エンドポイント パブリック<br/>ネットワークポリシー NAT の PIP のみ"]
  ingest["Application Insights 取り込み端点<br/>パブリック"]
  subgraph azure["Azure Japan East"]
    bastion["Bastion Developer<br/>共有基盤 無料"]
    foundry["Foundry アカウント PNA 無効"]
    kv["Key Vault PNA 無効"]
    subgraph dns["Private DNS ゾーン x4 VNet にリンク"]
      z1["privatelink.cognitiveservices.azure.com"]
      z2["privatelink.openai.azure.com"]
      z3["privatelink.services.ai.azure.com"]
      z4["privatelink.vaultcore.azure.net"]
    end
    subgraph vnet["vnet-fdylab-jpe 10.1.0.0/22"]
      subgraph snetAgent["snet-agent 10.1.0.0/24 委任 Microsoft.App/environments"]
        agent["hosted agent<br/>データプロキシ"]
      end
      subgraph snetPe["snet-pe 10.1.1.0/24"]
        peF["pep-fdylab-aif-jpe"]
        peK["pep-fdylab-kv-jpe"]
      end
      subgraph snetJump["snet-jumpbox 10.1.2.0/27"]
        vm["vm-fdylab-jump-jpe<br/>パブリック IP なし"]
      end
      nat["ng-fdylab-jpe<br/>pip-fdylab-ng-jpe"]
    end
  end
  pc -.->|"Bicep・az CLI"| arm
  pc -.->|"HTTPS"| portal
  portal -.-> bastion
  bastion -->|"RDP"| vm
  vm -->|"HTTPS"| peF
  vm -->|"HTTPS"| peK
  agent -->|"HTTPS"| peF
  agent -->|"HTTPS"| peK
  peF --> foundry
  peK --> kv
  agent -->|"外向き"| nat
  vm -->|"外向き"| nat
  nat -.->|"MCP + PAT"| sf
  nat -.->|"テレメトリ"| ingest
  vnet --- dns
```

- 外部からの受け口：なし（Bastion Developer は Microsoft 管理の共有基盤経由。M365 の Activity ルートは拡張時のみ。§9.2）
- 自宅 PC から Snowflake の Snowsight へは人のユーザーで直接接続し初期設定を行う（ネットワークポリシーはサービスユーザーにのみ適用。§5.3）。PAT の発行だけは踏み台のブラウザーから行う（§5.4）

### 2.4 シーケンス図：質問から回答まで（F-03）

```mermaid
sequenceDiagram
  autonumber
  actor Learner as 学習者
  participant Bastion as Bastion Developer
  participant Jump as 踏み台 VM のブラウザー
  participant Foundry as Foundry PE 経由
  participant Agent as hosted agent MAF
  participant KV as Key Vault PE 経由
  participant Model as gpt-5.4-mini
  participant SF as Snowflake MCP NAT 経由
  Learner->>Bastion: Azure ポータルから RDP 接続
  Bastion->>Jump: セッション確立
  Jump->>Foundry: プレイグラウンドで質問を送信
  Foundry->>Agent: Responses プロトコルで呼び出し
  Note over Agent: E1 同梱の用語集を読み込み、関連する定義を抽出
  Agent->>KV: MI で snowflake-pat を取得（初回のみ、以降はメモリに保持）
  KV-->>Agent: PAT
  Agent->>Model: 質問と用語定義から SQL を生成
  Model-->>Agent: SQL と使用テーブル・用語
  Note over Agent: SQL を検証（SELECT のみ、単文、行数上限）
  Agent->>SF: tools/call SYSTEM_EXECUTE_SQL（Bearer PAT）
  SF-->>Agent: 照会結果
  Agent->>Model: E3 結果と用語定義から要約を生成
  Model-->>Agent: 回答本文
  Note over Agent: 末尾に参照元（用語、テーブル、SQL）を付与
  Agent-->>Foundry: 回答
  Foundry-->>Jump: プレイグラウンドに表示
```

---

## 3. リソース一覧

### 3.1 Azure リソース

- 命名：CLAUDE.md §7（CAF 略語、プレフィックス `fdylab`、リージョン略称 `jpe`）。グローバル一意名は接尾辞 `<sfx>`（パラメータ。再作成ごとに変更可）。最終値は P- で確定
- 命名規約の例外：サブネット（`snet-agent` 等）は VNet 内でのみ一意のため用途名だけとする。hosted agent（`agent-fdylab-sql`）は Azure リソースではなく Foundry 内のオブジェクトのため CAF 略語の対象外。踏み台 VM はリソース名を `vm-fdylab-jump-jpe` とし、Windows のコンピューター名（15 文字以内）は別の値を P- で定める
- 層：「学習期間常設」＝学習開始時に作成し終了時に削除、「作業外停止」＝作業時間外は割り当て解除

| リソース名 | 種別 | SKU・設定 | 層 | リージョン | 用途 | 対応 R- |
|---|---|---|---|---|---|---|
| `rg-fdylab-jpe` | リソースグループ | — | 学習期間常設 | Japan East | 全リソースの格納（単一 RG） | R-N03 |
| `vnet-fdylab-jpe` | 仮想ネットワーク | 10.1.0.0/22 | 学習期間常設 | Japan East | 単一 VNet | R-N02 |
| `snet-agent`／`snet-pe`／`snet-jumpbox` | サブネット | §4.2 | 学習期間常設 | Japan East | エージェント注入／PE／踏み台 | R-N01、R-N02 |
| `nsg-fdylab-jumpbox-jpe` | NSG | §4.3 | 学習期間常設 | Japan East | 踏み台サブネットの受信制御 | R-N12 |
| `nsg-fdylab-pe-jpe` | NSG | §4.3 | 学習期間常設 | Japan East | PE サブネットの受信制御 | R-N12 |
| `ng-fdylab-jpe` | NAT Gateway | Standard | 学習期間常設 | Japan East | snet-agent・snet-jumpbox の外向き | R-N02 |
| `pip-fdylab-ng-jpe` | パブリック IP | Standard、静的、IPv4 | 学習期間常設 | Japan East | NAT の固定送信元 IP（Snowflake のネットワークポリシーで許可） | R-N01、R-N02 |
| `bas-fdylab-jpe` | Azure Bastion | Developer | 学習期間常設 | Japan East | 踏み台 VM への RDP（サブネット・PIP 不要） | R-N13 |
| `vm-fdylab-jump-jpe` | 仮想マシン | Windows、B2s、OS ディスク E4（smalldisk イメージ【要確認：Q-10】）、パブリック IP なし | **作業外停止** | Japan East | ブラウザーでプレイグラウンド、az／azd／Python、シークレット投入 | R-F01、R-N13 |
| `aif-fdylab-jpe-<sfx>` | Foundry アカウント | PNA 無効、ネットワーク注入（`scenario='agent'`）。略語 `aif` は CAF 準拠 | 学習期間常設 | Japan East | Foundry 本体 | R-N01、R-F01 |
| `proj-fdylab-jpe` | Foundry プロジェクト | — | 学習期間常設 | Japan East | hosted agent・モデル利用の単位 | R-F01 |
| `gpt-5.4-mini` | モデルデプロイ | Global Standard、版 2026-03-17、容量はパラメータ | 学習期間常設 | Japan East（推論処理地は国外になり得る） | SQL 生成・要約 | R-F02、R-N08 |
| `agent-fdylab-sql` | hosted agent | ソースコードデプロイ、`python_3_13`、1 vCPU／2 GiB | 学習期間常設（セッションはアイドルタイムアウトで自動終了） | Japan East | MAF ワークフロー | R-F02、R-F03 |
| `kv-fdylab-jpe-<sfx>` | Key Vault | Standard、PNA 無効、RBAC 認可、消去保護無効 | 学習期間常設 | Japan East | Snowflake PAT の保管 | R-N07 |
| `pep-fdylab-aif-jpe` | プライベートエンドポイント | Foundry アカウント向け | 学習期間常設 | Japan East | Foundry データプレーンの閉域接続 | R-N01 |
| `pep-fdylab-kv-jpe` | プライベートエンドポイント | Key Vault 向け | 学習期間常設 | Japan East | Key Vault の閉域接続 | R-N01、R-N07 |
| Private DNS ゾーン × 4 | Private DNS ゾーン＋VNet リンク | §4.6 | 学習期間常設 | Global | PE の名前解決 | R-N01 |
| `log-fdylab-jpe` | Log Analytics ワークスペース | 従量課金、保持 30 日 | 学習期間常設 | Japan East | ログ・トレースの保存先 | R-N05、R-N11 |
| `appi-fdylab-jpe` | Application Insights | ワークスペースベース | 学習期間常設 | Japan East | hosted agent のトレース | R-N05 |
| `budget-fdylab-5000`／`budget-fdylab-10000` | Cost Management の予算 | 5,000 円・10,000 円 | 学習期間常設（サブスクリプションスコープ。終了後も残してよい） | — | 予算アラート | R-N06 |

- 補助リソース（VM の NIC・OS ディスク、PE の NIC、DNS の VNet リンク）は親リソースと同じ層・ライフサイクル
- Foundry アカウントの capability host は Basic 構成ではプラットフォーム管理で、個別リソースとして作らない（§6.3）

### 3.2 Snowflake のオブジェクト（概要。詳細は §5.3、§7.4）

| 名前 | 種別 | 用途 | 対応 R- |
|---|---|---|---|
| `FDYLAB_WH` | ウェアハウス（X-Small） | SQL 実行 | R-F03 |
| `FDYLAB_DB`／`FDYLAB_DB.AGENT` | データベース／スキーマ | MCP サーバー・（任意）semantic view の置き場 | R-F03、R-F06 |
| `FDYLAB_DB.AGENT.FDYLAB_MCP` | 管理 MCP サーバー | `SYSTEM_EXECUTE_SQL`（read_only） | R-F03 |
| `FDYLAB_READER`／`FDYLAB_AGENT_SVC` | ロール／サービスユーザー | 最小権限の照会主体 | R-N12 |
| `FDYLAB_DB.AGENT.FDYLAB_NR_NAT`／`FDYLAB_NP_AGENT` | ネットワークルール／ポリシー | NAT の PIP のみ許可 | R-N01 |
| `FDYLAB_RM` | Resource Monitor | クレジット消費の監視・停止 | R-N06 |

### 3.3 採用しないリソース

| リソース | 現行で不要な理由 | 拡張時（EXT-） | 関連 D- |
|---|---|---|---|
| Cosmos DB | Basic 構成ではエージェントのデータ（会話）は Microsoft 管理ストレージに保存 | EXT-01（Standard 構成） | D-02、[ADR-002](adr/ADR-002-basic-setup-vnet-injection.md) |
| Storage（Blob） | 用語集はパッケージに同梱。エージェント用ストレージも Basic 構成では不要 | EXT-01、EXT-09 | D-02、D-15 |
| AI Search | Standard 構成でのみ必須（3 リソース一体）。RAG は使わない | EXT-01、EXT-09 | D-02、D-15 |
| ACR | ソースコードデプロイで不要（テンプレート 11 の `enableContainerRegistry=false`） | EXT-08 | D-04、D-14 |
| Azure Firewall＋UDR | Foundry の閉域に必須ではない。固定送信元 IP は NAT で充足 | EXT-03 | D-12 |
| ハブ＆スポーク（3 VNet、ピアリング） | Firewall・Snowflake Private Link を採らないため意味がない。Bastion Developer は同一 VNet の VM のみ接続可 | EXT-04 | D-13 |
| Snowflake 用 PE・`privatelink.snowflakecomputing.com` | トライアルでの Business Critical・Private Link の可否が未確定。パブリック＋ネットワークポリシーで代替 | EXT-05 | D-05 |
| M365 ライセンス・公開設定 | 利用画面はプレイグラウンド | EXT-02 | D-01、D-06 |
| Azure Monitor Private Link Scope | 取り込みは外向きのみで、閉域化の費用・複雑さに見合わない | —（必要時に D-18 を再検討） | D-18 |
| DNS Private Resolver・VPN Gateway | 操作は VNet 内の踏み台から行うため不要 | — | D-07、D-10 |

---

## 4. ネットワーク設計（単一 VNet）

### 4.1 アドレス設計

| 対象 | 既定案 | 予備案（「172 or 192」エラー時。【要確認：Q-12】） | 備考 |
|---|---|---|---|
| `vnet-fdylab-jpe` | 10.1.0.0/22 | 172.16.0.0/22 | RFC1918。予約範囲（172.30.0.0/16、172.31.0.0/16、169.254.0.0/16、192.0.2.0/24、100.100.0.0/17 等）と非重複 |
| `snet-agent` | 10.1.0.0/24 | 172.16.0.0/24 | 最小 /27、作成後のサイズ変更不可のため /24 で余裕を確保 |
| `snet-pe` | 10.1.1.0/24 | 172.16.1.0/24 | 現行 PE 2 個。拡張（EXT-01 の 3 個、EXT-05 の 1 個）も収容。hosted agent の制約により PE を 192.168.0.0/24 に置かない |
| `snet-jumpbox` | 10.1.2.0/27 | 172.16.2.0/27 | 踏み台 VM 1 台 |
| 空き | 10.1.2.32〜10.1.3.255 | 同様 | EXT-03 用：`AzureFirewallSubnet`（/26、例 10.1.3.0/26）、`AzureFirewallManagementSubnet`（/26、例 10.1.3.64/26） |

- Foundry アカウントと VNet は同一リージョン・同一サブスクリプション（必須）

### 4.2 サブネット

| 名前 | 範囲 | 委任 | NSG | NAT の関連付け | 既定の送信アクセス | 用途 |
|---|---|---|---|---|---|---|
| `snet-agent` | 10.1.0.0/24 | `Microsoft.App/environments`（専用、1 アカウント 1 サブネット） | なし（付与可否は【要確認：Q-12】） | あり | 使わない（NAT を明示的な出口にする。【要確認：Q-13】） | hosted agent のマイクロ VM、データプロキシ |
| `snet-pe` | 10.1.1.0/24 | なし | `nsg-fdylab-pe-jpe` | なし（外向き不要） | — | Foundry・Key Vault の PE |
| `snet-jumpbox` | 10.1.2.0/27 | なし | `nsg-fdylab-jumpbox-jpe` | あり | 使わない | 踏み台 VM |

- サブネット名は 63 バイト以内。委任サブネットの作成者は `Microsoft.Network/virtualNetworks/subnets/join/action` 権限が必要（§5.2）
- サブネット・VNet に `CanNotDelete` ロックを付けない（削除時の SAL 解放を阻害するため。§12.4）

### 4.3 NSG ルール

`nsg-fdylab-jumpbox-jpe`（snet-jumpbox）：

| 優先度 | 方向 | 名前 | 送信元 | 宛先 | ポート | 動作 | 理由 |
|---|---|---|---|---|---|---|---|
| 既定 | 受信 | AllowVnetInBound ほか既定規則 | — | — | — | 既定どおり | Bastion Developer 経由の RDP を受ける。明示規則の要否は構築時に確認【要確認：Q-12】 |
| 100 | 受信 | Deny-Agent-Inbound | snet-agent（`10.1.0.0/24`） | Any | Any | 拒否 | hosted agent（委任サブネット）から踏み台への到達を遮断（エージェントの侵害が踏み台に波及しないように） |
| — | 受信 | （追加しない） | Internet | — | 3389 ほか | — | インターネットからの受信許可を作らない。VM にパブリック IP を付けない |
| 既定 | 送信 | 既定規則 | — | — | — | 既定どおり | NAT 経由の外向き（Foundry ポータル、Entra ID、PyPI 等） |

`nsg-fdylab-pe-jpe`（snet-pe）：

| 優先度 | 方向 | 名前 | 送信元 | 宛先 | ポート | 動作 | 理由 |
|---|---|---|---|---|---|---|---|
| 100 | 受信 | Allow-Vnet-Https | VirtualNetwork | VirtualNetwork | 443 | 許可 | 踏み台・エージェントから PE への HTTPS |
| 4000 | 受信 | Deny-All-Inbound | Any | Any | Any | 拒否 | それ以外の受信を拒否 |

- PE に NSG を効かせるには、サブネットの PE ネットワークポリシーの有効化が前提【推測：Q-29】。P- で設定値を確定

`snet-agent`：NSG を付けない（既定の外向きを妨げないため）。付与する場合は Entra ID 等の必須宛先への外向きを許可する前提（拡張 EXT-03 と併せて検討）

### 4.4 外向き通信と UDR

| 項目 | 設計 | 理由 |
|---|---|---|
| 外向き手段 | NAT Gateway `ng-fdylab-jpe`＋静的 PIP `pip-fdylab-ng-jpe` を snet-agent・snet-jumpbox に関連付け | エージェント用サブネットは Entra ID 等への外向きが必須（外向きゼロは不可）。Snowflake のネットワークポリシーに固定の送信元 IP が必要 |
| hosted agent の外向き経路 | エージェント自身のコード（MAF の MCP クライアント含む）の通信は委任サブネットから直接 NAT へ | 公式の hosted agent の経路（エージェント自身の外向き＝委任サブネット）。送信元 IP の一致は【要確認：Q-06】 |
| 主な外向き宛先 | Entra ID（`login.microsoftonline.com`、`*.login.microsoft.com`、`*.identity.azure.net`）、`mcr.microsoft.com`（ソースコードデプロイ）、PyPI（`remote_build` 時【要確認：Q-07】）、Snowflake、Application Insights の取り込み端点 | NAT は宛先を制御しない。宛先の制御は EXT-03（Firewall）で扱う |
| UDR | 作らない | NAT はサブネットへの関連付けだけで既定経路になる。Firewall がないため強制トンネルの次ホップがない |
| 既定の送信アクセス | 使わない | 送信元 IP が予告なく変わり Snowflake の IP 制限に使えない。2026-03-31 以降の API で作る新規 VNet では既定で無効 |
| Agent 365 テレメトリ | アカウントでオプトアウト（`a365LoggingEnabled=false`。アカウントの API `2026-03-15-preview` で設定。根拠は 99_verification-log V-12、V-25） | Agent 365 を使わない（M365・Agent 365 のライセンスなし。D-01）。不要な外向きを抑止 |

### 4.5 プライベートエンドポイント

| 名前 | 接続先 | サブネット | 使う DNS ゾーン | 用途 |
|---|---|---|---|---|
| `pep-fdylab-aif-jpe` | Foundry アカウント `aif-fdylab-jpe-<sfx>` | snet-pe | `privatelink.cognitiveservices.azure.com`、`privatelink.openai.azure.com`、`privatelink.services.ai.azure.com` | ポータル・プレイグラウンド・エージェントのデプロイ・モデル推論 |
| `pep-fdylab-kv-jpe` | Key Vault `kv-fdylab-jpe-<sfx>` | snet-pe | `privatelink.vaultcore.azure.net` | シークレットの投入（踏み台）と取得（hosted agent） |

- PE のサブリソース名・DNS ゾーングループの構成はテンプレート 11 の定義を踏襲し、Key Vault 分は同じ形で追加（D-14）

### 4.6 Private DNS ゾーンとリンク先

| ゾーン | 対象 | リンク先 | 自動登録 |
|---|---|---|---|
| `privatelink.cognitiveservices.azure.com` | Foundry アカウント | `vnet-fdylab-jpe` | 無効 |
| `privatelink.openai.azure.com` | Foundry アカウント（OpenAI 互換端点） | `vnet-fdylab-jpe` | 無効 |
| `privatelink.services.ai.azure.com` | Foundry アカウント（`<account>.services.ai.azure.com`） | `vnet-fdylab-jpe` | 無効 |
| `privatelink.vaultcore.azure.net` | Key Vault | `vnet-fdylab-jpe` | 無効 |

- DNS Private Resolver は使わない（オンプレミス・VPN がなく、名前解決はすべて VNet 内の Azure DNS で完結）
- 委任サブネット上のマイクロ VM・データプロキシは、委任サブネットの VNet の DNS 設定（Azure 既定 DNS）で名前解決するため、VNet へのリンクが必須

### 4.7 名前解決の流れ（F-04）

```mermaid
sequenceDiagram
  autonumber
  participant Client as 踏み台 VM または hosted agent
  participant AzDNS as Azure DNS 168.63.129.16
  participant PDNS as Private DNS ゾーン
  participant PubDNS as パブリック DNS
  Client->>AzDNS: ACCOUNT.services.ai.azure.com を問い合わせ
  AzDNS->>PubDNS: CNAME を解決
  PubDNS-->>AzDNS: CNAME ACCOUNT.privatelink.services.ai.azure.com
  AzDNS->>PDNS: VNet にリンクされたゾーンを参照
  PDNS-->>AzDNS: A レコード 10.1.1.x（PE のプライベート IP）
  AzDNS-->>Client: 10.1.1.x
  Client->>AzDNS: KEYVAULT.vault.azure.net を問い合わせ
  AzDNS->>PDNS: privatelink.vaultcore.azure.net を参照
  PDNS-->>AzDNS: A レコード 10.1.1.y
  AzDNS-->>Client: 10.1.1.y
  Client->>AzDNS: SNOWFLAKE_ACCOUNT_URL を問い合わせ
  AzDNS->>PubDNS: 通常のパブリック解決
  PubDNS-->>AzDNS: Snowflake のパブリック IP
  AzDNS-->>Client: パブリック IP（NAT 経由で接続）
```

- 図中の大文字（ACCOUNT、KEYVAULT、SNOWFLAKE_ACCOUNT_URL）はプレースホルダー（実値は P- で管理）
- 自宅 PC で同じ名前を引くとパブリック側の解決結果になり、PNA 無効のため接続は拒否（AC-05 の確認観点）

### 4.8 外部からの受け口

| 受け口 | 現行 | 説明 |
|---|---|---|
| 踏み台 VM への RDP | Bastion Developer のみ | Azure ポータル経由。VM・VNet にパブリック IP・受信規則なし |
| Foundry のデータプレーン | なし | PNA 無効。PE 経由のみ |
| M365 からの受信（Activity ルート） | なし（拡張 EXT-02） | 拡張時は Foundry 管理の限定公開ルートのみを開放（§9.2） |
| Web UI | なし（拡張 EXT-07） | §9.3 |

---

## 5. ID・アクセス設計

### 5.1 Entra ID の主体

| 主体 | 種別 | 用途 | 備考 |
|---|---|---|---|
| 学習者 | Entra ユーザー（Azure サブスクリプションの既定テナント） | リソースの作成・削除（ARM）、プレイグラウンド、エージェントのデプロイ、シークレットの投入 | M365 ライセンスは不要（D-01）。グループは作らない（1 人のため） |
| hosted agent の実行 ID | エージェント固有の Entra Agent ID（instance identity）。エージェント作成時に生成され、新バージョンでも同一。プロジェクトの MI ではない | Key Vault からの PAT 取得（モデル呼び出しはロール不要） | `azd ai agent show -o json` の `instance_identity.principal_id` で取得。Key Vault のロールはエージェントのデプロイ後に付与（§5.2）。エージェントを削除・再作成すると新しい ID になり再付与が必要【推測：Q-41】 |
| Foundry アカウント・プロジェクトのシステム割り当て MI | マネージド ID | プラットフォームが使用 | 現行で追加のロール付与なし（Standard 構成の BYO ロールは EXT-01） |
| 踏み台 VM のローカル管理者 | VM ローカルアカウント | RDP ログイン | Entra ID ログインは使わない（KISS）。パスワードの扱いは §5.5 |

### 5.2 RBAC 割り当て

| 誰が | 何に | ロール | スコープ | 目的 | 備考 |
|---|---|---|---|---|---|
| 学習者 | Azure サブスクリプション | Owner（個人サブスクリプションの所有者） | サブスクリプション | リソースの作成・削除、委任サブネットへの `subnets/join/action`、Foundry のパージ（`deletedAccounts/delete`）、予算 | パージを Contributor で行う場合もサブスクリプションスコープが必要 |
| 学習者 | Foundry プロジェクト | Foundry Project Manager（旧 Azure AI Project Manager） | プロジェクト | プレイグラウンド、エージェントのデプロイ・呼び出し（データプレーン） | 公式のデプロイ要件。Foundry User でもバージョン作成・呼び出しは可。Owner／Contributor はデータアクションを含まず、Azure AI Developer は hosted agent には不足。プロジェクト作成時に Foundry User が自動付与される場合の重複回避は【要確認：Q-43】 |
| 学習者 | Key Vault | Key Vault Secrets Officer | Key Vault | 踏み台から PAT を投入 | — |
| hosted agent の実行 ID | Key Vault のシークレット `snowflake-pat` | Key Vault Secrets User | シークレット単位（Key Vault 全体には付与しない） | PAT の読み取り | **エージェントのデプロイ後に付与**（実行 ID がデプロイで生成されるため Bicep では事前付与できない。§12.2 手順 10）。`--assignee-object-id`＋`--assignee-principal-type ServicePrincipal` で付与し、反映に 5〜10 分見込む。PE 経由で到達できるかは【要確認：Q-08】（IC-07） |
| hosted agent の実行 ID | Foundry アカウント／プロジェクト | 不要 | — | E2・E3 のモデル呼び出し | プロジェクトエンドポイント経由の Responses API（`FoundryChatClient`）は暗黙アクセス。Chat Completions・アカウントレベル端点は 401 になるため使わない |

- Application Insights へのテレメトリは、アカウントの接続（`authType: ApiKey`、接続文字列）でプラットフォームが注入するため RBAC なし。Entra 認証（`ProjectManagedIdentity`）にする場合のみ Monitoring Metrics Publisher が必要
- ロール割り当ての作成時点：作成時に主体が存在するもの（学習者、Foundry アカウント・プロジェクトのシステム割り当て MI）は Bicep で作成（主体 ID はパラメータ。実値は文書に書かない）。hosted agent の実行 ID への割り当ては、デプロイ後に実行 ID を取得して az CLI で作成（ARM のため自宅 PC・踏み台のどちらからでも可）し、反映を待ってから動作確認（IC-07）

ID とアクセスの関係（F-06）：

```mermaid
flowchart LR
  learner["学習者 Entra ユーザー"]
  agentId["hosted agent の実行 ID<br/>Entra Agent ID"]
  svc["FDYLAB_AGENT_SVC<br/>TYPE=SERVICE"]
  subgraph azureRbac["Azure RBAC"]
    sub["サブスクリプション<br/>Owner"]
    proj["Foundry プロジェクト<br/>Foundry Project Manager"]
    kvW["Key Vault<br/>Secrets Officer"]
    kvR["Key Vault<br/>Secrets User"]
  end
  subgraph sfRbac["Snowflake RBAC"]
    role["FDYLAB_READER"]
    pol["FDYLAB_NP_AGENT<br/>NAT の PIP のみ"]
    data["TPCH_SF1 参照・FDYLAB_WH 使用・FDYLAB_MCP 使用"]
  end
  learner --> sub
  learner --> proj
  learner --> kvW
  agentId --> kvR
  agentId -->|"PAT で認証"| svc
  svc --> role
  svc --> pol
  role --> data
```

### 5.3 Snowflake のロール・ユーザー・認証

| 対象 | 名前 | 設定 | 理由 |
|---|---|---|---|
| 人のユーザー | `<snowflake-admin-user>` | トライアル作成時の管理者。Snowsight＋MFA。ACCOUNTADMIN で初期設定（自宅 PC）と PAT の発行（踏み台） | セットアップ用。ネットワークポリシーは適用しない（ポリシーはサービスユーザー単位のため、自宅 PC・踏み台のどちらからのログインも制限されない。ロックアウト防止） |
| ロール | `FDYLAB_READER` | `SNOWFLAKE_SAMPLE_DATA` への `IMPORTED PRIVILEGES`、`FDYLAB_WH` の USAGE、`FDYLAB_DB`・`FDYLAB_DB.AGENT` の USAGE、`FDYLAB_MCP` の USAGE、データベースロール `SNOWFLAKE.CORTEX_USER`（必須） | 照会のみの最小権限。`SYSTEM_EXECUTE_SQL` の呼び出しロールには CORTEX_USER 系のデータベースロールが必要（Snowflake の MCP 文書。V-16）。トライアル（カード未登録）で付与可を確認済み（V-23）。`CORTEX_AGENT_USER` は代替 |
| サービスユーザー | `FDYLAB_AGENT_SVC` | `TYPE=SERVICE`、既定ロール `FDYLAB_READER`、パスワードなし | hosted agent 専用の主体 |
| PAT | （名前のみ管理。値は Key Vault） | `ROLE_RESTRICTION=FDYLAB_READER`、有効期限＝学習日数＋4 日（既定 7 日。パラメータシートの P-SF-031。Snowflake 側の既定は 15 日、最大 365 日） | サービスユーザーは `ROLE_RESTRICTION` 必須。短期限で漏えい時の影響を限定 |
| ネットワークルール | `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` | `TYPE=IPV4`、`MODE=INGRESS`、値＝NAT の PIP（`<nat-pip>/32`）。NAT の PIP の確定後に `ALTER NETWORK RULE ... SET VALUE_LIST` で置換（作成済みのルールを再利用。`CREATE OR REPLACE` はポリシー参照中の再実行が未検証のため使わない【要確認：Q-36】） | 固定の送信元 IP のみ許可 |
| ネットワークポリシー | `FDYLAB_NP_AGENT` | 許可リスト＝`FDYLAB_NR_NAT` のみ。**サービスユーザーに適用**（アカウントには適用しない） | サービスユーザーの PAT はネットワークポリシー適用が前提。NAT の PIP 以外からの同じ PAT は拒否。確認は PAT を踏み台の外に持ち出さない方法で行う（AC-08） |

- 認証ヘッダー：`Authorization: Bearer <pat>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN`（MCP の毎リクエスト。事前検証で成功した組み合わせ。後者の要否は【要確認：Q-38】）
- ネットワークポリシーで遮断されたときの HTTP ステータス・エラーコードは未確認【要確認：Q-34】。観測済みのコード：`394400`（PAT の失効・期限切れ）、`390303`（PAT の破損）。遮断と PAT の誤りを応答だけでは区別できない可能性があり、切り分けは `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` の `CLIENT_IP` と `DESC NETWORK RULE` の value_list で行う（§10.5）
- 踏み台 VM も同じ NAT の PIP から出るため、踏み台からは PAT で MCP を呼べる（AC-04 の確認経路。PAT は Key Vault からシェル変数に取得し、ファイルに保存しない）
- 作成・付与の SQL は `snowflake/sql/` に置く。既存オブジェクトを再利用できる冪等な形（`IF NOT EXISTS`、ルールは `ALTER`、Resource Monitor は再作成して使用量をリセットしない）とする

### 5.4 Key Vault のシークレット

| シークレット名 | 内容 | 投入者・経路 | 読み取り主体 | 有効期限 |
|---|---|---|---|---|
| `snowflake-pat` | `FDYLAB_AGENT_SVC` の PAT | 学習者が踏み台 VM で発行から投入まで完結（下表。Key Vault は PNA 無効のため自宅 PC からは投入不可） | hosted agent の実行 ID | PAT の有効期限に合わせて設定 |

PAT の発行から Key Vault への投入まで（踏み台 VM で完結）：

| 順 | 操作 | 場所 | 秘密情報の扱い |
|---|---|---|---|
| 1 | ネットワークルール・ポリシーを `FDYLAB_AGENT_SVC` に適用済みであることを確認（サービスユーザーの PAT はポリシーなしでは発行・使用できない） | 自宅 PC または踏み台（Snowsight） | — |
| 2 | 踏み台の Edge で Snowsight に管理者ユーザー（MFA）でログインし、`FDYLAB_AGENT_SVC` の PAT を発行（`ROLE_RESTRICTION=FDYLAB_READER`、有効期限はパラメータ） | 踏み台 | 値は発行ダイアログでのみ表示され再表示できないため、その場でコピー。PAT は 128 文字超の JWT 形式のため、投入後に長さとドット 2 個を確認（手順 3） |
| 3 | 同じ踏み台の PowerShell で `Read-Host -AsSecureString` で受け取り、Key Vault の REST API（`PUT {vaultUri}secrets/snowflake-pat?api-version=7.4`、本文は `value` と `attributes.exp`、トークンは `az account get-access-token --resource https://vault.azure.net`）で `snowflake-pat` に登録 | 踏み台 | `az keyvault secret set --value` は値がプロセス引数に出るため使わない。値をコマンドラインに直接書かず、ファイルに保存しない。投入後に値を表示せず「長さ > 128 かつ `.` が 2 個」を確認 |
| 4 | 変数を消去し、クリップボード履歴（Win+V）が無効であることを確認してクリップボードを消去、PowerShell セッションを終了 | 踏み台 | 自宅 PC・リポジトリ・ファイルに PAT が存在しない状態（AC-06） |

- 踏み台は NAT の PIP から出るため、発行時の送信元 IP もネットワークポリシーの許可範囲に入る
- PAT の再発行（失効・期限切れ）も同じ手順。旧 PAT は Snowsight で失効

- Snowflake の MCP サーバー URL・アカウント URL は秘密情報ではないため、hosted agent の環境変数で渡す（§6.6）
- hosted agent の egress ポリシーの `secretRef`（ヘッダー注入）は Key Vault のパブリック端点が必須のため使わない。コードで MI により取得

### 5.5 踏み台 VM の管理者パスワード

| 項目 | 設計 |
|---|---|
| 渡し方 | Bicep のセキュアパラメータ（`@secure()`）としてデプロイ時に入力。パラメータファイル・リポジトリに書かない |
| 保存先 | 学習者のパスワードマネージャー。PNA 無効の Key Vault にも ARM（Bicep）からシークレットを作成できる（管理プレーンは Key Vault のファイアウォール規則の対象外）が、秘密値を IaC・デプロイ履歴に載せないため採用しない |
| 期限 | 学習期間のみ。全削除で VM ごと破棄 |

---

## 6. Foundry 設計

### 6.1 Foundry アカウント

| 項目 | 値 | 備考 |
|---|---|---|
| 名前 | `aif-fdylab-jpe-<sfx>` | グローバル一意（名前 2〜64 文字）。略語 `aif` は CAF 準拠 |
| 種別・SKU | テンプレート 11 の値を踏襲 | D-14 |
| リージョン | Japan East | hosted agent・Private VNet とも Japan East 対応 |
| パブリックネットワークアクセス | Disabled | R-N01 |
| ネットワーク注入 | `networkInjections.scenario='agent'`、サブネット＝`snet-agent` | **アカウント作成時のみ設定可**。後付け・変更・付け替え不可 |
| Agent 365 テレメトリ | 無効化（`a365LoggingEnabled=false`） | アカウントの API を `2026-03-15-preview` にして設定（テンプレート 11 にはない）。他リソースとの API 互換は【要確認：Q-42】。根拠は 99_verification-log V-12、V-25 |
| 組み合わせの成立 | Basic 構成＋BYO VNet 注入＋hosted agent の 3 つを同時に満たす明記はない【要確認：Q-02】 | IC-01・IC-06 で確認。不成立時は Standard 構成（EXT-01）へ切り替え（アカウント再作成） |
| 作成手段 | Bicep（テンプレート 11 改変版）。ポータルの作成フローは VNet 注入時に BYO 3 リソースを要求するため使わない | D-14 |
| 事前登録するリソースプロバイダー | `Microsoft.CognitiveServices`、`Microsoft.KeyVault`、`Microsoft.Network`、`Microsoft.App`、`Microsoft.ContainerService`、`Microsoft.MachineLearningServices` ほかテンプレートの前提 | `Microsoft.App`／`Microsoft.ContainerService` 未登録だとアカウントが Failed のまま残る |

### 6.2 Foundry プロジェクト

| 項目 | 値 |
|---|---|
| 名前 | `proj-fdylab-jpe` |
| エンドポイント | `https://<account>.services.ai.azure.com/api/projects/proj-fdylab-jpe`（PE 経由でのみ到達） |
| データの保存先 | Microsoft 管理ストレージ（Basic 構成。会話は 60 日で自動削除） |
| 接続 | §6.5 |

### 6.3 capability host

| 項目 | 設計 | 理由 |
|---|---|---|
| アカウント capability host | ネットワーク注入の指定によりプラットフォームが暗黙作成 | Basic 構成の既定 |
| プロジェクト capability host | 作らない（テンプレート 11 の `createProjectCapabilityHost=false` 既定を維持） | Basic 構成では BYO 接続がない。Foundry の MCP ツール（データプロキシ経由）は使わない（EXT-06） |
| 変更 | 不可（更新できず、削除・再作成のみ） | 構成変更はアカウント再作成で対応（EXT-01 への切り替えを含む） |
| 作成所要時間 | 【要確認：Q-01】（Standard 構成では 30〜35 分の記載） | IC-02 で記録 |

### 6.4 モデルデプロイ

| デプロイ名 | モデル | 版 | デプロイ種別 | 容量 | 退役日 | 用途 |
|---|---|---|---|---|---|---|
| `gpt-5.4-mini` | gpt-5.4-mini | 2026-03-17 | Global Standard | パラメータ（クォータは【要確認：Q-14】） | 2027-09-21 | E2 の SQL 生成、E3 の要約 |

- 埋め込みモデルは使わない（RAG なし。D-15、D-17）
- Global Standard のため推論の処理地は国外になり得る（R-N08）
- 代替モデル（退役・クォータ不足時）：gpt-5.4-nano（同日退役、最安志向）ほか。選定理由は [ADR-017](adr/ADR-017-model-selection.md)
- Agent Service のツール対応表で gpt-5.4 系の Function 列が No と表示される件は、E2 がモデルの tool calling に依存しない設計で回避（§8.3。【要確認：Q-23】）
- 全削除時はモデルデプロイを先に削除（アカウント削除後のクォータ解放が遅れるため。§12.4）

### 6.5 接続（connection）

| 接続 | 種類 | 用途 | 採否 |
|---|---|---|---|
| Application Insights | アカウントの接続（`category: AppInsights`、`authType: ApiKey`。テンプレート 11 の定義を流用） | hosted agent のトレース送信。プラットフォームが接続から `APPLICATIONINSIGHTS_CONNECTION_STRING` を注入する条件。注入は IC-06 後にトレースで確認【要確認：Q-44】 | 採用 |
| Snowflake MCP | プロジェクト接続（Custom keys） | Foundry の MCP ツールから呼ぶ方式 | **不採用**（MAF のコードから直接呼ぶ。D-16。拡張 EXT-06） |
| Cosmos DB／Storage／AI Search | capability host の BYO 接続 | Standard 構成 | 不採用（EXT-01） |

### 6.6 hosted agent の設定

| 項目 | 値 | 備考 |
|---|---|---|
| 名前 | `agent-fdylab-sql` | |
| デプロイ方式 | ソースコードデプロイ（zip）。ACR なし | D-04 |
| ランタイム | `python_3_13` | |
| ビルド方式 | `remote_build`（既定）。失敗時は `bundled`（依存同梱） | `remote_build` の PyPI 取得経路は【要確認：Q-07】 |
| デプロイ手段 | 踏み台 VM から azd 1.37.0 以上（拡張 `azure.ai.agents`。メタパッケージ `microsoft.foundry`）の `azd ai agent init`／`azd deploy`（または `azd up`）、または SDK（`azure-ai-projects` 2.3.0 以降） | PNA 無効のため VNet 内から実行。`azd down` は既存プロジェクトに接続した環境では何も削除しない（全削除は §12.4） |
| 定義ファイル | `azure.yaml` 1 本（`host: azure.ai.agent`、`codeConfiguration`） | `agent.yaml`／`agent.manifest.yaml` は非推奨で使わない。`entryPoint` の表記と `endpoint: ${VAR}` の展開は【要確認：Q-40】 |
| ホスティングパッケージ | `agent-framework-foundry-hosting-responses==1.0.0rc2`（共有の `agent-framework-foundry-hosting==1.0.0rc1` を自動導入）、`agent-framework-foundry==2.1.0`、`agent-framework-core==1.29.0`（RC。構築日に PyPI で再確認して固定） | 旧 `azure-ai-agentserver-agentframework`・`agent-framework-azure-ai` は使わない |
| プロトコル | Responses | プレイグラウンド・Responses API から呼び出し |
| CPU／メモリ | 1 vCPU／2 GiB | 組み合わせは固定 7 段階（0.25／0.5 GiB〜16／32 GiB）。縮小は応答速度とのトレードオフ（任意の削減策） |
| アイドルタイムアウト | 15 分（既定。範囲 2〜240 分。パラメータ） | `azure.yaml` では `sessionConfiguration.idleTimeoutSeconds`（120〜14,400 秒）。短縮すると費用減、再開時の待ちが増える |
| 同時セッション | 学習者 1 人の利用を想定（上限は既定値のまま） | |
| TLS | 検証を有効のまま。CA を固定せず、注入される `SSL_CERT_FILE`／`REQUESTS_CA_BUNDLE` を尊重 | egress プロキシが独自 CA を提示する場合がある |

環境変数（`azure.yaml` の `env` で設定するもの。最大 77 個）：

| 変数名 | 内容 | 秘密情報 |
|---|---|---|
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | `gpt-5.4-mini`（Foundry はモデル名を注入しない） | いいえ |
| `PYTHONNOUSERSITE` | `1`（公式推奨） | いいえ |
| `ENABLE_SENSITIVE_DATA` | `false`（プロンプト本文をトレースに記録しない） | いいえ |
| `KEY_VAULT_URI` | `https://<keyvault>.vault.azure.net/` | いいえ |
| `SNOWFLAKE_PAT_SECRET_NAME` | `snowflake-pat` | いいえ（名前のみ） |
| `SNOWFLAKE_MCP_URL` | `https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP` | いいえ |
| `SNOWFLAKE_MCP_SQL_TOOL` | MCP サーバー定義のツール名（§7.5） | いいえ |
| `SQL_MAX_ROWS` | 結果行数の上限（既定 100） | いいえ |
| `WORKFLOW_TIMEOUT_SEC` | ワークフロー全体の上限（既定 240。§8.2） | いいえ |
| `WORKFLOW_MODE` | `sql`（既定）／`diag`（最小エージェント：Key Vault から PAT を取得し MCP で `SELECT CURRENT_IP_ADDRESS()` を実行。LLM を呼ばない。IC-04〜IC-07 用）／`cortex_analyst`（任意。§8.6） | いいえ |

プラットフォームが注入する変数（予約名。自分では設定しない。設定するとバージョン作成が失敗し得る）：

| 変数名 | 内容 |
|---|---|
| `FOUNDRY_PROJECT_ENDPOINT` | プロジェクトのエンドポイント |
| `FOUNDRY_*`、`AGENT_*`、`PORT`、`HOME` ほか | エージェント名・版・セッション ID、Agent ID のクライアント ID など |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | App Insights の接続文字列。アカウントの App Insights 接続（§6.5）がある場合のみ注入。機微情報として扱いログに出さない |

### 6.7 テンプレート 11 からの改変点

| # | 改変 | 理由 | 関連 |
|---|---|---|---|
| 1 | `enableContainerRegistry=false` | ソースコードデプロイで ACR 不要（既定 true は Premium ACR を作成） | D-04 |
| 2 | NAT Gateway＋静的 PIP を追加し、snet-agent・snet-jumpbox に関連付け | 固定送信元 IP、既定の送信アクセスに依存しない | D-12 |
| 3 | snet-jumpbox、Bastion Developer、踏み台 VM を追加 | PNA 無効後のデータプレーン操作 | D-07 |
| 4 | Key Vault（PNA 無効）＋PE＋`privatelink.vaultcore.azure.net` を追加 | PAT の閉域保管 | D-20 |
| 5 | `application-insights.bicep`（Log Analytics＋App Insights＋アカウントの接続 `category: AppInsights`）を流用し、取り込みをパブリックにする（`publicNetworkAccessForIngestion` を有効）。AMPLS（`monitor-private-link-scope.bicep`）と Monitor 用 PE・DNS ゾーン 4 個は取り込まない | トレース。D-18 に合わせ取り込みは閉域化しない | D-18 |
| 6 | アドレスを 10.1.0.0/22 系に変更（予備 172.16.0.0/22） | D-13 | D-13 |
| 7 | 名前を命名規約に合わせ、接尾辞 `<sfx>` をパラメータ化 | 再作成時の衝突回避 | D-09 |
| 8 | VNet・サブネットの API バージョンを更新し、NAT の関連付けと `defaultOutboundAccess=false` を明示 | 2026-03-31 以降の API では新規 VNet のサブネットが既定でプライベート | D-12 |
| 9 | アカウントの API を `2026-03-15-preview` にして `a365LoggingEnabled=false` を設定 | Agent 365 テレメトリの無効化（§6.1） | — |
| 10 | `targetScope='subscription'` とし、RG・予算も作成。what-if は `az deployment sub what-if` | 全削除で RG ごと消せる、予算の一括管理 | D-09 |
| 11 | 既存 VNet・既存 DNS ゾーン・ACR の分岐とモジュールを削除（新規作成のみ） | 単一 VNet の学習用途で不要（YAGNI） | D-13 |
| 12 | Foundry の PE をモデルデプロイの後に作成し、DNS ゾーングループの設定名を明示 | アカウントのプロビジョニング競合の回避 | D-14 |
| 13 | RG に `managedBy` タグを付与 | destroy が対象 RG を検証して誤削除を防ぐ | D-09 |
| 14 | `nsg-fdylab-jumpbox-jpe` に Deny-Agent-Inbound（優先度 100）を追加（§4.3） | エージェントから踏み台への到達を遮断 | D-07 |

- 参照元 URL・ライセンス・改変点の記録は [ADR-014](adr/ADR-014-iac-base-template-11.md)

---

## 7. データ設計

### 7.1 採用しないデータストア

| データストア | 現行で不要な理由 | 拡張時の扱い |
|---|---|---|
| Cosmos DB | Basic 構成では会話・スレッドを Microsoft 管理ストレージに保存 | EXT-01：サーバーレスで BYO。プロジェクト capability host の接続先、PE・DNS ゾーン・プロジェクト MI へのロールが追加 |
| Blob（Storage） | 用語集は hosted agent のパッケージに同梱（§7.3） | EXT-01：エージェントのファイル保存先。EXT-09：用語集の原本置き場（インデクサーの入力） |
| AI Search | RAG を使わない。Basic 構成では不要 | EXT-01：ベクトルストア（Standard 構成で必須）。EXT-09：用語集のインデックス（埋め込みモデル、共有プライベートリンクが追加） |

### 7.2 エージェントのデータの保存先

| データ | 保存先 | 保持 | 備考 |
|---|---|---|---|
| 会話（Responses） | Foundry（Microsoft 管理ストレージ） | 60 日で自動削除 | アカウント削除で破棄 |
| セッション（`$HOME`、`/files`） | プラットフォーム管理のセッションストレージ | セッション単位 | 用語集は読み取り専用で利用し、書き込まない |
| トレース・ログ | Log Analytics | 30 日 | §10 |
| Snowflake の照会結果 | 保存しない（応答本文のみ） | — | `QUERY_HISTORY` は Snowflake 側に残る |

### 7.3 用語集・データ定義の同梱方式

| 項目 | 設計 |
|---|---|
| 正本 | リポジトリの `data/glossary/`（Markdown） |
| 同梱 | deploy-agent がデプロイ直前に `data/glossary/*.md` を `app/workflow/glossary/` にコピーしてからデプロイ。コピー先はリポジトリ直下の `.gitignore` で除外（azd の zip に含めるため `app/workflow/.gitignore` には書かない。zip への包含は【要確認：Q-49】）。正本は `data/glossary/` のみ |
| ファイル構成 | `glossary.md`（業務用語：売上高、地域、納期遅れ、市場セグメント、注文額、返品率 等）、`tables.md`（TPCH_SF1 の 8 テーブルの列定義・結合キー・データ範囲 1992〜1998 年） |
| 用語の書式 | 1 用語 1 見出し。項目は「用語」「定義」「対応テーブル／列」「計算式」「例」 |
| 読み込み | hosted agent の起動時に 1 回読み込みメモリに保持。E1 で質問語との文字列一致により該当用語を抽出し、該当なしの場合は全文を渡す |
| サイズの目安 | TPC-H 8 テーブル規模で全文をプロンプトに入れても問題ない大きさ【推測：Q-22】。実装時にトークン数を計測 |
| 更新 | ファイルを修正して再デプロイ |

用語の記述例：

| 項目 | 内容 |
|---|---|
| 用語 | 売上高 |
| 定義 | 割引後の明細金額の合計 |
| 対応テーブル／列 | `LINEITEM.L_EXTENDEDPRICE`、`LINEITEM.L_DISCOUNT` |
| 計算式 | `SUM(L_EXTENDEDPRICE * (1 - L_DISCOUNT))` |
| 例 | 地域別は `ORDERS`→`CUSTOMER`→`NATION`→`REGION` で結合 |

### 7.4 Snowflake のオブジェクト

| 種別 | 名前 | 設定 |
|---|---|---|
| ウェアハウス | `FDYLAB_WH` | X-Small（1 クレジット/時）、`AUTO_SUSPEND=60`、`AUTO_RESUME=TRUE` |
| データベース／スキーマ | `FDYLAB_DB`／`FDYLAB_DB.AGENT` | MCP サーバー・（任意）semantic view の置き場 |
| サンプルデータ | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` | 共有 DB。`FDYLAB_READER` に `IMPORTED PRIVILEGES` を付与 |
| ロール | `FDYLAB_READER` | §5.3（`SNOWFLAKE.CORTEX_USER` の付与を含む） |
| サービスユーザー | `FDYLAB_AGENT_SVC` | §5.3 |
| ネットワークルール／ポリシー | `FDYLAB_DB.AGENT.FDYLAB_NR_NAT`／`FDYLAB_NP_AGENT` | §5.3 |
| MCP サーバー | `FDYLAB_DB.AGENT.FDYLAB_MCP` | §7.5 |
| Resource Monitor | `FDYLAB_RM` | §11.2 |
| （任意）semantic view | `FDYLAB_DB.AGENT.TPCH_SV` | R-F06 採用時のみ（§8.6） |
| （任意）Budgets | アカウントの Budgets | Cortex 使用時のみ（§11.2） |

- エディション：Enterprise のトライアル、Azure Japan East（作成後変更不可。トライアルでは Standard／Enterprise／BC を選択可）
- 事前検証でオブジェクトを作成済みの場合は再利用する（作成 SQL は冪等）

### 7.5 MCP サーバー仕様

| 項目 | 値 |
|---|---|
| 作成構文 | `CREATE MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP FROM SPECIFICATION $$ <yaml> $$` |
| ツール | 1 個：種別 `SYSTEM_EXECUTE_SQL`、`config: { read_only: true, query_timeout: 45（§8.2 の時間予算から算出）, warehouse: "FDYLAB_WH" }`。Snowflake 側の既定値は文書で未確認のため必ず明示（公式の設定例は 600）。ツール名は仕様 YAML で定義（`fdylab_sql`）。SQL の引数名は `sql`（string）。応答は JSON で `result_set.data`（行の配列）、`resultSetMetaData`、`query_id` を含む。`tools/list` は `initialize` なしでも HTTP 200（事前検証）。値はパラメータシートで管理 |
| URL | `https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP`（ホスト名のアンダースコアはハイフンに置換） |
| プロトコル | MCP 2025-11-25、tools のみ（resources・prompts・sampling なし） |
| 認証 | `Authorization: Bearer <pat>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN`（§5.3） |
| 制約 | `tools/call` は 15 分でタイムアウト、SQL 応答は 250 KB で切り詰め、1 サーバー最大 50 ツール、動的クライアント登録なし |
| トライアルでの可否 | トライアル（カード未登録）で `CREATE MCP SERVER` と MCP 経由の SQL 実行が可能（事前検証で確認）。障害時の代替は Python コネクタ（D-16） |

---

## 8. ワークフロー設計

### 8.1 Executor・Edge（F-05）

```mermaid
flowchart TD
  start(["開始 質問テキスト"])
  e1["E1 用語集参照<br/>同梱 Markdown から関連定義を抽出"]
  e2a["E2a SQL 生成<br/>モデル gpt-5.4-mini"]
  e2v{"SQL 検証<br/>SELECT のみ・単文・行数上限"}
  e2b["E2b MCP 照会<br/>SYSTEM_EXECUTE_SQL"]
  e2r{"SQL エラー<br/>再生成は 1 回まで"}
  e3["E3 要約<br/>回答本文と参照元"]
  err["エラー応答<br/>原因と次の操作を提示"]
  done(["出力 Markdown の回答"])
  cortex["E2' Cortex Analyst<br/>任意 R-F06"]
  start --> e1
  e1 --> e2a
  e2a --> e2v
  e2v -->|"合格"| e2b
  e2v -->|"不合格"| e2r
  e2b -->|"成功"| e3
  e2b -->|"SQL エラー"| e2r
  e2b -->|"認証・接続エラー"| err
  e2r -->|"再試行可"| e2a
  e2r -->|"上限到達"| err
  e3 --> done
  err --> done
  e1 -.->|"WORKFLOW_MODE=cortex_analyst"| cortex
  cortex -.-> e3
```

- Executor は MAF ワークフローの処理単位、Edge はその間の状態の受け渡し。E1→E2→E3 は順次実行（R-F02）
- 公開方式：`ResponsesWorkflowHostServer(workflow=<ファクトリ>, parse_input=<関数>)`（`agent_framework.foundry`）。ワークフローはリクエストごとに組み立てるファクトリで生成し（MCP 接続・資格情報・クライアントもファクトリ内で生成）、ワークフロー名と Executor ID は固定。入力はプレイグラウンドの自由文（`str`）、出力は `ctx.yield_output(str)` のテキスト。`workflow.as_agent()` を `ResponsesHostServer` に渡す旧方式は RC で拒否されるため使わない。`str` 入出力のプレイグラウンド表示は IC-06 で確認
- Executor は `Executor` サブクラス＋`@handler`、Edge は `WorkflowBuilder.add_edge`、次段へは `ctx.send_message`

### 8.2 各ステップ

| ステップ | 入力 | 出力 | プロンプト方針 | エラー処理 | タイムアウト |
|---|---|---|---|---|---|
| E1 用語集参照 | 質問テキスト | 関連する用語定義（Markdown 抜粋）、該当用語名の一覧 | モデルを使わない（決定的な文字列一致）。該当なしなら全文 | ファイル読み込み失敗は起動時に検出して起動失敗（Fail Fast） | — |
| E2a SQL 生成 | 質問、E1 の定義、`tables.md` | SQL 1 文、使用テーブル、使用用語（構造化出力：JSON） | システムプロンプトで「Snowflake SQL、`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の完全修飾名、SELECT のみ、`LIMIT <SQL_MAX_ROWS>` を付ける、用語集の計算式を優先」を指示。前回の SQL エラーがあれば併せて渡す | JSON の解析失敗は再生成（E2a の再生成は理由を問わず合計 1 回） | 30 秒 |
| SQL 検証 | E2a の SQL | 合否 | — | §8.5 の規則に違反したら E2a に差し戻し（E2a の再生成の合計 1 回に含める） | — |
| E2b MCP 照会 | 検証済み SQL | 結果行（列名付き）、実行 SQL | — | E2b の再実行は理由を問わず合計 1 回：SQL エラー（エラー文を E2a に返して再生成後に再実行）、接続失敗・タイムアウト、401（Key Vault から PAT を再取得して再実行）のいずれか。再実行後も 401、または 403 はネットワークポリシーによる遮断か PAT の失効として即時エラー応答（エラーコードをトレースに記録。遮断時のコードは【要確認：Q-34】） | 50 秒（`query_timeout` 45 秒＋通信 5 秒） |
| E3 要約 | 質問、結果行、E1 の定義、実行 SQL | 回答本文（Markdown）＋参照元節 | 「結果の数値を改変しない、結果にない値を推測しない、用語は用語集の定義で説明、日本語」 | モデル呼び出し失敗は 1 回だけ再試行、失敗時は結果表をそのまま返す | 30 秒 |

時間予算（再試行をすべて使い切った最悪の場合）：

| 処理 | 1 回の上限（秒） | 最大回数 | 最大合計（秒） |
|---|---|---|---|
| Key Vault からの PAT 取得 | 10 | 2（初回＋401 時の再取得） | 20 |
| E1 用語集参照 | —（メモリ内の文字列一致） | 1 | 0 |
| E2a SQL 生成 | 30 | 2（初回＋再生成 1 回） | 60 |
| E2b MCP 照会 | 50 | 2（初回＋再実行 1 回） | 100 |
| E3 要約 | 30 | 2（初回＋再試行 1 回） | 60 |
| **合計** | | | **240** |

- ワークフロー全体の上限は 240 秒（`WORKFLOW_TIMEOUT_SEC`）。hosted agent の `proxy_timeout`（約 5 分＝300 秒）に対し 60 秒の余裕を残し、超過時はエラー応答を返す
- 1 質問の応答目安は 60 秒（R-N10。再試行なしの通常経路。【推測：Q-25】）。各上限は P- で確定
- 例外は握りつぶさず、トレースに記録したうえで利用者向けの短いメッセージに変換

### 8.3 ツール定義

| 項目 | 設計 |
|---|---|
| MCP クライアント | MAF の `MCPStreamableHTTPTool`（`url=SNOWFLAKE_MCP_URL`、`static_headers` に `Authorization: Bearer <pat>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN`、`load_prompts=False`、`allowed_tools` でツールを限定）。リクエストごとにファクトリ内で生成。`call_tool(<ツール名>, sql=<SQL>)` で LLM を介さず直接呼ぶ |
| PAT の取得 | Key Vault から MI で取得（`KEY_VAULT_URI`、`SNOWFLAKE_PAT_SECRET_NAME`）。プロセス内にキャッシュし、401 時に 1 回だけ再取得（E2b の再実行 1 回に含める。§8.2） |
| 呼び出し方 | **モデルの tool calling に依存しない**。E2a でモデルが SQL を生成し、E2b のコードが MCP の `tools/call` を決定的に実行 |
| 理由 | Agent Service のツール対応表で gpt-5.4 系の Function 列が No と表示される件の回避、SQL の事前検証、トレースの見やすさ【要確認：Q-23】 |
| 代替 | MCP の障害時は `snowflake-connector-python` で同じ SQL を実行する関数に差し替え（E2b のみ置換。インターフェースは同じ） |

### 8.4 応答の形式

```text
<回答本文（日本語、要点を先に。数値は結果どおり）>

<結果表（Markdown の表、最大 20 行）>

### 参照元
- 用語集：売上高、地域
- テーブル：SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.LINEITEM、ORDERS、CUSTOMER、NATION、REGION
- 実行 SQL：
  SELECT ...
```

- 参照元はテキストで本文に含める（R-F05。M365 公開時は引用機能が使えないため、拡張時も同じ形式で通用）

### 8.5 安全策

| 対策 | 内容 |
|---|---|
| 読み取り専用 | MCP ツールは `read_only: true`、ロール `FDYLAB_READER` は参照権限のみ（二重化） |
| SQL の検証 | 先頭が `SELECT` または `WITH`、セミコロンで区切られた複数文を拒否、DDL・DML のキーワードを拒否。バックスラッシュ、`$`（`$$` で囲む文字列を含む）、引用符付き識別子を拒否。禁止リスト（`SNOWFLAKE.`、`CORTEX.`、`AI_*(` などの AI 関数と旧来の Cortex 関数名（`COMPLETE(`、`SUMMARIZE(`、`EMBED_*` ほか）、`SYSTEM$`、`INFORMATION_SCHEMA`、`ACCOUNT_USAGE`、`GENERATOR`、`RESULT_SCAN`、`GET_PRESIGNED_URL` ほか）を含む SQL を拒否。末尾が単純な `LIMIT k` でなければ外側を `SELECT * FROM (...) LIMIT <SQL_MAX_ROWS>` で包む。最終防御は `read_only` とロール権限（検証は補助） |
| エラー本文 | Snowflake・MCP のエラー本文は利用者に出さず、短いメッセージに変換する（詳細はトレースに記録） |
| 行数・サイズ | `SQL_MAX_ROWS`（既定 100）。応答は 250 KB で切り詰められる前提で要約 |
| 秘密情報 | PAT をログ・トレース・応答に出さない。ヘッダーをログに記録しない |
| TLS | 検証を無効化しない |

### 8.6 Cortex Analyst を追加する場合（任意。R-F06、D-19）

| 項目 | 設計 |
|---|---|
| 位置づけ | 基本フロー（AC-01〜AC-15）が完成した後の任意ステップ。受け入れ基準に含めない（OPT-01 で確認） |
| Snowflake 側 | semantic view `FDYLAB_DB.AGENT.TPCH_SV` を作成し、同じ MCP サーバーに `CORTEX_ANALYST_MESSAGE` ツールを追加（`CREATE OR REPLACE MCP SERVER` で再定義） |
| 前提 | トライアルはカード登録まで AI 機能が無効。Japan East はネイティブ提供がなく、クロスリージョン推論（`CORTEX_ENABLED_CROSS_REGION`。Azure 向けの値は `AZURE_US`／`AZURE_EU` で JP なし）が必要【要確認：Q-17】 |
| 権限 | `FDYLAB_READER` に semantic view の SELECT を追加 |
| ワークフロー | `WORKFLOW_MODE=cortex_analyst` のとき、E2a・E2b の代わりに E2'（Cortex Analyst ツールの呼び出し）を実行し、E3 は共通 |
| 費用 | 67 クレジット／1,000 メッセージ（SQL 実行分のウェアハウス費用は別）。Snowflake Budgets で監視（§11.2） |
| 比較の観点 | 同じ質問で生成 SQL・数値・応答時間を基本フローと比較し記録 |

---

## 9. 利用画面（プレイグラウンド）と M365 連携（拡張）

### 9.1 現行：踏み台ブラウザーのプレイグラウンド

| 項目 | 設計 |
|---|---|
| 画面 | 踏み台 VM の Edge で Foundry ポータル（`ai.azure.com`）を開き、プロジェクト → エージェント → プレイグラウンドで `agent-fdylab-sql` と対話 |
| 前提の確認 | 踏み台で `nslookup <account>.services.ai.azure.com` がプライベート IP（10.1.1.x）を返すこと |
| 可否 | プレイグラウンドで hosted agent と対話できるかは【要確認：Q-03】（IC-06） |
| 代替 | 踏み台から Responses API を Python／curl で呼ぶ（エンドポイントは §6.2、トークンは `az account get-access-token --resource https://ai.azure.com`） |
| 使えないもの | Preview Web アプリ（PNA 無効時は 403 の仕様） |
| 必要な権限 | §5.2（学習者に Foundry Project Manager） |

### 9.2 拡張：M365 Copilot Chat・Teams（EXT-02）

| 項目 | 設計の要点 |
|---|---|
| 前提 | M365 ライセンス（Business Basic の月契約を想定。価格・試用は【要確認：Q-16】）、同じ Entra テナントのユーザー |
| 公開方式 | PNA 無効ではポータル公開不可（403）。踏み台から REST で実行：① `az account get-access-token --resource https://ai.azure.com` → ② `PATCH {endpoint}/agents/{agent_name}?api-version=v1`（`Content-Type: application/merge-patch+json`）で `agent_endpoint.protocol_configuration.activity.enable_m365_public_endpoint: true` と認可スキームを設定 → ③ `POST {endpoint}/agents/{agent_name}/microsoft365/publish?api-version=v1`（`performBotRegistration: true`） |
| 置換の注意 | PATCH は `protocol_configuration`・`authorization_schemes` を置換するため、`responses` と `AzureRbac` を必ず併記 |
| スコープ | `publishScope: "Shared"`（ポータル表記 Just you。管理者承認不要、認可スキーム `BotServiceRbac`）。`Tenant` は管理者承認が必要。扱いは【要確認：Q-16】 |
| Azure Bot Service | リソースを作らない（直接登録） |
| 受信経路 | M365 → インターネット → Foundry 管理の Activity Protocol ルート（送信元 IP 照合＋トークン検証）→ エージェント。Responses・管理 API は非公開のまま。VNet 側の公開 IP・DNAT・Firewall 規則は不要 |
| 制約と対処 | ストリーミング非対応（Responses 変換時）→ 応答は一括。引用非対応 → 参照元を本文に記載（§8.4、現行と同じ）。ファイルアップロード・画像生成は M365 で不可 |
| 再公開 | Foundry アカウント・エージェントを再作成すると再公開が必要になる可能性。学習期間中は常設（D-09）のため影響は再構築時のみ |
| Teams | 同じ公開操作で Teams にも表示（別手順なし） |
| 追加費用 | M365 ライセンスのみ（最短 1 か月分）。Copilot Chat の従量課金はテナントデータ未使用のため発生しない |

拡張時のシーケンス（F-08）：

```mermaid
sequenceDiagram
  autonumber
  actor User as 学習者
  participant M365 as M365 Copilot Chat または Teams
  participant Route as Foundry 管理の Activity ルート
  participant Agent as hosted agent MAF
  participant Ext as Key Vault・モデル・Snowflake MCP
  User->>M365: エージェントに質問
  M365->>Route: Activity をインターネット経由で送信
  Note over Route: 送信元 IP の照合、トークン検証、認可スキーム BotServiceRbac
  Route->>Agent: Responses に変換して呼び出し
  Agent->>Ext: E1 → E2 → E3（現行と同じ経路）
  Ext-->>Agent: 結果
  Agent-->>Route: 回答（参照元を本文に記載）
  Route-->>M365: Activity に変換して返信（ストリーミングなし）
  M365-->>User: 回答を表示
```

### 9.3 拡張：自作 Web（EXT-07）

| 案 | 設計の要点 | 評価 |
|---|---|---|
| 踏み台 VM 上で起動 | Streamlit 等を踏み台で起動し、Responses API を PE 経由で呼ぶ。追加リソースなし | プレイグラウンドの補助。API の呼び方の学習に有効 |
| App Service＋VNet 統合 | App Service から VNet 統合で Foundry の PE に到達。Entra 認証と公開範囲の設計が必要 | 本格的な閉域 Web。費用は単価未取得【要確認：Q-26】 |

---

## 10. 監視・ログ設計

### 10.1 構成

| 項目 | 設計 |
|---|---|
| 構成 | Application Insights `appi-fdylab-jpe`（ワークスペースベース）→ Log Analytics `log-fdylab-jpe` |
| 取り込み経路 | hosted agent → NAT → App Insights の取り込み端点（パブリック、外向きのみ）。AMPLS は使わない（D-18） |
| トレース | MAF・ホスティングパッケージの OpenTelemetry 計装。加えてアプリで E1・E2a・E2b・E3 のスパンを作成（名前：`fdylab.e1.glossary`、`fdylab.e2a.sqlgen`、`fdylab.e2b.mcp`、`fdylab.e3.summarize`） |
| スパンの属性 | 質問 ID、ステップ名、所要時間、結果行数、SQL のハッシュ（SQL 本文は応答に含めるためトレースには記録しない）、エラー種別。PAT・ヘッダーは記録しない |
| 保持期間 | 30 日（R-N11） |
| 取り込み上限 | 無料枠 5 GB/月以内を目安。日次上限（daily cap）をパラメータで設定（既定 0.2 GB/日） |

### 10.2 診断設定

| 対象 | 送信先 | カテゴリ | 採否 |
|---|---|---|---|
| Foundry アカウント | `log-fdylab-jpe` | 監査・要求ログ（カテゴリグループで指定。名前は P- で確定） | 採用 |
| Key Vault | `log-fdylab-jpe` | 監査ログ | 採用（シークレット取得の主体確認） |
| NAT Gateway | `log-fdylab-jpe` | メトリック | 任意（SNAT 接続数の確認） |
| 踏み台 VM | — | — | 不採用 |

### 10.3 トレースの流れ

| 順 | 内容 |
|---|---|
| 1 | プレイグラウンドからの要求ごとに hosted agent で要求スパンが開始 |
| 2 | E1〜E3 の子スパン、モデル呼び出し・HTTP（MCP、Key Vault）の依存関係スパンを記録 |
| 3 | NAT 経由で App Insights に送信し、Log Analytics の `AppRequests`・`AppDependencies`・`AppExceptions`・`AppTraces` に格納 |

- テーブルへの格納先（独自スパンが `AppDependencies` に入るか等）は計装の版に依存。IC-06 後に KQL で確認【要確認：Q-44】

### 10.4 KQL の例

ステップ別の所要時間（AC-02、AC-14）：

```kusto
AppDependencies
| where TimeGenerated > ago(1d)
| where Name startswith "fdylab."
| summarize count(), avg(DurationMs), max(DurationMs) by Name
| order by Name asc
```

1 回の質問でステップが順に実行されたか（AC-02）：

```kusto
AppDependencies
| where TimeGenerated > ago(1h)
| where Name startswith "fdylab."
| project TimeGenerated, OperationId, Name, DurationMs, Success
| order by OperationId, TimeGenerated asc
```

例外と MCP 呼び出しの失敗：

```kusto
union
  (AppExceptions | project TimeGenerated, OperationId, Kind = "exception", Detail = ExceptionType),
  (AppDependencies
    | where Target has "snowflakecomputing" and Success == false
    | project TimeGenerated, OperationId, Kind = "mcp-failure", Detail = tostring(ResultCode))
| where TimeGenerated > ago(1d)
| order by TimeGenerated desc
```

### 10.5 Snowflake 側の確認

| 確認 | ビュー・関数 | 観点 |
|---|---|---|
| 送信元 IP | `TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 20))` の `CLIENT_IP`（`USE DATABASE` が必要。反映が即時。`SNOWFLAKE.ACCOUNT_USAGE.LOGIN_HISTORY` は遅延があるため使わない） | NAT の PIP と一致（AC-07）、`FDYLAB_AGENT_SVC` のログインが NAT の PIP のみ（AC-08） |
| ネットワークポリシーの適用 | `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC`（`level=USER`）、`DESCRIBE NETWORK POLICY`、`DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の value_list | `FDYLAB_NP_AGENT` が適用され、許可が NAT の PIP のみ（AC-08） |
| 実行 SQL | `QUERY_HISTORY` | MCP 経由の実行、更新系の拒否（AC-04） |
| クレジット | Resource Monitor、ウェアハウスの使用量 | 学習期間の消費 |

---

## 11. コスト設計

### 11.1 予算アラート（Azure）

| 名前 | 金額 | スコープ | 通知 |
|---|---|---|---|
| `budget-fdylab-5000` | 5,000 円／月 | サブスクリプション（`main.bicep` がサブスクリプションスコープで作成） | 実績 80%・100%、予測 100% でメール（宛先は `<notify-email>`） |
| `budget-fdylab-10000` | 10,000 円／月 | サブスクリプション | 同上 |

- 予算は通知のみで自動停止しない。異常時は §12.4 の全削除で止める

### 11.2 Snowflake

| 対象 | 名前 | 設定 |
|---|---|---|
| Resource Monitor | `FDYLAB_RM` | 対象 `FDYLAB_WH`。クレジット上限はパラメータ（既定 5）。Notify 50%・80%、Suspend 100%、Suspend Immediate 110% |
| Budgets | アカウントの Budgets | Cortex Analyst を使う場合のみ（Resource Monitor はウェアハウスのみが対象） |
| トライアル中 | 無償残高 400 USD から消費 | 残高と期限（2027-01-19）を Snowsight で確認（IC-03） |

### 11.3 課金リソースと止め方

費用は [01_requirements.md §8](01_requirements.md) の試算（基準 3 日：常設 72 h・作業 15 h）。単価と根拠は同節を参照。稼働時間・呼び出し回数は【推測：Q-18】。

| リソース | 課金単位 | 3 日の試算 | 止め方 | 確認方法 |
|---|---|---|---|---|
| NAT Gateway＋静的 PIP | 時間＋処理データ量 | 約 580 円 | 終了時に削除 | `az resource list`、Cost Management |
| PE × 2 | 時間 | 約 230 円 | 終了時に削除 | 同上 |
| Private DNS ゾーン × 4 | 月額（日割りか【要確認：Q-09】） | 約 318 円 | 終了時に削除 | 同上 |
| 踏み台 VM（B2s Windows） | 時間（稼働中のみ） | 約 164 円 | **作業外は割り当て解除**、終了時に削除 | VM の電源状態が「割り当て解除済み」（AC-13） |
| 踏み台 OS ディスク（E4） | 月額（存在する限り） | 約 38 円 | 終了時に削除 | 同上 |
| hosted agent | セッションの vCPU・メモリ × 時間（アイドル待機も課金） | 約 323 円 | アイドルタイムアウト（既定 15 分）で自動終了。終了時にエージェント削除 | ポータルのセッション状態 |
| gpt-5.4-mini | トークン | 約 251 円 | 使わなければ 0。終了時にデプロイ削除 | Cost Management |
| Key Vault | 操作回数 | 約 5 円 | 終了時に削除・パージ | 同上 |
| Log Analytics／App Insights | 取り込み量（5 GB/月まで無料） | 0 円 | 終了時に削除 | ワークスペースの使用量 |
| Bastion Developer、VNet、Foundry アカウント・プロジェクト | なし | 0 円 | 終了時に削除 | — |
| Snowflake ウェアハウス | クレジット（秒課金、再開時最低 1 分） | トライアル中 0 円（終了後 Enterprise 約 1,000 円） | `AUTO_SUSPEND=60`、Resource Monitor | Snowsight |
| Snowflake Cortex Analyst（任意） | 67 クレジット／1,000 メッセージ | 使用量次第 | 使わなければ 0。Budgets | Snowsight |
| **Azure 合計** | | **約 1,907 円**（1 日のみの場合 約 694 円） | | |

- 月額目標（5,000〜10,000 円）との比較と削減案は [01_requirements.md §8](01_requirements.md)

---

## 12. 起動・停止・再構築の設計

### 12.1 層の構造

| 層 | 対象 | 作成 | 停止・削除 |
|---|---|---|---|
| 学習期間常設 | §3.1 の全リソース（踏み台 VM を除く）、Snowflake のオブジェクト | 学習開始時に一括作成（スクリプト 1 本） | 学習終了時に一括全削除（パージ含む、スクリプト 1 本） |
| 作業外停止 | 踏み台 VM | 一括作成に含む | 作業終了時に割り当て解除、作業開始時に起動 |

- 日次で作成・削除する層は置かない（推奨構成に時間単価の高いリソースがなく、Foundry の再作成・パージ・SAL 解放待ちの手間に見合わないため。D-09）
- スクリプト：一括作成（deploy）、全削除（destroy、パージ含む）、踏み台の起動・停止（vm-start／vm-stop）、エージェントのデプロイ（deploy-agent、踏み台から実行）。PowerShell と Bash の両方（D-08）。`main.bicep` はサブスクリプションスコープで、RG・予算も作成する

### 12.2 作成順序と全削除順序（F-07）

```mermaid
flowchart TD
  subgraph create["作成 学習開始時"]
    c0["0 既存トライアル・オブジェクトの確認<br/>未作成なら snowflake/sql で作成"]
    c1["1 リソースプロバイダー登録<br/>RG 作成"]
    c2["2 VNet・サブネット・NSG<br/>NAT Gateway・PIP"]
    c3["3 Private DNS ゾーン x4・VNet リンク<br/>Log Analytics・App Insights"]
    c4["4 Foundry アカウント<br/>PNA 無効・ネットワーク注入"]
    c5["5 Foundry PE・プロジェクト<br/>モデルデプロイ・監視接続"]
    c6["6 Key Vault・PE<br/>踏み台 VM・Bastion Developer<br/>学習者の RBAC・予算"]
    c7["7 ネットワークルールの値を<br/>NAT の PIP に ALTER・ポリシー適用確認"]
    c8["8 踏み台の Snowsight で PAT 発行<br/>同じ踏み台から Key Vault に投入"]
    c9["9 踏み台から hosted agent をデプロイ"]
    c10["10 実行 ID に Key Vault Secrets User を付与<br/>反映待ち"]
    c11["11 プレイグラウンドで確認"]
    c0 --> c7
    c1 --> c2 --> c3 --> c4 --> c5 --> c6 --> c7 --> c8 --> c9 --> c10 --> c11
  end
  subgraph destroy["全削除 学習終了時"]
    d0["0 踏み台で hosted agent 削除"]
    d1["1 RG タグ検証・対象一覧"]
    d2["2 モデル・プロジェクト・<br/>Foundry アカウント削除"]
    d3["3 Foundry アカウントのパージ"]
    d4["4 SAL 解放待ち 最大 30 分"]
    d5["5 Key Vault 削除・パージ"]
    d6["6 Log Analytics を<br/>force で完全削除"]
    d7["7 RG 一括削除"]
    d8["8 残存確認 予算は残す"]
    d9["9 Snowflake PAT 失効<br/>ルールをダミー IP に戻す"]
    d0 --> d1 --> d2 --> d3 --> d4 --> d5 --> d6 --> d7 --> d8 --> d9
  end
```

| 順 | 作成ステップ | 実行場所 | 所要時間の目安 | 依存 |
|---|---|---|---|---|
| 0 | 既存トライアル・オブジェクト（ウェアハウス・DB・ロール・サービスユーザー・MCP サーバー・ネットワークルール／ポリシー・Resource Monitor）の存在と期限・残高の確認（IC-03）。再利用し、未作成・期限切れの場合のみ `snowflake/sql/` で作成（期限切れは Q-37） | 自宅 PC（Snowsight） | 数分（作成時は 30 分程度【推測：Q-01】） | なし（Azure と並行可） |
| 1〜3 | プロバイダー登録、RG、ネットワーク、DNS、監視 | 自宅 PC（ARM） | 数分〜十数分【推測：Q-01】 | — |
| 4〜5 | Foundry アカウント（capability host のプラットフォーム作成を含む）、PE、プロジェクト、モデル | 自宅 PC（ARM） | 【要確認：Q-01】（Standard 構成では 30〜35 分の記載） | 2、3 |
| 6 | Key Vault、PE、踏み台 VM、Bastion、学習者の RBAC、予算 | 自宅 PC（ARM） | 十数分【推測：Q-01】 | 2、3 |
| 7 | `ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST` で値を `<nat-pip>/32` に置換し、`FDYLAB_AGENT_SVC` へのポリシー適用を確認 | 自宅 PC（Snowsight） | 数分 | 0、2 |
| 8 | Snowsight（管理者ユーザー）で PAT を発行し、同じ踏み台から Key Vault に投入（§5.4） | 踏み台 VM | 数分 | 6、7 |
| 9 | hosted agent のデプロイ | 踏み台 VM | 十数分【推測：Q-01】（IC-05） | 5、8 |
| 10 | 実行 ID（`instance_identity.principal_id`）を取得し、Key Vault Secrets User を付与。反映を待つ（IC-07） | 自宅 PC または踏み台 VM（ARM） | 5〜10 分 | 9 |
| 11 | プレイグラウンドで質問例を実行 | 踏み台 VM | — | 10 |

- 一括作成全体の目標は 60 分以内【推測：Q-01】（R-N03。実測で確定。AC-09）
- 作成時の関門（IC-01〜IC-09）は 01_requirements §9.3 に従い、不成立時は代替へ分岐

### 12.3 日々の運用

| 操作 | 内容 | 実行場所 |
|---|---|---|
| 作業開始 | 踏み台 VM を起動 → Bastion で接続 | 自宅 PC（ARM・ポータル） |
| 作業終了 | 踏み台 VM を割り当て解除（停止のみでは課金継続） | 自宅 PC（ARM） |
| hosted agent | 操作不要（アイドルタイムアウトで自動終了） | — |
| ウェアハウス | 操作不要（60 秒で自動サスペンド） | — |

### 12.4 全削除の順序

| 順 | 操作 | 注意点 |
|---|---|---|
| 0 | hosted agent の削除（踏み台から `azd ai agent delete`） | データプレーンのオブジェクトで PNA 無効のため VNet 内から削除。destroy は実施済みかを確認してから進む |
| 1 | 確認：RG の `managedBy` タグを検証し、削除対象の一覧を表示 | 別の RG を誤って消さないため |
| 2 | モデルデプロイ → プロジェクト → Foundry アカウントの削除 | モデルはアカウント削除前に（クォータがパージまで解放されないため）。プロジェクトはソフトデリート非対応。アカウントはソフトデリート（48 時間） |
| 3 | Foundry アカウントのパージ | `az cognitiveservices account purge -g rg-fdylab-jpe -n <account> -l japaneast`（内部では `deletedAccounts/<account>` の削除）。権限は §5.2 |
| 4 | SAL（`legionservicelink`）の解放待ち | SAL 由来のエラーのみ再試行（最大 30 分）。未解放だとサブネット削除が `InUseSubnetCannotBeDeleted`、同じサブネットでの再作成が `DelegatedSubnetInUse`（【要確認：Q-11】）。アカウント削除が capability host にブロックされるかは【要確認：Q-52】 |
| 5 | Key Vault の削除・パージ | 消去保護は無効で作成しておく |
| 6 | Log Analytics ワークスペースを `--force` で完全削除 | RG 削除ではソフトデリートされ、同名の再作成が衝突するため |
| 7 | RG の一括削除（踏み台 VM・Bastion・PE・DNS・NAT・VNet を含む） | 依存順は ARM が解決する想定【推測：Q-58】。VNet は SAL 解放後に消える |
| 8 | 残存確認 | 残存リソースがないこと（AC-10）。予算は残す |
| 9 | Snowflake：PAT の失効、ネットワークルールの値をダミー IP に戻す（`snowflake/sql/90_teardown.sql`。サービスユーザーは既定で無効化） | オブジェクトは残す。再開時は `02_service_user.sql` でサービスユーザーを再有効化し、ルール値の置換と PAT の再発行を行う。トライアルはそのまま期限切れで停止。アカウントの解約の扱いは事前検証 §4 に従う |

- 削除スクリプト（destroy）は各段の完了を確認してから次へ進む（待機とリトライを組み込む）
- 予算（サブスクリプションスコープ）は残す（課金なし）

### 12.5 ソフトデリートとパージ

| 対象 | 挙動 | 設計 |
|---|---|---|
| Foundry アカウント | 削除後 48 時間ソフトデリート。期間中は同名で再作成不可 | 全削除時に必ずパージ（AC-10）。アカウントを復旧しても PE・ロール割り当ては戻らない |
| Foundry プロジェクト | ソフトデリート非対応 | — |
| Key Vault | ソフトデリート（保持期間はパラメータ） | 消去保護は無効で作成し、全削除時にパージ |

### 12.6 再作成時の名前の衝突回避

| 対象 | 方法 |
|---|---|
| グローバル一意名（Foundry アカウント、Key Vault） | 接尾辞 `<sfx>` をパラメータ化し、再作成ごとに変更可能にする（パージ漏れ時の保険） |
| その他 | RG 内で一意なため、全削除後は同名で再作成可 |
| 確認 | 接尾辞を変えたパラメータで `az deployment sub what-if` が成功すること（AC-11） |

### 12.7 保持するデータ

| データ | 保持先 | 備考 |
|---|---|---|
| コード（MAF ワークフロー）、用語集、Bicep、スクリプト、Snowflake の SQL | リポジトリ | 再構築の再現性はリポジトリで担保（R-N09） |
| 会話、トレース、ログ | 保持しない | アカウント・ワークスペースの削除で破棄 |
| 秘密情報（PAT、VM パスワード） | 保持しない | 再構築時に再発行 |

### 12.8 Snowflake 側の停止

| 項目 | 設計 |
|---|---|
| ウェアハウス | `AUTO_SUSPEND=60`、`AUTO_RESUME=TRUE`。作業中も未使用時は自動停止 |
| 学習終了後 | PAT の失効、ネットワークルールをダミー IP に戻す、サービスユーザーを既定で無効化（`90_teardown.sql`）。再開時は `02_service_user.sql` で再有効化し、ルール値の置換と PAT の再発行を行う |

---

## 13. セキュリティ設計

### 13.1 脅威と対策

| # | 脅威 | 対策 | 残るリスク | 関連 |
|---|---|---|---|---|
| 1 | Foundry データプレーンへの外部からの到達 | PNA 無効＋PE、エージェントの VNet 注入、操作は踏み台から | ARM 管理プレーンはパブリック（Entra 認証・RBAC で保護。Azure の仕様） | R-N01、D-02 |
| 2 | Snowflake エンドポイントのパブリック到達 | サービスユーザー単位のネットワークポリシー（NAT の PIP のみ）、PAT の `ROLE_RESTRICTION`・短期限、人のユーザーは MFA | 人のユーザーはパブリックからログイン可能（MFA で緩和）。経路はインターネット（TLS） | R-N01、D-05 |
| 3 | PAT の漏えい | 発行から Key Vault（PNA 無効＋PE）への投入まで踏み台で完結し、自宅 PC・ファイル・シェル履歴に残さない。実行時は MI で取得。コード・定義・ログ・リポジトリに置かない。ログにヘッダーを出さない | 踏み台 VM の侵害時は PAT を取得され得る（作業外停止・短期限で緩和） | R-N07、D-20 |
| 4 | Snowflake 通信のインターネット経由 | TLS（検証を無効化しない）。データはサンプル DB のみ | 宛先の制御なし（NAT は宛先を絞れない）を受容。制御は EXT-03 | R-N12、D-12 |
| 5 | NAT の送信元 IP の共有 | NAT の PIP を許可するのはサービスユーザーのみ | 同じ VNet の踏み台からも PAT があれば接続可能（テスト経路として意図的に利用） | D-12 |
| 6 | 踏み台 VM の侵害 | パブリック IP なし、受信は Bastion Developer 経由のみ、作業外は割り当て解除、学習終了で削除 | VM のパッチ適用は学習期間が短いため作成時のイメージに依存 | R-N13、D-07 |
| 7 | 書き込み SQL・大量取得 | MCP `read_only: true`、参照のみのロール、SQL の検証（SELECT のみ、単文）、行数上限 | プロンプトインジェクションによる不適切な SELECT（参照範囲はサンプル DB のみ） | R-N12、D-16 |
| 8 | App Insights の取り込み経路がパブリック | 外向きのみ。PAT・ヘッダー・SQL 本文をテレメトリに記録しない | テレメトリはインターネット経由で送信（TLS） | R-N05、D-18 |
| 9 | 過剰な権限 | Azure はスコープを最小化（Key Vault は読み取りのみ）、Snowflake は専用ロール | 学習者はサブスクリプション Owner（個人環境のため受容） | R-N12 |
| 10 | 秘密情報の文書・リポジトリへの混入 | 実値は `<...>` のプレースホルダー、VM パスワードはセキュアパラメータ、秘密情報スキャン | — | R-N12、AC-15 |
| 11 | 削除漏れによる課金・残存 | 全削除スクリプト、パージ、予算アラート | — | R-N03、R-N04 |

### 13.2 指示書が求める論点（Activity ルート、ACR、Firewall、最小権限）の扱い

| 論点 | 現行構成での扱い |
|---|---|
| 限定公開の Activity ルート | 現行は使わない（M365 公開なし）。拡張時は Foundry 管理の Activity ルートのみが公開され、送信元 IP 照合とトークン検証で保護（§9.2） |
| ACR のパブリック到達 | ACR を作らないため該当なし（ソースコードデプロイ）。拡張時は Premium＋PE（EXT-08） |
| Firewall | 現行は使わず、外向きの宛先制御は行わない（#4 で受容）。拡張時は EXT-03 |
| 最小権限 | §5.2、§5.3、#7、#9 |

---

## 14. 将来の拡張ポイント

- EXT- の定義（ID・内容・優先度）は [01_requirements.md §3.3](01_requirements.md)。本節は設計上の詳細

| ID | 内容 | 優先度 | 前提・依存 | 主な追加リソース | 追加費用の目安 | 影響する D- |
|---|---|---|---|---|---|---|
| EXT-01 | Standard 構成（Cosmos DB・Storage・AI Search を BYO） | **高** | Foundry アカウントの再作成（capability host・ネットワーク注入は後から変更不可）。ポータル作成も可 | Cosmos DB（サーバーレス）、Storage、AI Search（Basic）、各 PE・DNS ゾーン、プロジェクト capability host、プロジェクト MI へのデータプレーンロール | 約 2,134 円／3 日 | D-02、D-09、D-13 |
| EXT-02 | M365 Copilot Chat・Teams への公開 | 中 | M365 ライセンス（月契約）、REST 公開を踏み台から（§9.2） | なし（Azure 側） | M365 Business Basic 月契約 約 1,259 円／月【要確認：Q-16】 | D-01、D-06 |
| EXT-03 | Azure Firewall Basic＋UDR による外向き制御 | 中 | 単一 VNet に `AzureFirewallSubnet`・`AzureFirewallManagementSubnet`（各 /26）を追加。必須宛先の許可リスト。PIP は常設推奨（Snowflake のポリシー更新を避ける） | Firewall Basic、PIP×2、UDR `0.0.0.0/0` | 常設で約 4,650 円／3 日 | D-12 |
| EXT-04 | ハブ＆スポーク | 低 | EXT-03 とセット。Bastion Developer は同一 VNet の VM のみのため、踏み台を hub に置くか Bastion Basic 以上 | VNet×2〜3、ピアリング、UDR、DNS リンク | ピアリングは少額。主な費用は EXT-03 | D-13、D-07 |
| EXT-05 | Snowflake Business Critical＋Azure Private Link | 中 | BC の有償アカウント（トライアルでの可否は未確定）。`SYSTEM$GET_PRIVATELINK_CONFIG` → PE 作成 → `SYSTEM$AUTHORIZE_PRIVATELINK` | Snowflake 用 PE、`privatelink.snowflakecomputing.com`、AZURELINKID のネットワークルール | Azure 約 194 円／3 日、Snowflake BC 終了後 約 1,325 円／3 日 | D-05 |
| EXT-06 | Foundry の MCP ツール（データプロキシ経由） | 中 | Basic＋注入での動作は未確認。プロジェクト接続（Custom keys） | プロジェクト接続 | 0 円 | D-16 |
| EXT-07 | 自作 Web UI（App Service＋VNet 統合、閉域公開） | 低 | Entra 認証設計（§9.3） | App Service、VNet 統合用サブネット | 単価未取得【要確認：Q-26】 | D-06 |
| EXT-08 | ACR Premium＋PE によるコンテナーデプロイ | 低 | 2026-06-25 以降に作成したプロジェクト | ACR Premium、PE、DNS ゾーン | Premium 単価未取得【要確認：Q-26】＋約 194 円／3 日 | D-04 |
| EXT-09 | AI Search による用語集の RAG | 低 | EXT-01 と同時が効率的。Blob・埋め込みモデル・共有プライベートリンク | AI Search、Storage、text-embedding-3-small | 約 2,147 円／3 日（常設） | D-15 |
| EXT-10 | 本番／開発の分離、ほかのデータソース | 低 | — | — | — | — |

- 費用の根拠と計算式は [01_requirements.md §8](01_requirements.md)

拡張後の全体像（F-09。EXT-01・EXT-03・EXT-05 を追加した構成。点線が追加分）：

```mermaid
flowchart LR
  sf["Snowflake BC<br/>管理 MCP サーバー"]
  subgraph azure["Azure Japan East"]
    foundry["Foundry アカウント PNA 無効<br/>Standard 構成"]
    cosmos["Cosmos DB サーバーレス"]
    st["Storage"]
    search["AI Search Basic"]
    kv["Key Vault"]
    subgraph vnet["vnet-fdylab-jpe"]
      subgraph snetAgent["snet-agent"]
        agent["hosted agent"]
      end
      subgraph snetPe["snet-pe"]
        peF["PE Foundry"]
        peK["PE Key Vault"]
        peC["PE Cosmos"]
        peS["PE Storage"]
        peA["PE AI Search"]
        peSf["PE Snowflake"]
      end
      subgraph snetFw["AzureFirewallSubnet ほか"]
        fw["Azure Firewall Basic<br/>PIP x2"]
      end
    end
  end
  agent --> peF --> foundry
  agent --> peK --> kv
  foundry -.->|"capability host"| peC
  foundry -.->|"capability host"| peS
  foundry -.->|"capability host"| peA
  peC -.-> cosmos
  peS -.-> st
  peA -.-> search
  agent -.->|"UDR 0.0.0.0/0"| fw
  agent -.->|"MCP Private Link"| peSf
  peSf -.-> sf
  fw -.->|"Entra ID・MCR・監視"| internet["インターネット"]
```

---

## 15. 設計判断の一覧とトレーサビリティ

### 15.1 設計判断（D-）と ADR

| ID | 判断 | ADR |
|---|---|---|
| D-01 | テナント：個人の Azure 従量課金サブスクリプションと、その既定の Entra テナント。M365 ライセンスは持たない（EXT-02 で月契約を追加） | [ADR-001](adr/ADR-001-tenant-and-subscription.md) |
| D-02 | Agent Service：Basic 構成＋BYO VNet 注入。Cosmos DB・Storage・AI Search は使わない | [ADR-002](adr/ADR-002-basic-setup-vnet-injection.md) |
| D-03 | エージェント種別：hosted agent（MAF ワークフロー）。ネットワーク注入は Foundry アカウント作成時に設定 | [ADR-003](adr/ADR-003-hosted-agent-maf.md) |
| D-04 | デプロイ方式：ソースコードデプロイ（zip、`python_3_13`）。ACR は作らない | [ADR-004](adr/ADR-004-source-code-deploy-without-acr.md) |
| D-05 | Snowflake：Enterprise のトライアル、Azure Japan East、パブリック端点＋サービスユーザー単位のネットワークポリシー（NAT の PIP のみ） | [ADR-005](adr/ADR-005-snowflake-trial-public-network-policy.md) |
| D-06 | 利用画面：踏み台ブラウザーのプレイグラウンド（代替：Responses API）。M365・Teams 公開、自作 Web は拡張 | [ADR-006](adr/ADR-006-playground-as-frontend.md) |
| D-07 | 管理用のアクセス：Bastion Developer＋同一 VNet の踏み台 VM（Windows、B2s、作業外は割り当て解除） | [ADR-007](adr/ADR-007-bastion-developer-windows-jumpbox.md) |
| D-08 | IaC：Bicep と Azure CLI（必要に応じて azd）。スクリプトは PowerShell と Bash の両方 | [ADR-008](adr/ADR-008-iac-bicep-cli.md) |
| D-09 | リソースの層：学習期間中は全部常設、終了時に全削除（パージ含む）。踏み台 VM のみ作業外停止。名前の接尾辞で衝突回避 | [ADR-009](adr/ADR-009-lifecycle-persist-during-study.md) |
| D-10 | 名前解決：Private DNS ゾーン 4 個を単一 VNet にリンク。DNS Private Resolver は使わない | [ADR-010](adr/ADR-010-private-dns-zones.md) |
| D-11 | ワークフローの実装言語：Python（MAF） | [ADR-011](adr/ADR-011-workflow-python-maf.md) |
| D-12 | 外向き通信：NAT Gateway＋固定 PIP を snet-agent・snet-jumpbox に関連付け。UDR・Firewall は使わない | [ADR-012](adr/ADR-012-egress-nat-gateway.md) |
| D-13 | ネットワーク構成：単一 VNet（3 サブネット）とアドレス設計（10.1.0.0/22、予備 172.16.0.0/22、Firewall 用の空きを確保） | [ADR-013](adr/ADR-013-single-vnet-address-plan.md) |
| D-14 | IaC の基点：公式テンプレート `11-private-network-basic-vnet` を改変 | [ADR-014](adr/ADR-014-iac-base-template-11.md) |
| D-15 | 用語集・データ定義：Markdown を hosted agent のパッケージに同梱し、E1 で読み込む（正本は `data/glossary/`） | [ADR-015](adr/ADR-015-glossary-bundled-markdown.md) |
| D-16 | Snowflake 呼び出し：MAF の `MCPStreamableHTTPTool` で管理 MCP サーバーを直接呼ぶ。認証はサービスユーザー＋PAT。代替は Python コネクタ | [ADR-016](adr/ADR-016-snowflake-mcp-direct-call.md) |
| D-17 | モデル：gpt-5.4-mini（版 2026-03-17、Global Standard、退役 2027-09-21）。埋め込みモデルは使わない | [ADR-017](adr/ADR-017-model-selection.md) |
| D-18 | 監視：Application Insights（ワークスペースベース）＋Log Analytics（取り込みはパブリック経由、AMPLS なし）＋予算アラート | [ADR-018](adr/ADR-018-monitoring-app-insights.md) |
| D-19 | Cortex Analyst：任意の追加ステップ。同じ MCP サーバーに `CORTEX_ANALYST_MESSAGE` ツールを追加 | [ADR-019](adr/ADR-019-cortex-analyst-optional.md) |
| D-20 | 秘密情報の保管：Key Vault（PNA 無効＋PE）、hosted agent の MI でコードから取得。投入は踏み台から | [ADR-020](adr/ADR-020-key-vault-private-mi.md) |

### 15.2 トレーサビリティマトリクス（R- → D- → 設計書の節）

| R- | 要件（要旨） | D- | 設計書の節 | AC- |
|---|---|---|---|---|
| R-F01 | プレイグラウンドから hosted agent を呼び出し | D-03、D-06、D-07 | §2.4、§6.6、§9.1 | AC-01 |
| R-F02 | MAF の 3 ステップワークフロー | D-03、D-04、D-11、D-15、D-17 | §6.4、§6.6、§8 | AC-01、AC-02 |
| R-F03 | 管理 MCP サーバーを直接呼ぶ（代替は Python コネクタ） | D-05、D-16、D-20 | §7.4、§7.5、§8.3 | AC-04 |
| R-F04 | TPCH_SF1 と同梱の用語集 | D-15 | §7.3、§7.4 | AC-01、AC-03 |
| R-F05 | 回答に参照元をテキストで明記 | D-15、D-16 | §8.4 | AC-03 |
| R-F06（任意） | Cortex Analyst の追加 | D-19 | §7.4、§8.6、§11.2 | （OPT-01） |
| R-N01 | 閉域性（Foundry・Key Vault、Snowflake はネットワークポリシー） | D-02、D-05、D-10、D-20 | §2.1、§4.5、§4.6、§5.3、§13 | AC-05、AC-06、AC-08 |
| R-N02 | 単一 VNet、NAT Gateway | D-12、D-13 | §4.1〜§4.4 | AC-07 |
| R-N03 | 一括作成・全削除、作業外停止、名前の衝突回避 | D-08、D-09、D-14 | §12 | AC-09、AC-10、AC-11、AC-13 |
| R-N04 | コスト（学習期間あたり） | D-07、D-09、D-12 | §11、§12.3 | AC-10、AC-12、AC-13 |
| R-N05 | 監視（App Insights＋Log Analytics） | D-18 | §10 | AC-02 |
| R-N06 | 予算アラート、Resource Monitor | D-05、D-18 | §11.1、§11.2 | AC-12 |
| R-N07 | MI と Key Vault | D-01、D-20 | §5.1、§5.2、§5.4 | AC-06 |
| R-N08 | Japan East、Global Standard | D-17、D-19 | §3.1、§6.4、§8.6 | — |
| R-N09 | 可用性の要求なし | D-09 | §12.7 | — |
| R-N10 | 性能（応答 60 秒目安） | D-17 | §8.2 | AC-14 |
| R-N11 | ログ保持 30 日 | D-18 | §10.1 | AC-02 |
| R-N12 | 最小権限・秘密情報 | D-16、D-20 | §5、§8.5、§13 | AC-04、AC-15 |
| R-N13 | 操作経路（ARM は自宅、データプレーンと PAT 発行は踏み台） | D-07 | §4.8、§5.1、§5.4、§9.1、§12.2 | AC-05、AC-06 |

- 逆引き：D-01〜D-20 の全件が 1 件以上の R- に対応（D-01 は R-N07、D-04 は R-F02、D-08 は R-N03、D-10 は R-N01、D-11 は R-F02、D-13 は R-N02、D-14 は R-N03）

---

## セルフチェック（完了条件チェックリストのうち本書の分）

| 項目 | 結果 | 補足 |
|---|---|---|
| V-01〜V-13 がすべて verification-log に記録されている | 対象外（本書） | 99_verification-log.md の担当。本書は同ログの根拠に基づく |
| すべての R- が、設計書のいずれかの節と D- に対応している | 済 | §15.2。R-F01〜R-F06、R-N01〜R-N13 の全 19 件に D- と節を割り当て |
| 【要確認】【推測】の箇所が一覧化されている | 済 | 本書の【要確認】【推測】はすべて Q- 番号付き（grep で確認）。一覧は 01_requirements §9.2（Q-01〜Q-59） |
| コスト試算に根拠（URL と確認日）があり、目標との差分と削減案がある | 参照で充足 | 試算・根拠・差分・削減案は 01_requirements §8。本書 §11.3 は同値を転記 |
| Mermaid 図が構文として正しい | 済 | F-01〜F-09 の 9 図を mermaid-cli（npx キャッシュ済みの mmdc）で SVG 化し全件成功（2026-12-20、レビュー指摘対応後の版で再実行）。ラベルは引用符、subgraph ID は英数字、participant は英数字＋as |
| 秘密情報の実値が含まれていない | 済 | テナント ID、サブスクリプション ID、PAT、アカウント URL、PIP、パスワードはすべて `<...>` または大文字のプレースホルダー |
| 体言止め、MECE、表中心の記述になっている | 済 | 本文に経緯表現なし（grep で確認。経緯は改訂履歴に集約） |

---

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版。CLAUDE.md の叩き台（§3〜§5）からの主な差分：Standard 構成（Cosmos DB・Storage・AI Search の BYO）→ Basic 構成＋BYO VNet 注入（テンプレート 11）、ハブ＆スポーク＋Azure Firewall＋UDR → 単一 VNet＋NAT Gateway、ACR Basic → ソースコードデプロイ（ACR なし）、Snowflake Business Critical＋Private Link → Standard／Enterprise トライアル＋パブリック端点＋サービスユーザー単位のネットワークポリシー、M365 Copilot Chat → 踏み台ブラウザーのプレイグラウンド（M365 は EXT-02）、AI Search による用語集検索 → 用語集の同梱、常設層／日次作成削除層 → 学習期間常設＋終了時全削除、OSS 版 MCP（アーカイブ済み）の代替 → Python コネクタ。比較の詳細は各 ADR の「選択肢」節 |
| 1.1 | 2026-12-20 | レビュー指摘対応：PAT の発行・投入を踏み台で完結（§5.3、§5.4、§12.2、§13.1）、hosted agent の実行 ID への RBAC をデプロイ後に付与（§5.2、§12.2 手順 10）、`CORTEX_USER` 系ロールを必須化、ワークフローの時間予算（合計 240 秒）と `query_timeout` 45 秒、`a365LoggingEnabled` の確定、命名規約の例外と踏み台 VM の名前、PE の NSG の推測を Q-29 に、§13.2 の見出し、EXT- の定義元を明記、版番号を統一 |
| 1.2 | 2026-12-20 | 事前検証・調査の反映：Snowflake を Enterprise トライアルに確定、認証ヘッダーの 2 本併用、遮断時のエラーコードの断定を削除、ネットワークルールの置き場所と ALTER 運用、LOGIN_HISTORY_BY_USER、実行 ID を Entra Agent ID に確定しロールを更新、環境変数・パッケージ版・azure.yaml・公開方式（`ResponsesWorkflowHostServer`）、テンプレート 11 の改変点（AMPLS 不採用、サブスクリプションスコープ、API 版）、用語集の同梱方式、手順 0 を既存オブジェクトの確認に変更 |
| 1.3 | 2026-12-20 | PAT の投入を Key Vault REST に変更、実行 ID のロールをシークレット単位に、踏み台 NSG の Deny-Agent-Inbound、SQL ガードの強化とエラー本文の非表示、destroy の実挙動に合わせた §12.4・§12.8、改変点 #12〜#14、用語集の除外規則の置き場所を更新 |
