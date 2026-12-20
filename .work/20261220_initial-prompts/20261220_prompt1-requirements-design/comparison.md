# 叩き台からの変更点の比較表（判断用）

- 作成日：2026-12-20
- 入力：`CLAUDE.md`（叩き台 §2〜§5）、`research/A〜G_*.md`、`summary.md`、`outline.md`（前回推奨。差し戻し済み）
- 凡例：【推測】＝根拠からの推論、【要確認】＝一次情報で未確定。根拠 URL は各 research ファイルを参照（略称 A〜G）
- 推奨度：◎ 推奨／○ 可／△ 条件付き／× 非推奨
- 必要性の分類：
  - **技術的に必須**：これが無いと動かない
  - **要件上必須**：ユーザー必須要件（Foundry 本体の閉域＝パブリックアクセス無効＋PE＋エージェントの VNet 注入）を満たすために必要
  - **任意（コスト増）／任意（難易度増）／任意（セキュリティ低下）**：採らなくても動く。採ると（または採らないと）何が増減するか
  - **要件逸脱**：ユーザー必須要件を満たさない

---

## 0. 結論サマリー

### 0.1 推奨構成（論点ごと）

| 論点 | 推奨選択肢 | 叩き台からの変更 | 理由（1 行） |
|---|---|---|---|
| L1 Foundry のセットアップ方式 | Basic 構成＋BYO VNet 注入（公式テンプレート 11） | **変更**（D-02） | Cosmos／Storage／AI Search 不要でも閉域・VNet 注入は同じく体験可能（F-1） |
| L2 用語集・データ定義の検索 | 用語集（Markdown）をコードに同梱し、ワークフロー ① で読み込む | **変更**（R-F02 ①、R-F04） | AI Search は Agent Service の必須要素ではなく、RAG も不要（F-1） |
| L3 エージェント用サブネットの外向き | NAT Gateway＋固定パブリック IP | **変更**（R-N02） | Snowflake の IP 制限に固定 IP が必要。Firewall の約 1/8 の費用 |
| L4 ネットワーク構成 | 単一 VNet（snet-agent／snet-pe／snet-jumpbox） | **変更**（R-N02、§4.1） | テンプレート 11 が単一 VNet。ハブ＆スポークは Firewall 前提の構成 |
| L5 管理操作の経路 | Bastion Developer（無料）＋踏み台 VM（Windows、同一 VNet） | 一部変更（D-07） | ポータル（プレイグラウンド）用にブラウザーが必要。Developer は同一 VNet の VM のみ |
| L6 Snowflake の接続経路・エディション | Standard または Enterprise のトライアル＋パブリック URL＋ネットワークポリシー（NAT の IP のみ許可） | **変更**（D-05、R-N01） | トライアルでの BC・Private Link 可否が未確定。Snowflake は主題でない |
| L7 Snowflake の呼び出し方式 | MAF の MCP クライアントから Snowflake 管理 MCP サーバーを直接呼ぶ（代替：Python コネクタ） | 維持（具体化）、R-F03 の代替を変更 | 経路が単純。OSS 版 MCP はアーカイブ済み（D） |
| L8 画面 | Foundry ポータルのプレイグラウンド（踏み台のブラウザー） | **変更**（R-F01、D-01、D-06） | M365 ライセンス不要・追加費用 0 円。M365／Teams は拡張学習で追加 |
| L9 hosted agent のデプロイ方式 | ソースコードデプロイ（ACR なし） | **変更**（D-04） | 0 円、ACR のパブリック到達リスクなし（A V-01） |
| L10 リソースの層 | 学習期間中は全部常設、終了時に全削除（踏み台 VM だけ作業外は停止） | **変更**（D-09、§5） | 推奨構成に高額な時間課金リソースがなく、日次削除の手間に見合わない |
| L11 監視 | Application Insights＋Log Analytics（取り込みはパブリック）＋予算アラート | 維持 | 無料枠内で hosted agent のトレースを見られる |
| L12 秘密情報（Snowflake PAT）の保管 | Key Vault（パブリック無効＋PE）＋マネージド ID でコードから取得 | 維持（R-N07） | Foundry PE と同じパターンで追加費用約 200 円 |

### 0.2 推奨構成の費用

| シナリオ | Azure | Snowflake | M365 | 合計 |
|---|---|---|---|---|
| 基準（学習期間 3 日、作業 1 日 5 時間、常設 72 時間） | **約 1,907 円** | トライアル中 0 円（終了後なら Std 約 663 円／Ent 約 1,000 円） | 0 円 | **約 1,907 円** |
| 1 日で終わる場合（全リソース 8 時間で作成〜削除） | **約 694 円** | トライアル中 0 円（終了後なら Std 約 221 円／Ent 約 333 円） | 0 円 | **約 694 円** |
| 参考：叩き台どおり（3 日） | 約 3,541 円 | 0 円（BC 終了後 約 1,325 円） | 約 1,259 円（1 か月分） | 約 4,800 円 |
| 参考：叩き台どおり（1 日） | 約 1,744 円 | 0 円 | 約 1,259 円 | 約 3,003 円 |

- Private DNS ゾーン（79.5475 円／ゾーン／月）は月額満額で計上（保守側）。日割りなら推奨構成は 3 日 約 1,620 円、1 日 約 379 円【要確認：日割りの有無】
- 叩き台との費用差は 3 日で約 2,900 円。**主な差は費用よりも構築・運用の難易度**（Firewall、ハブ＆スポーク、BYO 3 リソース、Private Link、日次再作成）
- 内訳と計算式は §4

### 0.3 推奨構成図

```mermaid
flowchart LR
  pc["自宅 PC"]
  arm["Azure Resource Manager<br/>管理プレーン・パブリック"]
  sf["Snowflake トライアル Std/Ent<br/>管理 MCP サーバー<br/>ネットワークポリシー: NAT の IP のみ"]
  subgraph azure["Azure Japan East"]
    bastion["Bastion Developer 無料"]
    foundry["Foundry アカウント PNA 無効<br/>プロジェクト・モデル"]
    kv["Key Vault PNA 無効"]
    mon["Application Insights<br/>Log Analytics"]
    subgraph vnet["単一 VNet"]
      subgraph snetAgent["snet-agent 委任 Microsoft.App/environments"]
        agent["hosted agent<br/>MAF ワークフロー"]
      end
      subgraph snetPe["snet-pe"]
        peF["PE Foundry"]
        peK["PE Key Vault"]
      end
      subgraph snetJump["snet-jumpbox"]
        vm["踏み台 VM Windows<br/>ブラウザーでプレイグラウンド"]
      end
      nat["NAT Gateway<br/>固定パブリック IP"]
    end
  end
  pc -->|"Bicep・az CLI"| arm
  pc -->|"Azure ポータル経由 RDP"| bastion
  bastion --> vm
  vm --> peF
  agent --> peF
  agent --> peK
  peF --> foundry
  peK --> kv
  agent -->|"外向き"| nat
  vm -->|"外向き"| nat
  nat -->|"HTTPS MCP + PAT"| sf
  nat -->|"テレメトリ・Entra ID・MCR"| mon
```

