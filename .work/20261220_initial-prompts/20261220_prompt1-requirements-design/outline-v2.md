# 目次と ID 体系の正本（v2）：要件定義書・設計書

- 作成日：2026-12-20
- 位置づけ：Step 3（執筆）の全担当が共有する正本。`outline.md`（旧案）は本書で置き換え、参照しない
- 入力と優先順位：`decisions.md`（ユーザー決定。最優先）＞ `comparison.md`（論点比較・費用内訳・初日確認）＞ `CLAUDE.md`（ID 体系・命名規約）＞ `tmp/prompt-1-requirements-design.md`（構成）＞ `research/A〜G_*.md`
- 凡例：【維持】＝叩き台（CLAUDE.md）から変更なし、【改訂】＝内容変更、【新規】＝追加、【推測】＝根拠からの推論、【要確認】＝一次情報で未確定（Q- で管理）
- 書き込み先：`tmp/` のみ。docs/ と CLAUDE.md は編集しない

---

## 0. 執筆の共通ルール（全担当）

| 項目 | ルール |
|---|---|
| 現行構成の呼び方 | 「現行構成」＝decisions.md の採用案（L1-B〜L12-A）。「拡張」＝将来候補（EXT-）。叩き台との比較は ADR の「選択肢」節と CLAUDE.md 更新方針（§9）にだけ書き、本文には書かない（AGENTS.md：本文に経緯を残さない） |
| 費用の単位 | 「学習期間あたり」：基準 3 日（作業 1 日 5 h、常設 72 h）と 1 日のみ（全 8 h）。月額目標 5,000〜10,000 円は比較対象として併記。為替 1 USD＝155 円、Azure は Retail Prices API の JPY |
| 数値の出典 | comparison.md §0.2・§4 の値を正とする（再計算しない）。根拠 URL は research/*.md から転記し、`docs/99_verification-log.md` に集約 |
| 【要確認】 | 本文中では「【要確認：Q-xx】」と ID 付きで書く。一覧は要件定義書 §9 に集約 |
| 秘密情報 | 実値なし。`<snowflake-account>`、`<tenant-id>` 等のプレースホルダー |
| 命名 | CLAUDE.md §7：プレフィックス `fdylab`、リージョン `jpe`、CAF 略語。グローバル一意名は接尾辞 `<sfx>`（例：`01`。パラメータ化、再作成ごとに変更可） |

### 0.1 ID 体系

| 接頭辞 | 意味 | 定義する文書 | 本書の節 |
|---|---|---|---|
| R-F／R-N | 機能要件／非機能要件 | 01_requirements §6・§7 | §3 |
| LG- | 学習ゴール | 01_requirements §2 | §1.2 |
| AC- | 受け入れ基準（T- の元） | 01_requirements §10 | §4 |
| IC- | 構築初日の確認項目（実現性の関門。AC とは別管理） | 01_requirements §9.3 | §4.2 |
| Q- | 【要確認】【推測】 | 01_requirements §9.2 | §7 |
| RK- | リスク | 01_requirements §9.1 | §1.1 節 9 |
| D-／ADR- | 設計判断／その記録（1 判断 1 ファイル、番号一致：D-nn ⇔ ADR-0nn） | 02_design §15、docs/adr/ | §5 |
| EXT- | 将来の拡張ポイント | 01_requirements §3、02_design §14 | §2 節 14 |
| F- | Mermaid 図 | 01／02 | §2.2 |
| B-／P-／T- | 構築手順／パラメータ／テスト | プロンプト2 | — |

---

## 1. 要件定義書（docs/01_requirements.md）の目次

### 1.1 節ごとの内容

| 節 | 見出し | 書く内容（置く表・図） |
|---|---|---|
| 1 | 文書情報 | 表：版（0.1）、作成日（2026-12-20）、対象読者（本人）、関連文書（02_design、adr、99_verification-log）。末尾に「改訂履歴」章 |
| 2 | 背景・目的・学習ゴール | 2.1 背景（Foundry・Snowflake とも未経験、単発の個人学習）／2.2 目的（Foundry 本体を閉域で構築し、MAF の hosted agent から Snowflake MCP を呼ぶ一連を体験）／2.3 学習ゴール一覧（表：LG-ID、テーマ、完了の判定、対応 AC）。§1.2 参照 |
| 3 | スコープ | 表 3 つ：3.1 対象（Azure：単一 VNet、Foundry Basic 構成＋VNet 注入、NAT Gateway、Key Vault、Bastion Developer＋踏み台、監視／Snowflake：Standard または Enterprise のトライアル、管理 MCP サーバー）、3.2 対象外（本番／開発の分離、高可用性、DR、CMK、オンプレミス接続、RAG）、3.3 将来拡張（EXT-01〜10。優先度列付き。EXT-01 Standard 構成は「高」）。図 F-R1（コンテキスト図） |
| 4 | 前提条件・制約 | 表：テナント（Azure サブスクリプションの既定 Entra テナント。M365 ライセンス不要）、サブスクリプション（個人の従量課金）、Snowflake トライアル（30 日または無償残高の早い方、残高額【要確認：Q-04】、エディションは作成後変更不可、AI 機能は既定無効）、リージョン（Japan East。モデル推論は Global Standard で処理地が国外になり得る）、学習スタイル（単発・数日、学習期間中は常設、終了時に全削除）、予算（月額目標 5,000〜10,000 円、上限ではない）、為替、操作端末（自宅 PC＝ARM 操作、踏み台 VM＝データプレーン操作）、Foundry のポータル作成フローは VNet 注入の Basic 構成に非対応（Bicep／azd 必須） |
| 5 | 利用シナリオ | 5.1 ユースケース（表：UC-01 学習者が踏み台のプレイグラウンドで自然言語の質問→回答／UC-02 構築・全削除／UC-03（任意）Cortex Analyst で同じ質問を比較）、5.2 質問例 3 件（§1.3 の表）、5.3 利用の流れ（箇条 5 行。図は 02_design F-03 を参照） |
| 6 | 機能要件（R-F） | 表：ID、要件、区分（必須／任意）、受け入れ基準 AC-、関連 D-。§3.1 の内容 |
| 7 | 非機能要件（R-N） | 表：ID、分類（閉域性／ネットワーク／運用／コスト／監視／ID・秘密情報／リージョン／可用性／性能／ログ保持／セキュリティ／操作経路）、要件、目標値、AC-。§3.2 の内容。7.x 補足表「パブリックになるもの／閉域のまま」（comparison §0.3 の 2 行を表化） |
| 8 | コスト要件と見積もり | §1.4 の構成 |
| 9 | リスク・課題・未決事項 | 9.1 リスク（表 RK-：内容、影響、対応、関連 Q-）／9.2 【要確認】【推測】一覧（本書 §7 の Q- 表をそのまま）／9.3 構築初日の確認項目（本書 §4.2 の IC- 表） |
| 10 | 受け入れ基準 | 表：AC-ID、基準、判定方法（どこで何を見るか）、対応 R-。本書 §4.1。任意要件（R-F06）は AC に含めず「任意確認 OPT-01」として別表 |
| 11 | 用語集 | 表：用語、説明（1〜2 行）、初出節。本書 §6 |
| — | セルフチェック | 指示書の完了条件チェックリスト（各項目の結果） |

#### 節 9.1 のリスク候補（RK-）

| ID | リスク | 影響 | 対応 | 関連 Q- |
|---|---|---|---|---|
| RK-01 | Basic 構成＋VNet 注入＋hosted agent の組み合わせが動かない | 全体 | Standard 構成（EXT-01）へ切り替え（アカウント再作成） | Q-02 |
| RK-02 | Snowflake トライアルで MCP サーバーが使えない（AI 機能ゲート） | R-F03 | カード登録で有効化 → 不可なら Python コネクタ | Q-05 |
| RK-03 | hosted agent の外向きが NAT の IP から出ない | R-N02、R-N01（Snowflake） | 出口 IP を調査し一時許可、構成を再確認 | Q-06 |
| RK-04 | 全削除時のパージ漏れ・SAL 解放待ちで再作成やサブネット削除が失敗 | R-N03 | 削除スクリプトに待機・確認を組み込む、名前接尾辞の変更 | Q-11 |
| RK-05 | モデルの退役（gpt-5.4-mini：2027-09-21）・クォータ不足 | R-F02 | モデル名・版・容量をパラメータ化、代替モデルを ADR に記載 | Q-14 |
| RK-06 | Snowflake トライアル期限切れ・残高消化 | R-F03 | Resource Monitor、学習期間をトライアル内に設定、終了後の従量単価を併記 | Q-04 |
| RK-07 | 費用試算の推測値（稼働時間・呼び出し回数）の外れ | R-N04 | 予算アラート、学習中に Cost Management を確認 | Q-18 |
| RK-08 | hosted agent の Python パッケージが RC で API が変わる | R-F02 | 版を固定、確認日を記載 | Q-15 |

### 1.2 学習ゴール一覧（節 2.3）

| ID | テーマ | 完了の判定 | 対応 AC- |
|---|---|---|---|
| LG-01 | Foundry アカウントの閉域化（PNA 無効、PE、Private DNS） | 自宅 PC からデータプレーンが拒否され、踏み台からは使える理由を説明できる | AC-05 |
| LG-02 | エージェントの VNet 注入（委任サブネット、作成時のみ設定） | 注入の設定箇所と変更不可の制約を説明できる | AC-01、AC-07 |
| LG-03 | hosted agent のソースコードデプロイ（ACR なし） | 踏み台からデプロイし、プレイグラウンドで呼び出せる | AC-01 |
| LG-04 | MAF ワークフロー（Executor・Edge）の設計と実装 | 3 ステップの順次実行をトレースで確認できる | AC-02 |
| LG-05 | MCP（Snowflake 管理 MCP サーバー）の呼び出し | `SYSTEM_EXECUTE_SQL`（read_only）で照会できる | AC-04 |
| LG-06 | 閉域の内側からの操作（Bastion Developer＋踏み台） | 管理プレーンとデータプレーンの操作経路を区別できる | AC-05 |
| LG-07 | マネージド ID と閉域 Key Vault による秘密情報の取得 | PAT をコードに持たずに取得できる | AC-06 |
| LG-08 | 外向き通信の設計（NAT Gateway、固定 IP、Snowflake ネットワークポリシー） | 送信元 IP の一致と自宅からの拒否を確認できる | AC-07、AC-08 |
| LG-09 | 監視・トレース（Application Insights） | ワークフローのトレースを KQL で引ける | AC-02 |
| LG-10 | IaC による一括作成・全削除（ソフトデリート・パージ）とコスト管理 | 作成・削除がスクリプトで完了し、課金リソースが残らない | AC-09〜AC-12 |
| LG-11 | （任意）Cortex Analyst の追加 | 同じ質問を Cortex Analyst 経由でも回答できる | OPT-01 |

### 1.3 質問例 3 件（節 5.2。TPC-H で答えられ、用語集の定義が効くもの）

| # | 質問例 | 用語集で効く定義 | 使うテーブル（TPCH_SF1） | 回答に含める参照元 |
|---|---|---|---|---|
| 1 | 「1995 年の地域別の売上高（割引後）を多い順に教えて」 | 売上高＝`L_EXTENDEDPRICE × (1 − L_DISCOUNT)`、地域＝`REGION`（`NATION` 経由で顧客に紐づく）、年は `O_ORDERDATE` で判定 | LINEITEM、ORDERS、CUSTOMER、NATION、REGION | 用語「売上高」「地域」、テーブル名、実行 SQL |
| 2 | 「納期遅れの多いサプライヤー上位 10 社は？」 | 納期遅れ＝`L_RECEIPTDATE > L_COMMITDATE`、対象は注文ステータス確定（`O_ORDERSTATUS = 'F'`） | SUPPLIER、LINEITEM、ORDERS | 用語「納期遅れ」、テーブル名、実行 SQL |
| 3 | 「市場セグメント別の顧客数と平均注文額は？」 | 市場セグメント＝`C_MKTSEGMENT`（5 区分と和訳：AUTOMOBILE＝自動車 ほか）、注文額＝`O_TOTALPRICE` | CUSTOMER、ORDERS | 用語「市場セグメント」「注文額」、テーブル名、実行 SQL |
| 予備 | 「1996 年の返品率を出荷モード別に」 | 返品＝`L_RETURNFLAG = 'R'`、返品率＝返品明細数／明細数、出荷モード＝`L_SHIPMODE` | LINEITEM | 用語「返品率」、実行 SQL |

- 注記：TPCH_SF1 の注文日は 1992〜1998 年の範囲（データ定義に明記）。期待値は構築後に Snowsight で同じ SQL を実行して確定（T- で使用）

### 1.4 節 8「コスト要件と見積もり」の構成

| 小節 | 内容（表） | 出典 |
|---|---|---|
| 8.1 試算の前提 | 学習期間パラメータ（日数、作業時間/日、常設時間）、為替、モデル呼び出し回数・Snowflake 稼働時間（【推測：Q-18】）、無料扱いの項目 | comparison §0.4 |
| 8.2 学習期間あたりの費用（基準 3 日／1 日） | リソース別の表（計算式・3 日・1 日）。Azure・Snowflake・M365 の区分列。M365 は「0 円（拡張時のみ。§8.4）」と 1 行 | comparison §4.1（Azure 約 1,907／694 円、Snowflake トライアル中 0 円、終了後 Std 約 663／221・Ent 約 1,000／333 円） |
| 8.3 月額目標との比較 | 表：シナリオ（月に 3 日の学習 1 回／1 日の学習 1 回／参考：月 30 時間＝3 日学習 2 回相当【推測：単純倍で約 3,800 円】／トライアル終了後）× 月額目標 5,000・10,000 円との差分 | comparison §0.2 |
| 8.4 拡張時の追加費用 | 表：EXT ごとの追加額（Standard 構成 約 2,134 円/3 日、Firewall Basic 常設 約 4,650 円/3 日、M365 Business Basic 月契約 約 1,259 円/月・年契約は 12 か月拘束【要確認：Q-16】、Snowflake BC 終了後 約 1,325 円/3 日、Cortex Analyst 67 クレジット/1,000 メッセージ） | comparison §1、research D・G |
| 8.5 削減案 | 目標内のため必須ではない旨を明記し、任意の削減策（踏み台の作業外停止の徹底、hosted agent のアイドルタイムアウト短縮、1 日で完結） | comparison §1 L10 |
| 8.6 根拠 | 単価ごとの URL・確認日（verification-log の ID 参照） | research E・F・G |

---

## 2. 設計書（docs/02_design.md）の目次

### 2.1 節ごとの内容

| 節 | 見出し | 書く内容（置く表・図） |
|---|---|---|
| 1 | 文書情報 | 版、作成日、関連文書、改訂履歴（末尾章） |
| 2 | 全体アーキテクチャ | 2.1 構成方針（Foundry 本体の閉域は必須、それ以外は簡素化。パブリックになるものの一覧表）／2.2 論理構成図 F-01／2.3 ネットワーク構成図 F-02／2.4 シーケンス図 F-03（学習者 → Bastion → 踏み台 → プレイグラウンド → Foundry（PE）→ hosted agent → ①同梱用語集 → ②Key Vault（PAT）→ Snowflake MCP（NAT 経由）→ ③モデルで要約 → 回答） |
| 3 | リソース一覧 | 表：リソース名（命名規約）、種別、SKU、層（「学習期間常設」／「作業外停止」）、リージョン、用途、対応 R-。§2.3 の名前案を使用。3.x 「採用しないリソース」表（Cosmos DB、Storage、AI Search、ACR、Azure Firewall、ハブ＆スポーク、Snowflake 用 PE、M365 ライセンス：理由と対応 EXT-） |
| 4 | ネットワーク設計（単一 VNet） | 4.1 アドレス設計表（§2.4）／4.2 サブネット表（名前、範囲、委任、NSG、NAT の関連付け、用途）／4.3 NSG ルール表（snet-jumpbox：受信は Bastion Developer からの RDP のみ。snet-pe：VNet 内のみ。snet-agent：既定）／4.4 外向き：NAT Gateway＋固定 PIP（snet-agent・snet-jumpbox に関連付け）、UDR は作らない（理由）／4.5 PE 一覧（Foundry、Key Vault）／4.6 Private DNS ゾーン一覧とリンク先（4 ゾーン → 単一 VNet）／4.7 名前解決の流れ F-04／4.8 外部からの受け口：なし（M365 の Activity ルートは拡張時。§9.2） |
| 5 | ID・アクセス設計 | 5.1 Entra の主体（学習者ユーザー、hosted agent の実行 ID【要確認：Q-19】、踏み台 VM のローカル管理者）／5.2 RBAC 割り当て表（誰が／何に／ロール／スコープ。ロール名は【要確認：Q-20】で裏取り）／5.3 Snowflake のロール・ユーザー・認証（人のユーザー：Snowsight＋MFA、サービスユーザー：`TYPE=SERVICE`＋PAT（`ROLE_RESTRICTION`、短い有効期限）＋ネットワークポリシー（NAT の PIP のみ）をユーザー単位で適用）／5.4 Key Vault のシークレット一覧（名前のみ：`snowflake-pat`。投入は踏み台から）／5.5 VM 管理者パスワードの扱い（デプロイ時のセキュアパラメータ。保存先【要確認：Q-21】） |
| 6 | Foundry 設計 | 6.1 アカウント（kind、PNA 無効、`networkInjections.scenario='agent'`、作成時のみ設定）／6.2 プロジェクト／6.3 capability host（プラットフォーム管理。`createProjectCapabilityHost=false` 既定）／6.4 モデルデプロイ表（gpt-5.4-mini、版 2026-03-17、Global Standard、退役 2027-09-21、容量はパラメータ。埋め込みモデルなし）／6.5 接続一覧（Application Insights のみ。Snowflake は接続を作らずコードから直接）／6.6 hosted agent 設定表（ソースコードデプロイ、`python_3_13`、1 vCPU／2 GiB、アイドルタイムアウト、環境変数一覧、`remote_build`／`bundled`）／6.7 テンプレート 11 からの改変点（`enableContainerRegistry=false`、NAT Gateway・Key Vault・踏み台・監視の追加） |
| 7 | データ設計 | 7.1 採用しないデータストア（表：Cosmos DB／Blob／AI Search ごとに「現行で不要な理由」「拡張時の扱い（EXT-01、EXT-09）」）／7.2 エージェントのデータの保存先（Basic 構成＝Microsoft 管理、会話 60 日保持）／7.3 用語集の同梱方式（ファイル構成、Markdown の書式：用語・定義・対応テーブル／列・計算式・例、サイズの目安【推測：Q-22】、更新は再デプロイ、正本は `data/glossary/`）／7.4 Snowflake のオブジェクト表（§2.5）／7.5 MCP サーバー仕様（`SYSTEM_EXECUTE_SQL`、`read_only: true`、URL 形式、`tools/call` 15 分タイムアウト、応答 250 KB 切り詰め） |
| 8 | ワークフロー設計 | 8.1 Executor・Edge 図 F-05／8.2 各ステップ表（E1 用語集参照、E2 SQL 生成と MCP 照会、E3 要約：入力・出力・プロンプト方針・エラー処理・タイムアウト）／8.3 ツール定義（MCP は `MCPStreamableHTTPTool`、PAT ヘッダー。モデルの tool calling に依存せず、E2 で生成した SQL をコードから決定的に実行する方針【要確認：Q-23】）／8.4 応答の形式（Markdown、末尾に「参照元」節：用語、テーブル、SQL）／8.5 安全策（SELECT のみ、行数上限、SQL の検証）／8.6 Cortex Analyst を追加する場合の分岐（任意。D-19） |
| 9 | 利用画面（プレイグラウンド）と M365 連携（拡張） | 9.1 現行：踏み台 VM の Edge で Foundry ポータルのプレイグラウンド。代替：踏み台から Responses API（Python／curl）。Preview Web アプリは PNA 無効で使えない／9.2 拡張：M365 Copilot Chat・Teams（REST 公開、`enable_m365_public_endpoint`、`publishScope`、`BotServiceRbac`、ライセンス、Activity ルートの限定公開、引用・ストリーミング非対応への対処、Foundry 再作成時の再公開）。シーケンス図 F-08／9.3 拡張：自作 Web（踏み台上／App Service＋VNet 統合） |
| 10 | 監視・ログ設計 | Application Insights（ワークスペースベース）＋Log Analytics、取り込みはパブリック（外向きのみ、NAT 経由）、トレースの流れ、診断設定の対象表（Foundry、Key Vault、NAT Gateway は任意）、保持期間（30 日）、取り込み上限の目安、KQL 例 3 件（ワークフローのステップ別所要時間、例外、MCP 呼び出し）、Snowflake 側の確認（`LOGIN_HISTORY`、`QUERY_HISTORY`） |
| 11 | コスト設計 | 予算アラート（5,000・10,000 円）、Snowflake Resource Monitor（ウェアハウス対象）と Budgets（Cortex 使用時）、課金リソースと止め方の対応表（リソース、課金単位、止め方：作業外停止／終了時削除、確認方法） |
| 12 | 起動・停止・再構築の設計 | 12.1 層の構造（学習期間常設の 1 層＋作業外停止の踏み台 VM）／12.2 作成順序と所要時間の目安（F-07。所要時間は【要確認：Q-01】）／12.3 日々の運用（踏み台 VM の起動・割り当て解除のみ）／12.4 全削除順序（エージェント → モデルデプロイ → プロジェクト → アカウント → パージ → SAL 解放待ち（最大約 20 分）→ Key Vault 削除・パージ → VM → PE → NAT・PIP → VNet → RG）／12.5 ソフトデリートとパージ（Foundry 48 時間、Key Vault の保持期間・消去保護は無効化）／12.6 名前の接尾辞による再作成時の衝突回避／12.7 保持するデータ（リポジトリのコード・用語集・SQL のみ。Azure 側は残さない）／12.8 Snowflake 側の停止（ウェアハウス自動サスペンド 60 秒、学習終了後の PAT 失効・ユーザー無効化） |
| 13 | セキュリティ設計 | 脅威と対策の表（Foundry データプレーンへの外部到達→PNA 無効＋PE／Snowflake 端点のパブリック到達→サービスユーザー単位の IP 制限＋PAT 最小権限・短期限／PAT 漏えい→Key Vault（閉域）＋MI、コード・定義に置かない／インターネット経由の Snowflake 通信→TLS、宛先の制御なしを受容（Firewall は EXT-03）／踏み台の侵害→Bastion 経由のみ、パブリック IP なし、作業外停止／書き込み SQL の実行→`read_only` と SELECT 限定ロール／App Insights 取り込みのパブリック経路→外向きのみ・機密値をログに出さない） |
| 14 | 将来の拡張ポイント | 表：EXT-ID、内容、優先度、前提・依存、主な追加リソース、追加費用の目安、影響する D-（§2.6） |
| 15 | 設計判断一覧とトレーサビリティ | 15.1 D-／ADR 一覧（本書 §5）／15.2 トレーサビリティマトリクス（R- → D- → 設計書の節。本書 §8） |
| — | セルフチェック | 指示書の完了条件チェックリスト |

### 2.2 Mermaid 図の一覧

| 図 ID | 文書・節 | 種類 | 内容 |
|---|---|---|---|
| F-R1 | 01 §3 | flowchart LR | コンテキスト図：学習者、自宅 PC、Azure（Foundry 閉域）、Snowflake、拡張（M365）を点線で |
| F-01 | 02 §2.2 | flowchart LR | 論理構成図：Foundry アカウント・プロジェクト・モデル・hosted agent、Key Vault、監視、Snowflake（MCP サーバー、ウェアハウス、サンプル DB） |
| F-02 | 02 §2.3 | flowchart LR | ネットワーク構成図：単一 VNet と 3 サブネット、PE×2、DNS ゾーン×4、NAT Gateway＋PIP、Bastion Developer、ARM（パブリック）、Snowflake（パブリック＋ポリシー）。comparison §0.3 を基に、パブリック／閉域を線種で区別 |
| F-03 | 02 §2.4 | sequenceDiagram | 質問から回答まで：学習者 → Bastion → 踏み台 → プレイグラウンド → Foundry（PE）→ hosted agent → E1 → Key Vault（MI）→ Snowflake MCP（NAT）→ モデル → 回答 |
| F-04 | 02 §4.7 | sequenceDiagram | 名前解決：踏み台／hosted agent → Azure DNS（168.63.129.16）→ Private DNS ゾーン → PE のプライベート IP。Snowflake はパブリック DNS |
| F-05 | 02 §8.1 | flowchart TD | MAF ワークフロー：Start → E1 用語集参照 → E2 SQL 生成・MCP 照会 →（エラー時の分岐）→ E3 要約 → 出力。任意の Cortex 分岐を点線 |
| F-06 | 02 §5.2 | flowchart LR | ID とアクセス：学習者・hosted agent の実行 ID → RBAC → Foundry／Key Vault、サービスユーザー → ロール → サンプル DB |
| F-07 | 02 §12.2 | flowchart TD | 作成順序と全削除順序（2 列。パージ・SAL 解放待ちを明示） |
| F-08 | 02 §9.2 | sequenceDiagram | 拡張：M365 Copilot Chat → Foundry 管理の Activity ルート → hosted agent → 回答 |
| F-09 | 02 §14 | flowchart LR | 拡張後の全体像：EXT-01（Cosmos・Storage・AI Search）、EXT-03（Firewall＋UDR）、EXT-05（Snowflake Private Link）を追加した構成 |

- 構文ルール：ラベルは引用符で囲む、サブグラフ ID は英数字、`<br/>` で改行。描画検証の方法（mermaid-cli の有無）はレビュー担当が記録

### 2.3 リソース名案（節 3。最終値は P- で確定）

| 種別 | 名前案 | 備考 |
|---|---|---|
| リソースグループ | `rg-fdylab-jpe` | 単一層のため 1 個 |
| VNet | `vnet-fdylab-jpe` | |
| サブネット | `snet-agent`、`snet-pe`、`snet-jumpbox` | 名前 63 バイト以内 |
| NSG | `nsg-fdylab-jumpbox-jpe`、`nsg-fdylab-pe-jpe` | snet-agent への NSG 付与可否は【要確認：Q-12】に含める |
| NAT Gateway／PIP | `ng-fdylab-jpe`／`pip-fdylab-ng-jpe` | |
| Bastion（Developer） | `bas-fdylab-jpe` | サブネット不要 |
| 踏み台 VM | `vm-fdylab-jump`（コンピューター名は 15 文字以内） | Windows、B2s、smalldisk【要確認：Q-10】 |
| Foundry アカウント | `aif-fdylab-jpe-<sfx>` | グローバル一意。CAF 略語は裏取り【要確認：Q-24】 |
| Foundry プロジェクト | `proj-fdylab-jpe` | |
| モデルデプロイ | `gpt-5.4-mini`（デプロイ名） | |
| hosted agent | `agent-fdylab-sql` | |
| Key Vault | `kv-fdylab-jpe-<sfx>` | 24 文字以内、グローバル一意 |
| PE | `pep-fdylab-aif-jpe`、`pep-fdylab-kv-jpe` | |
| Log Analytics／App Insights | `log-fdylab-jpe`／`appi-fdylab-jpe` | |
| 予算 | `budget-fdylab-5000`、`budget-fdylab-10000` | |

### 2.4 アドレス設計（節 4.1）

| 対象 | 既定案 | 予備案（「172 or 192」エラー時。Q-12） | 備考 |
|---|---|---|---|
| vnet-fdylab-jpe | 10.1.0.0/22 | 172.16.0.0/22 | 予約範囲 172.30/16・172.31/16・192.168.0.0/24 と非重複 |
| snet-agent | 10.1.0.0/24 | 172.16.0.0/24 | `Microsoft.App/environments` に委任、最小 /27、作成後サイズ変更不可、NAT 関連付け |
| snet-pe | 10.1.1.0/24 | 172.16.1.0/24 | PE 2 個（拡張 EXT-01・EXT-05 で追加分を収容） |
| snet-jumpbox | 10.1.2.0/27 | 172.16.2.0/27 | NAT 関連付け |
| 空き | 10.1.2.32〜10.1.3.255 | 同様 | EXT-03（AzureFirewallSubnet /26、AzureFirewallManagementSubnet /26）用に確保 |

### 2.5 Snowflake のオブジェクト（節 7.4、5.3）

| 種別 | 名前案 | 設定 |
|---|---|---|
| ウェアハウス | `FDYLAB_WH` | X-Small、`AUTO_SUSPEND=60`、`AUTO_RESUME=TRUE` |
| データベース／スキーマ | `FDYLAB_DB`／`FDYLAB_DB.AGENT` | MCP サーバー・（任意）semantic view の置き場 |
| サンプルデータ | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` | 共有 DB。`IMPORTED PRIVILEGES` を付与 |
| ロール | `FDYLAB_READER` | サンプル DB の参照、ウェアハウス使用、MCP サーバーの使用のみ |
| サービスユーザー | `FDYLAB_AGENT_SVC` | `TYPE=SERVICE`、既定ロール `FDYLAB_READER` |
| PAT | （名前のみ管理） | `ROLE_RESTRICTION=FDYLAB_READER`、有効期限＝学習期間＋数日（パラメータ） |
| ネットワークルール／ポリシー | `FDYLAB_NR_NAT`／`FDYLAB_NP_AGENT` | NAT の PIP のみ許可、サービスユーザーに適用（アカウントには適用しない） |
| MCP サーバー | `FDYLAB_DB.AGENT.FDYLAB_MCP` | `SYSTEM_EXECUTE_SQL`、`read_only: true` |
| Resource Monitor | `FDYLAB_RM` | クレジット上限（パラメータ）、通知と停止 |
| （任意）semantic view／Budgets | `FDYLAB_DB.AGENT.TPCH_SV` | R-F06 採用時のみ |

### 2.6 拡張ポイント（EXT-。節 14、要件 §3.3）

| ID | 内容 | 優先度 | 前提・依存 | 影響する D- |
|---|---|---|---|---|
| EXT-01 | Standard 構成（Cosmos DB・Storage・AI Search を BYO、各 PE・DNS） | **高** | Foundry アカウント再作成（capability host・注入は後から変更不可） | D-02、D-09、D-13 |
| EXT-02 | M365 Copilot Chat・Teams への公開 | 中 | M365 ライセンス（月契約）、REST 公開を踏み台から | D-01、D-06 |
| EXT-03 | Azure Firewall Basic＋UDR による外向き制御 | 中 | 単一 VNet にサブネット 2 個追加、PIP の常設推奨 | D-12 |
| EXT-04 | ハブ＆スポーク | 低 | EXT-03 とセット。Bastion は Basic 以上か hub に踏み台 | D-13、D-07 |
| EXT-05 | Snowflake Business Critical＋Azure Private Link | 中 | BC の有償アカウント（トライアルでの可否は未確定） | D-05 |
| EXT-06 | Foundry の MCP ツール（データプロキシ経由） | 中 | Basic＋注入での動作は未確認 | D-16 |
| EXT-07 | 自作 Web UI（App Service＋VNet 統合、閉域公開） | 低 | Entra 認証設計 | D-06 |
| EXT-08 | ACR Premium＋PE によるコンテナーデプロイ | 低 | 2026-06-25 以降作成のプロジェクト | D-04 |
| EXT-09 | AI Search による用語集の RAG | 低 | EXT-01 と同時が効率的 | D-15 |
| EXT-10 | 本番／開発の分離、ほかのデータソース | 低 | — | — |

---

## 3. 要件 ID 一覧

- 欠番：なし（CLAUDE.md の R-F01〜R-F04、R-N01〜R-N08 はすべて改訂で存続）。廃止した内容（M365 からの呼び出し、AI Search・Blob、ハブ＆スポーク、Firewall、Snowflake Private Link）は EXT- に移管

### 3.1 機能要件（R-F）

| ID | 要件 | 区分 | 叩き台との関係 | AC- | 関連 D- |
|---|---|---|---|---|---|
| R-F01 | 踏み台 VM のブラウザーで Foundry ポータルのプレイグラウンドを開き、hosted agent に質問して回答を取得。プレイグラウンドで不可の場合は踏み台から Responses API で呼び出す | 必須 | 【改訂】M365 Copilot Chat → プレイグラウンド（M365 は EXT-02） | AC-01 | D-03、D-06、D-07 |
| R-F02 | MAF で実装する 3 ステップのワークフロー：① 同梱した用語集・データ定義を参照 → ② Snowflake MCP でデータを照会 → ③ 要約して回答 | 必須 | 【改訂】① を AI Search 検索から同梱用語集の参照へ | AC-01、AC-02 | D-03、D-04、D-11、D-15、D-17 |
| R-F03 | Snowflake 照会は Snowflake 管理の MCP サーバー（`SYSTEM_EXECUTE_SQL`、`read_only`）を MAF から直接呼ぶ。使えない場合は Python コネクタ（`snowflake-connector-python`）に切り替え | 必須 | 【改訂】代替を「OSS 版 MCP を Container Apps」から Python コネクタへ（OSS 版はアーカイブ済み） | AC-04 | D-16、D-20 |
| R-F04 | データ：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` と、hosted agent のパッケージに同梱する用語集・データ定義（Markdown） | 必須 | 【改訂】Blob＋AI Search のインデックス化 → 同梱 | AC-01、AC-03 | D-15 |
| R-F05 | 回答本文に参照元（用語集の用語名、Snowflake のテーブル名、実行した SQL）をテキストで含める | 必須 | 【新規】 | AC-03 | D-15、D-16 |
| R-F06 | Cortex Analyst ツールを同じ MCP サーバーに追加し、基本フローと同じ質問に回答（基本フローの完成後に実施） | **任意** | 【新規】受け入れ基準に含めない（OPT-01 で確認） | （OPT-01） | D-19 |

### 3.2 非機能要件（R-N）

| ID | 分類 | 要件 | 目標値・判定 | 叩き台との関係 | AC- |
|---|---|---|---|---|---|
| R-N01 | 閉域性 | Foundry アカウントはパブリックアクセス無効＋PE＋Private DNS＋エージェントの VNet 注入（必須）。Key Vault もパブリックアクセス無効＋PE。Snowflake はパブリック端点を使い、サービスユーザーにネットワークポリシー（NAT の PIP のみ）を適用。パブリックになるもの（Snowflake 端点、NAT の外向き、App Insights 取り込み、ARM 管理プレーン）を一覧化 | 自宅 PC から Foundry・Key Vault のデータプレーンが拒否される | 【改訂】Cosmos・Storage・AI Search を対象外、Snowflake Private Link を EXT-05 へ | AC-05、AC-06、AC-08 |
| R-N02 | ネットワーク | 単一 VNet（snet-agent／snet-pe／snet-jumpbox）。エージェントと踏み台の外向きは NAT Gateway＋固定 PIP | エージェントの送信元 IP が NAT の PIP と一致 | 【改訂】ハブ＆スポーク＋Firewall → 単一 VNet＋NAT | AC-07 |
| R-N03 | 運用 | 学習開始時に一括作成、終了時に一括全削除（パージ含む）。各スクリプト 1 本。学習期間中は常設、踏み台 VM のみ作業外停止。再作成時に名前が衝突しない | 作成・全削除の所要時間を記録（目標値は Q-01 の結果で確定【推測：作成 60 分以内、削除 45 分以内】） | 【改訂】日次作成削除 → 学習期間常設＋終了時全削除 | AC-09、AC-10、AC-11 |
| R-N04 | コスト | 月額目標 5,000〜10,000 円（上限ではない）を維持し、学習期間あたり（基準 3 日／1 日）で試算して比較。学習期間の日数・作業時間はパラメータ | 基準 3 日 約 1,907 円、1 日 約 694 円（Azure、トライアル中） | 【改訂】月 30 時間 → 学習期間あたり（月 30 時間は参考値） | AC-12、AC-13 |
| R-N05 | 監視 | Application Insights＋Log Analytics。ワークフローのトレースを記録（取り込みはパブリック経由を許容） | 3 ステップのスパンが確認できる | 【維持】（取り込み経路を明記） | AC-02 |
| R-N06 | コスト管理 | Cost Management の予算アラート（5,000 円・10,000 円）、Snowflake の Resource Monitor（Cortex 使用時は Budgets も） | 設定の存在 | 【維持】（Budgets を追記） | AC-12 |
| R-N07 | ID・秘密情報 | Entra ID を使用。マネージド ID を優先し、秘密情報（Snowflake PAT）は Key Vault に格納してコードから MI で取得 | PAT がコード・定義・ログに現れない | 【維持】 | AC-06 |
| R-N08 | リージョン | Japan East。モデル推論は Global Standard（処理地が国外になり得る）。Cortex 使用時はクロスリージョン推論を許容 | — | 【改訂】注記の追加 | — |
| R-N09 | 可用性 | 要求なし（SLA・冗長化・バックアップ・DR は対象外。再現性は IaC・SQL・リポジトリで担保） | — | 【新規】 | — |
| R-N10 | 性能 | 1 質問の応答 60 秒以内を目安（判定ではなく記録） | 【推測：Q-25】 | 【新規】 | AC-14 |
| R-N11 | ログ保持 | Log Analytics の保持 30 日、取り込みは無料枠（5 GB/月）以内を目安 | — | 【新規】 | AC-02 |
| R-N12 | セキュリティ | 最小権限（RBAC、Snowflake ロールは SELECT のみ、MCP は read_only）、PAT は短期限、秘密情報の実値を文書・コード・リポジトリに含めない、TLS 検証を無効化しない | 秘密情報スキャンで検出なし | 【新規】 | AC-04、AC-15 |
| R-N13 | 操作経路 | リソースの作成・削除は自宅 PC から ARM 経由。閉域リソースのデータプレーン操作（エージェントのデプロイ、プレイグラウンド、Key Vault へのシークレット投入）は Bastion Developer 経由の踏み台 VM から | — | 【新規】 | AC-05 |

---

## 4. 受け入れ基準と構築初日の確認項目

### 4.1 受け入れ基準（AC-。T- の元）

| ID | 基準 | 判定方法 | 対応 R- |
|---|---|---|---|
| AC-01 | プレイグラウンドで質問例 3 件（§1.3）に回答が返り、数値が Snowsight で実行した同じ SQL の結果と一致 | 踏み台の Edge で質問 → 回答と期待値を照合 | R-F01、R-F02、R-F04 |
| AC-02 | 1 回の質問で E1→E2→E3 の順にステップが実行されたことを App Insights のトレースで確認できる | KQL（設計書 §10 の例） | R-F02、R-N05、R-N11 |
| AC-03 | 回答に用語集の用語名・テーブル名・実行 SQL が含まれる | 回答本文の目視 | R-F04、R-F05 |
| AC-04 | Snowflake 照会が管理 MCP サーバー経由で行われ、更新系 SQL（例：`CREATE TABLE`）が拒否される | Snowflake の `QUERY_HISTORY` と、踏み台から PAT 付きで `tools/call` に更新系 SQL を送り拒否を確認 | R-F03、R-N12 |
| AC-05 | Foundry アカウントのパブリックアクセスが無効で、自宅 PC からのデータプレーン呼び出しが拒否され、踏み台からは `<account>.services.ai.azure.com` がプライベート IP に解決される | `az` で `publicNetworkAccess` を確認、自宅から呼び出し（403 等）、踏み台で `nslookup` | R-N01、R-N13 |
| AC-06 | Key Vault のパブリックアクセスが無効で、PAT は Key Vault にのみ存在し、hosted agent が MI で取得できる | `az keyvault show`、App Insights のログ（値は出さない） | R-N01、R-N07 |
| AC-07 | hosted agent の Snowflake への送信元 IP が NAT の PIP と一致 | Snowflake の `LOGIN_HISTORY` の `CLIENT_IP` | R-N02 |
| AC-08 | 自宅 PC から同じサービスユーザーの PAT で接続すると拒否される | 自宅から MCP に接続（`invalid_client` 等） | R-N01 |
| AC-09 | 一括作成スクリプトで全リソースが作成され、所要時間が記録されている | スクリプトの終了コードとログ | R-N03 |
| AC-10 | 全削除スクリプトの後、課金リソースが残らず、Foundry の削除済みアカウントと Key Vault がパージ済み | `az resource list`、`deletedAccounts` が空、`az keyvault list-deleted` | R-N03、R-N04 |
| AC-11 | 名前の接尾辞を変えたパラメータで、再作成の what-if が成功する | `az deployment group what-if` | R-N03 |
| AC-12 | 予算アラート 2 件と Snowflake Resource Monitor が設定されている | ポータル／`SHOW RESOURCE MONITORS` | R-N04、R-N06 |
| AC-13 | 踏み台 VM の割り当て解除で VM の時間課金が止まり、学習期間の実費が試算から大きく外れない | VM の電源状態、Cost Management | R-N03、R-N04 |
| AC-14 | 質問例 3 件の応答時間が記録されている（目安 60 秒） | App Insights のリクエスト時間 | R-N10 |
| AC-15 | リポジトリに秘密情報の実値が含まれない | 秘密情報スキャン（ツールは P- で決定）と目視 | R-N12 |

| 任意確認 | 基準 | 対応 R- |
|---|---|---|
| OPT-01 | Cortex Analyst ツールを追加した MCP サーバーで、質問例 1 件以上に回答が返る（費用・クロスリージョン推論の設定を記録） | R-F06 |

### 4.2 構築初日の確認項目（IC-）の位置づけ

- 位置づけ：AC（完成した環境の合否）とは分け、**構築手順の中に置く関門**とする。不成立時は代替案へ分岐（comparison §5）。結果は verification-log に追記し、対応する Q- を解消
- プロンプト2 では各 IC- を該当する B- 手順の「確認」に埋め込み、70_test では T- として再掲しない（ただし IC-04 は AC-07 と同じ確認のため T- と共用）

| ID | 確認内容 | 解消する Q- | 確認するタイミング | 不成立時の分岐 |
|---|---|---|---|---|
| IC-01 | Bicep 設計書の再確認：Basic＋VNet 注入＋hosted agent の組み合わせが公式に明記されているか | Q-02 | 構築前 | 明記がなければ IC-06 で実機確認、不可なら EXT-01 |
| IC-02 | テンプレート 11 改変版（NAT 付き、ACR 無効）の作成成功と所要時間 | Q-01、Q-12 | 作成時 | アドレスエラー → 予備案 172.16.x |
| IC-03 | Snowflake トライアルのエディション一覧と `CREATE MCP SERVER` の可否 | Q-04、Q-05 | Snowflake 準備時 | カード登録で有効化 → 不可なら Python コネクタ |
| IC-04 | hosted agent の送信元 IP が NAT の PIP（AC-07 と共用） | Q-06 | 最小エージェントのデプロイ後 | 出口 IP を調査 |
| IC-05 | ソースコードデプロイ（`remote_build`）の成功 | Q-07 | 最小エージェントのデプロイ時 | `bundled` に切り替え |
| IC-06 | 最小 MAF サンプルの hosted agent がプレイグラウンドで応答 | Q-02、Q-03 | 最小エージェントのデプロイ後 | Responses API で呼ぶ／EXT-01 |
| IC-07 | hosted agent から Key Vault（PE）に MI で到達 | Q-08、Q-19 | 最小エージェントで PAT 取得のみ実行 | RBAC 付与先・DNS リンクの確認 |
| IC-08 | Windows smalldisk イメージで踏み台が作成できる | Q-10 | 作成時 | 127 GB ディスクの単価を確認 |
| IC-09 | gpt-5.4-mini のデプロイとクォータ | Q-14 | 作成時 | 代替モデル（ADR-017） |
| IC-10 | Private DNS ゾーンの課金が日割りか | Q-09 | 2 日目 | 運用は変えない（影響は最大約 300 円） |
| IC-11 | 全削除（パージ・SAL 解放）が手順どおり完了 | Q-11 | 最終日（AC-10 と共用） | 最大約 20 分待って再実行 |

---

## 5. 設計判断（D-）と ADR

- 番号規則：D-nn ⇔ `docs/adr/ADR-0nn-<kebab>.md`。D-01〜D-11 は番号を維持し内容を改訂。新規は D-12 から
- ADR の形式：背景／選択肢（comparison の L 番号の選択肢を転記）／決定／理由／影響／再検討の条件（EXT- への移行条件）
- 欠番：なし

| ID | 判断（現行構成） | 区分 | 根拠論点 | ADR ファイル名 |
|---|---|---|---|---|
| D-01 | テナント：個人の Azure 従量課金サブスクリプションと、その既定の Entra テナント。M365 ライセンスは持たない（EXT-02 で月契約を追加） | 【改訂】 | L8 | ADR-001-tenant-and-subscription.md |
| D-02 | Agent Service：Basic 構成＋BYO VNet 注入。Cosmos DB・Storage・AI Search は使わない（エージェントのデータは Microsoft 管理） | 【改訂】 | L1 | ADR-002-basic-setup-vnet-injection.md |
| D-03 | エージェント種別：hosted agent（MAF ワークフロー）。ネットワーク注入は Foundry アカウント作成時に設定 | 【維持】 | L0、L1 | ADR-003-hosted-agent-maf.md |
| D-04 | デプロイ方式：ソースコードデプロイ（zip、`python_3_13`）。ACR は作らない | 【改訂】 | L9 | ADR-004-source-code-deploy-without-acr.md |
| D-05 | Snowflake：Standard または Enterprise のトライアル、Azure Japan East、パブリック端点＋サービスユーザー単位のネットワークポリシー（NAT の PIP のみ） | 【改訂】 | L6 | ADR-005-snowflake-trial-public-network-policy.md |
| D-06 | 利用画面：踏み台ブラウザーの Foundry ポータルのプレイグラウンド（代替：Responses API）。M365・Teams 公開、自作 Web は拡張 | 【改訂】 | L8 | ADR-006-playground-as-frontend.md |
| D-07 | 管理用のアクセス：Bastion Developer＋同一 VNet の踏み台 VM（Windows、B2s、作業外は割り当て解除） | 【改訂】 | L5 | ADR-007-bastion-developer-windows-jumpbox.md |
| D-08 | IaC：Bicep と Azure CLI（必要に応じて azd）。スクリプトは PowerShell と Bash の両方 | 【維持】 | — | ADR-008-iac-bicep-cli.md |
| D-09 | リソースの層：学習期間中は全部常設、終了時に全削除（パージ含む）。踏み台 VM のみ作業外停止。名前の接尾辞で再作成時の衝突を回避 | 【改訂】 | L10 | ADR-009-lifecycle-persist-during-study.md |
| D-10 | 名前解決：Azure Private DNS ゾーン 4 個（`privatelink.cognitiveservices.azure.com`、`privatelink.openai.azure.com`、`privatelink.services.ai.azure.com`、`privatelink.vaultcore.azure.net`）を単一 VNet にリンク。DNS Private Resolver は使わない | 【改訂】 | L4 | ADR-010-private-dns-zones.md |
| D-11 | ワークフローの実装言語：Python（MAF） | 【維持】 | — | ADR-011-workflow-python-maf.md |
| D-12 | 外向き通信：NAT Gateway＋固定 PIP を snet-agent・snet-jumpbox に関連付け。UDR・Firewall は使わない | 【新規】 | L3 | ADR-012-egress-nat-gateway.md |
| D-13 | ネットワーク構成：単一 VNet（3 サブネット）とアドレス設計（10.1.0.0/22、予備 172.16.0.0/22、Firewall 用の空きを確保） | 【新規】 | L4 | ADR-013-single-vnet-address-plan.md |
| D-14 | IaC の基点：公式テンプレート `11-private-network-basic-vnet` を改変（`enableContainerRegistry=false`、NAT・Key Vault・踏み台・監視を追加）。参照元 URL・ライセンス・改変点を記録 | 【新規】 | L1、L9 | ADR-014-iac-base-template-11.md |
| D-15 | 用語集・データ定義：Markdown を hosted agent のパッケージに同梱し、E1 で読み込む（正本は `data/glossary/`） | 【新規】 | L2 | ADR-015-glossary-bundled-markdown.md |
| D-16 | Snowflake 呼び出し：MAF の `MCPStreamableHTTPTool` で管理 MCP サーバーを直接呼ぶ。認証はサービスユーザー＋PAT。代替は Python コネクタ。Foundry の MCP ツール・接続は使わない | 【新規】 | L7 | ADR-016-snowflake-mcp-direct-call.md |
| D-17 | モデル：gpt-5.4-mini（版 2026-03-17、Global Standard、退役 2027-09-21）。埋め込みモデルは使わない。名前・版・容量はパラメータ化 | 【新規】 | V-11 | ADR-017-model-selection.md |
| D-18 | 監視：Application Insights（ワークスペースベース）＋Log Analytics（取り込みはパブリック経由、AMPLS は使わない）＋予算アラート | 【新規】 | L11 | ADR-018-monitoring-app-insights.md |
| D-19 | Cortex Analyst：任意の追加ステップ。同じ MCP サーバーに `CORTEX_ANALYST_MESSAGE` ツール（semantic view）を追加。前提はカード登録・クロスリージョン推論、費用は 67 クレジット/1,000 メッセージ、Budgets で監視 | 【新規】 | L7、R-F06 | ADR-019-cortex-analyst-optional.md |
| D-20 | 秘密情報の保管：Key Vault（パブリックアクセス無効＋PE）、hosted agent の MI でコードから取得。シークレットの投入は踏み台から | 【新規】 | L12 | ADR-020-key-vault-private-mi.md |

---

## 6. 用語集に載せる用語（要件定義書 §11）

| 区分 | 用語 |
|---|---|
| Foundry | Microsoft Foundry、Foundry アカウント、Foundry プロジェクト、Agent Service、hosted agent、prompt agent（対比用）、Basic 構成、Standard 構成、capability host、ネットワーク注入（VNet 注入）、プレイグラウンド、Responses API、ソースコードデプロイ（`remote_build`／`bundled`）、モデルデプロイ、Global Standard、データプロキシ、ソフトデリート、パージ |
| MAF | Microsoft Agent Framework（MAF）、ワークフロー、Executor、Edge、MCP（Model Context Protocol）、MCP クライアント（`MCPStreamableHTTPTool`） |
| Azure ネットワーク | VNet、サブネット、サブネットの委任、NSG、NAT Gateway、パブリック IP（PIP）、既定の送信アクセス、UDR、プライベートエンドポイント（PE）、Private DNS ゾーン、パブリックネットワークアクセス（PNA）、SAL（サービス関連付けリンク）、Azure Bastion（Developer SKU）、踏み台 VM、管理プレーン（ARM）、データプレーン |
| Azure その他 | Entra ID、マネージド ID（MI）、RBAC、Key Vault、Application Insights、Log Analytics、KQL、Cost Management の予算、Bicep、Azure CLI、azd、what-if、CAF |
| Snowflake | Snowflake トライアル、エディション（Standard／Enterprise／Business Critical）、Snowsight、ウェアハウス、クレジット、Resource Monitor、Budgets、サービスユーザー、PAT（プログラマティックアクセストークン）、ネットワークルール、ネットワークポリシー、管理 MCP サーバー、`SYSTEM_EXECUTE_SQL`、Cortex Analyst、semantic view、クロスリージョン推論、TPC-H（TPCH_SF1）、Azure Private Link（拡張） |
| M365（拡張） | M365 Copilot Chat、Teams、Activity Protocol ルート、`publishScope` |
| 本書固有 | 学習期間、現行構成、拡張（EXT-）、構築初日の確認項目（IC-）、作業外停止 |

---

## 7. 【要確認】【推測】一覧（Q-）

| ID | 種別 | 内容 | 影響する R-／D- | 確認方法 | 関連 IC-／V- |
|---|---|---|---|---|---|
| Q-01 | 要確認 | テンプレート 11 改変版（NAT 付き、ACR 無効）の作成成功と所要時間（プラットフォーム管理 capability host の作成待ち） | R-N03／D-02、D-14 | 作成時に時間を記録 | IC-02／V-02 |
| Q-02 | 要確認 | Basic 構成＋VNet 注入＋hosted agent の組み合わせが動くか（個別には確認済み、同時の明記なし） | R-F01、R-F02／D-02、D-03 | 公式文書・テンプレート README の再確認、最小サンプルで実機確認 | IC-01、IC-06／V-01、V-02 |
| Q-03 | 要確認 | プレイグラウンドで hosted agent と対話できるか（踏み台のブラウザー、PNA 無効） | R-F01／D-06 | 踏み台の Edge で確認 | IC-06／V-05 |
| Q-04 | 要確認 | Snowflake トライアルで選べるエディション、無償残高の額（400 USD は二次情報）、期限 | R-N04／D-05 | サインアップ画面、Snowsight の残高表示 | IC-03／V-07 |
| Q-05 | 要確認 | トライアルで `CREATE MCP SERVER` が使えるか（AI 機能の既定無効の対象か） | R-F03／D-16 | トライアルで作成を試行、`tools/list` | IC-03／V-06 |
| Q-06 | 要確認 | hosted agent（委任サブネット）の外向きが NAT の PIP から出るか | R-N02、R-N01／D-12、D-05 | `LOGIN_HISTORY` の `CLIENT_IP` | IC-04／V-12 |
| Q-07 | 要確認 | ソースコードデプロイの `remote_build` が NAT 経由で成功するか（PyPI 取得経路） | D-04 | 最小サンプルのデプロイ | IC-05／V-01 |
| Q-08 | 要確認 | hosted agent から Key Vault（PE）に MI で到達できるか | R-N07／D-20 | 最小サンプルで PAT 取得のみ | IC-07 |
| Q-09 | 要確認 | Private DNS ゾーンの課金が日割りか（試算は月額満額） | R-N04 | Cost Management | IC-10／V-13 |
| Q-10 | 要確認 | Windows smalldisk イメージで E4（32 GiB）に収まるか | R-N04／D-07 | VM 作成時 | IC-08／V-09 |
| Q-11 | 要確認 | 全削除（パージ・SAL 解放）が手順どおり完了し、同名の再作成・サブネット削除ができるか | R-N03／D-09 | 最終日に削除スクリプト | IC-11 |
| Q-12 | 要確認 | 10.x 帯で「172 or 192」エラーが出るか。snet-agent に NSG を付けられるか | R-N02／D-13 | 作成時のエラー確認 | IC-02／V-03 |
| Q-13 | 要確認 | 委任サブネットで既定の送信アクセスが無効でも、NAT の関連付けでエージェントのプロビジョニングが通るか | R-N02／D-12 | 作成時 | IC-02／V-03 |
| Q-14 | 要確認 | 新規サブスクリプションで gpt-5.4-mini（Global Standard）のクォータ・登録要否 | R-F02／D-17 | デプロイ時 | IC-09／V-11 |
| Q-15 | 要確認 | hosted agent の Python パッケージ（RC）の版と API、azd 拡張名の表記ゆれ | R-F02／D-03、D-04、D-11 | 執筆時と構築時に公式を再確認 | V-01 |
| Q-16 | 要確認 | （拡張時のみ）M365 Business Basic の月契約価格・試用版、Teams Essentials で足りるか、`publishScope`（Individual／Shared）の扱い | EXT-02／D-01、D-06 | M365 管理センター、公式手順 | V-05 |
| Q-17 | 要確認 | （任意時のみ）Cortex Analyst：カード登録の要否、Japan East でのクロスリージョン推論の既定値、費用 | R-F06／D-19 | Snowsight で設定確認、Budgets | V-06 |
| Q-18 | 推測 | 費用試算の推測値：起動停止 0.5 h/日、モデル 20 回/h・入力 4K・出力 0.5K、Snowflake 稼働 1.5 h、Foundry 固定費なし、Log Analytics 5 GB/月以内 | R-N04 | 学習中に Cost Management で実績確認 | V-13 |
| Q-19 | 要確認 | hosted agent の実行 ID（エージェント固有の ID かプロジェクトの MI か）と、Key Vault の RBAC を付与する主体 | R-N07／D-20 | 公式文書、IC-07 | IC-07／V-01 |
| Q-20 | 要確認 | 学習者に必要な Foundry の RBAC ロール名（プロジェクト操作、エージェントのデプロイ、パージ） | R-N12／D-02 | 公式文書 | V-02 |
| Q-21 | 要確認 | Key Vault が PNA 無効のとき、ARM（Bicep）からシークレットを作成できるか（VM 管理者パスワードの保存先の判断） | R-N07／D-20、D-07 | 公式文書、作成時 | — |
| Q-22 | 推測 | 用語集のサイズが小さく、全文をプロンプトに入れても費用・精度に問題がない（TPC-H 8 テーブル規模） | R-F02／D-15 | 実装時にトークン数を計測 | — |
| Q-23 | 要確認 | gpt-5.4-mini の Agent Service のツール対応表で Function が No と表示される件。E2 はモデルの tool calling に依存せず、SQL 生成後にコードから MCP を呼ぶ設計で回避できるか | R-F02、R-F03／D-16、D-17 | 公式表の再確認、実装時 | V-11 |
| Q-24 | 要確認 | Foundry アカウントの CAF 略語（`aif` 等）と名前の文字数制約 | — （命名） | CAF の略語一覧 | — |
| Q-25 | 推測 | 応答時間の目安 60 秒（hosted agent・MCP のタイムアウト未満） | R-N10 | AC-14 で記録 | — |

---

## 8. トレーサビリティの骨格（R- → D- → 設計書の節）

| R- | D- | 設計書の節 |
|---|---|---|
| R-F01 | D-03、D-06、D-07 | §2.4、§6.6、§9.1 |
| R-F02 | D-03、D-04、D-11、D-15、D-17 | §6.4、§6.6、§8 |
| R-F03 | D-16、D-20、D-05 | §7.4、§7.5、§8.3 |
| R-F04 | D-15 | §7.3、§7.4 |
| R-F05 | D-15、D-16 | §8.4 |
| R-F06（任意） | D-19 | §7.4、§8.6、§11 |
| R-N01 | D-02、D-05、D-10、D-20 | §2.1、§4.5、§4.6、§13 |
| R-N02 | D-12、D-13 | §4.1〜§4.4 |
| R-N03 | D-08、D-09、D-14 | §12 |
| R-N04 | D-09、D-12、D-07 | §11、§12.3 |
| R-N05 | D-18 | §10 |
| R-N06 | D-18、D-05 | §11 |
| R-N07 | D-01、D-20 | §5.1、§5.2、§5.4 |
| R-N08 | D-17、D-19 | §3、§6.4 |
| R-N09 | D-09 | §12.7 |
| R-N10 | D-17 | §8.2 |
| R-N11 | D-18 | §10 |
| R-N12 | D-16、D-20 | §5、§8.5、§13 |
| R-N13 | D-07 | §4.3、§5.1、§9.1 |

- 逆引きの確認：D-01〜D-20 の全件が 1 件以上の R- に対応（D-01 は R-N07、D-04 は R-F02）
---

## 9. CLAUDE.md の更新方針（執筆後に差分提示。本タスクでは編集しない）

| 節 | 変更前（要旨） | 変更後（要旨） |
|---|---|---|
| §1.1 目的 | M365 Copilot Chat（無料版）から MAF を呼び出す | 踏み台のプレイグラウンドから hosted agent（MAF）を呼び出し、Snowflake MCP 経由で回答。M365 は拡張 |
| §1.2 スコープ | 対象：ハブ＆スポーク、Standard 構成、Snowflake Private Link、M365 公開。将来拡張：閉域 Web UI | 対象：単一 VNet、Basic 構成＋VNet 注入、NAT、Key Vault、Snowflake トライアル（パブリック＋ネットワークポリシー）。将来拡張：EXT-01〜10（Standard 構成が優先度・高） |
| §2.1 R-F01〜04 | M365 から呼び出し／① AI Search／代替は OSS MCP on Container Apps／Blob＋AI Search | 本書 §3.1 の改訂文。R-F05（参照元の明記）、R-F06（Cortex、任意）を追加 |
| §2.2 R-N01〜08 | 5 リソース閉域＋Snowflake Private Link／ハブ＆スポーク＋Firewall／停止容易／月 30 時間 | 本書 §3.2 の改訂文。R-N09〜R-N13 を追加 |
| §3 D-01〜D-11 | M365 テナント、Standard＋BYO、ACR Basic、BC＋Private Link、M365 直接公開、ハブの踏み台、常設層／日次層、全 VNet リンク | 本書 §5 の改訂文。D-12〜D-20 を追加 |
| §4 想定アーキテクチャ | 叩き台：3 VNet のアドレス案、Firewall 経由の通信経路、M365 受け口 | 「確定構成」に変更：単一 VNet のアドレス表（本書 §2.4）、外向き＝NAT、受け口なし。見出しの「叩き台」表記を外す |
| §5 層 | 常設層／日次作成削除層の 2 層 | 学習期間常設の 1 層＋作業外停止（踏み台 VM）、終了時に全削除。必須論点（パージ、注入の変更不可、削除順序、名前衝突）は維持 |
| §6 V-01〜V-13 | 13 項目 | V-04、V-05、V-07、V-08、V-10 に「拡張時のみ」注記（調査結果は verification-log に保持）。V-14（Basic＋注入＋hosted agent の組み合わせ）、V-15（NAT 経由の外向きとネットワークポリシー）、V-16（トライアルでの MCP サーバー可否）、V-17（Cortex のトライアル・クロスリージョン条件）を追加 |
| §7 命名規約 | 例：`rg-fdylab-persist-jpe` | 例：`rg-fdylab-jpe`（層の語を外す）。グローバル一意名の接尾辞 `<sfx>` を追記 |
| §8 ディレクトリ | `40_data-search.md`、`60_m365.md`、`main-persistent／main-ephemeral.bicep`、`start／stop`、`publish-m365` | §10 の引き継ぎに合わせて改訂（プロンプト2 の構成確定後） |
| §0 | 「叩き台」は検証前の仮説 | 確定版である旨と、確定日・決定記録（ADR）への参照に変更 |

---

## 10. プロンプト2（tmp/prompt-2-build-guide-iac.md）との食い違い（引き継ぎ事項）

| # | プロンプト2 の記述 | 現行構成との食い違い | 引き継ぎ時の扱い（案） |
|---|---|---|---|
| 1 | 10_azure-base：M365 テナント、ピアリング、UDR、Storage、ACR を常設層で作成 | M365・ピアリング・UDR・Storage・ACR は不要。NAT、Key Vault＋PE、Bastion Developer、踏み台を作成 | 内容を差し替え |
| 2 | 20_snowflake：Business Critical、Private Link（PE 作成→承認→DNS） | Standard／Enterprise、パブリック＋サービスユーザー単位のネットワークポリシー | Private Link 手順を削除（EXT-05 として拡張節へ） |
| 3 | 30_foundry：日次層として Firewall、各 PE、Cosmos DB、AI Search、capability host、接続を作成 | Basic 構成（テンプレート 11 改変）、PE 1 個、capability host はプラットフォーム管理、Firewall・Cosmos・AI Search なし。日次層はない | 内容を差し替え |
| 4 | 40_data-search：Blob 配置、AI Search のインデックスとインデクサー | 不要（用語集は同梱） | ファイルを欠番にするか「用語集の作成と同梱」に転用（要決定） |
| 5 | 50_workflow：ACR へプッシュ → hosted agent デプロイ | ソースコードデプロイ（ACR なし）、踏み台から実行 | 差し替え。成果物は Dockerfile ではなく `azure.yaml`（azd）等 |
| 6 | 60_m365：Copilot への公開（REST、Individual） | 現行はプレイグラウンド。M365 は拡張 | 「プレイグラウンドでの確認」に転用し、M365 手順は拡張付録へ（要決定） |
| 7 | 80_start-stop：日次層の作成削除、Firewall の割り当て解除 | 学習期間常設、踏み台 VM の起動・停止のみ | 「一括作成・全削除・踏み台の停止」に変更 |
| 8 | IaC：`main-persistent.bicep`／`main-ephemeral.bicep` | 層が 1 つ | `main.bicep` 1 本＋modules に統合（要決定） |
| 9 | スクリプト：start・stop・deploy-agent・publish-m365・purge | publish-m365 は拡張時のみ。start／stop の意味が変わる | deploy（一括作成）・destroy（全削除＋パージ）・vm-start／vm-stop・deploy-agent。publish-m365 は拡張 |
| 10 | IaC 要件「Standard 構成＋プライベートネットワークは公式サンプルを参照」 | 基点はテンプレート 11（Basic） | 参照元をテンプレート 11 に変更 |
| 11 | MAF：「AI Search 検索 → Snowflake MCP → 要約」の 3 Executor | E1 は同梱用語集の参照 | Executor 名・処理を変更 |
| 12 | パラメータシートの「層（常設・日次）」列 | 層は 1 つ | 列の値を「常設／作業外停止」に変更 |
| 13 | 完了報告：月額コスト（月 30 時間想定） | 費用は学習期間あたり | 学習期間あたり＋参考の月換算を併記 |
| 14 | 操作する場所に「M365 管理センター／Copilot Chat」 | 現行は使わない | 拡張時のみ |
| 15 | data/glossary（サンプルデータ） | 同梱が必要 | 正本は `data/glossary/`、デプロイ時に `app/workflow/` のパッケージへ含める方式を決定（コピーか参照か） |
| 16 | Step 5 静的検証 | 変更なし | 維持（Snowflake SQL は構文確認手段を明記） |

---

## 11. 執筆時に統一すべき注意点（本書作成中に気づいた矛盾・曖昧さ）

| # | 内容 | 本書での扱い |
|---|---|---|
| 1 | 指示書（prompt-1）の設計書 §2 シーケンス図・§7 データ設計・§9 M365・§13 の「ACR のパブリック到達」は叩き台前提 | 節の見出しは指示書どおり、中身を「現行／不採用・拡張」で書き分け（§2.1） |
| 2 | 指示書 §8 の「月 30 時間」と決定の「学習期間あたり」 | 学習期間あたりを主、月 30 時間を参考値（§1.4） |
| 3 | 完了条件「V-01〜V-13 をすべて記録」 | 拡張時のみの V- も結論は記録し、「設計への影響：拡張時」と明記 |
| 4 | gpt-5.4-mini の Function 非対応表示 | E2 の設計で回避し、Q-23 で管理 |
| 5 | Key Vault が PNA 無効のため、PAT の投入は踏み台から（自宅 PC の CLI では不可） | 設計書 §5.4、R-N13 に明記 |
| 6 | D-06 の叩き台「Individual スコープを優先」と調査 C の `Shared` 既定 | 拡張時の論点として Q-16 に集約 |
| 7 | 指示書が言う「層（常設／日次）」列 | 「学習期間常設／作業外停止」の 2 値で記載 |

## セルフチェック

| 観点 | 結果 |
|---|---|
| decisions.md の L1〜L12・追加決定の反映 | 全 12 論点を D-／R- に反映。Cortex は R-F06（任意）・D-19・OPT-01 |
| D-01〜D-11 の番号維持、R-F01〜04・R-N01〜08 の番号維持 | 維持。欠番なし |
| MECE | R-N は分類列で重複なし。AC と IC を分離 |
| 事実と推測の区別 | Q- に種別列、推測値は【推測】付き |
| 秘密情報 | 実値なし（名前とプレースホルダーのみ） |
| 書き込み先 | `tmp/20261220_prompt1-requirements-design/outline-v2.md` のみ |
