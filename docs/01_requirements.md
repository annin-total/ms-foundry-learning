# 要件定義書：閉域 Microsoft Foundry 体験学習環境

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 文書名 | 要件定義書（docs/01_requirements.md） |
| 版 | 1.3 |
| 作成日 | 2026-12-20 |
| 対象読者 | 本環境の構築者・学習者（本人） |
| 関連文書 | [設計書](./02_design.md)／[ADR 一覧](./adr/)／[裏取りログ](./99_verification-log.md)／[文書一覧](./00_README.md) |
| ID 体系 | LG-（学習ゴール）、UC-（ユースケース）、R-F／R-N（要件）、AC-（受け入れ基準）、OPT-（任意確認）、RK-（リスク）、Q-（【要確認】【推測】）、IC-（構築初日の確認項目）、EXT-（拡張。詳細は設計書 §14）、F-（図）、U-（単価の参照番号。本書内のみ）。D-／ADR- は設計書 §15 で定義 |
| 表記 | 【要確認：Q-xx】＝一次情報で未確定、【推測：Q-xx】＝根拠からの推論。全件に Q- 番号を付け、一覧は §9.2。確認が済んだ Q- は §9.2 で【解消】と根拠を示し、本文では事実として記述 |
| 変更履歴 | 末尾の「改訂履歴」章 |

---

## 2. 背景・目的・学習ゴール

### 2.1 背景

| 項目 | 内容 |
|---|---|
| 学習者 | Microsoft Foundry（以下 Foundry）・Snowflake とも未経験 |
| 形態 | 個人の単発学習（数日）。終了後は全削除し、拡張学習をしたくなった時点で再作成 |
| 方針 | 主題は Foundry。Foundry 本体の閉域化だけを必須とし、それ以外は簡素な構成を優先。対象によってはパブリック経路を許容 |

### 2.2 目的

- Foundry 本体を閉域（パブリックアクセス無効＋プライベートエンドポイント＋エージェントの VNet 注入）で構築
- Microsoft Agent Framework（MAF。Microsoft のエージェント・ワークフロー実装用フレームワーク）で作ったワークフローを hosted agent（Foundry が実行基盤を管理するコード型エージェント）として動かし、Snowflake の管理 MCP サーバー経由でデータを照会して回答する一連の流れを体験

### 2.3 学習ゴール一覧

| ID | テーマ | 完了の判定 | 対応 AC- |
|---|---|---|---|
| LG-01 | Foundry アカウントの閉域化（PNA 無効、PE、Private DNS） | 自宅 PC からデータプレーンが拒否され、踏み台からは使える理由を説明できる | AC-05 |
| LG-02 | エージェントの VNet 注入（委任サブネット、作成時のみ設定） | 注入の設定箇所と変更不可の制約を説明できる | AC-01、AC-07 |
| LG-03 | hosted agent のソースコードデプロイ（ACR なし） | 踏み台からデプロイし、プレイグラウンドで呼び出せる | AC-01 |
| LG-04 | MAF ワークフロー（Executor・Edge）の設計と実装 | 3 ステップの順次実行をトレースで確認できる | AC-02 |
| LG-05 | MCP（Snowflake 管理 MCP サーバー）の呼び出し | `SYSTEM_EXECUTE_SQL`（read_only）で照会できる | AC-04 |
| LG-06 | 閉域の内側からの操作（Bastion Developer＋踏み台） | 管理プレーンとデータプレーンの操作経路を区別できる | AC-05 |
| LG-07 | マネージド ID と閉域 Key Vault による秘密情報の取得 | PAT をコードに持たずに取得できる | AC-06 |
| LG-08 | 外向き通信の設計（NAT Gateway、固定 IP、Snowflake ネットワークポリシー） | 送信元 IP の一致と、サービスユーザーへのネットワークポリシー適用を確認できる | AC-07、AC-08 |
| LG-09 | 監視・トレース（Application Insights） | ワークフローのトレースを KQL で引ける | AC-02 |
| LG-10 | IaC による一括作成・全削除（ソフトデリート・パージ）とコスト管理 | 作成・削除がスクリプトで完了し、課金リソースが残らない | AC-09〜AC-12 |
| LG-11 | （任意）Cortex Analyst の追加 | 同じ質問を Cortex Analyst 経由でも回答できる | OPT-01 |

---

## 3. スコープ

### 3.1 対象

| 区分 | 対象 |
|---|---|
| Azure：ネットワーク | 単一 VNet（snet-agent／snet-pe／snet-jumpbox）、NAT Gateway＋固定パブリック IP、NSG、Private DNS ゾーン 4 個 |
| Azure：Foundry | Basic 構成＋BYO VNet 注入（公式テンプレート `11-private-network-basic-vnet` を改変）、プロジェクト、モデルデプロイ（gpt-5.4-mini）、hosted agent（MAF、ソースコードデプロイ） |
| Azure：周辺 | Key Vault（パブリックアクセス無効＋PE）、Bastion Developer＋踏み台 VM（Windows）、Application Insights＋Log Analytics、Cost Management の予算 |
| Snowflake | トライアル（Enterprise、Azure Japan East）、管理 MCP サーバー（`SYSTEM_EXECUTE_SQL`）、サービスユーザー＋PAT＋ネットワークポリシー、Resource Monitor、サンプルデータ `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` |
| 成果物 | 要件定義書・設計書・ADR・裏取りログ、構築手順書・パラメータシート・IaC（プロンプト2） |

### 3.2 対象外

| 項目 | 理由 |
|---|---|
| 本番／開発の環境分離 | 単発の個人学習（EXT-10） |
| 高可用性・DR・バックアップ | R-N09（可用性要求なし） |
| CMK（顧客管理キー） | 学習の主題外 |
| オンプレミス接続（VPN・ExpressRoute） | 操作は Bastion 経由の踏み台で足りる |
| RAG（検索拡張生成） | 用語集は小規模で、コードに同梱して全文参照（EXT-09 で扱う） |
| M365 Copilot Chat・Teams への公開 | 利用画面はプレイグラウンド（EXT-02 で扱う） |

### 3.3 将来拡張

| ID | 内容 | 優先度 | 前提・依存 | 追加費用の目安（§8.4） |
|---|---|---|---|---|
| EXT-01 | Standard 構成（Cosmos DB・Storage・AI Search を BYO、各 PE・DNS） | **高** | Foundry アカウント再作成（capability host・注入は後から変更不可） | 約 2,134 円／3 日 |
| EXT-02 | M365 Copilot Chat・Teams への公開 | 中 | M365 ライセンス（月契約）、REST 公開を踏み台から | 約 1,259 円／月【要確認：Q-16】 |
| EXT-03 | Azure Firewall Basic＋UDR による外向き制御 | 中 | 単一 VNet にサブネット 2 個追加、PIP の常設推奨 | 約 4,650 円／3 日 |
| EXT-04 | ハブ＆スポーク | 低 | EXT-03 とセット。Bastion は Basic 以上か hub に踏み台 | ピアリング数円＋EXT-03 |
| EXT-05 | Snowflake Business Critical＋Azure Private Link | 中 | BC の有償アカウント（トライアルでの可否は未確定） | Azure 約 194 円／3 日＋Snowflake 単価差 |
| EXT-06 | Foundry の MCP ツール（データプロキシ経由） | 中 | Basic＋注入での動作は未確認 | 0 円 |
| EXT-07 | 自作 Web UI（App Service＋VNet 統合、閉域公開） | 低 | Entra 認証設計 | 【要確認：Q-26】 |
| EXT-08 | ACR Premium＋PE によるコンテナーデプロイ | 低 | 2026-06-25 以降作成のプロジェクト | Premium 単価【要確認：Q-26】＋約 194 円／3 日 |
| EXT-09 | AI Search による用語集の RAG | 低 | EXT-01 と同時が効率的 | 約 2,147 円／3 日 |
| EXT-10 | 本番／開発の分離、ほかのデータソース | 低 | — | — |

### 3.4 コンテキスト図（F-R1）

```mermaid
flowchart LR
  learner["学習者"]
  pc["自宅 PC"]
  arm["Azure Resource Manager<br/>管理プレーン"]
  subgraph azure["Azure Japan East"]
    bastion["Bastion Developer"]
    jump["踏み台 VM<br/>ブラウザー・CLI"]
    foundry["Foundry<br/>PNA 無効・VNet 注入<br/>hosted agent"]
    kv["Key Vault<br/>PNA 無効"]
    nat["NAT Gateway<br/>固定 IP"]
  end
  sf["Snowflake トライアル<br/>管理 MCP サーバー<br/>TPCH_SF1"]
  m365["M365 Copilot Chat・Teams<br/>拡張 EXT-02"]
  learner --> pc
  pc -->|"Bicep・az CLI"| arm
  pc -->|"RDP"| bastion
  bastion --> jump
  jump -->|"プライベート"| foundry
  foundry -->|"プライベート"| kv
  foundry -->|"外向き"| nat
  jump -->|"外向き Snowsight で PAT 発行"| nat
  nat -->|"HTTPS・PAT"| sf
  pc -->|"Snowsight・MFA 初期設定"| sf
  m365 -.->|"拡張時のみ"| foundry
```

- 実線：現行構成の通信。点線：拡張（EXT-02）
- 詳細なネットワーク構成は設計書 F-02、シーケンスは設計書 F-03

---

## 4. 前提条件・制約

