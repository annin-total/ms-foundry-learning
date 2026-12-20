# 調査B：データ基盤・モデル（V-04 / V-10 / V-11）

確認日：2026-12-20。一次情報は Microsoft Learn（URL は各表）。Foundry IQ は Azure AI Search の新名称（同一サービス）。

---

## V-04 Cosmos DB 最低スループット要件

| 項目 | 内容 |
|---|---|
| ID | V-04 |
| 調査項目 | Agent Service Standard 構成（BYO thread storage）の Cosmos DB 最低スループット、サーバーレス対応 |
| 結論 | **サーバーレス対応（公式明記）**。アカウント合計スループット上限 3,000 RU/s 以上が要件。ベースラインコンテナー 5 個×各 1,000 RU/s（プロジェクトごと）。hosted agent は実行時に `state-storage-v1` を追加作成（計 6 個） |
| 根拠 URL | https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/use-your-own-resources ／ https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/standard-agent-setup ／ https://learn.microsoft.com/azure/cosmos-db/free-tier |
| 確認日 | 2026-12-20 |
| 設計への影響 | D-02 の「Cosmos DB サーバーレス」は成立。無料枠（Free tier）はサーバーレス不可のため使えない（採用不要）。RU 不足はプロビジョニング失敗になるため、サーバーレスのアカウント上限（公式の数値は本調査で未確認）が要件を満たすかを構築時に確認 |
| 【要確認】の有無 | あり（下記） |

### 補足（事実）

| コンテナー | 作成契機 | 系統 |
|---|---|---|
| `thread-message-store` / `system-thread-message-store` / `agent-entity-store` | Agent Service 基盤の作成時（3 個） | Classic |
| `agent-definitions-v1` / `run-state-v1` | Responses API を使うエージェントの初回呼び出し時（動的） | New |
| `state-storage-v1` | hosted agent の durable state store 初回アクセス時 | hosted |

- データベース名：`enterprise_memory`。コンテナー名は `<project-id>-` 接頭辞付き
- 公式の計算例：2 プロジェクト＋Responses API＝10,000 RU/s（5×1,000×2）。本件は 1 プロジェクトのため 5,000 RU/s 相当（hosted の state-storage 分は別枠）
- 「RU/s 不足はデプロイ時のプロビジョニング失敗」と明記
- Free tier：サーバーレスアカウントは対象外（公式明記）。プロビジョンド＋Free tier（1,000 RU/s・25GB 無料）は別選択肢だが、必要 3,000 RU/s 以上のため超過分課金で優位性が薄い【推測】

### 【要確認】

- サーバーレスのコンテナー単位上限（バースト上限）が「1,000 RU/s 要件」を満たす扱いか。公式は「サーバーレス対応」とのみ記載。実デプロイで検証（B- 手順に確認項目化）
- hosted agent の `state-storage-v1` 作成を含めた実効ストレージ・RU 消費量（学習規模では軽微と【推測】）

---

## V-10 AI Search Basic（PE／共有プライベートリンク／統合ベクトル化／制約／停止）

| 項目 | 内容 |
|---|---|
| ID | V-10 |
| 調査項目 | AI Search Basic の PE、共有プライベートリンク（SPL）、閉域 Blob 接続方式、閉域の埋め込み接続、Basic の制約、停止可否 |
| 結論 | ①**Basic で受信 PE 可**（Free は不可）。②**Basic で SPL 可**。③**統合ベクトル化（スキルセットに Azure OpenAI Embedding スキルを含む）の SPL は Basic で可**（条件：2024-04-03 以降作成の高容量リージョン＝Japan East は対象。Private 実行環境でスキル最大 2 個）。④スキルセットに埋め込みスキルを含まず組込み・カスタムスキルのみの場合は Basic 不可（S1 以上）。⑤Blob 接続は SPL（group ID `blob`）＋マネージド ID＋`executionEnvironment: private` を第一候補、信頼されたサービス例外（system-assigned MI＋Storage Blob Data Reader）を代替。⑥**停止不可。課金停止は削除のみ**（Dedicated） |
| 根拠 URL | https://learn.microsoft.com/en-us/azure/search/search-indexer-howto-access-private ／ https://learn.microsoft.com/en-us/azure/search/search-limits-quotas-capacity ／ https://learn.microsoft.com/en-us/azure/search/search-indexer-howto-access-trusted-service-exception ／ https://learn.microsoft.com/azure/search/search-sku-manage-costs#faq ／ https://learn.microsoft.com/azure/search/semantic-how-to-enable-disable ／ https://azure.microsoft.com/en-us/pricing/details/search/ |
| 確認日 | 2026-12-20 |
| 設計への影響 | AI Search Basic で要件（PE＋閉域 Blob インデクサー＋統合ベクトル化）を満たせる。日次作成削除層（D-09）に置く場合、毎回「SPL 作成→Storage 側で承認→インデクサー再実行」が必要（手順・スクリプト化）。インデックスは再作成のたびに再構築 |
| 【要確認】の有無 | あり（下記） |