- Private DNS ゾーン 4 個（Foundry 用 3、Key Vault 用 1）を VNet にリンク（図では省略）
- **パブリックになるもの**：Snowflake のエンドポイント（サービスユーザーは NAT の IP からのみ。人のユーザーは自宅から Snowsight＋MFA）、NAT の送信元 IP（外向きのみ、受信なし）、ARM 管理プレーン（Azure の仕様。閉域化の対象外）、Application Insights の取り込み先（外向きのみ）
- **閉域のまま**：Foundry のデータプレーン（エージェント、モデル、プレイグラウンド、デプロイ）、Key Vault

### 0.4 試算の前提

| 記号・項目 | 値 | 備考 |
|---|---|---|
| 学習期間 | 3 日、作業 1 日 5 時間 | ユーザー指定の基準シナリオ |
| T_p（常設リソースの課金時間） | 72 h | ユーザー指定 |
| T_d（日次削除リソースの課金時間） | 16.5 h＝(5 h＋起動停止 0.5 h)×3 日 | 起動停止 0.5 h は【推測】 |
| T_w（作業時間＝踏み台・hosted agent 稼働） | 15 h | 踏み台 VM は T_d（16.5 h）で計上 |
| 1 日の場合 | 全リソース 8 h（構築 2 h＋作業 5 h＋削除 1 h）、hosted agent 5 h | 【推測】 |
| hosted agent | 1 vCPU／2 GiB＝17.3954＋2×2.0651＝21.5256 円/h | E V-13 |
| モデル | gpt-5.4-mini（Global）、20 回/h × 入力 4K・出力 0.5K トークン → 3 日で入力 1.2M・出力 0.15M | B、E。回数は【推測】 |
| Snowflake | X-Small 1 クレジット/h、稼働 1.5 h（3 日）／0.5 h（1 日）、155 円/USD | D、G。稼働時間は【推測】 |
| 単価 | Azure は Retail Prices API の JPY（E、F）。USD は 155 円 | 合意済み |
| 無料扱い | Foundry アカウント・プロジェクト・capability host・モデルデプロイの固定費、Bastion Developer、VNet、Log Analytics 5 GB/月以内 | 【推測】（E、summary） |

---

## 1. 論点ごとの比較表

### L0（前提）Foundry 本体の閉域：比較対象外

| 項目 | 内容 |
|---|---|
| 内容 | Foundry アカウントのパブリックアクセス無効（PNA 無効）＋PE＋Private DNS＋エージェントの VNet 注入（`networkInjections.scenario='agent'`） |
| 必要性 | 要件上必須（ユーザー指定） |
| 制約 | ネットワーク注入はアカウント作成時のみ設定可能、後付け・変更不可（A V-02）。委任サブネットは `Microsoft.App/environments`、最小 /27、サイズ変更不可（A V-03） |
| 帰結 | PNA 無効後は、エージェントのデプロイ・プレイグラウンド・M365 公開などデータプレーン操作を VNet 内から実行（L5 が必要） |

### L1 Foundry のセットアップ方式

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| A. Standard 構成＋VNet 注入（叩き台、テンプレート 15／19） | Cosmos DB（サーバーレス）・Storage・AI Search（Basic）を自前で用意し、各 PE と DNS ゾーンも作成 | 会話・ファイル・ベクトルが自分の閉域リソースに残る。capability host と BYO 接続の仕組みまで学べる。ポータルからも作成可 | リソース 3 個＋PE 3 個＋DNS ゾーン 3 個＋RBAC が増える。RU 不足・ロール不足・DNS リンク漏れで capability host 作成失敗（F-1）。capability host 作成 30〜35 分（A）。AI Search を削除すると capability host が壊れる可能性【要確認】 | 任意（コスト増・難易度増） | なし（全部 PE） | 約 2,134／461 円（AI Search 21.1596×72＋PE 1.5909×3×72＋DNS 79.5475×3＋Cosmos・Storage 約 28）／（同 8 h） | 高 | 高（ただし Foundry 本体より周辺 PaaS の学習比率が高い） | △（拡張学習の 2 回目向け） |
| **B. Basic 構成＋VNet 注入（テンプレート 11）** | Foundry アカウント（PNA 無効・注入）＋PE 1 個＋DNS 3 ゾーン＋プロジェクト＋モデル。データは Microsoft 管理（会話 60 日保持） | 必須要件をそのまま満たす最小構成。追加リソースなし、失敗ポイント少（F-1） | 会話データが自分の Cosmos に入らない。**ポータルの作成フローは VNet 注入時に BYO を要求するため Bicep／azd でのみ作成**（F-1）。capability host はプラットフォーム管理で、作成時間は【要確認】 | 要件上必須（の最小実装） | なし | 追加 0 円（Foundry PE・DNS は全選択肢共通。§4） | 中 | 高（Foundry 本体の閉域・VNet 注入・hosted agent に集中できる） | **◎** |
| C. Microsoft 管理 VNet（テンプレート 18） | 自前 VNet を使わず Microsoft 管理 VNet に注入 | 自前のサブネット設計が不要 | Standard 前提、post-deploy スクリプト必須、承認制の外向きはマネージド Firewall 課金（単価【要確認】）、自アカウント向け PE ルール漏れで 403（F-2） | 任意（難易度増） | 外向き制御次第 | 【要確認】 | 高 | 中（自前 VNet の学習にならない） | × |
| D. 注入なし（テンプレート 10、PE のみ） | 受信だけ PE、エージェントの外向きは Microsoft 側から公開で出る | 最も簡単 | VNet 注入がないため必須要件を満たさない。後から注入を追加できない（再作成）（F-5） | 要件逸脱 | エージェントの外向き | 0 円 | 低 | 低 | × |

- 叩き台との差分：D-02「Standard＋BYO（Cosmos・Storage・AI Search・Key Vault）」→ Basic＋VNet 注入。R-N01 の閉域対象から Cosmos・Storage・AI Search が消える（Key Vault は L12 で別判断）。IaC の基点はテンプレート 19 → 11
- 判断のポイント：
  - 「AI Search は Agent Service で必須」は **Standard 構成の場合のみ正しい**（3 リソース一体で必須、AI Search だけ省略は不可）。Basic なら 3 つとも不要（F-1）
  - 「自分の閉域リソースにデータを置く」学習をしたいかどうか。今回 Foundry が主題で数日の単発なら、B で十分
  - B→A の切り替えはアカウント再作成で可能（単発学習の作り直しで対応）
- 【要確認】
  - テンプレート 11 の作成所要時間（プラットフォーム管理 capability host の作成待ち）
  - テンプレート 11 の `enableContainerRegistry` 既定 true（Premium ACR）→ false に変更して動くこと（L9）