| 区分 | 前提・制約 | 根拠・関連 |
|---|---|---|
| テナント | Azure サブスクリプションの既定 Entra テナントを使用。M365 ライセンスは不要（EXT-02 でのみ必要） | D-01 |
| サブスクリプション | 個人の従量課金サブスクリプション | D-01 |
| Snowflake トライアル | 期限は 30 日または無償残高消化の早い方。無償残高 400 USD、期限はサインアップ日（2026-12-20）から 30 日の 2027-01-19（2026-12-20 の事前検証で確認。[事前検証 §5.1](./05_pre-verification/snowflake-trial-check.md)）。エディション（Standard／Enterprise／BC から選択可）・クラウド・リージョンはサインアップ時に選択し、作成後は変更不可（Enterprise、Azure Japan East を選択済み）。AI 機能は既定で無効（クレジットカード登録で有効化、トライアルは継続）。カード未登録で `CORTEX_USER` の付与・`CREATE MCP SERVER`・MCP 経由の SQL 実行が可能 | V-07、V-23、D-05 |
| 学習期間の制約 | 構築・学習・全削除を Snowflake トライアルの期限（2027-01-19）までに完了。期限後は新しいトライアルの作成（同じメールアドレスでの再登録可否は【要確認：Q-37】）またはカード登録による有償化 | R-N04、RK-06 |
| リージョン | Japan East。モデル推論は Global Standard のため処理地が国外になり得る。Cortex Analyst は Japan East にネイティブ提供がなく、クロスリージョン推論が必要 | R-N08、V-11 |
| Foundry 作成方法 | Azure ポータルの作成フローは VNet 注入時に BYO リソース（Cosmos DB・Storage・AI Search）を要求するため、Basic 構成＋VNet 注入は Bicep または azd でのみ作成 | D-02、D-14 |
| 変更不可の設定 | ネットワーク注入・capability host は Foundry アカウント作成時のみ設定可能。委任サブネットは作成後にサイズ変更不可 | V-02、V-03 |
| 学習スタイル | 単発・数日。学習期間中は全リソースを常設し、踏み台 VM のみ作業外に停止。終了時に全削除（パージ含む） | D-09 |
| 予算 | 月額目標 5,000〜10,000 円（上限ではない）。費用は学習期間あたりで試算し、目標と比較 | R-N04 |
| 為替 | Azure は Retail Prices API の JPY 単価を直接使用。USD 建て（Snowflake）は 1 USD＝155 円（パラメータ）。両者は別の換算で、JPY 単価から USD 換算レートは逆算しない | §8.1 |
| 操作端末 | 自宅 PC：ARM（管理プレーン）経由のリソース作成・削除、Snowsight での初期設定。踏み台 VM：閉域リソースのデータプレーン操作（エージェントのデプロイ、プレイグラウンド、シークレット投入）と、Snowsight での PAT 発行（PAT を自宅 PC に出さない） | R-N13 |
| 実環境への変更 | 本書の作成工程では Azure・Snowflake・M365 に変更を加えない（構築はプロンプト2 の手順書で実施） | CLAUDE.md §9 |

---

## 5. 利用シナリオ

### 5.1 ユースケース

| ID | アクター | ユースケース | 区分 |
|---|---|---|---|
| UC-01 | 学習者 | Bastion 経由で踏み台 VM に入り、Foundry ポータルのプレイグラウンドで hosted agent に自然言語で質問し、回答（参照元付き）を受け取る | 必須 |
| UC-02 | 学習者 | 学習開始時にスクリプトで環境を一括作成し、終了時に一括で全削除（パージ含む）する | 必須 |
| UC-03 | 学習者 | Cortex Analyst ツールを追加し、同じ質問への回答を基本フローと比較する | 任意 |

### 5.2 想定する質問例

- データ：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1`（TPC-H ベンチマークの配布サンプル、スケール係数 1）。注文日は 1992〜1998 年の範囲（用語集のデータ定義に明記）。トライアルに既定で存在（8 テーブル、注文日は 1992-01-01〜1998-08-02。事前検証で確認）
- 用語集の定義を E1（用語集参照）で読み込み、E2（SQL 生成・MCP 照会）の SQL に反映することで、正しい回答になる質問を選定

| # | 質問例 | 用語集で効く定義 | 使うテーブル | 回答に含める参照元 |
|---|---|---|---|---|
| 1 | 「1995 年の地域別の売上高（割引後）を多い順に教えて」 | 売上高＝`L_EXTENDEDPRICE × (1 − L_DISCOUNT)`、地域＝`REGION`（`NATION` 経由で顧客に紐づく）、年は `O_ORDERDATE` で判定 | LINEITEM、ORDERS、CUSTOMER、NATION、REGION | 用語「売上高」「地域」、テーブル名、実行 SQL |
| 2 | 「納期遅れの多いサプライヤー上位 10 社は？」 | 納期遅れ＝`L_RECEIPTDATE > L_COMMITDATE`、対象は注文ステータス確定（`O_ORDERSTATUS = 'F'`） | SUPPLIER、LINEITEM、ORDERS | 用語「納期遅れ」、テーブル名、実行 SQL |
| 3 | 「市場セグメント別の顧客数と平均注文額は？」 | 市場セグメント＝`C_MKTSEGMENT`（5 区分と和訳：AUTOMOBILE＝自動車 ほか）、注文額＝`O_TOTALPRICE` | CUSTOMER、ORDERS | 用語「市場セグメント」「注文額」、テーブル名、実行 SQL |
| 予備 | 「1994 年の返品率を出荷モード別に」 | 返品＝`L_RETURNFLAG = 'R'`、返品率＝返品明細数／明細数、出荷モード＝`L_SHIPMODE` | LINEITEM | 用語「返品率」、実行 SQL |

#### 期待される SQL の概要

スキーマ修飾（`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.`）は省略して記載。いずれも SELECT のみ。

| # | SQL の概要 |
|---|---|
| 1 | `SELECT r.R_NAME, SUM(l.L_EXTENDEDPRICE * (1 - l.L_DISCOUNT)) AS revenue FROM LINEITEM l JOIN ORDERS o ON l.L_ORDERKEY = o.O_ORDERKEY JOIN CUSTOMER c ON o.O_CUSTKEY = c.C_CUSTKEY JOIN NATION n ON c.C_NATIONKEY = n.N_NATIONKEY JOIN REGION r ON n.N_REGIONKEY = r.R_REGIONKEY WHERE YEAR(o.O_ORDERDATE) = 1995 GROUP BY r.R_NAME ORDER BY revenue DESC` |
| 2 | `SELECT s.S_NAME, COUNT(*) AS late_lines FROM LINEITEM l JOIN ORDERS o ON l.L_ORDERKEY = o.O_ORDERKEY JOIN SUPPLIER s ON l.L_SUPPKEY = s.S_SUPPKEY WHERE o.O_ORDERSTATUS = 'F' AND l.L_RECEIPTDATE > l.L_COMMITDATE GROUP BY s.S_NAME ORDER BY late_lines DESC LIMIT 10` |
| 3 | `SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount FROM CUSTOMER c LEFT JOIN ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY GROUP BY c.C_MKTSEGMENT ORDER BY c.C_MKTSEGMENT` |
| 予備 | `SELECT L_SHIPMODE, COUNT_IF(L_RETURNFLAG = 'R') / COUNT(*) AS return_rate FROM LINEITEM WHERE YEAR(L_SHIPDATE) = 1994 GROUP BY L_SHIPMODE ORDER BY return_rate DESC` |

- 期待値（数値）は構築後に Snowsight で同じ SQL を実行して確定し、テスト（T-）で使用
- 用語集を使わない場合に起きやすい誤り（判定の観点）：#1 割引前の金額で集計、#2 `L_SHIPDATE` との比較や未確定注文の混入、#3 区分名の英語のまま回答、予備 年の判定列の取り違え（返品率の年は出荷日 `L_SHIPDATE` で判定する想定。用語集で定義）

### 5.3 利用の流れ

1. 自宅 PC から一括作成スクリプトを実行（ARM 経由）し、Snowflake 側の SQL を Snowsight で実行
2. Bastion Developer で踏み台 VM に RDP し、踏み台のブラウザーで Snowsight（管理者ユーザー）から PAT を発行してそのまま Key Vault に投入。hosted agent をソースコードデプロイし、実行 ID に Key Vault の読み取り権限を付与
3. 踏み台の Edge で Foundry ポータルのプレイグラウンドを開き、§5.2 の質問を入力
4. hosted agent が E1 用語集参照 → E2 SQL 生成・MCP 照会（NAT 経由）→ E3 要約の順に実行し、参照元付きで回答
5. 学習終了時に全削除スクリプトを実行し、パージ完了と課金リソースの残存なしを確認

- シーケンス図は設計書 F-03

---

## 6. 機能要件（R-F）

| ID | 要件 | 区分 | 受け入れ基準 | 関連 D- |
|---|---|---|---|---|
| R-F01 | 踏み台 VM のブラウザーで Foundry ポータルのプレイグラウンドを開き、hosted agent に質問して回答を取得。プレイグラウンドで不可の場合は踏み台から Responses API で呼び出す【要確認：Q-03】 | 必須 | AC-01 | D-03、D-06、D-07 |
| R-F02 | MAF で実装する 3 ステップのワークフロー：① 同梱した用語集・データ定義を参照 → ② Snowflake MCP でデータを照会 → ③ 要約して回答 | 必須 | AC-01、AC-02 | D-03、D-04、D-11、D-15、D-17 |
| R-F03 | Snowflake 照会は Snowflake 管理の MCP サーバー（`SYSTEM_EXECUTE_SQL`、`read_only`）を MAF から直接呼ぶ。トライアル（カード未登録）で利用可を確認済み。障害時の代替として Python コネクタ（`snowflake-connector-python`）に切り替え可 | 必須 | AC-04 | D-05、D-16、D-20 |
| R-F04 | データ：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` と、hosted agent のパッケージに同梱する用語集・データ定義（Markdown） | 必須 | AC-01、AC-03 | D-15 |
| R-F05 | 回答本文に参照元（用語集の用語名、Snowflake のテーブル名、実行した SQL）をテキストで含める | 必須 | AC-03 | D-15、D-16 |
| R-F06 | Cortex Analyst ツールを同じ MCP サーバーに追加し、基本フローと同じ質問に回答（基本フローの完成後に実施） | **任意** | （OPT-01。AC に含めない） | D-19 |

---

## 7. 非機能要件（R-N）

