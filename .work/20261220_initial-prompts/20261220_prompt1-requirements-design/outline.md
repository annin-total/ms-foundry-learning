# Step 2 提示資料：目次案・ID 一覧・変更案・確認事項

- 作成日：2026-12-20
- 根拠の詳細：`summary.md`（矛盾解消・層構成比較・コスト）、`research/A〜E`
- 凡例：【新規】＝追加、【変更】＝叩き台から変更、【維持】＝変更なし、【推測】【要確認】は summary.md と同義

---

## 1. 目次案

### 1.1 要件定義書（docs/01_requirements.md）

| 節 | 主要内容 |
|---|---|
| 1 文書情報 | 版、作成日、改訂履歴 |
| 2 背景・目的・学習ゴール | 学習テーマ一覧（閉域 Foundry、hosted agent／MAF、PE・Private DNS、Firewall 強制トンネル、Snowflake Private Link＋MCP、M365 公開、IaC と日次運用、コスト管理） |
| 3 スコープ | 対象／対象外（環境分離・HA・DR・CMK・オンプレ）／将来拡張（閉域 Web UI） |
| 4 前提条件・制約 | 個人テナント、Business Basic 新規契約、Snowflake トライアル 30 日（BC・Japan East）、Japan East（推論は Global 処理）、予算、為替（Azure は API の JPY、USD は 155 円） |
| 5 利用シナリオ | ユースケース、質問例 3 件（TPC-H：地域別売上上位、出荷遅延の多いサプライヤー、顧客セグメント別の注文件数など） |
| 6 機能要件（R-F） | §2.1 の一覧 |
| 7 非機能要件（R-N） | 閉域性、ネットワーク、起動・停止時間、コスト、監視、ID、リージョン、可用性（不要）、性能目安、ログ保持、セキュリティ、データ所在 |
| 8 コスト要件と見積もり | 常設／日次 × Azure／Snowflake（トライアル中・終了後）／M365 の表と計算式、目標との差分、削減案 |
| 9 リスク・課題・未決事項 | 【要確認】一覧（summary §4）、トライアル Private Link 不可時の分岐 |
| 10 受け入れ基準（AC-） | §2.3 の一覧 |
| 11 用語集 | hosted agent、capability host、PE、SPL、UDR、PAT、AZURELINKID ほか |

### 1.2 設計書（docs/02_design.md）

| 節 | 主要内容 |
|---|---|
| 1 文書情報 | 版、改訂履歴 |
| 2 全体アーキテクチャ | 論理構成図、ネットワーク構成図、シーケンス図（Copilot → Foundry Activity ルート → hosted agent → AI Search／Snowflake MCP → 回答）を Mermaid で |
| 3 リソース一覧 | 名前（`fdylab`／`jpe`）、種別、SKU、層（常設／日次）、用途、R- |
| 4 ネットワーク設計 | アドレス表（10.x、予備 172.16.x）、サブネット、NSG、UDR（snet-agent `0.0.0.0/0`→FW）、Firewall Basic ルール（HTTPS アプリルール＋Snowflake PE 宛てネットワークルール）、PE、Private DNS 8 ゾーンとリンク、名前解決、M365 受け口（Foundry 管理 Activity ルート） |
| 5 ID・アクセス設計 | Entra ユーザー、MI、RBAC 表（Foundry User、Search／Storage／Cosmos／KV のデータプレーンロール、パージ権限）、Snowflake サービスユーザー＋PAT＋ネットワークポリシー、KV シークレット名一覧 |
| 6 Foundry 設計 | アカウント（ネットワーク注入、Agent 365 ログ無効）、プロジェクト、capability host（非プレビュー API）、モデル（gpt-5.4-mini／text-embedding-3-small、退役日）、接続一覧、hosted agent（コードデプロイ、CPU／メモリ、アイドルタイムアウト） |
| 7 データ設計 | Cosmos（`enterprise_memory`、コンテナー一覧）、Blob コンテナー、AI Search インデックス（フィールド・1,536 次元ベクトル・`ja` アナライザー）、インデクサー（SPL＋private 実行環境）、Snowflake オブジェクト（DB／スキーマ／WH／ロール／MCP サーバー `SYSTEM_EXECUTE_SQL` read_only） |
| 8 ワークフロー設計 | MAF の Executor・Edge 図、各ステップの入出力・プロンプト方針・エラー処理・タイムアウト（hosted 5 分、MCP 15 分）、ツール定義、応答形式（出典をテキスト明記）、M365 制約への対処 |
| 9 M365 連携設計 | REST 公開（`enable_m365_public_endpoint`、`publishScope: Shared`、`BotServiceRbac`、Responses 変換方式）、権限、データの流れと注意点、踏み台からの実行 |
| 10 監視・ログ設計 | App Insights／LA、トレース、診断設定対象（Firewall、Foundry、Search、KV）、保持期間、KQL 例 |
| 11 コスト設計 | 予算アラート（5,000／10,000 円）、Resource Monitor、課金リソースと止め方の対応表 |
| 12 起動・停止・再構築 | 層構造（案 2）、実行順序、所要時間目安、依存関係、ソフトデリート・パージ、データ保持、全削除手順 |
| 13 セキュリティ設計 | 脅威と対策（限定公開 Activity ルート、ACR 不使用、Firewall、最小権限、PAT 期限、踏み台サブネットの外向き） |
| 14 将来の拡張ポイント | 閉域 Web UI、環境分離、他データソース、Cortex Analyst |
| 15 設計判断一覧・トレーサビリティ | D-／ADR リンク、R- → D- → 節のマトリクス |