### L2 ワークフロー ①「用語集・データ定義の検索」

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| A. AI Search（Basic）でインデックス化（叩き台） | Blob に置いた用語集を、PE＋共有プライベートリンク（SPL）×2＋インデクサー＋埋め込みモデルでベクトル化 | 本格的な閉域 RAG を学べる | 停止不可（削除のみ）、SPL 承認・インデクサー再実行の手順が多い（B V-10）。Storage・埋め込みモデル・DNS 2 ゾーンも必要 | 任意（コスト増・難易度増） | なし（全部 PE） | 常設：約 2,147／385 円（21.1596×72＋PE 1.5909×4×72（Search・Storage・SPL×2【推測：SPL も PE 単価】）＋DNS 79.5475×2＋Storage・埋め込み 約 6）。日次削除：約 708 円 | 高 | 中（Foundry より AI Search の学習） | × |
| **B. 用語集（Markdown）をコードに同梱** | hosted agent のパッケージに用語集ファイルを入れ、① で全文をプロンプトに入れる（または単純な文字列一致で該当部分を抽出） | 追加リソース 0。ワークフローの 3 ステップ構成（R-F02）を維持できる | 用語集が大きいとトークン増（TPC-H の 8 テーブル程度なら小さい【推測】）。更新は再デプロイ | 任意（簡素化） | なし | 0 円（トークン増分はモデル費に含む） | 低 | 中（MAF の Executor 設計に集中できる） | **◎** |
| C. 用語集を Snowflake のテーブルに置く | 用語集を Snowflake のテーブル化し、② と同じ MCP で照会 | 追加の Azure リソース 0。MCP の利用回数が増え学習になる | Snowflake 側の準備（テーブル作成・データ投入）が増える。L7 が動くことが前提 | 任意 | なし（L6 の経路に同じ） | 約 0 円（ウェアハウス稼働に含む） | 中 | 中 | ○ |
| D. Foundry の File Search（ベクトルストア）で代替 | Basic 構成の Microsoft 管理ベクトルストアに用語集をアップロード | Foundry の組み込み機能を学べる | prompt agent 向けのツールで、hosted agent（MAF）からの使い方・閉域での動作・課金は未調査【要確認】 | 任意 | 【要確認】 | 【要確認】 | 中〜高 | 中 | △ |
| E. ① を削除（2 ステップ化） | 用語の説明はシステムプロンプトに数行書くだけ | 最も簡単 | R-F02 の 3 ステップ構成が崩れる。ワークフローらしさが減る | 任意 | なし | 0 円 | 低 | 低 | ○ |

- 叩き台との差分：R-F02 ①「AI Search で検索」→「同梱した用語集を参照」。R-F04 の「Blob に置き AI Search でインデックス化」を削除。Storage・AI Search・埋め込みモデル・SPL が不要
- 判断のポイント：RAG に使わないなら、AI Search は Basic 構成（L1-B）では不要。ワークフローの「ステップを分けて状態を渡す」学習は B でも同じ
- 【要確認】D の File Search を hosted agent から使えるか（採らない場合は不要）

### L3 エージェント用サブネットの外向き

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| 外向きなし | インターネット宛てを全遮断 | — | **不可**。エージェント用サブネットは Entra ID（`login.microsoftonline.com` 等）宛てが必須（F-3） | 技術的に不可 | — | — | — | — | × |
| A. Azure Firewall Basic＋UDR `0.0.0.0/0`（叩き台） | snet-agent の外向きを Firewall に強制し、FQDN（HTTPS）・IP で許可制 | 外向きの宛先を絞れる・ログで見える。固定 IP あり | `AzureFirewallSubnet`／`AzureFirewallManagementSubnet`（各 /26）＋PIP 2 本が必須。許可リスト（Entra、MI、MCR、App Insights 等）漏れで構築失敗。停止は PowerShell のみ、再作成で IP 変動→UDR 更新（E V-08） | 任意（コスト増・難易度増） | Firewall の PIP（外向きのみ） | 常設：約 4,650／526 円（(62.8425＋0.7955×2)×72＋10.3412×1 GB）。日次削除：約 1,074 円（×16.5 h） | 高 | 中（Azure ネットワークの学習。Foundry 固有ではない） | △（外向き制御を学びたい場合） |
| **B. NAT Gateway＋固定 PIP** | snet-agent と snet-jumpbox に NAT Gateway を関連付け | 関連付けるだけで簡単。固定の送信元 IP → Snowflake の IP 制限に使える（G2-4）。既定の送信アクセス廃止の影響を受けない（GH-15 が明示的な出口として記載） | 宛先の制御はできない（NSG で補助） | 技術的に必須（L6-B 採用時は固定 IP が必須） | NAT の PIP（外向きのみ、受信なし） | 約 580／71 円（(7.1593＋0.7955)×72＋7.1593×1 GB）／(同×8 h＋7.16) | 低 | 低〜中 | **◎** |
| C. 既定の送信アクセス | サブネットを非プライベートにし、Azure 既定の出口を使う（テンプレート 11 は旧 API でこの状態） | 0 円、設定不要 | 送信元 IP が Microsoft 所有で予告なく変わる → Snowflake の IP 制限不可。**2026-03-31 以降の API で作る新規 VNet は既定で無効**、ポータルも既定で無効、将来廃止の方向（F-3、A）。委任サブネットで既定の出口が使えるかは【要確認】 | 任意（セキュリティ低下・将来リスク） | Microsoft 所有の変動 IP（外向きのみ） | 0 円 | 低（ただし旧 API 依存を意識する必要） | 低 | △（L6 を Private Link にする場合のみ） |

- 叩き台との差分：R-N02「Foundry→Snowflake はハブの Firewall 経由（UDR）」→ NAT Gateway。§4.2 の Firewall 許可リスト設計が不要
- 判断のポイント：
  - Firewall は Foundry の閉域に必須ではない（F-3）。「外向きを FQDN で絞る」体験の有無だけが差
  - L6 をパブリック＋IP 制限にする場合、固定 IP が要るため C は選べない
  - Firewall を後で学びたくなったら、単一 VNet に Firewall サブネットを足して UDR を向ける拡張で可能
- 【要確認】hosted agent（委任サブネット上のマイクロ VM）の外向きが NAT の IP から出ること（§5 の確認手順 4）

### L4 ネットワーク構成

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| A. ハブ＆スポーク 3 VNet（叩き台） | hub（Firewall・踏み台）、spoke-foundry、spoke-snowflake。スポーク間は Firewall 経由 | 企業の標準形を学べる | スポーク間通信に Firewall（または NVA）が必要 → L3-A とセット。ピアリング・UDR・DNS リンク×3。テンプレート 11／19 は単一 VNet 前提で改変が必要（A V-02）。Bastion Developer はピアリング先 VM に入れない（E V-09） | 任意（難易度増・コスト増） | L3 に依存 | VNet 自体は 0 円。ピアリング 1.5909 円/GB×両方向（約 1 GB で約 3 円）。実質的なコストは Firewall（L3-A） | 高 | 中（Azure ネットワークの学習） | × |
| **B. 単一 VNet** | snet-agent（/24 委任）、snet-pe（/24）、snet-jumpbox（/27 程度） | テンプレート 11 そのまま。DNS リンク 1 か所。Bastion Developer と踏み台が同一 VNet で成立 | 企業のハブ＆スポークは体験しない | 任意（簡素化） | なし | 0 円 | 低 | 中（Foundry の閉域に集中） | **◎** |