| ID | 分類 | 要件 | 目標値・判定 | AC- |
|---|---|---|---|---|
| R-N01 | 閉域性 | Foundry アカウントはパブリックアクセス無効＋PE＋Private DNS＋エージェントの VNet 注入（必須）。Key Vault もパブリックアクセス無効＋PE。Snowflake はパブリック端点を使い、サービスユーザーにネットワークポリシー（NAT の PIP のみ）を適用。パブリックになるものを §7.1 に一覧化 | 自宅 PC から Foundry・Key Vault のデータプレーンが拒否される | AC-05、AC-06、AC-08 |
| R-N02 | ネットワーク | 単一 VNet（snet-agent／snet-pe／snet-jumpbox）。エージェントと踏み台の外向きは NAT Gateway＋固定 PIP | エージェントの送信元 IP が NAT の PIP と一致【要確認：Q-06】 | AC-07 |
| R-N03 | 運用 | 学習開始時に一括作成、終了時に一括全削除（パージ含む）。各スクリプト 1 本。学習期間中は常設、踏み台 VM のみ作業外停止。再作成時に名前が衝突しない | 作成・全削除の所要時間を記録。目標値は Q-01 の結果で確定【推測：Q-01。作成 60 分以内、削除 45 分以内】。日々の運用：踏み台 VM の起動から Bastion 接続まで 5 分以内【推測：Q-25】 | AC-09、AC-10、AC-11、AC-13 |
| R-N04 | コスト | 月額目標 5,000〜10,000 円（上限ではない）を維持し、学習期間あたり（基準 3 日／1 日）で試算して比較。学習期間の日数・作業時間はパラメータ | 基準 3 日 約 1,907 円、1 日 約 694 円（Azure、Snowflake トライアル中）。§8 | AC-10、AC-12、AC-13 |
| R-N05 | 監視 | Application Insights＋Log Analytics。ワークフローのトレースを記録（取り込みはパブリック経由を許容） | 3 ステップのスパンが確認できる | AC-02 |
| R-N06 | コスト管理 | Cost Management の予算アラート（5,000 円・10,000 円）、Snowflake の Resource Monitor（Cortex 使用時は Budgets も） | 設定の存在 | AC-12 |
| R-N07 | ID・秘密情報 | Entra ID を使用。マネージド ID を優先し、秘密情報（Snowflake PAT）は Key Vault に格納してコードから MI で取得 | PAT がコード・設定・リポジトリ・自宅 PC に存在せず、ログにも現れない | AC-06 |
| R-N08 | リージョン | Japan East。モデル推論は Global Standard（処理地が国外になり得る）。Cortex 使用時はクロスリージョン推論を許容 | — | — |
| R-N09 | 可用性 | 要求なし（SLA・冗長化・バックアップ・DR は対象外。再現性は IaC・SQL・リポジトリで担保） | — | — |
| R-N10 | 性能 | 1 質問の応答 60 秒以内を目安（判定ではなく記録）【推測：Q-25】 | 応答時間の記録 | AC-14 |
| R-N11 | ログ保持 | Log Analytics の保持 30 日、取り込みは無料枠（5 GB/月）以内を目安 | — | AC-02 |
| R-N12 | セキュリティ | 最小権限（RBAC、Snowflake ロールは SELECT のみ、MCP は read_only）、PAT は短期限、秘密情報の実値を文書・コード・リポジトリに含めない、TLS 検証を無効化しない | 秘密情報スキャンで検出なし | AC-04、AC-15 |
| R-N13 | 操作経路 | リソースの作成・削除は自宅 PC から ARM 経由。閉域リソースのデータプレーン操作（エージェントのデプロイ、プレイグラウンド、Key Vault へのシークレット投入）と Snowflake の PAT 発行は Bastion Developer 経由の踏み台 VM から | — | AC-05、AC-06 |

### 7.1 パブリックになるもの／閉域のまま（R-N01 の補足）

| 区分 | 対象 | 方向 | 緩和策 |
|---|---|---|---|
| パブリック | Snowflake のエンドポイント | 受信（Snowflake 側） | サービスユーザーは NAT の PIP からのみ許可（ネットワークポリシー）、PAT は最小権限・短期限で、発行から Key Vault への投入まで踏み台で完結。人のユーザーは Snowsight＋MFA（ネットワークポリシーの対象外） |
| パブリック | NAT Gateway の送信元 IP | 外向きのみ（受信なし） | 宛先は NSG で補助（宛先の FQDN 制御は EXT-03） |
| パブリック | Application Insights の取り込み先 | 外向きのみ | 秘密情報をログに出さない |
| パブリック | Azure Resource Manager（管理プレーン） | 受信（Azure の仕様） | Entra ID 認証・RBAC（閉域化の対象外） |
| 閉域のまま | Foundry のデータプレーン（エージェント、モデル、プレイグラウンド、デプロイ） | — | PNA 無効＋PE＋Private DNS＋VNet 注入 |
| 閉域のまま | Key Vault | — | PNA 無効＋PE＋Private DNS |

---

## 8. コスト要件と見積もり

### 8.1 試算の前提

| 項目 | 値 | 備考 |
|---|---|---|
| 学習期間（基準） | 3 日、作業 1 日 5 時間 | パラメータ |
| 常設時間 T_p | 72 h（3 日）／8 h（1 日） | 学習期間中は全部常設（D-09） |
| 踏み台 VM の稼働 T_d | 16.5 h＝(5 h＋起動停止 0.5 h)×3 日／8 h（1 日） | 起動停止 0.5 h は【推測：Q-18】 |
| hosted agent の稼働 T_w | 15 h（3 日）／5 h（1 日） | 1 vCPU／2 GiB |
| 1 日のみの場合 | 全リソース 8 h（構築 2 h＋作業 5 h＋削除 1 h） | 【推測：Q-18】 |
| モデル呼び出し | gpt-5.4-mini（Global Standard）、20 回/h × 入力 4K・出力 0.5K トークン → 3 日で入力 1.2M・出力 0.15M（1 日は 0.4M／0.05M） | 回数・トークン数は【推測：Q-18】 |
| Snowflake 稼働 | X-Small（1 クレジット/h）、1.5 h（3 日）／0.5 h（1 日） | 稼働時間は【推測：Q-18】 |
| 為替 | Azure は Retail Prices API の JPY（API 側の換算を含む値）。USD 建ての Snowflake は 1 USD＝155 円 | パラメータ（155 円は Snowflake の USD 単価の換算専用） |
| 無料扱い | Foundry アカウント・プロジェクト・capability host・モデルデプロイの固定費、Bastion Developer、VNet、Log Analytics 5 GB/月以内 | 固定費なしは【推測：Q-18】 |
| Private DNS ゾーン | 月額満額で計上（保守側） | 日割りなら 3 日 約 1,620 円、1 日 約 379 円【要確認：Q-09】 |

### 8.2 学習期間あたりの費用（現行構成）

| 提供元 | 課金の区分 | リソース | 計算式（3 日） | 3 日（円） | 計算式（1 日） | 1 日（円） | 単価の根拠（§8.6） |
|---|---|---|---|---|---|---|---|
| Azure | 常設 | Foundry アカウント・プロジェクト・モデルデプロイ | 固定費なし【推測：Q-18】 | 0 | 同左 | 0 | U-09 |
| Azure | 常設 | PE：Foundry | 1.5909 × 72 h | 115 | 1.5909 × 8 h | 13 | U-03 |
| Azure | 常設 | PE：Key Vault | 1.5909 × 72 h | 115 | 1.5909 × 8 h | 13 | U-03 |
| Azure | 常設 | Private DNS ゾーン × 4 | 79.5475 × 4（月額満額） | 318 | 同左 | 318 | U-04 |
| Azure | 常設 | NAT Gateway＋Standard PIP＋データ 1 GB | (7.1593 ＋ 0.7955) × 72 h ＋ 7.1593 × 1 GB | 580 | (7.1593 ＋ 0.7955) × 8 h ＋ 7.1593 | 71 | U-01、U-02 |
| Azure | 常設 | 踏み台ディスク（E4、時間按分【推測：Q-18】） | 381.828 ÷ 730 × 72 h | 38 | 381.828 ÷ 730 × 8 h | 4 | U-06 |
| Azure | 常設 | Bastion Developer | 無料 | 0 | 無料 | 0 | U-07 |
| Azure | 常設 | Key Vault 操作 | 4.7728 × 約 1（万回） | 5 | 同左 | 5 | U-08 |
| Azure | 常設 | Application Insights／Log Analytics | 5 GB/月以内【推測：Q-18】 | 0 | 同左 | 0 | U-12 |
| **Azure** | **常設 小計** | | | **約 1,170** | | **約 423** | |
| Azure | 作業時間連動（日次で起動・停止） | 踏み台 VM（Windows B2s） | 9.9275 × 16.5 h | 164 | 9.9275 × 8 h | 79 | U-05 |
| Azure | 作業時間連動 | hosted agent（1 vCPU／2 GiB） | (17.3954 ＋ 2 × 2.0651) × 15 h＝21.5256 × 15 h | 323 | 21.5256 × 5 h | 108 | U-10 |
| Azure | 作業時間連動 | gpt-5.4-mini | 119.3212 × 1.2M ＋ 715.9275 × 0.15M（円/1M tokens） | 251 | 119.3212 × 0.4M ＋ 715.9275 × 0.05M | 84 | U-11 |
| **Azure** | **作業時間連動 小計** | | | **約 737** | | **約 271** | |
| **Azure** | **合計** | | | **約 1,907** | | **約 694** | |
| Snowflake | トライアル中 | ウェアハウス・ストレージ | 無償残高から消費 | 0 | 同左 | 0 | U-13 |
| Snowflake | 参考：トライアル終了後 | ウェアハウス（Enterprise） | 4.30 USD × 1.5 h × 155 | 1,000 | 4.30 × 0.5 h × 155 | 333 | U-14 |
| M365 | — | 現行構成では使わない（拡張時のみ。§8.4） | — | 0 | — | 0 | — |
| **合計** | **トライアル中** | | | **約 1,907** | | **約 694** | |

- 端数処理：各行は円未満を四捨五入して表示。小計・合計は丸める前の各行の値を合算してから円未満を四捨五入するため、表示上の行の和と 1〜2 円ずれる
- 学習期間の日数を N 日に変えた場合の概算【推測：Q-18】：常設 ≒ 318（DNS 固定）＋(1,170 − 318) × N／3、作業時間連動 ≒ 737 × N／3

### 8.3 月額目標との比較

| シナリオ | 月あたりの費用（円） | 目標 5,000 円との差 | 目標 10,000 円との差 | 判定 |
|---|---|---|---|---|
| 月に 3 日の学習を 1 回（Snowflake トライアル中） | 約 1,907 | −3,093 | −8,093 | 目標内 |
| 月に 1 日の学習を 1 回（トライアル中） | 約 694 | −4,306 | −9,306 | 目標内 |
| 月に 3 日の学習を 1 回（トライアル終了後、Enterprise） | 約 2,907（1,907＋1,000） | −2,093 | −7,093 | 目標内 |
| 参考：月 30 時間（3 日の学習 2 回相当【推測：Q-18。単純倍】） | 約 3,814 | −1,186 | −6,186 | 目標内 |
| 参考：月に 3 日の学習 1 回＋EXT-02（M365 月契約） | 約 3,166（1,907＋1,259） | −1,834 | −6,834 | 目標内【要確認：Q-16】 |