---

## 2. ID 一覧

### 2.1 機能要件（R-F）

| ID | 要件 | 区分 |
|---|---|---|
| R-F01 | M365 Copilot Chat（無料版）からエージェントを呼び出し回答を取得 | 【維持】 |
| R-F02 | MAF の 3 ステップ（① AI Search で用語集検索 → ② Snowflake MCP で照会 → ③ 要約回答） | 【維持】（① のクエリ埋め込みはアプリ側で計算） |
| R-F03 | Snowflake 管理 MCP（`SYSTEM_EXECUTE_SQL`、read_only）を第一候補。Private Link 経由で使えない場合は自作の薄い MCP サーバーを Container Apps（spoke-snowflake）で稼働 | 【変更】OSS 版はアーカイブ済み |
| R-F04 | データ：TPCH_SF1 と Blob の用語集・データ定義（Markdown 主体、PDF は任意）を AI Search でインデックス化 | 【変更】Markdown 主体を明記 |
| R-F05 | 回答本文に参照元（用語集文書名、Snowflake テーブル名）をテキストで含める | 【新規】M365 は引用非対応（C） |

### 2.2 非機能要件（R-N）

| ID | 要件 | 区分 |
|---|---|---|
| R-N01 | 閉域：Foundry・Cosmos・Storage・AI Search・Key Vault はパブリック無効＋PE＋Private DNS。Snowflake は Private Link＋AZURELINKID ルールのみ許可するネットワークポリシー（サービスユーザー→アカウントの順に適用） | 【変更】具体化 |
| R-N02 | ハブ＆スポーク。snet-agent の外向きは UDR `0.0.0.0/0` で Firewall へ強制トンネル | 【変更】強制トンネル化 |
| R-N03 | 停止・削除が容易、再構築はスクリプト 1 本。目標：日次起動 30 分以内、日次停止 15 分以内 | 【変更】時間目標を追加 |
| R-N04 | コスト：月 5,000〜10,000 円目標、月 30 時間（8 日 × 3.75h、パラメータ） | 【変更】日数仮定を追加 |
| R-N05 | 監視：Application Insights＋Log Analytics | 【維持】 |
| R-N06 | 予算アラート（5,000／10,000 円）、Snowflake Resource Monitor（Cortex 利用時は Budgets 併用） | 【変更】Budgets 追記 |
| R-N07 | Entra ID、MI 優先、シークレットは Key Vault | 【維持】 |
| R-N08 | Japan East（モデル推論は GlobalStandard のため処理地は国外になり得る） | 【変更】注記追加 |
| R-N09 | 可用性：要求なし（SLA・冗長化・バックアップ・DR 対象外。再現性は IaC・SQL で担保） | 【新規】 |
| R-N10 | 性能目安：1 質問の応答 60 秒以内を目安、hosted agent の 5 分タイムアウト未満を上限 | 【新規】【推測】目安値 |
| R-N11 | ログ保持：Log Analytics 30 日（無料保持範囲）、取り込み 5GB/月以内 | 【新規】 |
| R-N12 | セキュリティ：最小権限 RBAC、秘密情報の実値を文書・コードに含めない、PAT 有効期限をパラメータ化、TLS 検証を無効化しない | 【新規】 |
| R-N13 | 操作経路：閉域リソースのデータプレーン操作（デプロイ・M365 公開・Snowflake 管理）は踏み台 VM から実施 | 【新規】 |

### 2.3 受け入れ基準（AC-）【新規】