- 叩き台との差分：R-N02・§4.1 のハブ＆スポーク（3 VNet、10.0〜10.2.x）→ 単一 VNet。D-10 の「全 VNet にリンク」は 1 VNet へのリンクになる
- 判断のポイント：ハブ＆スポークは Firewall（L3-A）や Snowflake の Private Link（L6-A）と組み合わさって初めて意味が出る。両方採らないなら不要
- 【要確認】アドレスに 10.x を使う場合の「172 or 192 の範囲」エラーの可能性（A V-03）。予備案として 172.16.0.0/16 系を用意

### L5 管理操作の経路

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A-1. Bastion Developer＋踏み台 VM（Windows B2s）** | Azure ポータル経由で RDP し、VM 内の Edge でポータル・プレイグラウンド、az／azd／Python を実行 | Bastion 無料・サブネット不要。ブラウザーで Foundry ポータルを使える（公式手順あり、G1-5） | 1 VM・1 セッション、同一 VNet の VM のみ（E V-09）。Windows の既定 OS ディスクは 127 GB（smalldisk イメージなら 32 GB）【要確認】 | 技術的に必須（PNA 無効後のデータプレーン操作に VNet 内クライアントが必要） | なし（Bastion は Microsoft 管理の共有基盤） | 約 201／84 円（9.9275×16.5 h＋E4 381.828/730×72）／(×8 h＋按分) | 低 | 高（閉域の内側から Foundry を触る体験） | **◎** |
| A-2. Bastion Developer＋踏み台 VM（Linux B2s） | SSH で az／azd／Python を実行 | 少し安い | Developer の Linux は SSH のみ → ブラウザー不可、プレイグラウンド不可（E V-09） | 同上 | なし | 約 181／73 円（8.6548×16.5 h＋ディスク） | 中（CLI のみ） | 中 | ○（L8 でプレイグラウンドを使わない場合） |
| B. P2S VPN（Basic SKU） | 自宅 PC から VPN 接続 | 手元の PC で開発できる | 作成 45 分以上、証明書、Basic はポータル非対応。**P2S から Private DNS を解決できない** → DNS Private Resolver（月 約 28,637 円相当【要確認：課金単位】）か hosts 手書き（F-4） | 任意（コスト増・難易度増） | VPN ゲートウェイの PIP | 約 494／60 円（5.7274×72＋0.7955×72＋1.5909×15）＋DNS 対策 | 高 | 中（VPN の学習） | △ |
| C. 自分の IP だけ許可（Foundry の PNA「選択した IP」） | Foundry のパブリック端点を自宅 IP に開く | 0 円・即時 | **PNA 無効にならず必須要件を満たさない**。VNet 注入との併用可否【要確認】、ポータルの Agents 画面 403 の報告（非公式） | 要件逸脱 | Foundry のパブリック端点 | 0 円 | 低 | 低 | × |

- 叩き台との差分：D-07「Bastion Developer＋ハブの踏み台 VM」→ 単一 VNet の snet-jumpbox。OS は Windows（プレイグラウンド用）
- 判断のポイント：
  - リソースの作成・削除（Bicep、`az deployment`）は ARM（管理プレーン）経由なので**自宅 PC から可能**。踏み台が必要なのはデータプレーン操作（hosted agent のデプロイ、プレイグラウンド、M365 公開）だけ
  - 踏み台 VM は作業時間外に「停止（割り当て解除）」で課金停止（ディスクのみ残る）
- 【要確認】Windows の smalldisk イメージで E4（32 GiB）に収まるか。127 GB の場合は E10 の単価が未取得

### L6 Snowflake の接続経路とエディション

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| A. Business Critical＋Azure Private Link（叩き台） | Snowflake 用 PE＋DNS ゾーン、AZURELINKID ルールのネットワークポリシー | Snowflake 側まで閉域 | **トライアルで BC を選べるか、Private Link を承認できるか未確定**（D、G）。エイリアス関連エラー時はサポート連絡が必要。DNS レコード 4〜6 個。privatelink URL で MCP が応答するか【要確認】。トライアル後の単価が最も高い | 任意（コスト増・難易度増） | なし | Azure：約 194／92 円（PE 1.5909×72＋DNS 79.5475）。Snowflake：トライアル中 0 円、終了後 約 1,325／442 円（5.70×1.5 h×155） | 高 | 中（Snowflake の閉域学習。Foundry 固有ではない） | △（拡張学習向け） |
| **B. Standard または Enterprise＋パブリック＋ネットワークポリシー（NAT の IP のみ）** | サービスユーザーに「NAT の PIP のみ許可」のネットワークポリシーを付け、PAT で認証 | トライアルで確実に作れる。Snowflake 側の作業が最小。PAT の前提（サービスユーザーはネットワークポリシー必須、D）も同時に満たす | 通信が Azure→インターネット→Snowflake（TLS）。ポリシーで遮断されると `invalid_client` と表示され原因が分かりにくい（G2-1） | 任意（セキュリティ低下：経路がインターネット。IP 制限＋PAT 最小権限で緩和） | Snowflake のエンドポイント（サービスユーザーは NAT の IP のみ。人のユーザーは Snowsight＋MFA） | Azure：0 円（NAT は L3 に計上）。Snowflake：トライアル中 0 円、終了後 Std 約 663／221 円（2.85×1.5 h×155）、Ent 約 1,000／333 円（4.30×1.5 h×155） | 低 | 中（MCP・PAT・ネットワークポリシーは体験できる） | **◎** |
| C. パブリック＋IP 制限なし | ネットワークポリシーなし | 最も簡単 | サービスユーザーの PAT はネットワークポリシーなしで生成・使用不可（D）。認証ポリシーで緩めればセキュリティ低下 | 任意（セキュリティ低下） | Snowflake のエンドポイント（全 IP） | 同上 | 低 | 低 | × |

- 叩き台との差分：D-05「トライアル・BC・Private Link」→ Standard／Enterprise＋パブリック＋ネットワークポリシー。R-N01 の Snowflake 閉域を外す。spoke-snowflake・Snowflake 用 PE・DNS ゾーンが不要
- 判断のポイント：
  - エディション：トライアル中は無償残高で差がない。Standard で足りる見込み（G 2.1）。Snowflake はトライアルで Enterprise を推奨しており、迷ったら Enterprise【推測】。作成後の変更は不可
  - ネットワークポリシーはアカウント全体でなく**サービスユーザー単位**で適用（自宅からの Snowsight ログインを妨げない、ロックアウト防止）
  - Private Link は後日の拡張学習で、BC の有償アカウントを作り直して試す方が確実
- 【要確認】トライアルで選べるエディション（サインアップ画面で確認）、トライアル無償残高の額（400 USD は二次情報）