- 月 30 時間は単純倍のため、Private DNS ゾーンの月額（318 円）を二重計上した保守側の値

### 8.4 拡張時の追加費用

| EXT- | 追加するもの | 3 日（円） | 1 日（円） | 計算式・備考 | 単価の根拠 |
|---|---|---|---|---|---|
| EXT-01 | Standard 構成（AI Search Basic・Cosmos DB サーバーレス・Storage、PE × 3、DNS × 3） | 約 2,134 | 約 461 | 21.1596 × 72 ＋ 1.5909 × 3 × 72 ＋ 79.5475 × 3 ＋ Cosmos・Storage 約 28（1 日は同 8 h） | U-03、U-04、U-15、U-16 |
| EXT-02 | M365 Business Basic（1 ライセンス） | 約 1,259／月 | 約 1,259／月 | 月契約（再販価格）【要確認：Q-16】。年契約は月 1,049 円だが 12 か月拘束（総額 約 12,588 円）。学習期間が 1 日でも最短 1 か月分。Teams Essentials（月 599 円）で足りるかは【要確認：Q-16】 | U-17 |
| EXT-03 | Azure Firewall Basic＋PIP × 2＋データ 1 GB（常設） | 約 4,650 | 約 526 | (62.8425 ＋ 0.7955 × 2) × 72 h ＋ 10.3412 × 1 GB。日次削除なら 3 日 約 1,074 円（× 16.5 h）。NAT を置き換える場合の NAT 分の減額は【推測：Q-18】 | U-02、U-18 |
| EXT-04 | ハブ＆スポーク（VNet ピアリング） | 約 3 | 約 3 | 1.5909 円/GB × 両方向（約 1 GB）。実質の費用は EXT-03 | U-19 |
| EXT-05 | Snowflake Business Critical＋Azure Private Link | Azure 約 194／Snowflake トライアル中 0（終了後 約 1,325） | Azure 約 92／Snowflake 終了後 約 442 | Azure：1.5909 × 72 h ＋ 79.5475。Snowflake：5.70 USD × 1.5 h × 155（Enterprise 比で 3 日 ＋約 325 円） | U-03、U-04、U-14 |
| R-F06（任意） | Cortex Analyst | 100 メッセージで 6.7 クレジット | 同左 | 67 クレジット／1,000 メッセージ。円換算は Enterprise 4.30 USD で 100 メッセージ 約 4,465 円（1 メッセージ 約 45 円）。トライアル中は無償残高から消費。SQL 実行分のウェアハウス費用は別。前提としてカード登録・クロスリージョン推論【要確認：Q-17】 | U-14、U-20 |
| EXT-08 | ACR Premium＋PE | 【要確認：Q-26】＋約 194 | 【要確認：Q-26】＋約 92 | Premium 単価未取得。PE＋DNS は EXT-05 の Azure 分と同じ式 | U-03、U-04 |
| EXT-09 | AI Search による用語集の RAG（Storage・SPL・埋め込み） | 約 2,147 | 約 385 | 21.1596 × 72 ＋ 1.5909 × 4 × 72【推測：Q-18。SPL も PE 単価】＋ 79.5475 × 2 ＋ 約 6。EXT-01 と同時なら AI Search 分は共通 | U-03、U-04、U-15 |
| EXT-06、EXT-07、EXT-10 | — | 0／【要確認：Q-26】／— | 同左 | EXT-06 は追加リソースなし。EXT-07 は App Service 単価未取得 | — |

- Cortex Analyst の円換算は、学習で使うメッセージ数が少なくても 1 メッセージあたり 約 45 円と、他の要素に比べ単価が高い。R-F06 実施時は Snowflake の Budgets で上限を設定（R-N06）

### 8.5 削減案

- 現行構成は全シナリオで月額目標内のため、**追加の削減は不要**
- 任意の削減案

| # | 削減案 | 効果の目安 | トレードオフ |
|---|---|---|---|
| 1 | 踏み台 VM の作業外停止（割り当て解除）の徹底 | 停止忘れ 1 晩（約 15 h）で約 150 円の差 | なし（R-N03 の運用どおり） |
| 2 | hosted agent のアイドルタイムアウト短縮・最小サイズ（0.25 vCPU／0.5 GiB、約 5.38 円/h） | 3 日で最大 約 240 円減【推測：Q-18】 | 応答開始の遅延、メモリ不足の可能性 |
| 3 | 1 日で完結（構築〜全削除） | 3 日比で約 1,213 円減 | 学習の深さ・試行回数が減る |
| 4 | Snowflake のウェアハウスを X-Small・`AUTO_SUSPEND=60` に固定 | トライアル残高の延命 | なし |

### 8.6 単価の根拠

- 確認日はすべて 2026-12-20。詳細な取得条件（API の `$filter`）は [裏取りログ](./99_verification-log.md) の V-13 に集約
- Retail Prices API：`https://prices.azure.com/api/retail/prices`（`currencyCode=JPY`、`armRegionName=japaneast`。Private Link・ピアリング・NAT・DNS は `Global`／`Zone 1`）

| ID | 単価 | 値（円） | 根拠 URL | 関連 V- |
|---|---|---|---|---|
| U-01 | NAT Gateway Standard（時間／データ処理） | 7.1593／h、7.1593／GB | https://prices.azure.com/api/retail/prices（`serviceName eq 'NAT Gateway'`） | V-13 |
| U-02 | Standard 静的パブリック IP | 0.7955／h | https://prices.azure.com/api/retail/prices（`serviceName eq 'Virtual Network'`） | V-13 |
| U-03 | Private Endpoint | 1.5909／h／個 | https://prices.azure.com/api/retail/prices（`contains(productName,'Private Link')`） | V-13 |
| U-04 | Private DNS ゾーン（1〜25 ゾーン） | 79.5475／ゾーン／月 | https://prices.azure.com/api/retail/prices（`serviceName eq 'Azure DNS'`） | V-13 |
| U-05 | VM B2s（Windows） | 9.9275／h | https://prices.azure.com/api/retail/prices（`serviceName eq 'Virtual Machines'`、`Standard_B2s`） | V-09、V-13 |
| U-06 | Managed Disk E4 LRS（32 GiB） | 381.828／月 | https://prices.azure.com/api/retail/prices（`skuName eq 'E4 LRS'`） | V-13 |
| U-07 | Bastion Developer | 無料 | https://learn.microsoft.com/azure/bastion/bastion-sku-comparison | V-09 |
| U-08 | Key Vault 操作（Standard） | 4.7728／1 万回 | https://prices.azure.com/api/retail/prices（`serviceName eq 'Key Vault'`） | V-13 |
| U-09 | Foundry Agent Service（固定費なし） | 0【推測：Q-18】 | https://learn.microsoft.com/azure/foundry/concepts/billing-concepts ／ https://azure.microsoft.com/pricing/details/foundry-agent-service/ | V-13 |
| U-10 | hosted agent（Hosted vCPU／Memory） | 17.3954／vCPU-h、2.0651／GiB-h | https://prices.azure.com/api/retail/prices（`productName eq 'Foundry Agents'`）／ https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents#pricing | V-01、V-13 |
| U-11 | gpt-5.4-mini Global（入力／出力） | 119.3212／715.9275（1M tokens） | https://prices.azure.com/api/retail/prices（`productName eq 'Azure OpenAI GPT5'`）／ https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule | V-11、V-13 |
| U-12 | Log Analytics 取り込み（5 GB/月まで無料、超過 531.3773／GB） | 0 | https://prices.azure.com/api/retail/prices（`serviceName eq 'Log Analytics'`） | V-13 |
| U-13 | Snowflake トライアル（30 日または無償残高） | 0 | https://docs.snowflake.com/en/user-guide/admin-trial-account | V-07 |
| U-14 | Snowflake クレジット（Azure Japan East、オンデマンド） | Std 2.85／Ent 4.30／BC 5.70 USD | https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf（2026-12-18 発効） | V-07、V-13 |
| U-15 | AI Search Basic | 21.1596／h | https://prices.azure.com/api/retail/prices（`serviceName eq 'Azure Cognitive Search'`） | V-10、V-13 |
| U-16 | Cosmos DB サーバーレス | 45.3421／1M RU | https://prices.azure.com/api/retail/prices（`productName eq 'Azure Cosmos DB serverless'`） | V-04、V-13 |
| U-17 | M365 Business Basic（年契約／月契約） | 1,049／1,259（月、税抜） | https://www.microsoft.com/ja-jp/microsoft-365/business/microsoft-365-business-basic ／ https://www.softbank.jp/business/service/cloud/microsoft-365/pdf/cidna-m365-20260701correctprice-notice.pdf（再販価格）／ https://www.microsoft.com/ja-jp/microsoft-teams/essentials | V-05 |
| U-18 | Azure Firewall Basic（時間／データ処理） | 62.8425／h、10.3412／GB | https://prices.azure.com/api/retail/prices（`serviceName eq 'Azure Firewall'`）／ https://learn.microsoft.com/azure/firewall/choose-firewall-sku | V-08 |
| U-19 | VNet ピアリング（同一リージョン） | 1.5909／GB（各方向） | https://prices.azure.com/api/retail/prices（`contains(productName,'Peering')`） | V-13 |
| U-20 | Cortex Analyst | 67 クレジット／1,000 メッセージ | https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf | V-06 |

- U-01〜U-20 は本書内だけで使う単価の参照番号（パラメータ ID の P- とは別）

---

## 9. リスク・課題・未決事項

### 9.1 リスク

