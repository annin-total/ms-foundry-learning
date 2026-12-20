# D. Snowflake・Foundry 連携 裏取り調査（V-06 / V-07）

- 調査日：2026-12-20
- 対象：CLAUDE.md の R-F03、D-05、V-06、V-07（関連：R-N01、R-N02、R-N06、V-12、V-13）
- 凡例：【要確認】＝一次情報で裏取りできない事項、【推測】＝根拠からの推論
- 一次情報：docs.snowflake.com、Snowflake Service Consumption Table（PDF）、GitHub Snowflake-Labs/mcp、Microsoft Learn、microsoft/agent-framework（Context7 経由）

---

## 1. V-06：Snowflake 管理の MCP サーバー

### 1.1 結論表

| 項目 | 内容 |
|---|---|
| ID | V-06 |
| 調査項目 | Snowflake 管理 MCP サーバーの提供状況・ツール種別・URL・Private Link 可否・認証・ネットワークポリシー、Foundry／MAF からの接続方法、Cortex のトライアル／Japan East 可否、OSS 版の現状 |
| 結論 | Snowflake 管理 MCP サーバーは GA（2025-11-04）。`CREATE MCP SERVER ... FROM SPECIFICATION` で作成、`SYSTEM_EXECUTE_SQL` ツールで Cortex 不要の SQL 照会が可能。認証は Snowflake OAuth（推奨）／External OAuth／PAT（`Authorization: Bearer`）。PAT はネットワークポリシー適用が前提。MAF の `MCPStreamableHTTPTool` に PAT ヘッダーを渡す構成が最小。Private Link URL での利用は公式に禁止されておらず、VNet 内クライアントからは privatelink ホスト名で到達する想定【推測・要確認】。OSS 版（Snowflake-Labs/mcp）は deprecated・アーカイブ済みのため代替案として不適 |
| 根拠 URL | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp ／ https://docs.snowflake.com/release-notes/2025/other/2025-11-04-cortex-agents-mcp ／ https://docs.snowflake.com/en/user-guide/programmatic-access-tokens ／ https://github.com/Snowflake-Labs/mcp ／ https://learn.microsoft.com/azure/foundry/agents/how-to/mcp-authentication ／ https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol ／ https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive ／ https://github.com/microsoft/agent-framework/blob/main/python/samples/02-agents/mcp/mcp_api_key_auth.py |
| 確認日 | 2026-12-20 |
| 設計への影響 | ①MCP ツールは `SYSTEM_EXECUTE_SQL`（read_only: true）を主、Cortex Analyst は任意拡張。②認証は PAT＋サービスユーザー（TYPE=SERVICE、ROLE_RESTRICTION 付き）＋ネットワークポリシー（AZURELINKID ルール）。PAT は Key Vault 格納。③R-F03 の OSS 代替（Container Apps）は前提が崩れるため見直し要。④hosted agent からは MAF の MCP クライアントで直接呼ぶ（Foundry の MCP ツール／プロジェクト接続は使わない構成が単純） |
| 【要確認】の有無 | あり（privatelink URL での MCP エンドポイント動作、トライアルで MCP サーバーが「AI 機能」扱いで無効化されるか） |

### 1.2 補足：提供状況とツール種別

| 項目 | 内容 | 出典 |
|---|---|---|
| 提供状況 | プレビュー 2025-10-02 → GA 2025-11-04。2026 年に Native Apps 対応 GA（2026-08-07）、長時間ツール呼び出しのバックグラウンド化等の機能追加 | リリースノート |
| 作成構文 | `CREATE [OR REPLACE] MCP SERVER [IF NOT EXISTS] <name> FROM SPECIFICATION $$ <yaml> $$;` | cortex-agents-mcp |
| ツール種別 | `CORTEX_AGENT_RUN`、`CODING_AGENT`、`CORTEX_SEARCH_SERVICE_QUERY`、`CORTEX_ANALYST_MESSAGE`（semantic view のみ）、`SYSTEM_EXECUTE_SQL`、`GENERIC`（UDF／ストアドプロシージャ） | 同上 |
| SQL ツール設定例 | `type: "SYSTEM_EXECUTE_SQL"`、`config: { read_only: true, query_timeout: 600, warehouse: "<warehouse_name>" }` | 同上 |
| エンドポイント | `https://<account_url>/api/v2/databases/{database}/schemas/{schema}/mcp-servers/{name}`。ホスト名のアンダースコアはハイフンに置換推奨 | 同上 |
| プロトコル | MCP 2025-11-25、tools 機能のみ（resources／prompts／sampling 非対応）。1 サーバー最大 50 ツール、`tools/call` 15 分タイムアウト、SQL／GENERIC 応答は 250 KB で切り詰め | 同上 |
| 必要権限 | MCP サーバーへの USAGE（接続・tools/list・tools/call）、semantic view への SELECT（Analyst）、Search サービスへの USAGE 等。SQL ツールは実行ロールのオブジェクト権限に従う【推測】 | 同上 |
| 動的クライアント登録 | 非対応 | 同上 |