### L7 Snowflake の呼び出し方式

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A. MAF から Snowflake 管理 MCP サーバーを直接呼ぶ** | `CREATE MCP SERVER`（`SYSTEM_EXECUTE_SQL`、read_only）。MAF の `MCPStreamableHTTPTool` に PAT ヘッダー | 外向きはエージェント自身の通信（委任サブネット→NAT）で経路が単純（A V-12）。MCP を体験できる。Cortex 不要 | トライアルで MCP が「AI 機能」扱いで無効か【要確認】（カード登録で有効化）。Snowflake 側でロール・PAT・ポリシーの準備 | 任意（R-F02 ② の実現方式） | L6 に同じ | 追加 0 円（ウェアハウス稼働は L6） | 中 | 高（MAF のツール接続） | **◎** |
| B. Foundry の MCP ツール経由 | プロジェクト接続（Custom keys）を作り、Foundry のツールとして呼ぶ（データプロキシ経由） | Foundry のツール接続・承認の仕組みを学べる | Basic＋VNet 注入でデータプロキシ経由の MCP が動くか未確認（F-1）。M365 公開時は承認カード対応が必要（C） | 任意（難易度増） | L6 に同じ | 追加 0 円 | 中〜高 | 高（Foundry 固有） | △（A が動いた後の追加学習） |
| C. Python コネクタを直接呼ぶ | MAF のツール関数で `snowflake-connector-python` | コード量最小、試行錯誤しやすい（G-3） | MCP の体験なし | 任意 | L6 に同じ | 追加 0 円 | 低 | 中 | ○（A が使えない場合の代替） |
| D. SQL API を直接呼ぶ | MAF のツール関数から REST で SQL を送信 | MCP・サーバー側オブジェクト不要 | JWT 生成・非同期結果取得を自作。PAT 対応の記載が薄い【要確認】 | 任意（難易度増） | L6 に同じ | 追加 0 円 | 中 | 低 | △ |
| E. 自作 MCP サーバー（Container Apps） | Python MCP SDK＋コネクタを Container Apps で稼働 | MCP サーバー側を学べる | Container Apps 環境・サブネット・デプロイが増える。OSS 版はアーカイブ済み（D） | 任意（コスト増・難易度増） | 構成次第 | Container Apps 課金（vCPU 0.0038 円/秒ほか、E） | 高 | 低（主題から外れる） | × |

- 叩き台との差分：R-F02 ②・R-F03 の第一候補は維持。R-F03 の代替「OSS 版 MCP を Container Apps」→「Python コネクタ（C）」
- 判断のポイント：Foundry が主題なら、まず A で E2E を通し、余力があれば B に挑戦（Foundry 固有の学習価値が高い）
- 【要確認】トライアルで `CREATE MCP SERVER` が使えるか（§5 手順 3）

### L8 画面（フロントエンド）

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（学習期間あたり） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| A. M365 Copilot Chat（叩き台） | REST で `enable_m365_public_endpoint`＋`microsoft365/publish`（`Shared`）を踏み台から実行（C） | 業務アプリ風の体験。公式に PNA 無効での公開手順あり | **M365 ライセンスが必要**（Business Basic）。ポータル公開不可（403）で REST 必須。引用・ストリーミング非対応。ストア反映に約 1 時間 | 任意（コスト増・難易度増） | Foundry 管理の Activity Protocol ルートのみ（送信元 IP 制限＋トークン検証）。ほかは閉域のまま | Business Basic：年契約 月 1,049 円（**12 か月拘束で総額 約 12,588 円**）／月契約 約 1,259 円（再販価格、【要確認】）。1 日でも最短 1 か月分 | 中 | 中（公開の仕組み） | ○（拡張学習で追加） |
| B. Teams | A と同じ公開操作で Teams にも出る（G1-1） | Teams だけ別手順は不要 | A と同じライセンス問題。Teams Essentials（月 599 円）で足りるかは【要確認】 | 任意（コスト増） | A に同じ | A に同じ（Essentials なら 599 円【要確認】） | 中 | 中 | ○（A と同時に得られる） |
| **C. Foundry ポータルのプレイグラウンド（踏み台のブラウザー）** | 踏み台 VM の Edge で `ai.azure.com` を開き、エージェントと対話 | M365 不要・追加費用 0 円。公開作業なし。閉域の内側から使う体験そのもの（G1-5） | 踏み台からしか使えない。Preview Web アプリは PNA 無効で 403（F-4） | 任意（簡素化） | なし | 0 円（踏み台は L5 に計上） | 低 | 高（Foundry ポータルに慣れる） | **◎** |
| D-1. 自作 Web（踏み台 VM 上で起動） | Streamlit 等を踏み台で動かし、Responses API を PE 経由で呼ぶ | 追加リソース 0。API の呼び方を学べる | 画面は踏み台の中だけ。C と価値が近い | 任意（難易度増） | なし | 0 円 | 中 | 中 | ○（C の補助として、または Python スクリプトで代用） |
| D-2. 自作 Web（App Service＋VNet 統合） | App Service から PE 経由で Foundry を呼ぶ | 本格的な閉域 Web を学べる（叩き台の将来拡張） | App Service 課金（単価未取得【要確認】）、Entra 認証設計、公開範囲の設計が増える | 任意（コスト増・難易度増） | App Service の公開端点 | 【要確認】 | 高 | 中 | △（将来拡張） |

- 叩き台との差分：R-F01「M365 Copilot Chat から呼び出し」→ プレイグラウンド。D-01 の M365 テナント（Business Basic）と D-06 の M365 公開は拡張扱いに。Entra テナントは Azure サブスクリプションの既定テナントで足りる
- 判断のポイント：
  - M365 の費用は「学習期間が 1 日でも最短 1 か月分」。年契約を選ぶと 12 か月分の支払い義務【要確認：契約条件】
  - 公開を学ぶなら、後日の拡張学習で M365 を 1 か月だけ月契約するのが効率的
  - Foundry アカウントを日次で作り直すと、M365 では再公開が必要になる可能性（C）→ L10 にも影響
- 【要確認】プレイグラウンドで hosted agent と対話できること（§5 手順 2）。不可の場合は踏み台から Responses API を Python／curl で呼ぶ

### L9 hosted agent のデプロイ方式

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A. ソースコードデプロイ（ACR なし）** | azd または SDK（`azure-ai-projects` 2.3.0 以降）で zip をアップロード（`python_3_13`） | ACR 不要・0 円。ACR の閉域問題が消える（A V-01） | 外向きに `mcr.microsoft.com`・`*.login.microsoft.com` が必要（NAT で充足）。`remote_build` 時の PyPI 取得経路【要確認】 | 任意（簡素化） | なし | 0 円 | 低 | 高（hosted agent の基本の流れ） | **◎** |
| B. ACR Basic（叩き台） | コンテナーイメージを build／push | 任意の依存・ネイティブライブラリを使える | Basic は PE 不可 → レジストリがパブリック到達（D-04 のリスク） | 任意（コスト増・セキュリティ低下） | ACR のレジストリ端点（認証必須） | 約 80／27 円（26.5052 円/日×3 日／×1 日） | 中 | 中 | △ |
| C. ACR Premium＋PE | プライベート ACR（2026-06-25 以降作成のプロジェクトで対応） | 閉域でコンテナーを使える | Premium 単価未取得【要確認】、PE＋DNS ゾーン追加 | 任意（コスト増・難易度増） | なし | Premium 単価＋約 194 円（PE 114.5＋DNS 79.5） | 高 | 中 | × |