| ID | リスク | 影響 | 対応 | 関連 Q- |
|---|---|---|---|---|
| RK-01 | Basic 構成＋VNet 注入＋hosted agent の組み合わせが動かない | 全体 | Standard 構成（EXT-01）へ切り替え（アカウント再作成） | Q-02 |
| RK-02 | Snowflake トライアルで MCP サーバーが使えない（AI 機能ゲート）。発生確率：低（事前検証でカード未登録のまま利用可を確認） | R-F03 | 障害時：カード登録で有効化 → 不可なら Python コネクタ | Q-05（解消） |
| RK-03 | hosted agent の外向きが NAT の IP から出ない | R-N02、R-N01（Snowflake） | 出口 IP を調査し一時許可、構成を再確認 | Q-06 |
| RK-04 | 全削除時のパージ漏れ・SAL 解放待ちで再作成やサブネット削除が失敗 | R-N03 | 削除スクリプトに待機・確認を組み込む、名前接尾辞の変更 | Q-11 |
| RK-05 | モデルの退役（gpt-5.4-mini：2027-09-21）・クォータ不足 | R-F02 | モデル名・版・容量をパラメータ化、代替モデルを ADR に記載 | Q-14 |
| RK-06 | Snowflake トライアル期限切れ（2027-01-19）・残高消化（400 USD） | R-F03 | Resource Monitor、期限日までに学習・全削除を完了、終了後の従量単価を併記。期限後は新しいトライアル（Q-37）またはカード登録 | Q-04（解消）、Q-37 |
| RK-07 | 費用試算の推測値（稼働時間・呼び出し回数）の外れ | R-N04 | 予算アラート、学習中に Cost Management を確認 | Q-18 |
| RK-08 | hosted agent の Python パッケージが RC で API が変わる | R-F02 | 版を固定、確認日を記載 | Q-15 |

### 9.2 【要確認】【推測】一覧

| ID | 種別 | 内容 | 影響する R-／D- | 確認方法 | 関連 IC-／V- |
|---|---|---|---|---|---|
| Q-01 | 要確認 | テンプレート 11 改変版（NAT 付き、ACR 無効）の作成成功と所要時間（プラットフォーム管理 capability host の作成待ち） | R-N03／D-02、D-14 | 作成時に時間を記録 | IC-02／V-02 |
| Q-02 | 要確認 | Basic 構成＋VNet 注入＋hosted agent の組み合わせが動くか（個別には確認済み、同時の明記なし） | R-F01、R-F02／D-02、D-03 | 公式文書・テンプレート README の再確認、最小サンプルで実機確認 | IC-01、IC-06／V-01、V-02 |
| Q-03 | 要確認 | プレイグラウンドで hosted agent と対話できるか（踏み台のブラウザー、PNA 無効） | R-F01／D-06 | 踏み台の Edge で確認 | IC-06／V-05 |
| Q-04 | 解消 | 【解消：事前検証 V-SF-01、V-SF-02（2026-12-20）】Standard／Enterprise／BC を選択可、Azure Japan East あり、無償残高 400 USD、期限は 2027-01-19。構築時は期限・残高の再確認のみ（IC-03） | R-N04／D-05 | サインアップ画面、Snowsight の残高表示 | IC-03／V-07 |
| Q-05 | 解消 | 【解消：事前検証 V-SF-06〜10、V-SF-12〜13（2026-12-20）】カード未登録で `SNOWFLAKE.CORTEX_USER` の付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行がすべて成功。Python コネクタは障害時の代替 | R-F03／D-16 | トライアルで作成を試行、`tools/list` | IC-03／V-06 |
| Q-06 | 要確認 | hosted agent（委任サブネット）の外向きが NAT の PIP から出るか（確認方法は事前検証で確立：PAT による MCP 呼び出しが `LOGIN_HISTORY_BY_USER` に `CLIENT_IP` 付きで記録される） | R-N02、R-N01／D-12、D-05 | `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` の `CLIENT_IP` | IC-04／V-12 |
| Q-07 | 要確認 | ソースコードデプロイの `remote_build` が NAT 経由で成功するか（PyPI 取得経路） | D-04 | 最小サンプルのデプロイ | IC-05／V-01 |
| Q-08 | 要確認 | hosted agent から Key Vault（PE）に MI で到達できるか | R-N07／D-20 | 最小サンプルで PAT 取得のみ | IC-07 |
| Q-09 | 要確認 | Private DNS ゾーンの課金が日割りか（試算は月額満額） | R-N04 | Cost Management | IC-10／V-13 |
| Q-10 | 要確認 | Windows smalldisk イメージで E4（32 GiB）に収まるか。使うイメージ SKU（`2022-datacenter-azure-edition-smalldisk` の存在は未確認。確実なのは `2025-datacenter-azure-edition-smalldisk`、`2022-datacenter-smalldisk-g2`） | R-N04／D-07 | VM 作成時 | IC-08／V-09 |
| Q-11 | 要確認 | 全削除（パージ・SAL 解放）が手順どおり完了し、同名の再作成・サブネット削除ができるか | R-N03／D-09 | 最終日に削除スクリプト | IC-11 |
| Q-12 | 要確認 | 10.x 帯で「172 or 192」エラーが出るか。snet-agent に NSG を付けられるか。snet-jumpbox の NSG で Bastion Developer 経由の RDP に明示規則が要るか | R-N02／D-13 | 作成時のエラー確認 | IC-02／V-03 |
| Q-13 | 要確認 | 委任サブネットで既定の送信アクセスが無効でも、NAT の関連付けでエージェントのプロビジョニングが通るか | R-N02／D-12 | 作成時 | IC-02／V-03 |
| Q-14 | 要確認 | 新規サブスクリプションで gpt-5.4-mini（Global Standard）のクォータ・登録要否 | R-F02／D-17 | デプロイ時 | IC-09／V-11 |
| Q-15 | 解消 | 【解消：調査 V-24（2026-12-20）】版：`agent-framework-foundry-hosting-responses==1.0.0rc2`、`agent-framework-foundry==2.1.0`、`agent-framework-core==1.29.0`。公開は `ResponsesWorkflowHostServer`、定義は `azure.yaml` 1 本、azd 拡張は `azure.ai.agents`（メタパッケージ `microsoft.foundry`）。RC 版の固定は構築日に PyPI で再確認（RK-08） | R-F02／D-03、D-04、D-11 | 構築日に PyPI で版を再確認 | V-01、V-24 |
| Q-16 | 要確認 | （拡張時のみ）M365 Business Basic の月契約価格・試用版、Teams Essentials で足りるか、`publishScope`（`Shared`＝ポータル表記 Just you・FAQ 上の Individual／`Tenant`）の扱い | EXT-02／D-01、D-06 | M365 管理センター、公式手順 | V-05 |
| Q-17 | 要確認 | （任意時のみ）Cortex Analyst：カード登録の要否、Japan East でのクロスリージョン推論の既定値、費用。事前検証では未実施（V-SF-16）。OPT-01 実施時に `SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT` から確認 | R-F06／D-19 | Snowsight で設定確認、Budgets | V-06 |
| Q-18 | 推測 | 費用試算の推測値：起動停止 0.5 h/日、モデル 20 回/h・入力 4K・出力 0.5K、Snowflake 稼働 1.5 h、Foundry 固定費なし、Log Analytics 5 GB/月以内、ディスクの時間按分、日数換算、SPL の単価、削減効果、hosted agent の課金表示、ADR の比較値（ADR-009 C の日次化、ADR-018 B の DNS ゾーン数） | R-N04 | 学習中に Cost Management で実績確認 | V-13 |
| Q-19 | 解消 | 【解消：調査 V-24（2026-12-20）】実行 ID はエージェント固有の Entra Agent ID（作成時に生成、以後のバージョンでも同一）。Key Vault の RBAC はデプロイ後に `instance_identity.principal_id` へ付与。モデル呼び出しのロールは不要。Key Vault（PE）への到達は Q-08 | R-N07／D-20 | IC-07 で付与・到達を実機確認 | IC-07／V-01、V-24 |
| Q-20 | 解消 | 【解消：調査 V-24（2026-12-20）】学習者はプロジェクトスコープで Foundry Project Manager（エージェントのデプロイ・呼び出し）、Key Vault スコープで Key Vault Secrets Officer、リソース作成・削除・パージはサブスクリプション Owner | R-N12／D-02 | 構築時にデプロイが通ることを確認 | V-02、V-24 |
| Q-21 | 解消 | 【解消：調査 V-25（2026-12-20）】PNA 無効でも ARM（Bicep）からシークレットを作成可（管理プレーン）。ただし秘密値を IaC・デプロイ履歴に載せないため、VM 管理者パスワードは既定どおりパスワードマネージャーに保存し、PAT は踏み台から投入 | R-N07／D-20、D-07 | — | V-25 |
| Q-22 | 推測 | 用語集のサイズが小さく、全文をプロンプトに入れても費用・精度に問題がない（TPC-H 8 テーブル規模） | R-F02／D-15 | 実装時にトークン数を計測 | — |
| Q-23 | 要確認 | gpt-5.4-mini の Agent Service のツール対応表で Function が No と表示される件。E2 はモデルの tool calling に依存せず、SQL 生成後にコードから MCP を呼ぶ設計で回避できるか | R-F02、R-F03／D-16、D-17 | 公式表の再確認、実装時 | V-11 |
| Q-24 | 解消 | 【解消：調査 V-25（2026-12-20）】Foundry アカウントの CAF 略語は `aif`（プロジェクトは `proj`）。アカウント名 2〜64 文字、Key Vault 名 3〜24 文字（`kv-fdylab-jpe-<sfx>` の `<sfx>` は最大 10 文字） | —（命名） | — | V-25 |
| Q-25 | 推測 | 時間の目安：1 質問の応答 60 秒（ワークフロー全体の上限 240 秒・hosted agent の `proxy_timeout` 約 5 分未満）、踏み台 VM の起動から Bastion 接続まで 5 分 | R-N03、R-N10 | AC-14 で記録、運用時に計測 | — |
| Q-26 | 要確認 | （拡張・代替案のみ）未取得の単価・課金単位：ACR Premium（EXT-08）、App Service（EXT-07）、Microsoft 管理 VNet のマネージド Firewall（テンプレート 18）、DNS Private Resolver の課金単位、gpt-5.4-nano・gpt-6 系の単価、Cosmos DB サーバーレスのストレージ単価（EXT-01）、gpt-5-mini の標準メーター | EXT-07、EXT-08／D-02、D-04、D-06、D-07、D-10、D-14、D-17 | 採用を検討する時点で Retail Prices API を取得 | V-13 |
| Q-27 | 解消 | 【解消：調査 V-25（2026-12-20）】`microsoft-foundry/foundry-samples`、MIT、コミット `17cd7b5b39412c4afb6f5805fd6ecd7f6ee12629`（2026-11-18）。ADR-014 に記録 | R-N03／D-14 | — | V-14、V-25 |
| Q-28 | 要確認 | （拡張・不採用案のみ）未調査の動作・仕様：Foundry の File Search を hosted agent から閉域で使えるか、gpt-6 系の本構成での動作、Standard 構成で AI Search を削除した場合の capability host への影響、Snowflake SQL API の PAT 対応、ほか裏取りログの【要確認】列で「拡張時」「不採用案」とした項目（V-02、V-04〜V-10、V-12、V-14、V-18、V-19、V-21） | EXT-01〜EXT-09／D-09、D-15、D-16、D-17 | 採用を検討する時点で公式文書を確認 | V-02、V-04〜V-10、V-12、V-14、V-18、V-19、V-21 |
| Q-29 | 推測 | snet-pe の PE ネットワークポリシーを有効にすると `nsg-fdylab-pe-jpe` が PE に効く。テンプレート 11 の既定値は未確認 | R-N12／D-13 | 公式文書、作成後に PE の有効規則を確認 | IC-02／V-03 |
| Q-30 | 解消 | 【解消：事前検証 V-SF-01（2026-12-20）】Enterprise を選択。SQL 照会・PAT・ネットワークポリシー・MCP がすべて Enterprise トライアルで動作 | R-F03、R-N04／D-05 | — | V-16、V-23 |
| Q-31 | 推測 | 判断理由・不採用案の評価に関する推測：ADR-001 C の別テナントとの衝突、ADR-008 C の学習範囲、ADR-010 C の hosts の限界、ADR-011 B のサンプル量、ADR-019 の難易度、V-10 の Markdown 主体、V-21 の経路条件・Python コネクタの手順 | —（現行構成の成否に影響しない） | 再検討の条件に該当した時点で確認 | V-10、V-21 |
| Q-32 | 解消 | 【解消：事前検証 V-SF-04、V-SF-05、V-SF-12〜13（2026-12-20）】`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` は既定で存在（8 テーブル、`O_ORDERDATE` は 1992-01-01〜1998-08-02） | R-F04／D-05 | — | V-23 |
| Q-33 | 解消 | 【解消：事前検証 V-SF-06〜11、V-SF-15（2026-12-20）】PAT の値は発行ダイアログでのみ表示（再表示不可）、JWT 形式で 128 文字超。`SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC` で `level=USER` を確認、許可 IP は `DESC NETWORK RULE` の value_list で確認。遮断時の挙動は Q-34 | R-N01、R-N07／D-05、D-20 | — | V-23 |
| Q-34 | 要確認 | ネットワークポリシーで拒否されたときの HTTP ステータス・エラーコード・本文、反映時間。`394400`（PAT の失効・期限切れ）が遮断でも返るか | R-N01／D-05 | 構築時の AC-08（NAT の IP で許可、別 IP で拒否） | AC-08／V-23 |
| Q-35 | 推測 | PAT の認証失敗が `LOGIN_HISTORY_BY_USER` に残らない（事前検証で 394400 の記録なし） | R-N01／D-05 | AC-08 で拒否時のログイン履歴を確認 | AC-08／V-23 |
| Q-36 | 要確認 | ポリシーから参照中のネットワークルールに対する `CREATE OR REPLACE NETWORK RULE` の再実行可否。回避策として値の変更は `ALTER NETWORK RULE ... SET VALUE_LIST` を使用 | R-N01／D-05 | 再実行が必要になった時点で確認 | IC-03／V-23 |
| Q-37 | 要確認 | 同じメールアドレスでのトライアル再登録の可否（期限切れ時のみ） | R-N04／D-05 | 期限切れ時にサインアップ画面で確認 | V-23 |
| Q-38 | 要確認 | `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` ヘッダーの要否（事前検証は `Authorization: Bearer` と併用して成功。Bearer のみでの動作は未確認。設計・コードは 2 ヘッダー併用を既定） | R-F03／D-16 | Snowflake Docs、実装時 | V-23 |
| Q-39 | 推測 | `read_only` による拒否のエラー `!399517!` の意味（read_only の効果と推測。AC-04 は 400109 と合わせて判定） | R-F03、R-N12／D-16 | AC-04 | AC-04／V-23 |
| Q-40 | 要確認 | azd の `azure.yaml` の `entryPoint` 表記（文字列／配列）と、`azure.ai.project` の `endpoint: ${VAR}` の展開（azd 拡張の版依存） | D-04／D-14 | `azd ai agent init` の生成内容とデプロイ結果 | IC-05／V-24 |
| Q-41 | 推測 | エージェントを削除・再作成すると Agent ID が新しくなり、Key Vault Secrets User の再付与が必要。Entra 上の Agent ID の残存の扱いも未確認 | R-N07／D-20 | 再デプロイ時と全削除時に確認 | IC-07／V-24 |
| Q-42 | 要確認 | Foundry アカウントの API を `2026-03-15-preview` に上げたとき、モデルデプロイ・プロジェクト・接続の API との互換 | D-14 | `az bicep build`、`az deployment sub what-if` | IC-02／V-25 |
| Q-43 | 要確認 | Bicep でプロジェクトを作成したとき、学習者に Foundry User が自動付与されるか（Foundry Project Manager の割り当てとの重複回避） | R-N12／D-02 | 作成後のロール割り当ての確認 | IC-02／V-24 |
| Q-44 | 要確認 | アカウントの App Insights 接続で `APPLICATIONINSIGHTS_CONNECTION_STRING` が hosted agent に注入されトレースが届くか。独自スパンが `AppDependencies` に入るか | R-N05／D-18 | IC-06 後にポータルの Traces タブと KQL で確認 | IC-06／V-24 |
| Q-45 | 要確認 | Bastion Developer の RDP クリップボード共有により、踏み台でコピーした PAT が自宅 PC のクリップボードに伝わるか | R-N07、R-N12／D-07、D-20 | PAT 投入時に自宅 PC のクリップボード履歴を確認。手順では踏み台・自宅 PC の両方で消去 | IC-03／V-09 |
| Q-46 | 要確認 | Key Vault の監査ログ（`AzureDiagnostics`）でシークレット取得の呼び出し元 ID が入る列名（`identity_claim_*` 系） | R-N07／D-18、D-20 | AC-06 の確認時に KQL で列を確認 | IC-07 |
| Q-47 | 要確認 | 秘密情報スキャンに使う gitleaks のサブコマンド（新しい版の `git`／`dir` と旧版の `detect`） | R-N12 | 実行時に `gitleaks --help` で確認 | — |
| Q-48 | 要確認 | Snowsight の画面のメニュー名（PAT の発行画面以外は SQL を正とする） | R-N13／D-05 | 構築時に画面を確認 | IC-03 |
| Q-49 | 要確認 | azd のソースコードデプロイが zip 作成時に .gitignore 等で `glossary/`・`packages/` を除外するか（除外は直下 .gitignore に置き、app/workflow/.gitignore には書かない） | R-F02、R-F04／D-04、D-15 | B-50-03 で `azd ai agent code download` の zip を確認 | IC-05 |
| Q-50 | 要確認 | 予算の `startDate` が翌月以降の再 deploy で変わる場合に更新エラーになるか | R-N06／D-18 | 再 deploy 時の what-if。エラー時は予算を削除して再実行 | IC-02 |
| Q-51 | 要確認 | `a365LoggingEnabled`（API 2026-03-15-preview）を ARM が受理するか（Bicep の型定義にないため BCP037 を抑止） | R-N12／D-14 | what-if・初回作成。拒否時はプロパティを外して再実行 | IC-02 |
| Q-52 | 要確認 | hosted agent が暗黙作成するアカウント capability host が、アカウント削除をブロックするか | R-N03／D-09 | B-90-02 の結果 | IC-11 |
| Q-53 | 要確認 | ローカル実行時の既定のチェックポイント保存先（`CheckpointStoreProvider`）がプロジェクトに接続できるか | R-F02／D-11 | B-50-02 のローカル実行 | IC-06 |
| Q-57 | 要確認 | Cost Management の query API の版・次元名（`MeterSubCategory`）とコストデータの反映遅延 | R-N04／D-18 | B-80-04 で実行・観察 | IC-10 |
| Q-58 | 推測 | `az group delete` の一括削除で ARM が依存順（PE・NIC・Bastion → VNet）を解決し 1 回で完了するか | R-N03／D-09 | B-90-02 の結果 | IC-11 |
| Q-59 | 要確認 | Azure ポータル・Foundry ポータルの画面名とパス（クォータ、削除済みリソースの管理、エージェントの削除）。CLI を正とする | R-N13／D-06 | 構築時に画面を確認 | IC-09 |