### 1.3 補足：認証方式とネットワークポリシー

| 方式 | MCP での可否 | 留意点 |
|---|---|---|
| Snowflake OAuth | 可（既定・推奨） | 人がサインインするクライアント向け。Private Link 併用時は `USE_PRIVATELINK_FOR_AUTHORIZATION_ENDPOINT = TRUE` の設定項目あり |
| External OAuth（Entra ID 等） | 可 | `OAUTH_AUTHORIZATION_SERVER` で IdP を紐づけ。Entra ID 連携は学習価値高いが構成重い |
| PAT | 可 | カスタム HTTP ヘッダーを送れるクライアント向け。`Authorization: Bearer <token_secret>` を毎リクエスト送信。最小権限ロールに制限推奨 |
| キーペア（JWT） | MCP ページに記載なし【要確認】 | 本構成では採用しない |

PAT とネットワークポリシーの関係（programmatic-access-tokens）：

| ユーザー種別 | PAT 生成 | PAT で認証 |
|---|---|---|
| SERVICE／LEGACY_SERVICE | ネットワークポリシー適用が必須 | 必須 |
| PERSON | ポリシーなしで生成可 | ポリシー適用が必須 |
| SERVICE_AGENT | ポリシー不要 | 不要 |

- 認証ポリシーの `PAT_POLICY` の `NETWORK_POLICY_EVALUATION`（`ENFORCED_REQUIRED` 既定／`ENFORCED_NOT_REQUIRED`／`NOT_ENFORCED`）で変更可
- 有効期限：既定 15 日、最大 365 日（`MAX_EXPIRY_IN_DAYS`）。サービスユーザーは `ROLE_RESTRICTION` 必須
- MCP ページの注意：ネットワークポリシーで遮断されたトークン要求は `invalid_client` を返し、認証情報誤りと区別不能
- 設計含意：サービスユーザーに「AZURELINKID ルールのみ許可」のネットワークポリシーを付与すれば、PAT 要件と R-N01 の閉域要件を同時に満たす【推測】

### 1.4 補足：Private Link 経由での利用可否

| 観点 | 事実 | 評価 |
|---|---|---|
| 公式記述 | 「Private Link 利用アカウントで SaaS MCP クライアント（Claude.ai、ChatGPT 等）から接続する場合は、PrivateLink URL ではなく公開 MCP サーバー URL を使う」 | SaaS クライアントがアカウントの PE に到達できないための注意。VNet 内クライアントでの privatelink URL 利用を禁じる記述はなし |
| 本構成 | hosted agent（VNet 注入）上の MAF コードが MCP クライアント | `<account>.privatelink.snowflakecomputing.com` 等の privatelink URL に `/api/v2/.../mcp-servers/...` を付けて到達する想定【推測・要確認】 |
| 検証方法 | 踏み台 VM から privatelink URL へ PAT 付き `tools/list` を curl | 構築手順（B-／T-）に検証ステップとして組み込む |

### 1.5 補足：Foundry／MAF からの接続方法

| 方式 | 内容 | 本構成での評価 |
|---|---|---|
| A. MAF の MCP クライアント（推奨） | `agent_framework.MCPStreamableHTTPTool(url=..., header_provider=lambda _: {"Authorization": f"Bearer {pat}"})`（`static_headers` も可）。PAT は Key Vault からマネージド ID で取得 | hosted agent の「エージェント自身の外向き通信」は委任サブネット経由（agents-networking-deep-dive）。UDR→Firewall→Snowflake PE の経路に乗る。R-N02 と整合 |
| B. Foundry の MCP ツール＋プロジェクト接続 | 接続 `category: RemoteTool`、`authType: CustomKeys`、`keys: { "Authorization": "Bearer <token>" }`。ポータルでは「Custom keys」 | Foundry のツール呼び出しは単一テナントのデータプロキシ経由。プライベート MCP は「専用 MCP サブネット＋内部 ingress の Container Apps」を前提とした記述が中心で、外部 SaaS の PE 宛ての可否は【要確認】。接続資格情報はキャッシュ（既定 120 秒） |
| C. hosted agent の secret 参照ヘッダー注入（プレビュー） | egress ポリシーの `secretRef` でヘッダー注入 | プレビュー。学習目的の任意拡張 |