### 補足（事実）

| 論点 | Basic の値・挙動 |
|---|---|
| インデックス／インデクサー／データソース／スキルセット上限 | 各 15（2017-12 以前作成は 5） |
| ストレージ | 15 GB／パーティション（2024-04-03 以降作成、Japan East は高容量対象）。パーティション最大 3、レプリカ最大 3（計 9 SU） |
| ベクトル容量 | 5 GB／パーティション |
| 最大ベクトル次元 | 4,096（text-embedding-3-large の 3,072 次元は収まる） |
| ファイル上限 | ソースファイル 16 MB、抽出文字数 512,000 |
| SPL 上限 | 最大 PE 10 または 30、リソース種別 4 種 |
| セマンティックランカー | Free プラン（既定）で月 1,000 リクエスト無料、超過後は Standard プラン（Basic 以上）で従量。無料枠超過で Free プランのままだと課金エラーを返す。クエリ文字列が空なら課金なし |
| SPL 自体の課金 | 利用量課金（Private Link 料金）。料金は V-13 側で確認 |
| 停止 | 一時停止機能なし。「課金を止めるには削除」と公式 FAQ に明記。SU 数の縮小・Tier 変更（Basic↔Standard）は可 |
| 同一リージョンの Storage | 公式脚注：同一リージョンなら SPL は冗長。**ただし Storage に PE を設定済みなら SPL も設定しないと接続拒否**（本件は該当するため SPL 必須） |
| SPL の対象 | Foundry/Azure OpenAI 埋め込みは `openai_account`（Azure OpenAI）／`foundry_account`（Foundry リソース）。Azure OpenAI の SPL は public cloud 対応 |
| 信頼されたサービス例外 | Blob／ADLS Gen2 のみ。system-assigned MI のみ（user-assigned 不可）。Storage の公衆ネットワークは「選択したネットワークから有効」が前提 |
| 新プラン Serverless（2026-09-13 課金開始） | アイドル時は計算課金なし（ストレージのみ）。ただし**送信 SPL・Private 実行環境は非対応**、インデックス 10 GB・ベクトル 3 GB。本件の閉域インデクサー要件に合わないため不採用【推測：Standard 構成が BYO 検索に Serverless を許すかも未確認】 |

### 閉域構成の接続方式（推奨案）

| 経路 | 方式 |
|---|---|
| クライアント（Foundry／エージェント）→ AI Search | 受信 PE（`searchService`）＋Private DNS |
| AI Search → Blob | SPL（`blob`）→ Storage 側で承認。インデクサーは `executionEnvironment: private`、認証は AI Search の MI＋Storage Blob Data Reader |
| AI Search → 埋め込みモデル | SPL（`openai_account` または `foundry_account`）→ Foundry 側で承認。認証は MI（Cognitive Services OpenAI User） |
| クエリ時のベクトル化（vectorizer） | 公式は「クエリ時ベクトライザーの private ルート対応を推論してはならない」旨の記述あり。アプリ側で埋め込みを計算して渡す方式が安全【推測】 |

### 【要確認】

- 日本語用語集の Markdown／PDF を **PDF で処理する場合の要件**（PDF の抽出は Blob インデクサーで可だが、Document Layout 等の追加スキルは Basic＋private 実行で不可の可能性）。用語集は Markdown 主体が安全【推測】
- Agent Service の BYO 検索（vector store 用）と、用語集検索用の AI Search を**同一サービスで共用してよいか**（インデックス名衝突・容量。共用は公式想定内と【推測】）
- クエリ時ベクトライザー（vectorizer）の SPL 経由動作（上記）
- Storage を「パブリック無効」にした状態での信頼されたサービス例外の有効性（SPL を採用すれば不要）
- 日本語アナライザー（`ja.lucene` / `ja.microsoft`）とセマンティックランカーの日本語対応（本調査で未確認）

---

## V-11 モデル（チャット・埋め込み）の提供状況と退役日