- 要件定義書・設計書・ADR・裏取りログの【要確認】【推測】は、すべて上表の Q- 番号付きで記載。費用の推測（§8）は Q-18 に集約し、学習中の実績で置き換え
- Q-54〜Q-56、Q-60 は欠番（手順書・コードの作業中に仮置きした番号で、確認項目として採用しなかった）
- 種別が「解消」の Q- は根拠を内容の先頭に【解消：…】で示す（ID は欠番にしない）

### 9.3 構築初日の確認項目（IC-）

- 位置づけ：AC-（完成した環境の合否）とは別管理の、**構築手順の中に置く関門**。不成立時は代替案へ分岐し、結果を [裏取りログ](./99_verification-log.md) に追記して対応する Q- を解消
- プロンプト2 では各 IC- を該当する構築手順（B-）の「確認」に埋め込む。IC-04 は AC-07、IC-11 は AC-10 と同じ確認のため T- と共用

| ID | 確認内容 | 解消する Q- | 確認するタイミング | 不成立時の分岐 |
|---|---|---|---|---|
| IC-01 | Bicep 設計書の再確認：Basic＋VNet 注入＋hosted agent の組み合わせが公式に明記されているか | Q-02 | 構築前 | 明記がなければ IC-06 で実機確認、不可なら EXT-01 |
| IC-02 | テンプレート 11 改変版（NAT 付き、ACR 無効）の作成成功と所要時間 | Q-01、Q-12、Q-13 | 作成時 | アドレスエラー → 予備案 172.16.x |
| IC-03 | Snowflake トライアルの確認（エディション一覧・サンプルデータ・`CORTEX_USER`・`CREATE MCP SERVER` は事前検証で消化済み）。残り：①期限（2027-01-19）と残高が学習期間をカバー（Q-04）、②事前検証で残したオブジェクトの存在と設定、③ネットワークルール `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の値を `<nat-pip>/32` へ `ALTER`（Q-36 の回避）、④踏み台で PAT を発行・Key Vault に投入し `tools/list` が 200 | Q-04、Q-36 | ①②：Snowflake 準備時、③：NAT の PIP 確定後、④：踏み台・Key Vault の完成後 | 期限切れ：新しいトライアル（Q-37）またはカード登録。オブジェクト未作成：`snowflake/sql/` で作成 |
| IC-04 | hosted agent の送信元 IP が NAT の PIP（AC-07 と共用） | Q-06 | 最小エージェントのデプロイ後 | 出口 IP を調査 |
| IC-05 | ソースコードデプロイ（`remote_build`）の成功 | Q-07 | 最小エージェントのデプロイ時 | `bundled` に切り替え |
| IC-06 | 最小 MAF サンプルの hosted agent がプレイグラウンドで応答 | Q-02、Q-03 | 最小エージェントのデプロイ後 | Responses API で呼ぶ／EXT-01 |
| IC-07 | hosted agent の実行 ID（エージェント固有の Entra Agent ID）を `instance_identity.principal_id` で特定し、デプロイ後に Key Vault Secrets User を付与して、Key Vault（PE）に到達 | Q-08 | 最小エージェントのデプロイ後（PAT 取得のみ実行） | RBAC 付与先・反映待ち・DNS リンクの確認 |
| IC-08 | Windows smalldisk イメージで踏み台が作成できる | Q-10 | 作成時 | 127 GB ディスクの単価を確認 |
| IC-09 | gpt-5.4-mini のデプロイとクォータ | Q-14 | 作成時 | 代替モデル（ADR-017） |
| IC-10 | Private DNS ゾーンの課金が日割りか | Q-09 | 2 日目 | 運用は変えない（影響は最大約 300 円） |
| IC-11 | 全削除（パージ・SAL 解放）が手順どおり完了 | Q-11 | 最終日（AC-10 と共用） | 最大約 20 分待って再実行 |

---

## 10. 受け入れ基準

### 10.1 受け入れ基準（AC-。テストケース T- の元）

| ID | 基準 | 判定方法 | 対応 R- |
|---|---|---|---|
| AC-01 | プレイグラウンドで質問例 3 件（§5.2）に回答が返り、数値が Snowsight で実行した同じ SQL の結果と一致 | 踏み台の Edge で質問 → 回答と期待値を照合 | R-F01、R-F02、R-F04 |
| AC-02 | 1 回の質問で E1→E2→E3 の順にステップが実行されたことを App Insights のトレースで確認できる | KQL（設計書 §10 の例） | R-F02、R-N05、R-N11 |
| AC-03 | 回答に用語集の用語名・テーブル名・実行 SQL が含まれる | 回答本文の目視 | R-F04、R-F05 |
| AC-04 | Snowflake 照会が管理 MCP サーバー経由で行われ、更新系 SQL（例：`CREATE TABLE`）が拒否される | Snowflake の `QUERY_HISTORY` と、踏み台で Key Vault から PAT をシェル変数に取得し（ファイルに保存しない）、`tools/call` に更新系 SQL を送り拒否を確認 | R-F03、R-N12 |
| AC-05 | Foundry アカウントのパブリックアクセスが無効で、自宅 PC からのデータプレーン呼び出しが拒否され、踏み台からは `<account>.services.ai.azure.com` がプライベート IP に解決される | `az` で `publicNetworkAccess` を確認、自宅から呼び出し（403 等）、踏み台で `nslookup` | R-N01、R-N13 |
| AC-06 | Key Vault のパブリックアクセスが無効。PAT はコード・設定・リポジトリ・自宅 PC に存在せず、実行時は hosted agent が Key Vault から MI で取得する | `az keyvault show`、秘密情報スキャン（AC-15）、Key Vault の監査ログで取得主体が実行 ID であること、App Insights の依存関係（値は出さない） | R-N01、R-N07、R-N13 |
| AC-07 | hosted agent の Snowflake への送信元 IP が NAT の PIP と一致 | `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` の `CLIENT_IP` | R-N02 |
| AC-08 | サービスユーザー `FDYLAB_AGENT_SVC` にネットワークポリシー（NAT の PIP のみ許可）が適用され、同ユーザーのログインの送信元 IP が NAT の PIP のみ | `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC`、`DESCRIBE NETWORK POLICY FDYLAB_NP_AGENT`、`DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の value_list、`TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 20))`（`USE DATABASE` が必要）で同ユーザーの `CLIENT_IP` が NAT の PIP のみ（PAT を踏み台の外に持ち出さない）。遮断時の応答は【要確認：Q-34】 | R-N01 |
| AC-09 | 一括作成スクリプトで全リソースが作成され、所要時間が記録されている | スクリプトの終了コードとログ | R-N03 |
| AC-10 | 全削除スクリプトの後、課金リソースが残らず、Foundry の削除済みアカウントと Key Vault がパージ済み | `az resource list`、`deletedAccounts` が空、`az keyvault list-deleted` | R-N03、R-N04 |
| AC-11 | 名前の接尾辞を変えたパラメータで、再作成の what-if が成功する | `az deployment sub what-if`（`main.bicep` はサブスクリプションスコープ） | R-N03 |
| AC-12 | 予算アラート 2 件と Snowflake Resource Monitor が設定されている | ポータル／`SHOW RESOURCE MONITORS` | R-N04、R-N06 |
| AC-13 | 踏み台 VM の割り当て解除で VM の時間課金が止まり、学習期間の実費が試算から大きく外れない | VM の電源状態、Cost Management | R-N03、R-N04 |
| AC-14 | 質問例 3 件の応答時間が記録されている（目安 60 秒） | App Insights のリクエスト時間 | R-N10 |
| AC-15 | リポジトリに秘密情報の実値が含まれない | 秘密情報スキャン（ツールは P- で決定）と目視 | R-N12 |