- 注意：hosted agent に egress ポリシー（RAI ポリシー）を付けると外向きは TCP 80/443 のみ。Snowflake は HTTPS 443 のため影響なし
- 参考：Firewall 許可リスト表に「新しい Hosted Agent セッションは Microsoft 管理の egress を使用」との記述（Agent 365 テレメトリ用途の文脈）。エージェントコード自身の通信経路との関係は【要確認】（V-12 担当と突合）

### 1.6 補足：Cortex（トライアル・Japan East）

| 項目 | 事実 | 出典 |
|---|---|---|
| トライアルの AI 機能 | 「セルフサービストライアルでは AI 機能が既定で無効。クレジットカード登録で有効化（有償化・トライアル終了にはならない）」 | admin-trial-account |
| MCP サーバー自体が「AI 機能」扱いか | 記載なし【要確認】。`SYSTEM_EXECUTE_SQL` のみなら LLM 不要だが、MCP 機能自体がゲートされる可能性あり | — |
| Cortex Analyst の Japan East | ネイティブ提供 9 リージョンに Azure Japan East なし。クロスリージョン推論で利用可。性能面は AWS US 推奨 | cortex-analyst |
| AI 関数の Japan East | ネイティブ表に Azure Japan East 列なし。拡張リージョン表で AI_EMBED、AI_EXTRACT のみ記載 | aisql-regional-availability |
| クロスリージョン推論 | パラメータ `CORTEX_ENABLED_CROSS_REGION`。2026-03-09 以降に作成された商用組織は既定 `ANY_REGION`。データは保存されず推論時のみ転送、egress 課金なし。Azure 向け地域値は `AZURE_US`／`AZURE_EU` のみ（JP なし） | cross-region-inference |
| Cortex Analyst 単価 | 67 Platform Credits／1,000 メッセージ（Cortex Analyst API 利用時）。SQL 実行分のウェアハウス費用は別 | Service Consumption Table（2026-12-18 発効） |

- 設計含意：Cortex を使うなら Japan East では実質クロスリージョン推論必須（トライアル新規組織は既定 `ANY_REGION`【推測】）。データ所在要件がない学習環境のため許容可能だが、要件定義で明記
- 推奨：MCP は `SYSTEM_EXECUTE_SQL` を主ツールとし、要約は Foundry 側モデルで実施（R-F02 ③）。Cortex Analyst は拡張オプション

### 1.7 補足：OSS 版 Snowflake MCP サーバー（Snowflake-Labs/mcp）

| 項目 | 内容 |
|---|---|
| 状態 | **アーカイブ済み（archived: true）**、README 冒頭に「DEPRECATED・保守終了。公式 Snowflake MCP Server へ移行」 |
| 最終リリース | v.1.4.2（2026-05-15） |
| ライセンス | Apache-2.0 |
| 評価 | R-F03 の代替案（Container Apps で OSS 版を稼働）としては不適。代替が必要な場合は「自作の薄い MCP サーバー（Python `mcp` SDK＋snowflake-connector-python）を Container Apps で稼働」へ置換【推測】 |

---

## 2. V-07：Snowflake トライアルと Azure Private Link

### 2.1 結論表