| 項目 | 内容 |
|---|---|
| ID | V-11 |
| 調査項目 | Japan East／デプロイ種別別のチャット・埋め込みモデルの提供状況、退役日、Agent Service のツール呼び出し対応、最安の推奨組み合わせ |
| 結論 | **gpt-4.1 系は退役済みではなく Deprecated（既存顧客のみ新規作成可、退役 2027-04-14）。新規は不可の可能性が高く非推奨**。Japan East の Global Standard／Data Zone Standard に gpt-5-mini／gpt-5.4-mini／gpt-5.4-nano／text-embedding-3-small/large あり。**Standard（Regional）は gpt-4.1-mini／gpt-4o／埋め込み系のみ**で gpt-5 系なし。推奨：チャット `gpt-5.4-mini`（Global Standard、退役 2027-09-21、Agent Service で MCP・Function・File Search 対応）、埋め込み `text-embedding-3-small`（退役 2028-02-09）。最安志向なら `gpt-5.4-nano`（同日退役、MCP 対応） |
| 根拠 URL | https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule ／ https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability ／ https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions ／ https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirements |
| 確認日 | 2026-12-20 |
| 設計への影響 | モデルはグローバル系デプロイ（データ処理が日本外に出うる）が前提。R-N08「Japan East」はリソース配置であり推論の処理地は Global になる点を ADR に明記。Regional 限定にすると gpt-4.1-mini（2027-04-14 退役）しか選べず、半年以内に移行が必要 |
| 【要確認】の有無 | あり（下記） |

### Japan East の提供状況（Japan East 列。2026-12-20 時点）

| モデル | バージョン | Global Standard | Data Zone Standard | Standard（Regional） | GA／退役日 |
|---|---|---|---|---|---|
| gpt-4.1 / mini / nano | 2025-04-14 | ✅ | 未確認 | mini のみ ✅ | Deprecated／2027-04-14 |
| gpt-4o | 2024-11-20 | ✅ | 未確認 | ✅ | Legacy／2027-04-14 |
| gpt-5 | 2025-08-07 | ✅ | 未確認 | － | GA／2027-02-09 |
| gpt-5-mini | 2025-08-07 | ✅ | 未確認 | － | GA／2027-07-13 |
| gpt-5-nano | 2025-08-07 | ✅ | 未確認 | － | GA／2027-02-09 |
| gpt-5.4-mini | 2026-03-17 | ✅ | ✅ | － | GA／2027-09-21 |
| gpt-5.4-nano | 2026-03-17 | ✅ | 未確認 | － | GA／2027-09-21 |
| gpt-5.4 | 2026-03-05 | ✅ | ✅ | － | GA／2027-09-02 |
| gpt-6-luna ほか gpt-6 系 | 2026-09-22〜 | ✅ | ✅ | － | GA／2028-03-11 等 |
| text-embedding-3-small | 1 | ✅ | － | ✅ | GA／2028-02-09 |
| text-embedding-3-large | 1 | ✅ | － | ✅ | GA／2028-02-09 |

- gpt-4o 2024-05-13 は Regional Standard が 2026-03-31 に退役済み、全オファー 2027-01-14 退役
- GA モデルは退役 60 日前通知。退役日の延長は不可（公式 FAQ）
- 公式の新規モデル展開順：Global Standard → Data Zone → Standard（Regional）。Regional は縮小傾向

### Agent Service のツール対応（モデル別。MCP が本件の必須ツール）

| モデル | MCP | Function | File Search | Foundry IQ |
|---|---|---|---|---|
| gpt-5.4 / 5.4-mini / 5.4-nano | Yes | 表に記載なし（「Functions」列は No と表示） | Yes | Yes |
| gpt-5-mini | Yes | No | Yes | No |
| gpt-5-nano | **No** | No | Yes | No |
| gpt-5.1 | Yes | Yes | Yes | Yes |

- hosted agent（MAF ワークフロー）は自前コードでモデルを呼ぶため、上記ツール対応表は prompt agent 前提。**MAF 内で MCP ツールを自前接続する場合の影響は限定的**【推測】。ただし M365 公開・Foundry ツール連携を使うなら表を参照
- gpt-5 系は Classic エージェントでは code interpreter・file search のみ（Classic は 2027-03-31 退役予定）

### 推奨組み合わせ

| 用途 | 推奨 | 理由 | 代替 |
|---|---|---|---|
| チャット（要約・MCP 呼び出し） | gpt-5.4-mini（GlobalStandard） | 現行 GA、Japan East 対応、MCP 対応、退役 2027-09-21 | gpt-5.4-nano（最安志向、性能は評価要）／gpt-6-luna（退役 2028-03） |
| 埋め込み | text-embedding-3-small（GlobalStandard または Standard） | 安価、1,536 次元、退役 2028-02-09 | text-embedding-3-large（3,072 次元。Basic の 5GB ベクトル枠でも用語集規模なら問題なし） |