- 叩き台との差分：D-04「ACR Basic」→ ACR なし。§5 常設層から ACR を削除
- 判断のポイント：テンプレート 11 の `enableContainerRegistry`（既定 true＝Premium）を false にする
- 【要確認】`remote_build` が外向き通信を要するか（要しても NAT で通る見込み【推測】。不可なら `bundled`）

### L10 リソースの層

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（推奨構成、3 日） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A. 学習期間中は全部常設、終了時に全削除**（踏み台 VM は作業外に停止） | 初日に Bicep で一括作成、最終日に一括削除＋パージ | 作成は 1 回。待ち時間・パージ・名前衝突が 1 回で済む。M365 を足しても再公開不要 | 期間中も常設分の時間課金が続く（推奨構成では高額品なし） | 任意 | — | 約 1,907 円（§4） | 低 | 中（作成・削除を 1 回ずつ体験） | **◎** |
| B. 高額なものだけ日次削除 | Firewall・AI Search など高額品だけ毎日削除・再作成 | 高額品を採る構成で費用を抑えられる | 推奨構成には対象がない（最大の NAT でも 3 日 約 580 円。日次削除で約 183 円＝(7.1593×16.5＋0.7955×72＋7.16)、差は約 400 円）。日次削除すると起動・停止のスクリプトと順序管理が必要 | 任意（難易度増） | — | 約 1,510 円（NAT を日次化した場合） | 中 | 中 | ○（Firewall・AI Search を採る場合） |
| C. すべて日次削除（叩き台の Foundry 日次化） | Foundry も毎日作成・削除 | 毎日 IaC を回す練習になる | capability host 作成 30〜35 分（Standard の場合）、削除後パージ＋SAL 解放 最大約 20 分、未パージで `DelegatedSubnetInUse`、同名は 48 時間再作成不可（A）。M365 を使うなら毎回再公開の可能性（C） | 任意（難易度増） | — | 約 1,500 円前後【推測】（節約は数百円） | 高 | 中（削除・パージの学習。毎日は過剰） | × |

- 叩き台との差分：D-09・§5 の「常設層／日次作成削除層」の 2 層 → 「学習期間中は常設、終了時に全削除」の 1 層。踏み台 VM の停止のみ日次
- 判断のポイント：
  - 日次削除が効くのは時間単価の高いもの（Firewall 64.4 円/h、AI Search 21.2 円/h）。推奨構成で最も高いのは踏み台 VM（9.9 円/h、停止で対応）と NAT（8.0 円/h）
  - **全削除時の必須手順**：モデルデプロイ削除 → アカウント削除 → **パージ**（ソフトデリート 48 時間。未パージだと同名で再作成不可・サブネット削除不可）→ SAL 解放待ち（最大約 20 分）→ VNet 削除（最後）（A）。Key Vault もソフトデリートのため、パージするか次回は別名にする
  - 次回の拡張学習で作り直すときに名前衝突しないよう、名前に連番などの接尾辞をパラメータ化
- 【要確認】テンプレート 11 の作成・削除の所要時間

### L11 監視

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A. Application Insights＋Log Analytics（取り込みはパブリック経由）＋予算アラート** | hosted agent のトレースを App Insights へ送信（NAT 経由）。Cost Management の予算アラート | hosted agent の動作・エラーを追える。予算アラートは無料 | 取り込み先がパブリック（外向きのみ） | 任意（叩き台 R-N05、R-N06 を維持） | App Insights の取り込み端点（外向きのみ） | 0 円（5 GB/月以内【推測】） | 低 | 高（Foundry のトレース） | **◎** |
| B. Azure Monitor Private Link Scope（AMPLS）で閉域化 | 監視の取り込みも PE 経由 | 監視も閉域 | PE＋DNS ゾーン約 5 個、設計が複雑 | 任意（コスト増・難易度増） | なし | 約 512 円（PE 114.5＋DNS 79.5475×5）【推測：ゾーン数】 | 高 | 低（Foundry 固有ではない） | × |
| C. 監視なし（予算アラートのみ） | App Insights を作らない | 最小 | ワークフローの失敗原因を追いにくい | 任意 | なし | 0 円 | 低 | 低 | △ |

- 叩き台との差分：なし（R-N05、R-N06 を維持）。Snowflake の Resource Monitor はトライアル中も設定（残高の消費監視）
- 判断のポイント：外向きが NAT なので、追加設定なしで App Insights に送れる（Firewall を採る場合は許可ルールが必要）

### L12 秘密情報（Snowflake PAT）の保管（追加論点）

| 選択肢 | 概要 | メリット | デメリット | 必要性の種類 | パブリックになるもの | 費用（3 日／1 日、計算式） | 難易度 | 学習価値 | 推奨度 |
|---|---|---|---|---|---|---|---|---|---|
| **A. Key Vault（PNA 無効＋PE）＋マネージド ID でコードから取得** | hosted agent のコードが MI で Key Vault から PAT を取得 | 秘密情報も閉域。Foundry PE と同じパターンの反復で学べる | PE・DNS ゾーン・RBAC が 1 組増える。egress の `secretRef` 機能は Key Vault のパブリック端点が必須で使えない（A） | 任意（R-N07 を満たす実装） | なし | 約 199／97 円（PE 1.5909×72＋DNS 79.5475＋操作 約 5） | 中 | 高（MI と RBAC） | **◎** |
| B. Key Vault（パブリック）＋RBAC | Entra 認証必須のままパブリック端点を使う | PE・DNS 不要。`secretRef` も使える | 秘密情報の保管先がインターネットから到達可能（認証は必要） | 任意（セキュリティ低下） | Key Vault の端点（Entra 認証必須） | 約 5 円 | 低 | 中 | ○ |
| C. エージェント定義の環境変数に直接設定 | PAT を平文で設定 | 最も簡単 | エージェント定義を読める人に PAT が見える | 任意（セキュリティ低下） | なし | 0 円 | 低 | 低 | × |

- 叩き台との差分：なし（R-N07「シークレットは Key Vault」を維持。叩き台では Key Vault の閉域化を R-N01 に含む）
- 判断のポイント：PAT は有効期限を短く（学習期間＋数日）、ロールは SELECT のみに制限

---

## 2. §1 の表の列の定義