| 項目 | 内容 |
|---|---|
| ID | V-07 |
| 調査項目 | トライアルでの Business Critical・Azure Japan East 選択可否、期間とクレジット、Private Link のセルフ構成可否、DNS、パブリック遮断、単価、Resource Monitor |
| 結論 | トライアルは 30 日または無償残高消化の早い方（残高 400 USD は二次情報）。サインアップ時にクラウド・リージョン・エディションを選択（後から変更不可）。Azure Japan East（`japaneast`）は提供リージョン。Business Critical がトライアルで選べるかは公式文書に明記なし【要確認】。Azure Private Link は Business Critical 以上で `SYSTEM$GET_PRIVATELINK_CONFIG` → PE 作成 → `SYSTEM$AUTHORIZE_PRIVATELINK` のセルフサービス手順。トライアルの制限一覧に「インバウンド Private Link 不可」の記載はなし（不可は「Outbound private connectivity」）。単価は Azure Japan East・Business Critical・オンデマンドで 5.70 USD／クレジット、ストレージ 25 USD／TB・月。X-Small は 1 クレジット／時。Resource Monitor は ACCOUNTADMIN で作成可（ウェアハウスのみ対象） |
| 根拠 URL | https://docs.snowflake.com/en/user-guide/admin-trial-account ／ https://docs.snowflake.com/en/user-guide/intro-regions ／ https://docs.snowflake.com/en/user-guide/privatelink-azure ／ https://docs.snowflake.com/en/sql-reference/functions/system_get_privatelink_config ／ https://docs.snowflake.com/en/sql-reference/sql/create-network-rule ／ https://docs.snowflake.com/en/user-guide/security-disable-public-access-privatelink ／ https://docs.snowflake.com/en/user-guide/private-internal-stages-azure ／ https://docs.snowflake.com/en/user-guide/resource-monitors ／ https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf |
| 確認日 | 2026-12-20 |
| 設計への影響 | ①Business Critical 不可・Private Link 不可の場合の分岐（§4）を設計に組み込む。②DNS は Private DNS ゾーン `privatelink.snowflakecomputing.com` を全 VNet にリンク（D-10 と整合）。③パブリック遮断はネットワークポリシー（AZURELINKID）を主、`SYSTEM$ENFORCE_PRIVATELINK_ACCESS_ONLY` は戻し操作の制約を踏まえ任意。④コスト試算は P- パラメータ化（5.70 USD／クレジット、155 円／USD） |
| 【要確認】の有無 | あり（トライアルでの Business Critical 選択可否、トライアルでの PE 承認可否、トライアル無償残高の公式額、トライアルのサポートケース起票可否） |

### 2.2 補足：トライアル条件

| 項目 | 事実 | 区分 |
|---|---|---|
| 期間 | 30 日（サインアップ日起点）または無償残高消化の早い方 | 公式 |
| 無償残高 | 400 USD（検索結果・サインアップ訴求文） | 二次情報【要確認】（公式文書は額を明記せず、Snowsight のタイルで確認） |
| 選択項目 | クラウド・リージョン・エディションをサインアップ時に選択 | 公式 |
| Business Critical 選択可否 | 公式文書に明記なし。サインアップフォームは JS 描画で取得不可 | 【要確認】（従来のフォームでは Standard／Enterprise／Business Critical を選択可能だった記憶あり【推測】） |
| Azure Japan East | Cloud Region ID `japaneast`、ISMAP 対応 | 公式 |
| トライアル非対応機能 | External network access、Hybrid tables、Outbound private connectivity、Openflow、Duo MFA | 公式 |
| AI 機能 | 既定無効、クレジットカード登録で有効化 | 公式 |
| 終了時 | アカウント停止（ログイン可・ウェアハウス実行不可）。未使用残高は失効 | 公式 |
| サポートケース | 公式文書はトライアル解約を「サポートへの連絡」で行うとのみ記載。起票手順はコミュニティアカウント連携が必要との個人ブログあり | 【要確認】 |
| Serverless／AI 消費 | 無償残高から消費 | 公式 |

### 2.3 補足：Azure Private Link 手順（セルフサービス）

| 手順 | 実施者 | 内容 |
|---|---|---|
| 1 | Snowflake（ACCOUNTADMIN） | `SELECT SYSTEM$GET_PRIVATELINK_CONFIG();` で `privatelink-pls-id`（Private Link Service エイリアス）とホスト名群を取得 |
| 2 | Azure | spoke-snowflake の `snet-pe-snowflake` に PE を作成（「リソース ID またはエイリアスで接続」→ `privatelink-pls-id`） |
| 3 | Azure | `az network private-endpoint show` で PE のリソース ID、`az account get-access-token` でアクセストークン取得（サブスクリプションの Read 権限が必要） |
| 4 | Snowflake | `SELECT SYSTEM$AUTHORIZE_PRIVATELINK('<pe_resource_id>', '<access_token>');` |
| 5 | Azure | Private DNS ゾーンに A レコード登録、全 VNet にリンク |
| 6 | Snowflake | `SYSTEM$GET_PRIVATELINK_AUTHORIZED_ENDPOINTS()` で LinkID 確認 → ネットワークルール作成 |