| ID | 基準 | 対応 R- |
|---|---|---|
| AC-01 | Copilot Chat で質問例 3 件に回答が返る | R-F01, R-F02 |
| AC-02 | 回答に用語集文書名・テーブル名が含まれる | R-F05 |
| AC-03 | 対象 PaaS のパブリックアクセスが無効で、踏み台以外から到達不可 | R-N01 |
| AC-04 | Snowflake へのパブリック経路からの PAT 認証が拒否される | R-N01 |
| AC-05 | エージェント→Snowflake 通信が Firewall ログに記録される | R-N02 |
| AC-06 | start／stop スクリプトが目標時間内に完了 | R-N03 |
| AC-07 | stop 後に時間課金リソース（Firewall、PIP、AI Search、日次 PE）が残存しない | R-N03, R-N04 |
| AC-08 | 予算アラート 2 件と Resource Monitor が設定済み | R-N06 |
| AC-09 | App Insights にワークフローのトレースが記録される | R-N05 |
| AC-10 | Snowflake PAT が Key Vault のみに存在し、MI で取得される | R-N07, R-N12 |
| AC-11 | 全削除→再構築がスクリプトで成功（パージ含む） | R-N03 |

### 2.4 設計判断（D-）と ADR ファイル名案

| ID | 判断 | 区分 | ADR ファイル名案 |
|---|---|---|---|
| D-01 | 個人 M365 テナント（Business Basic 新規 1 ライセンス）＋同一 Entra の従量課金サブスクリプション | 【維持】 | ADR-001-tenant-and-subscription.md |
| D-02 | Standard 構成＋BYO VNet。Cosmos（サーバーレス）・Storage・AI Search（Basic）・Key Vault | 【維持】 | ADR-002-standard-agent-private-network.md |
| D-03 | hosted agent（MAF ワークフロー）。Workflow Agents は不使用。ネットワーク注入は作成時 | 【維持】 | ADR-003-hosted-agent-maf.md |
| D-04 | ACR を作らずソースコードデプロイ（zip、`python_3_13`、`bundled`） | 【変更】 | ADR-004-code-deploy-without-acr.md |
| D-05 | Snowflake トライアル・BC・Azure Japan East・Private Link（トライアル可否【要確認】と分岐） | 【維持】 | ADR-005-snowflake-trial-privatelink.md |
| D-06 | M365 直接公開（REST、`publishScope: Shared`、`BotServiceRbac`、Responses 変換方式、Bot Service なし） | 【変更】具体化 | ADR-006-m365-direct-publish.md |
| D-07 | Bastion Developer＋hub の踏み台 VM（Linux）。snet-jumpbox の外向き方式 | 【変更】補強 | ADR-007-bastion-developer-jumpbox.md |
| D-08 | IaC は Bicep＋Azure CLI、スクリプトは PowerShell・Bash | 【維持】 | ADR-008-iac-bicep-cli.md |
| D-09 | 層構成：Foundry 一式・Cosmos・Snowflake PE を常設、Firewall・AI Search・PE・踏み台起動を日次（案 2） | 【変更】 | ADR-009-resource-tiering.md |
| D-10 | Private DNS ゾーン 8 個を全 VNet にリンク（Resolver なし） | 【維持】 | ADR-010-private-dns.md |
| D-11 | ワークフロー実装は Python（MAF） | 【維持】 | ADR-011-workflow-python-maf.md |
| D-12 | IaC のベースは公式 `19-private-network-agent-tools`、capability host は非プレビュー API | 【新規】 | ADR-012-iac-base-template.md |
| D-13 | snet-agent の強制トンネル（UDR `0.0.0.0/0`→Firewall Basic）、FQDN は HTTPS アプリルール、Agent 365 ログ無効 | 【新規】 | ADR-013-egress-forced-tunneling.md |
| D-14 | Firewall＋PIP は日次で削除・再作成（deallocate 不採用）、起動時に UDR 次ホップ更新 | 【新規】 | ADR-014-firewall-daily-lifecycle.md |
| D-15 | Snowflake 接続：管理 MCP（`SYSTEM_EXECUTE_SQL` read_only）を MAF の `MCPStreamableHTTPTool` で直接呼ぶ。サービスユーザー＋PAT（KV 格納）＋AZURELINKID ネットワークポリシー | 【新規】 | ADR-015-snowflake-mcp-connection.md |
| D-16 | Snowflake 代替経路（Private Link 不可時・MCP が privatelink 非対応時） | 【新規】 | ADR-016-snowflake-fallback.md |
| D-17 | モデル：gpt-5.4-mini（GlobalStandard）＋text-embedding-3-small。名前・版はパラメータ化 | 【新規】 | ADR-017-model-selection.md |
| D-18 | AI Search：Basic、SPL（blob／foundry_account）、private 実行環境、クエリ埋め込みはアプリ側、caphost と共用 | 【新規】 | ADR-018-ai-search-private-indexing.md |
| D-19 | アドレス設計：10.x を採用、エラー時の予備案 172.16.x | 【新規】 | ADR-019-address-plan.md |

---

## 3. 叩き台からの変更案