### 【要確認】

- 単価（V-13 担当）。Global Standard の gpt-5.4-mini／nano、埋め込みの Japan East 単価
- 新規サブスクリプションで gpt-5 系・gpt-5.4 系に**登録（アクセス申請）や初期クォータ**が必要か（gpt-5 は過去に登録必須だった。現行は未確認）
- Data Zone Standard で gpt-5.4-nano／gpt-5-mini が使えるか（上表は取得範囲では未確認）
- hosted agent 内から呼ぶモデルの制約（Agent Service のモデル表との関係）
- 学習期間中の退役：gpt-5.4 系 2027-09、gpt-5-mini 2027-07、埋め込み 2028-02。再構築スクリプトのモデル名・バージョンはパラメータ化

---

## CLAUDE.md 叩き台（§3〜§5）を覆す・修正すべき点

| # | 対象 | 判定 | 内容（事実／推測） |
|---|---|---|---|
| 1 | D-02（Cosmos DB サーバーレス） | 維持（根拠確定） | 公式がサーバーレス対応を明記。「合計 3,000 RU/s 以上」「5 コンテナー×1,000 RU/s」を設計書に記載。Free tier はサーバーレス不可のため選択肢から除外。残る確認事項は【要確認】参照 |
| 2 | D-02（AI Search Basic） | 維持 | Basic で PE・SPL・統合ベクトル化の SPL が使える。条件（2024-04-03 以降作成の高容量リージョン）は Japan East で満たす |
| 3 | §5 日次作成削除層（AI Search） | 維持（理由付け） | AI Search は停止不可、課金停止は削除のみ。日次削除層に置く判断は妥当。**再作成のたびに SPL 作成と Storage 側承認が必要** |
| 4 | §5 常設層（Storage） | 修正提案 | Storage（常設）に PE があるため、AI Search 再作成ごとに SPL（`blob`）の承認が必要。承認を自動化するスクリプトを start に組み込む。同一リージョンでも PE 設定済み Storage は SPL なしでは拒否される（公式脚注） |
| 5 | §5 日次作成削除層（Cosmos DB） | 要検討 | Cosmos DB サーバーレスはアイドル課金なし（ストレージ課金のみ）【推測】のため、**常設層に置く案も可**。ただし Foundry を削除する際の capability host 依存と、スレッドデータ保持の要否で決定。ADR 化 |
| 6 | R-F04／D-02（モデル） | 修正提案 | gpt-4.1 系は Deprecated（新規利用不可の可能性、退役 2027-04-14）。「gpt-4.1 系は退役済み」は不正確（退役前の Deprecated）。選択は gpt-5.4-mini＋text-embedding-3-small |
| 7 | R-N08（Japan East） | 注記追加 | チャットモデルは Global Standard のため推論はリージョン外で処理され得る。Regional Standard では gpt-5 系が Japan East にない |
| 8 | R-N04（コスト） | 要補足 | Cosmos DB のサーバーレス課金は RU 消費量＋ストレージ。ベースラインコンテナー 5〜6 個の最低 RU 保証はサーバーレスでは課金対象外のはずだが、実運用で確認【推測】 |
| 9 | R-F02 ①（AI Search） | 修正提案 | クエリ時のベクトル化（vectorizer）の閉域動作が公式で保証されていない記述あり。クエリ埋め込みはアプリ側（MAF）で計算しベクトルクエリで渡す設計を第一案にする【推測】 |
| 10 | R-F04（PDF） | 注記追加 | 用語集は Markdown 主体を推奨。PDF は Basic＋Private 実行環境で追加スキルが制約されうる【要確認】 |
| 11 | 新情報 | 設計書に記載 | AI Search に Serverless プラン（2026-09 課金開始）が追加。アイドル課金なしだが送信 SPL 非対応のため閉域インデクサー要件に合わず不採用。ADR に記録 |

---

## セルフチェック

- 3 項目とも一次情報（Microsoft Learn）で裏取り。URL・確認日を付記
- 未取得・未確認は【要確認】、推測は【推測】と明記（Data Zone の一部モデル、Serverless 上限、単価、PDF 取扱い）
- 単価・日本語アナライザー・クォータ申請要否は本調査の範囲外または未確認
- gpt-5.4-nano の「Functions」列は取得表で No。hosted agent では自前実装のため影響は限定的との見立ては【推測】