- 例外：エイリアス関連のエラー時は「サポートに連絡してリソース ID を受け取る」と公式記載。トライアルでのサポート可否と合わせ【要確認】
- Azure Storage リソースプロバイダーへのサブスクリプション登録が前提

### 2.4 補足：Private DNS とレコード

ゾーン：`privatelink.snowflakecomputing.com`（公式例で使用）。登録対象は `SYSTEM$GET_PRIVATELINK_CONFIG` の戻り値：

| キー | 用途 | 本構成での要否 |
|---|---|---|
| `privatelink-account-url` | アカウント URL（`<account_locator>.<region>.privatelink...` 形式【推測】） | 必須 |
| `regionless-privatelink-account-url` | 組織-アカウント形式の推奨 URL（CNAME 先） | 必須 |
| `privatelink_ocsp-url` | OCSP（キー名はアンダースコアとハイフン混在） | 必須 |
| `regionless-privatelink-ocsp-url` | `ocsp.<org>-<account>.privatelink...` 形式の OCSP | 必須 |
| `snowsight-privatelink-url`／`regionless-snowsight-privatelink-url` | Snowsight・Marketplace の閉域アクセス | 踏み台から Snowsight を使う場合必須 |
| `privatelink-internal-stage` | 内部ステージ（`ENABLE_INTERNAL_STAGES_PRIVATELINK=TRUE` 時のみ返却） | 任意（後述） |
| `privatelink-dashed-urls-for-duo` | ホスト名にアンダースコアがある場合のハイフン版 | 該当時は両方登録 |
| `privatelink-connection-urls` 等 | Client Redirect 用 | 不要 |

内部ステージ（Azure Blob）：

| 項目 | 内容 |
|---|---|
| 前提 | Business Critical 以上、`ENABLE_INTERNAL_STAGES_PRIVATELINK = TRUE` |
| 手順 | 設定値の ResourceID（ストレージアカウント）宛てに PE（sub-resource `blob`）作成 → `SYSTEM$AUTHORIZE_STAGE_PRIVATELINK_ACCESS('<pe_resource_id>')` |
| DNS | `<storage_account_name>.privatelink.blob.core.windows.net`。既存の `privatelink.blob.core.windows.net` ゾーン（Foundry 用 Storage と共用）に追加。Microsoft は「インターネットへのフォールバック」有効化を推奨 |
| 要否 | 公式はステージへのロード／アンロード用途と記述。サンプルデータ照会のみなら不要【推測】。大きな結果セットのダウンロード経路への影響は【要確認】。MCP（REST API v2）経由の SQL 応答は API 応答本体で返る想定【推測】 |

### 2.5 補足：パブリック経路の遮断

| 方式 | 内容 | 評価 |
|---|---|---|
| ネットワークルール＋ネットワークポリシー（推奨） | `CREATE NETWORK RULE ... TYPE = AZURELINKID VALUE_LIST = ('<link_id>') MODE = INGRESS;` → これのみを `ALLOWED_NETWORK_RULE_LIST` に持つネットワークポリシーをアカウントまたはユーザーに適用 | 細粒度。PAT の前提（ネットワークポリシー）も同時に満たす。誤設定によるロックアウト防止のため、まずユーザー単位で適用し、アカウント適用は最後 |
| `SYSTEM$ENFORCE_PRIVATELINK_ACCESS_ONLY` | 全サービスエンドポイントのパブリックアクセスを無効化。戻しは `SYSTEM$DISABLE_PRIVATELINK_ACCESS_ONLY` | Business Critical 以上。内部ステージのパブリックアクセスは対象外。PE を経由しない SaaS・IdP（SCIM 等）が断たれる。学習用途では任意 |
| IPV4 ルール | PE 経由時は送信元プライベート IP で評価 | Firewall 経由時の SNAT 有無に依存するため不採用【推測】 |

- `AZURELINKID` は `INGRESS` のみ（Snowflake サービスへのアクセスのみ制御）
- ロックアウト対策：ACCOUNTADMIN 作業は踏み台 VM（privatelink 経由）から実施する手順にする【推測】

### 2.6 補足：コスト単価（Snowflake Service Consumption Table、発効 2026-12-18、USD）