| 列 | 定義 |
|---|---|
| 必要性の種類 | 冒頭の凡例の分類（技術的に必須／要件上必須／任意（コスト増・難易度増・セキュリティ低下）／要件逸脱） |
| パブリックになるもの | その案でインターネットから到達できる、またはインターネットを経由する通信・端点 |
| 費用 | 学習期間 3 日（基準）／1 日の場合。計算式は §0.4 の前提と単価による。全選択肢に共通の費用（Foundry PE・DNS 等）は §4 に計上 |
| 難易度 | 低：テンプレートや設定 1 つで済む／中：数リソースの設定と確認が要る／高：複数リソースの連携・許可リスト・待ち時間の管理が要る |
| 学習価値 | 主題である Foundry の理解に効く度合い（周辺サービスの学習は「中」以下） |

## 3. 論点同士の依存関係

| 起点の選択 | 影響を受ける論点 | 依存の内容 |
|---|---|---|
| L6-B（Snowflake をパブリック＋IP 制限） | L3 | 固定の送信元 IP が必須 → NAT Gateway（B）または Firewall（A）。既定の送信アクセス（C）は IP が変わるため不可 |
| L6-A（Snowflake Private Link） | L3、L4 | Snowflake 用 PE と DNS ゾーンを VNet に追加。Entra ID 宛ての外向きは別途必要（L3 は省略不可） |
| L1-B（Basic 構成） | L2、L10 | AI Search が不要になり L2 を自由に選べる。BYO が無いため日次削除の対象も減る |
| L1-A（Standard 構成） | L2、L10 | AI Search が必須（RAG に使わなくても課金）。AI Search を日次削除すると capability host が壊れる可能性【要確認】→ 常設が無難 |
| L1-B（Basic＋VNet 注入） | IaC 全体 | ポータルでは作成不可。Bicep／azd が必須 |
| L5（Bastion Developer） | L4 | 踏み台 VM は Bastion と同一 VNet が必須。単一 VNet なら自然に成立、ハブ＆スポークなら hub に置く |
| L8-C（プレイグラウンド） | L5 | ブラウザーが必要 → Windows 踏み台（A-1）。Linux（A-2）では不可 |
| L8-A／B（M365・Teams） | L5、L10 | 公開 REST を踏み台から実行。Foundry を日次再作成すると再公開の可能性 → L10-A と相性が良い |
| L9-A（ソースコードデプロイ） | L3 | `mcr.microsoft.com` 等への外向きが必要。NAT なら追加設定なし、Firewall なら許可ルール |
| L3-A（Firewall） | L4、L10、L6 | Firewall 用サブネット 2 個。日次削除すると IP 変動 → UDR 更新、Snowflake のネットワークポリシー更新（PIP を常設すれば回避） |
| L11-A（App Insights） | L3 | 取り込み先への外向きが必要（NAT なら設定不要） |
| L12-A（Key Vault＋PE） | DNS | `privatelink.vaultcore.azure.net` ゾーンを VNet にリンク |
| L7-B（Foundry の MCP ツール） | L1 | Basic＋VNet 注入でデータプロキシ経由の MCP が動くか【要確認】。L7-A なら影響なし |
| L2-C（用語集を Snowflake に置く） | L7 | L7 の MCP（またはコネクタ）が動くことが前提 |

---

## 4. 推奨構成の費用内訳と叩き台との比較

### 4.1 推奨構成（リソース別）

| リソース | 計算式（3 日） | 3 日（円） | 計算式（1 日） | 1 日（円） |
|---|---|---|---|---|
| Foundry アカウント・プロジェクト・モデルデプロイ | 固定費なし【推測】 | 0 | 同左 | 0 |
| PE：Foundry | 1.5909 × 72 h | 115 | 1.5909 × 8 h | 13 |
| PE：Key Vault | 1.5909 × 72 h | 115 | 1.5909 × 8 h | 13 |
| Private DNS ゾーン × 4（cognitiveservices／openai／services.ai／vaultcore） | 79.5475 × 4（月額満額） | 318 | 同左 | 318 |
| NAT Gateway＋Standard PIP＋データ 1 GB | (7.1593 ＋ 0.7955) × 72 h ＋ 7.1593 × 1 GB | 580 | (7.1593 ＋ 0.7955) × 8 h ＋ 7.1593 | 71 |
| 踏み台 VM（Windows B2s） | 9.9275 × 16.5 h | 164 | 9.9275 × 8 h | 79 |
| 踏み台ディスク（E4、時間按分【推測】） | 381.828 ÷ 730 × 72 h | 38 | 381.828 ÷ 730 × 8 h | 4 |
| Bastion Developer | 無料 | 0 | 無料 | 0 |
| hosted agent（1 vCPU／2 GiB） | 21.5256 × 15 h | 323 | 21.5256 × 5 h | 108 |
| gpt-5.4-mini | 119.3212 × 1.2M ＋ 715.9275 × 0.15M（円/1M tokens） | 251 | 119.3212 × 0.4M ＋ 715.9275 × 0.05M | 84 |
| Key Vault 操作 | 4.7728 × 約 1（万回） | 5 | 同左 | 5 |
| Application Insights／Log Analytics | 5 GB/月 以内【推測】 | 0 | 同左 | 0 |
| **Azure 合計** | | **約 1,907** | | **約 694** |
| Snowflake（トライアル中） | 無償残高から消費 | 0 | 同左 | 0 |
| 参考：Snowflake トライアル終了後 | Std 2.85／Ent 4.30 USD × 1.5 h × 155 | 663／1,000 | × 0.5 h | 221／333 |
| M365 | 使わない | 0 | 同左 | 0 |
| 参考：M365／Teams を追加する場合 | Business Basic 月契約 約 1,259【要確認】 | ＋1,259 | 同左 | ＋1,259 |

### 4.2 叩き台どおりに作った場合（参考）

前提：ハブ＆スポーク、Firewall Basic＋PIP×2、Standard 構成（Cosmos サーバーレス・Storage・AI Search Basic・Key Vault）、PE 6 個（Foundry・Cosmos・Storage・AI Search・Key Vault・Snowflake）＋SPL×2、DNS ゾーン 8 個、ACR Basic、踏み台 Linux B2s、Snowflake BC＋Private Link、M365 Business Basic。§5 の層構成どおり Foundry 一式も日次削除。日次層の課金時間は Foundry 再作成の待ちを含め (5 h＋1.5 h)×3 日＝19.5 h【推測】