| # | 対象 | 変更前 | 変更後 | 理由 | 根拠 |
|---|---|---|---|---|---|
| 1 | §5／D-09 | Foundry 一式・Cosmos・AI Search・Firewall・PE を日次 | Foundry 一式・Cosmos・Snowflake PE を常設。Firewall＋PIP・AI Search・PE を日次 | 起動 60〜80 分→15〜30 分、パージ不要、M365 再公開不要、月 約 840 円安 | A, C, E, summary §2 |
| 2 | D-04／§5 | ACR Basic（常設） | ACR を作らずコードデプロイ | PE は Premium 限定、Basic はパブリック到達。0 円化 | A V-01, E |
| 3 | §4.1 | AzureFirewallManagementSubnet（要確認） | 必須（/26）＋管理用 PIP。PIP 計 2 本を日次 | Basic は管理 NIC 常時有効 | E V-08 |
| 4 | §4.2 | 外向き最小許可（例：`*.azureml.ms`） | UDR `0.0.0.0/0`→FW。許可先は Entra・MI・MCR・App Insights・Snowflake PE。`*.azureml.ms` は利用者端末側 | 新規サブネットは既定で外向き不可、出典との整合 | A V-12, C, E |
| 5 | R-F03 | OSS 版 MCP を Container Apps | 自作の薄い MCP サーバー（暫定：パブリック URL＋ネットワークポリシー） | OSS 版はアーカイブ済み | D |
| 6 | D-06 | `enable_m365_public_endpoint`、Individual | 正式パラメータ名、`publishScope: Shared`、`BotServiceRbac`、REST を踏み台から実行 | PNA 無効はポータル公開不可 | C |
| 7 | V-11 | gpt-4.1 系は退役済みの可能性 | Deprecated（2027-04-14 退役）。gpt-5.4-mini＋text-embedding-3-small | 新規利用不可の可能性 | B |
| 8 | IaC 参照 | （未定） | 公式テンプレート 19 を改変 | 15 は VNet 内ツール非対応 | A V-02 |
| 9 | §5 Snowflake | Private Link 維持 | 維持（PE を常設層と明記） | 再作成時の再承認・DNS・ルール更新が煩雑 | D, summary §2.3 |
| 10 | 要件追加 | — | R-F05、R-N09〜R-N13、AC-01〜AC-11 | 指示書の構成（可用性・性能・ログ保持・受け入れ基準） | 指示書, C |
| 11 | D-07 | Bastion Developer＋hub 踏み台 | 維持。踏み台は hub 必須、外向き方式を明記 | Developer はピアリング先に接続不可 | E V-09, A |

---

## 4. ユーザーに判断を仰ぐ論点

| # | 論点 | 選択肢 | 推奨 |
|---|---|---|---|
| 1 | 層構成 | A. 案 2：Foundry・Cosmos 常設、Firewall・AI Search・PE を日次（起動 15〜30 分、Azure 約 7,250 円/月）<br>B. 案 1：叩き台どおり Foundry も日次（起動 60〜80 分、M365 再公開の可能性、約 8,090 円）<br>C. 案 4：AI Search も常設（約 21,930 円） | **A (Recommended)**。初日に AI Search 再作成後の capability host 継続を試験し、不可なら案 3（プロジェクト caphost のみ日次）→ 案 1 へ退避 |
| 2 | エージェントのデプロイ方式 | A. ソースコードデプロイ・ACR なし（0 円）<br>B. ACR Basic（約 795 円、パブリック到達リスク）<br>C. ACR Premium＋PE（高額【要確認】） | **A (Recommended)** |
| 3 | Snowflake の代替経路（トライアルで Private Link 不可、または privatelink URL で MCP 不応答の場合） | A. 段階対応：PL 不可→パブリック URL＋ネットワークポリシー（Firewall の PIP のみ許可）で暫定運用し、継続時に有償化して PL 再構成／MCP が PL 非対応→自作 MCP を Container Apps<br>B. 自作 MCP（Container Apps）に一本化<br>C. MCP をやめ MAF から SQL API を直接呼ぶ | **A (Recommended)**。暫定運用中は R-N01 の例外として ADR に明記 |
| 4 | コスト目標の扱い（Snowflake 終了後 約 10,800 円で上限を約 800 円超過、M365 899 円は仮置き【要確認】） | A. 軽微な削減を既定値にする（hosted agent 0.5 vCPU、踏み台 B2ats v2＋S4、Snowflake 稼働 2h 目安）→ 約 9,200 円<br>B. 既定値はそのまま、削減案を文書に記載するのみ<br>C. 学習日を 4 日 × 7.5h に集約する前提に変更 | **A (Recommended)**。各値はパラメータ化し戻せるようにする |