| 項目 | 値 | 円換算（155 円／USD） |
|---|---|---|
| オンデマンド クレジット単価（Azure Japan East） | Standard 2.85／Enterprise 4.30／**Business Critical 5.70**／VPS 8.55 | BC：883.5 円／クレジット |
| オンデマンド ストレージ（Azure Japan East） | 25.00 USD／TB・月 | 3,875 円／TB・月 |
| X-Small 標準ウェアハウス | 1 クレジット／時（起動・再開時は最低 1 分、その後秒課金） | BC：883.5 円／時 |
| Cloud Services | ウェアハウス消費の日次 10% 以内は無課金 | — |
| Cortex Analyst | 67 クレジット／1,000 メッセージ | — |

- 試算例【推測】：月 30 時間学習のうちウェアハウス稼働 3 時間（自動サスペンド 60 秒）→ 3 クレジット ≈ 17.1 USD ≈ 2,650 円。サンプルデータ（共有 DB）はストレージ課金対象外【推測】
- Private Link のインバウンド自体の Snowflake 側課金は Consumption Table に記載なし（表 4(e) は Outbound Privatelink）。Azure 側 PE 料金は V-13 で算定
- トライアル期間中は無償残高から消費、終了後は上記単価（試算は両方併記）

### 2.7 補足：Resource Monitor

| 項目 | 内容 |
|---|---|
| 作成 | ACCOUNTADMIN のみ（MONITOR／MODIFY は付与可） |
| エディション | 基本機能に制約記載なし（レプリケーションのみ BC 以上） |
| 対象 | **ウェアハウスのみ**。サーバーレス・AI 機能はバジェット（Budgets）で管理 |
| アクション | Notify／Notify & Suspend／Notify & Suspend Immediately（Suspend 1、Suspend Immediate 1、Notify 最大 5） |
| クォータ | 任意の数値を指定可 |
| トライアル | 記載なし（作成可能と【推測】） |
| 設計含意 | R-N06 の Resource Monitor に加え、Cortex を使う場合は Snowflake Budgets も併用 |

---

## 3. CLAUDE.md の叩き台を覆す・修正すべき点

| 対象 | 叩き台 | 調査結果 | 修正案 |
|---|---|---|---|
| R-F03 | 管理 MCP が Private Link で使えない場合は OSS 版 MCP を Container Apps で稼働 | OSS 版（Snowflake-Labs/mcp）は deprecated・アーカイブ済み | 代替を「自作の薄い MCP サーバー（Python MCP SDK＋Snowflake Connector、PAT／キーペア認証）を Container Apps（snet-mcp）で稼働」または「MAF のツール関数から Snowflake SQL API／Connector を直接呼ぶ（MCP なし）」に変更。ADR 化 |
| R-F02 ② | Snowflake MCP でデータ照会 | ツール種別に `SYSTEM_EXECUTE_SQL` あり、Cortex 不要で TPCH_SF1 照会可能 | MCP サーバー仕様を `SYSTEM_EXECUTE_SQL`（read_only）に固定。Cortex Analyst（semantic view）は拡張ポイント |
| D-05 | トライアル・Business Critical・Japan East・Private Link | Japan East は提供リージョン。BC のトライアル選択可否・トライアルでの PE 承認可否は公式未記載 | D-05 を維持しつつ【要確認】とし、§4 の分岐を ADR に記録 |
| R-N01（Snowflake） | ネットワークポリシーでパブリック遮断 | AZURELINKID の INGRESS ルールで実現可。PAT の前提とも整合 | 「AZURELINKID ルールのみ許可するネットワークポリシーをサービスユーザー→アカウントの順に適用」と具体化 |
| R-N06 | Snowflake Resource Monitor | ウェアハウスのみ対象 | Cortex 利用時は Budgets を併記 |
| 認証（R-N07 関連） | 記載なし | MCP の認証は OAuth／PAT。hosted agent からは PAT＋Key Vault が最小 | サービスユーザー（TYPE=SERVICE）＋PAT（ROLE_RESTRICTION、有効期限パラメータ化）。PAT を Key Vault に格納しマネージド ID で取得 |
| Cortex 前提 | 記載なし | トライアルは AI 機能既定無効（カード登録で有効化）。Japan East はクロスリージョン推論が実質必須 | 要件に「Cortex は必須としない」を明記。MCP 自体が AI 機能ゲートに含まれる場合はカード登録を手順化【要確認】 |
| §4.2 通信経路 | snet-agent → UDR → Firewall → Snowflake PE | hosted agent のエージェント自身の外向き通信は委任サブネット経由（公式） | 維持。ただし Foundry 組み込み MCP ツール（データプロキシ経由）を使う場合の経路は別途確認（V-12） |
| DNS（D-10） | Private DNS を全 VNet にリンク | `privatelink.snowflakecomputing.com` に account／regionless／OCSP／Snowsight の各レコード | ゾーン一覧に追加。内部ステージを使う場合は `privatelink.blob.core.windows.net` にレコード追加 |