| リソース | 計算式（3 日） | 3 日（円） | 1 日（円、全 8 h） |
|---|---|---|---|
| Firewall Basic＋PIP×2＋データ 1 GB | (62.8425 ＋ 0.7955×2) × 19.5 h ＋ 10.3412 | 1,267 | 526 |
| AI Search Basic | 21.1596 × 19.5 h | 413 | 169 |
| PE（日次 5 個＋SPL 2 個） | 1.5909 × 7 × 19.5 h | 217 | 102（8 個 × 8 h） |
| PE（Snowflake、常設） | 1.5909 × 72 h | 115 | （上に含む） |
| Private DNS ゾーン × 8 | 79.5475 × 8 | 636 | 636 |
| 踏み台 VM（Linux B2s）＋ディスク | 8.6548 × 19.5 h ＋ 38 | 207 | 73 |
| ACR Basic | 26.5052 × 3 日 | 80 | 27 |
| hosted agent・モデル | 推奨構成と同じ | 574 | 191 |
| Cosmos DB サーバーレス・Storage・Key Vault | RU 約 0.5M × 45.3421 ＋ 約 10 | 33 | 20 |
| **Azure 合計** | | **約 3,541** | **約 1,744** |
| Snowflake BC（トライアル中／終了後） | 5.70 × 1.5 h × 155 | 0／1,325 | 0／442 |
| M365 Business Basic（月契約） | 1 か月分【要確認】 | 1,259 | 1,259 |
| **合計（トライアル中）** | | **約 4,800** | **約 3,003** |

### 4.3 比較のまとめ

| 観点 | 推奨構成 | 叩き台どおり |
|---|---|---|
| 費用（3 日） | 約 1,907 円 | 約 4,800 円 |
| 費用（1 日） | 約 694 円 | 約 3,003 円 |
| Azure リソース数（主なもの） | 約 12（VNet、NAT、PIP、PE×2、DNS×4、Foundry、Key Vault、VM、App Insights、LA） | 約 30（VNet×3、ピアリング、UDR、Firewall、PIP×2、PE×6、SPL×2、DNS×8、Cosmos、Storage、AI Search、Key Vault、ACR、VM ほか） |
| 毎日の起動・停止 | 踏み台 VM の起動・停止のみ | Foundry 再作成（capability host 30〜35 分＋パージ・SAL 最大約 20 分）、Firewall・AI Search・PE の作成削除 |
| パブリックになるもの | Snowflake 端点（IP 制限）、NAT／App Insights の外向き、ARM | Firewall の外向き、ARM、（M365 の Activity ルート） |
| Foundry 本体の閉域 | 満たす | 満たす |

- 費用差の多くは M365（1,259 円）、Firewall（1,267 円）、DNS ゾーン数（318 円）。単発学習ではどちらも月目標（5,000〜10,000 円）の範囲内で、**判断の主軸は費用より難易度**

---

## 5. 推奨構成で残る【要確認】と構築初日の確認手順

| # | 【要確認】 | 影響する論点 | 確かめ方（構築初日） | 不成立時の対応 |
|---|---|---|---|---|
| 1 | テンプレート 11（NAT Gateway 付き、ACR 無効）でアカウント作成と capability host が成功し、所要時間はどのくらいか | L1、L3、L9、L10 | `az deployment group create` の完了時間を記録。アカウントの `provisioningState` と capability host の状態を確認 | エラー内容で分岐：アドレス帯エラーなら 172.16.x の予備案、出口不足なら NAT の関連付けを確認 |
| 2 | 踏み台のブラウザーでプレイグラウンドを開き、hosted agent と対話できるか | L5、L8 | Bastion で踏み台に RDP → Edge で `ai.azure.com` → プロジェクト → エージェント → プレイグラウンド。名前解決は `nslookup <account>.services.ai.azure.com` がプライベート IP を返すことを先に確認 | 踏み台から Responses API を Python／curl で呼ぶ（L8-D1） |
| 3 | Snowflake トライアルで選べるエディションと、`CREATE MCP SERVER`（`SYSTEM_EXECUTE_SQL`）が使えるか | L6、L7 | サインアップ画面でエディション一覧を確認。作成後 `CREATE MCP SERVER` → 踏み台から PAT 付き curl で `tools/list` | AI 機能扱いで無効ならカード登録で有効化（トライアルは継続）。それでも不可なら L7-C（Python コネクタ） |
| 4 | hosted agent の外向きが NAT の PIP から出るか（ネットワークポリシーが効くか） | L3、L6 | Snowflake の `LOGIN_HISTORY` の `CLIENT_IP` が NAT の PIP と一致することを確認。あわせて自宅 PC から同じ PAT で接続し、拒否されること（`invalid_client`）を確認 | NAT の関連付けと委任サブネットを再確認。出口が違えば、その IP を調べてポリシーに一時追加し原因を調査 |
| 5 | ソースコードデプロイ（`remote_build`）が NAT 経由で成功するか | L9 | 最小の MAF サンプルを踏み台から azd／SDK でデプロイ | `bundled`（依存同梱）に切り替え |
| 6 | hosted agent から Key Vault（PE）に MI で到達できるか | L12 | 最小サンプルで PAT の取得だけを実行し、ログ（App Insights）で確認 | RBAC（Key Vault Secrets User）と DNS ゾーンのリンクを確認 |
| 7 | Private DNS ゾーンの月額が日割りか | 費用 | 2 日目に Cost Management でゾーンの請求額を確認 | 費用影響は最大約 300 円のため運用は変えない |
| 8 | Windows 踏み台の OS ディスク（smalldisk イメージで 32 GiB に収まるか） | L5、費用 | VM 作成時に `[smalldisk]` イメージを指定 | 127 GB ディスク（E10）の単価を確認。差額は数十円規模【推測】 |
| 9 | 全削除（パージ・SAL 解放）が手順どおり完了するか | L10 | 最終日に削除スクリプトを実行し、`deletedAccounts` が空、サブネット削除が成功することを確認 | `DelegatedSubnetInUse` なら最大約 20 分待って再実行。公式の cleanup ツールを利用 |
| 11 | **Basic 構成＋VNet 注入の組み合わせで hosted agent が動くか**（F-1 は Basic＋注入、F-2 は hosted agent の最小構成を個別に確認したが、3 つを同時に満たす組み合わせの明記はない【要確認】） | L1、L9 | 構築前に公式ドキュメントとテンプレート 11 の README を再確認。構築後に最小の MAF サンプルをデプロイして呼び出す | Standard 構成（L1-A）に切り替え（Cosmos・Storage・AI Search を追加） |
| 10 | （M365 を追加する場合のみ）Business Basic の月契約価格・試用版の有無 | L8 | Microsoft 365 管理センターの購入画面 | Teams Essentials で足りるか確認、または M365 を見送り |

---

## セルフチェック

| 観点 | 結果 |
|---|---|
| ユーザー方針（簡単さ優先、Foundry 本体の閉域だけ必須、パブリック許容）に沿った推奨 | 推奨 12 項目すべてで Foundry 本体の閉域は維持。パブリックになるものを各案で明記 |
| 前回推奨（outline.md 案 2：Standard・Firewall・ハブ＆スポーク）からの独立 | L1・L3・L4・L6・L8・L10 で前回と異なる推奨 |
| 計算式 | 費用列・§4 に計算式を付記。単価は E・F の API 値、USD は 155 円 |
| 事実と推測の区別 | 【推測】【要確認】を明記 |
| Mermaid | flowchart LR、ラベルは引用符で囲み、サブグラフ ID は英数字。目視確認のみ（mermaid-cli による描画検証は未実施） |
| 秘密情報 | 実値なし |
| 書き込み先 | `tmp/` 配下のみ（docs/ には書いていない） |