### 10.2 任意確認（受け入れ基準に含めない）

| ID | 基準 | 対応 R- |
|---|---|---|
| OPT-01 | Cortex Analyst ツールを追加した MCP サーバーで、質問例 1 件以上に回答が返る（費用・クロスリージョン推論の設定を記録） | R-F06 |

### 10.3 要件 → 受け入れ基準の対応表

| 要件 | AC- | 備考 |
|---|---|---|
| R-F01 | AC-01 | |
| R-F02 | AC-01、AC-02 | |
| R-F03 | AC-04 | |
| R-F04 | AC-01、AC-03 | |
| R-F05 | AC-03 | |
| R-F06 | （OPT-01） | 任意要件 |
| R-N01 | AC-05、AC-06、AC-08 | |
| R-N02 | AC-07 | |
| R-N03 | AC-09、AC-10、AC-11、AC-13 | |
| R-N04 | AC-10、AC-12、AC-13 | |
| R-N05 | AC-02 | |
| R-N06 | AC-12 | |
| R-N07 | AC-06 | |
| R-N08 | — | 設定値の確認のみ（設計書 §6.4 のモデルデプロイ表） |
| R-N09 | — | 要求なし |
| R-N10 | AC-14 | 記録のみ（合否判定なし） |
| R-N11 | AC-02 | 保持期間の設定は設計書 §10 |
| R-N12 | AC-04、AC-15 | |
| R-N13 | AC-05、AC-06 | |

- R- → D- → 設計書の節のトレーサビリティマトリクスは [設計書 §15](./02_design.md) に掲載

---

## 11. 用語集