---

## 4. トライアルで Private Link を構成できない場合の代替案

| 案 | 内容 | 長所 | 短所・リスク | 推奨度 |
|---|---|---|---|---|
| A. トライアル内で検証（第一案） | BC・Japan East でサインアップ → 初日に `SYSTEM$GET_PRIVATELINK_CONFIG`／`SYSTEM$AUTHORIZE_PRIVATELINK` を試行 | 無償。要件どおり | 失敗時は 30 日の時間を浪費。トライアル期限内に Azure 側構築を終える必要 | ◎（まず実施） |
| B. 有償化（オンデマンド）後に Private Link | トライアル終了・または早期にカード登録して有償アカウントへ移行 | サポートケース起票が可能になる【推測】。期限の制約が消える | 5.70 USD／クレジット課金。R-N04 予算内に収まる見込み（§2.6 試算）【推測】 | ○ |
| C. MCP 先行・Private Link 後追い | Private Link を【要確認】とし、MCP はパブリック URL＋ネットワークポリシー（Azure Firewall のパブリック IP のみ許可、IPV4 ルール）で先行。Foundry → Firewall（SNAT）→ Snowflake 公開エンドポイント | トライアル中に E2E 体験可能。経路は Firewall 経由のまま（R-N02 維持） | R-N01（Snowflake の閉域）を一時的に満たさない。ADR で例外として明記 | ○（A 失敗時の暫定） |
| D. 別リージョン・別エディション | BC 不可なら Enterprise で開始し Private Link 断念 | 単価低い（4.30 USD） | Private Link 不可（BC 必須）。要件逸脱 | △ |

- 判断フロー：A の手順 1（PE 承認）で失敗 → C で MCP 体験を継続 → 学習継続を決めた時点で B に移行し Private Link を再構成
- 共通の前提：Azure 側の `snet-pe-snowflake`、Private DNS ゾーン、Firewall ルールは案 A／B 用に常設層で用意しておけば、案 C からの切替は Snowflake 側設定と DNS レコード追加のみ【推測】

---

## 5. 【要確認】一覧

| # | 事項 | 確認方法 |
|---|---|---|
| 1 | トライアルで Business Critical を選択可能か | サインアップフォームで実確認 |
| 2 | トライアルで `SYSTEM$AUTHORIZE_PRIVATELINK` が成功するか | 実機試行（案 A） |
| 3 | トライアル無償残高の公式額（400 USD） | Snowsight の残高タイル |
| 4 | トライアルでサポートケースを起票できるか | Snowflake Community／サポートポータル |
| 5 | privatelink URL で MCP エンドポイント（`/api/v2/.../mcp-servers/...`）が応答するか | 踏み台 VM から curl で `tools/list` |
| 6 | MCP サーバーがトライアルの「AI 機能既定無効」の対象か | トライアルで `CREATE MCP SERVER` を試行 |
| 7 | Foundry 組み込み MCP ツール（データプロキシ経由）で外部 SaaS の PE に到達できるか | V-12 担当と突合、実機検証 |
| 8 | 内部ステージ PE なしで大きな結果セット取得に支障がないか | MCP 応答（250 KB 上限）の範囲では影響小【推測】 |

## 6. セルフチェック

| 観点 | 結果 |
|---|---|
| 一次情報で確認 | MCP（GA・ツール・認証・URL）、PAT、Private Link 手順、DNS キー、ネットワークルール、Resource Monitor、単価は一次情報で確認済み |
| 二次情報依存 | トライアル無償残高 400 USD、トライアルのサポート起票方法 |
| 未確認 | Business Critical のトライアル選択可否、privatelink URL での MCP 動作、MCP が AI 機能ゲート対象か |
| 推測の明記 | 【推測】を付記済み |