| 区分 | 用語 | 説明 |
|---|---|---|
| Foundry | Microsoft Foundry | Azure の AI アプリ・エージェント開発基盤（旧 Azure AI Foundry） |
| Foundry | Foundry アカウント | Foundry の最上位リソース（Cognitive Services 種別）。ネットワーク設定・モデルデプロイの単位 |
| Foundry | Foundry プロジェクト | アカウント配下の作業単位。エージェントや接続を管理 |
| Foundry | Agent Service | Foundry のエージェント実行・管理サービス |
| Foundry | hosted agent | 自作コード（MAF など）を Foundry 管理の実行基盤で動かすエージェント |
| Foundry | prompt agent | 指示文とツール定義だけで作るエージェント（hosted agent との対比用） |
| Foundry | Basic 構成 | エージェントのデータ（会話など）を Microsoft 管理のストレージに置く構成。会話は 60 日で自動削除 |
| Foundry | Standard 構成 | エージェントのデータを自前の Cosmos DB・Storage・AI Search に置く構成（EXT-01） |
| Foundry | capability host | エージェント機能の実行設定。Basic 構成ではプラットフォーム管理。作成後の変更不可 |
| Foundry | ネットワーク注入（VNet 注入） | エージェントの実行基盤を自前 VNet の委任サブネットに配置する設定。アカウント作成時のみ設定可能 |
| Foundry | プレイグラウンド | Foundry ポータル上でエージェントやモデルと対話する画面 |
| Foundry | Responses API | エージェント・モデルを呼び出す API。プレイグラウンドの代替手段 |
| Foundry | ソースコードデプロイ | コンテナーイメージを作らず、コードを zip でアップロードして hosted agent を作る方式。`remote_build`（依存をサーバー側で取得）と `bundled`（依存を同梱）がある |
| Foundry | モデルデプロイ | アカウント内で使えるようにしたモデルの実体（名前・版・容量） |
| Foundry | Global Standard | 推論を Azure 全体のリージョンで処理するデプロイ種別 |
| Foundry | データプロキシ | Foundry の組み込みツールが閉域リソースに到達するための中継（EXT-06） |
| Foundry | ソフトデリート | 削除後も一定期間（Foundry アカウントは 48 時間）復元可能な状態で残る仕組み。同名で再作成不可 |
| Foundry | パージ | ソフトデリート状態のリソースを完全に消去する操作 |
| MAF | Microsoft Agent Framework（MAF） | Microsoft のエージェント・マルチエージェントワークフロー実装用フレームワーク（Python／.NET） |
| MAF | ワークフロー | Executor を Edge でつないだ処理の流れ |
| MAF | Executor | ワークフローの 1 ステップを担う処理単位（本書の E1〜E3） |
| MAF | Edge | Executor 間のデータの受け渡し経路 |
| MAF | MCP（Model Context Protocol） | AI アプリがツール・データにアクセスするための標準プロトコル |
| MAF | MCP クライアント（`MCPStreamableHTTPTool`） | MAF から HTTP 経由で MCP サーバーを呼ぶクラス |
| Azure ネットワーク | VNet | Azure の仮想ネットワーク |
| Azure ネットワーク | サブネット | VNet 内のアドレス区画 |
| Azure ネットワーク | サブネットの委任 | サブネットを特定サービス（ここでは `Microsoft.App/environments`）専用にする設定 |
| Azure ネットワーク | NSG | サブネット・NIC 単位の通信許可・拒否ルール |
| Azure ネットワーク | NAT Gateway | サブネットの外向き通信を固定パブリック IP に集約するサービス |
| Azure ネットワーク | パブリック IP（PIP） | Azure リソースに割り当てる公開 IP アドレス |
| Azure ネットワーク | 既定の送信アクセス | 明示的な出口がないサブネットに Azure が与える暗黙の外向き通信。新規 VNet では既定で無効化の方向 |
| Azure ネットワーク | UDR | ユーザー定義ルート。通信の経路を指定（EXT-03 で使用） |
| Azure ネットワーク | プライベートエンドポイント（PE） | PaaS を VNet 内のプライベート IP で公開する NIC |
| Azure ネットワーク | Private DNS ゾーン | VNet 内だけで有効な DNS ゾーン。PE の名前解決に使用 |
| Azure ネットワーク | パブリックネットワークアクセス（PNA） | PaaS のパブリック端点の有効・無効設定 |
| Azure ネットワーク | SAL（サービス関連付けリンク） | 委任サブネットとサービスの関連付け。解放までサブネットを削除できない |
| Azure ネットワーク | Azure Bastion（Developer SKU） | ブラウザー経由で VM に RDP／SSH する無料 SKU。同一 VNet の VM 1 台・1 セッションのみ |
| Azure ネットワーク | 踏み台 VM | VNet 内から閉域リソースを操作するための VM |
| Azure ネットワーク | 管理プレーン（ARM） | リソースの作成・削除・設定を行う Azure Resource Manager の API。パブリック |
| Azure ネットワーク | データプレーン | リソースの中身（エージェント、シークレットなど）を操作する API。閉域化の対象 |
| Azure その他 | Entra ID | Microsoft の ID 基盤（旧 Azure AD） |
| Azure その他 | マネージド ID（MI） | Azure リソースに付与する、資格情報不要の ID |
| Azure その他 | RBAC | ロールベースのアクセス制御 |
| Azure その他 | Key Vault | 秘密情報・鍵・証明書の保管サービス |
| Azure その他 | Application Insights | アプリのトレース・ログを収集する監視サービス |
| Azure その他 | Log Analytics | ログの保管・検索基盤（ワークスペース） |
| Azure その他 | KQL | Log Analytics の検索言語 |
| Azure その他 | Cost Management の予算 | 費用の閾値と通知を設定する機能 |
| Azure その他 | Bicep | Azure の IaC 言語 |
| Azure その他 | Azure CLI | Azure のコマンドラインツール（`az`） |
| Azure その他 | azd | Azure Developer CLI。アプリとインフラをまとめてデプロイ |
| Azure その他 | what-if | Bicep デプロイの変更内容を事前確認する操作 |
| Azure その他 | CAF | Cloud Adoption Framework。命名の略語規約の出典 |
| Snowflake | Snowflake トライアル | 30 日または無償残高（400 USD）消化までの無料試用アカウント |
| Snowflake | エディション | Standard／Enterprise／Business Critical（BC）。機能とクレジット単価が異なる。作成後の変更不可 |
| Snowflake | Snowsight | Snowflake の Web UI |
| Snowflake | ウェアハウス | SQL を実行する計算資源。稼働時間でクレジットを消費 |
| Snowflake | クレジット | Snowflake の課金単位 |
| Snowflake | Resource Monitor | ウェアハウスのクレジット消費を監視・停止する機能 |
| Snowflake | Budgets | AI 機能などを含む費用の監視機能（Cortex 使用時） |
| Snowflake | サービスユーザー | `TYPE=SERVICE` のプログラム用ユーザー（パスワード・MFA なし） |
| Snowflake | PAT（プログラマティックアクセストークン） | API・MCP 呼び出し用のトークン。ロール制限・有効期限を設定可能 |
| Snowflake | ネットワークルール／ネットワークポリシー | 許可する送信元 IP などを定義し、ユーザーまたはアカウントに適用する仕組み |
| Snowflake | 管理 MCP サーバー | Snowflake がホストする MCP サーバー（`CREATE MCP SERVER` で作成） |
| Snowflake | `SYSTEM_EXECUTE_SQL` | 管理 MCP サーバーの SQL 実行ツール。`read_only` で更新系を拒否 |
| Snowflake | Cortex Analyst | 自然言語から SQL を生成する Snowflake の AI 機能（R-F06、任意） |
| Snowflake | semantic view | Cortex Analyst が参照するデータの意味定義 |
| Snowflake | クロスリージョン推論 | AI 機能の推論を別リージョンで処理する設定（`CORTEX_ENABLED_CROSS_REGION`） |
| Snowflake | TPC-H（TPCH_SF1） | 受注・明細・顧客などからなるベンチマーク用サンプルデータ（スケール係数 1） |
| Snowflake | Azure Private Link（Snowflake） | Snowflake への接続を Azure の PE 経由にする機能。BC 以上（EXT-05） |
| M365（拡張） | M365 Copilot Chat | Microsoft 365 の AI チャット。Foundry のエージェントを公開可能（EXT-02） |
| M365（拡張） | Teams | Microsoft のチャット・会議アプリ。Copilot と同じ公開操作で利用可能 |
| M365（拡張） | Activity Protocol ルート | M365 からエージェントへのメッセージを受ける Foundry 管理の限定公開の受け口 |
| M365（拡張） | `publishScope` | M365 公開時の公開範囲（`Shared`＝ポータル表記 Just you・FAQ 上の Individual／`Tenant`＝組織全体） |
| 本書固有 | 学習期間 | 一括作成から全削除までの期間（基準 3 日、最短 1 日） |
| 本書固有 | 現行構成 | 本書の要件で構築する構成（拡張を含まない） |
| 本書固有 | 拡張（EXT-） | 将来の学習で追加する構成要素 |
| 本書固有 | 構築初日の確認項目（IC-） | 構築手順の中で実現性を確かめる関門 |
| 本書固有 | 作業外停止 | 作業時間外に踏み台 VM を割り当て解除して課金を止める運用 |

---

## セルフチェック（完了条件チェックリスト）

| # | 完了条件 | 本書での結果 |
|---|---|---|
| 1 | V-01〜V-13 がすべて verification-log に記録されている | 他文書の担当。[裏取りログ](./99_verification-log.md) で確認（本書は §8.6 で V- を参照） |
| 2 | すべての R- が、設計書のいずれかの節と D- に対応している | 本書 §6・§7 で全 R-（R-F01〜R-F06、R-N01〜R-N13）に D- または AC- を記載。R- → D- → 設計書の節の対応は設計書 §15 で確認 |
| 3 | 【要確認】【推測】の箇所が一覧化されている | 済：§9.2（Q-01〜Q-59）。要件定義書・設計書・ADR・裏取りログの【要確認】【推測】は全件 Q- 番号付き（grep で Q- のない箇所が凡例以外にないことを確認） |
| 4 | コスト試算に根拠（URL と確認日）があり、目標との差分と削減案がある | 済：§8.2（計算式）、§8.3（目標との差分）、§8.5（削減案。目標内のため任意）、§8.6（URL・確認日 2026-12-20） |
| 5 | Mermaid 図が構文として正しい | F-R1 の 1 図。ラベルを引用符で囲み、サブグラフ ID は英数字。mermaid-cli（npx キャッシュ済みの mmdc）で SVG 化し成功（2026-12-20、レビュー指摘対応後に再実行） |
| 6 | 秘密情報の実値が含まれていない | 済：実値なし（`<account>` 等のプレースホルダーのみ） |
| 7 | 体言止め、MECE、表中心の記述になっている | 済：各節を表中心で記述。R-N は分類列で重複なし、AC と IC を分離。本文に経緯表現なし（経緯は改訂履歴に集約）。費用の端数処理は §8.2 に明記し、外部の作業ファイルに依存しない |

---

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版。叩き台（CLAUDE.md §2〜§5）からの主な変更：利用画面を M365 Copilot Chat から踏み台のプレイグラウンドへ（M365 は EXT-02）、Agent Service を Standard 構成から Basic 構成＋VNet 注入へ（EXT-01）、用語集を AI Search 検索からコード同梱へ、ハブ＆スポーク＋Azure Firewall を単一 VNet＋NAT Gateway へ（EXT-03・EXT-04）、Snowflake を Business Critical＋Private Link からトライアル（Standard／Enterprise）＋ネットワークポリシーへ（EXT-05）、ACR を廃止しソースコードデプロイへ、常設層／日次層の 2 層を学習期間常設＋終了時全削除へ、コストの単位を月 30 時間から学習期間あたりへ、R-F05・R-F06・R-N09〜R-N13 を追加 |
| 1.1 | 2026-12-20 | レビュー指摘対応：PAT の発行・投入を踏み台で完結させ AC-04・AC-06・AC-08 を改訂、Key Vault の RBAC はエージェントのデプロイ後に付与（IC-07・Q-19）、Q-26〜Q-32 を新設し全【要確認】【推測】に Q- 番号を付与、`publishScope` の値、R-F03 の関連 D-、R-N03 に踏み台の起動目標、`SNOWFLAKE_SAMPLE_DATA` の確認（IC-03）、費用の端数処理の規則、用語集の初出節の列を削除、版番号を統一 |
| 1.2 | 2026-12-20 | プロンプト2 着手時の整合性確認と事前検証・調査の反映：Snowflake を Enterprise トライアルに確定し期限 2027-01-19 を制約化、Q-04・05・15・19・20・21・24・27・30・32・33 を解消、Q-34〜Q-48 を新設、IC-03 を残りの確認に再定義、Cortex Analyst の円換算を Enterprise 単価へ、AC-07・AC-08・AC-11 の確認方法を更新 |
| 1.3 | 2026-12-20 | Q-49〜Q-53、Q-57〜Q-59 を追加（Q-54〜Q-56、Q-60 は欠番）。予備の質問の年を 1994 年に変更（TPC-H では `L_RETURNFLAG` の R／A は受領日 1995-06-17 以前の明細のみのため） |
