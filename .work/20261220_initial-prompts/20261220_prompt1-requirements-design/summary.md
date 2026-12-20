# 統合サマリー：調査結果の矛盾解消・層構成の比較・コスト概算

- 作成日：2026-12-20（統合担当）
- 入力：`CLAUDE.md`、`tmp/prompt-1-requirements-design.md`、`research/A_foundry.md`〜`E_network_price.md`
- 凡例：【推測】＝根拠からの推論、【要確認】＝一次情報で未確定。research ファイルは A〜E の略称で参照
- 前提（ユーザー合意済み）：M365 ライセンスは新規契約、Snowflake はトライアル中／終了後を併記、1 USD＝155 円（USD 建てのみ適用）、Azure は Retail Prices API の JPY 値を直接使用、月 30 時間

---

## 1. 調査間の矛盾の解消

### 1.1 主論点：hosted agent の外向き通信の出口（A：V-12 と D：§1.5 補足）

| 項目 | 内容 |
|---|---|
| A の記述 | hosted agent 自身の外向き通信（コンテナー内コード、MAF の MCP クライアント含む）は委任サブネット（snet-agent）から直接出る。Foundry のツール呼び出しもデータプロキシ経由で委任サブネットから出る |
| D の記述 | Firewall 許可リスト表に「新しい hosted agent セッションは Microsoft 管理の egress を使用」とあり、エージェントコード自身の通信経路との関係は【要確認】 |
| 一次情報の確認（2026-12-20） | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent-365-data-collection#understand-telemetry-routing-in-a-virtual-network ：対象は **Agent 365 のアクティビティデータ（トレース）の送信経路のみ**。「Microsoft 管理ルーティング有効化後に開始した新規 hosted agent セッションのトレースは Microsoft 管理 egress を使う。既存セッションは終了まで顧客 VNet egress（`agent365.svc.cloud.microsoft` または `AzureFrontDoor.Frontend` タグの許可が必要）」。https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration も同旨。さらに Agent 365 へのデータ取り込みはテナントの Agent 365 ライセンスと管理者の利用規約同意が前提 |
| 結論 | **矛盾なし（対象が異なる）**。「Microsoft 管理 egress」は Agent 365 テレメトリに限った経路。エージェントのコード・MCP 呼び出し・ツール呼び出しは A のとおり委任サブネット発で、UDR／Firewall の制御下。§4.2 の通信経路（snet-agent → UDR → Firewall → Snowflake PE）を維持 |
| 設計への反映 | ・Firewall に `agent365.svc.cloud.microsoft` は許可しない（個人テナントは Agent 365 未契約【推測】。新規セッションは Microsoft 管理経路のため不要）<br>・Foundry アカウントに Agent 365 ログのオプトアウト（`a365LoggingEnabled=false` 相当）を設定し、不要な外向き通信を抑止（A の変更案 No.10。プロパティ名は手順書作成時に再確認【要確認】）<br>・UDR が Micro VM 発トラフィックに確実に適用されることは公式に明文なし（A：【推測】）→ 構築後に Firewall ログで実測（受け入れ基準 AC-05） |

### 1.2 その他の食い違いと解消

| # | 論点 | 食い違い | 解消・扱い |
|---|---|---|---|
| 1 | `*.azureml.ms` の位置づけ | CLAUDE.md §4.2：Firewall で許可する例／A：出典で確認できず／C：利用者端末側ネットワークの許可先 | **解消**：C の一次情報（troubleshoot-publish-copilot）を採用。Azure Firewall の許可先から削除し、利用者端末側の要件として記載 |
| 2 | ACR の閉域化 | E：2026-06-25 以降作成のプロジェクトは private ACR 対応で D-04 のリスク緩和／A：ACR の PE は Premium 限定 | **解消**：両立する事実。Basic では PE 不可。ソースコードデプロイ（zip）で ACR 自体を不要化（D-04 変更） |
| 3 | hosted agent の VNet 注入の Japan East 提供 | E：対象外・他担当確認要／A：Japan East は Agents・Private VNet とも Yes | **解消**：A を採用 |
| 4 | hosted agent の提供段階と課金 | E：「Public Preview 中も請求されるか」【要確認】／A：hosted agent は GA（Python パッケージは RC）。`configure-private-link` に旧「preview」表記残存 | **解消**：GA と扱い課金前提で試算。請求の実額は Cost Management で確認（運用手順に記載） |
| 5 | 円換算 | E：API の JPY 値は約 159 円/USD 相当【推測】で 155 円と不一致 | **扱い確定**：Azure は API の JPY 値を直接使用（ユーザー合意）、Snowflake 等 USD 建てのみ 155 円。この非対称性を要件定義書のコスト節に明記 |
| 6 | Foundry の MCP ツール（データプロキシ）で外部 SaaS の PE に届くか | A：データプロキシも委任サブネットから出る、Private MCP は Supported／D：外部 SaaS の PE 宛ては【要確認】 | **回避**：MAF の `MCPStreamableHTTPTool` でコンテナーから直接呼ぶ方式（A・D 双方の推奨）を採用し、Foundry の MCP ツールは使わない。データプロキシ経路は論点から外す |
| 7 | R-F03 の代替（OSS 版 MCP） | CLAUDE.md：OSS 版を Container Apps で稼働／D：Snowflake-Labs/mcp はアーカイブ済み | **変更**：代替を「自作の薄い MCP サーバー（Python MCP SDK＋Snowflake Connector）を Container Apps（snet-mcp）で稼働」へ。暫定手段としてパブリック URL＋ネットワークポリシー案も併記（§論点 3） |
| 8 | gpt-4.1 系の状態 | CLAUDE.md：退役済みの可能性／B：Deprecated（退役 2027-04-14、新規作成は既存顧客のみ） | **解消**：B を採用。gpt-5.4-mini（GlobalStandard、退役 2027-09-21）＋text-embedding-3-small（退役 2028-02-09） |
| 9 | Cosmos DB サーバーレスと RU 要件 | B：公式はサーバーレス対応を明記する一方「合計 3,000 RU/s 以上」「5 コンテナー×1,000 RU/s」も記載 | **【要確認】**として残す（サーバーレスのバースト上限で満たす扱いか）。構築手順に確認ステップ、失敗時はプロビジョンド（最小構成）へ切替を ADR の再検討条件に記載 |
| 10 | 踏み台サブネットの外向き通信 | A：2026-03-31 以降の API で作成する新規サブネットは既定でプライベート（外向き不可）／E：踏み台サブネットには UDR を付けない方が安全（Bastion Developer との相性が未検証） | **【要確認】**。第一案：snet-jumpbox は `defaultOutboundAccess` を明示的に有効化（UDR なし。学習環境の割り切りとしてリスク明記）。第二案：UDR `0.0.0.0/0 → Firewall`（Bastion Developer 接続可否を検証）。いずれも ADR-007 に記載 |
| 11 | 公式テンプレート | A：15 は VNet 内ツール非対応、19 を参照／Learn は 19 を旧名で参照 | **解消**：`19-private-network-agent-tools` をベースに改変（ハブ＆スポーク化、ACR 無効化）。capability settings（`2026-07-15-preview`）は使わず、テンプレートどおりの capability host フロー（非プレビュー API）を採用 |
| 12 | 10.0.0.0/8 の可否 | A：Limitations は可、トラブルシュートに「172 または 192 の範囲」エラー記載 | **【要確認】**。10.x を採用し、エラー時の代替アドレス案（172.16.0.0/16 系）を ADR に予備案として記載 |
| 13 | Firewall の停止方式 | E：deallocate は PowerShell のみ、PIP は停止中も課金、再開後に IP 変動の可能性 | **決定案**：Firewall と PIP 2 本を日次で削除・再作成（Bicep）。起動スクリプトで Firewall のプライベート IP を取得し UDR を更新。deallocate は採らない（PIP 固定費 約 1,161 円/月、Bash 版で実装不可） |
| 14 | PE の常設／日次の数 | E §3.2：常設 3 個＋日次 6 個の仮置き | **本サマリーで再設計**：常設は Snowflake PE 1 個のみ、日次は Foundry・Storage(blob)・Cosmos・AI Search・Key Vault の 5 個＋AI Search の共有プライベートリンク 2 個（§2・§3） |

---

## 2. 層構成の再設計

### 2.1 比較の前提

| 項目 | 値 | 根拠 |
|---|---|---|
| 学習パターン | 月 8 日 × 約 3.75 時間＝30 時間（P- パラメータ） | R-N04 |
| 日次の課金時間 | 学習 3.75h＋起動・停止の待ち（案ごと）。案 2 は約 0.75h/日 → 36h/月 | 【推測】 |
| capability host 作成 | 約 30〜35 分 | A（GH-15 README） |
| 削除・パージ・SAL 解放 | 最大約 20 分、同名再作成は 48 時間不可（パージで解消） | A |
| M365 再公開 | エージェント再作成でエージェント ID（Entra アプリ／`botId`）が変わり再公開・残骸整理が必要になる可能性【推測】、ストア反映に約 1 時間 | C |
| 時間課金の主要単価 | Firewall Basic 62.8425 円/h、PIP 0.7955 円/h、AI Search Basic 21.1596 円/h、PE 1.5909 円/h | E |
| 固定費がないもの【推測】 | Foundry アカウント・プロジェクト・capability host（課金はトークンと hosted agent セッション）、Cosmos DB サーバーレス（RU 消費＋ストレージのみ） | A No.1、B #5、E |

### 2.2 案の比較

| 観点 | 案 1：叩き台どおり | **案 2：Foundry・Cosmos 常設（推奨）** | 案 3：案 2 の縮退版 | 案 4：AI Search も常設（参考） |
|---|---|---|---|---|
| 日次作成削除の対象 | Foundry 一式（アカウント／プロジェクト／capability host／モデル／エージェント）、Cosmos、AI Search、Firewall＋PIP、PE、App Insights | Firewall＋PIP×2、AI Search（＋SPL×2）、PE×5、踏み台 VM（停止）。hosted agent セッションはアイドルタイムアウトで自動終了 | 案 2 ＋**プロジェクト capability host**（AI Search と同時に削除・再作成。アカウント・プロジェクト・エージェント定義は常設） | Firewall＋PIP、PE のみ |
| 常設 | ネットワーク、DNS、LA、Storage、KV、ACR | 案 1 の常設＋Foundry アカウント・プロジェクト・capability host・モデルデプロイ・エージェント・Cosmos・App Insights・Snowflake PE。ACR なし | 案 2 からプロジェクト capability host を除く | 案 2＋AI Search |
| 起動時間（目安） | 60〜80 分（caphost 30〜35 分＋モデル・エージェント・M365 再公開）【推測】 | 15〜30 分（Firewall・AI Search・PE を並列作成＋SPL 承認＋インデクサー実行）【推測】 | 案 2＋プロジェクト caphost 作成時間【要確認】 | 10〜15 分【推測】 |
| 停止時間（目安） | 30〜40 分（パージ・SAL 解放待ち） | 10〜15 分【推測】 | 案 2＋caphost 削除時間 | 10 分【推測】 |
| M365 再公開 | 毎日必要の可能性（ID 変化・旧アプリ整理）【推測】 | 不要（エージェント常設。バージョン既定「常に最新」なら再デプロイ時も再公開不要：C） | 不要の見込み【要確認】 | 不要 |
| ソフトデリート・名前衝突 | 毎日パージ必須。パージ失敗で `DelegatedSubnetInUse` | 発生しない（Foundry は削除しない） | 発生しない | 発生しない |
| 月額 Azure（§3 の方法） | 約 8,090 円（案 2 比 +約 840：課金時間 44h/月） | **約 7,250 円** | 案 2 とほぼ同額＋α | 約 21,930 円（AI Search 常時 +約 14,680） |
| 成立性のリスク | 低（公式手順どおり）。ただし待ち時間とパージ失敗の運用負荷 | **AI Search を削除・同名再作成しても既存のプロジェクト capability host（vectorStoreConnections）が継続利用できるか【要確認】**（A No.2）。ロール割り当ては AI Search 再作成で消えるため日次 Bicep で再付与が必要 | プロジェクト caphost の削除・再作成でエージェント定義（Cosmos 上）が維持されるか【要確認】 | 低 |
| 学習体験 | Foundry 構築を毎回体験できるが、学習時間の約 2 割が待ち | 待ちが少なく、閉域・Firewall・PE は毎日作り直すため IaC の学習効果は残る | 案 2 と同等 | 予算超過 |
| 評価 | △ | **◎** | ○（案 2 失敗時の退避先） | ×（R-N04 を大幅超過） |

### 2.3 推奨と論点

| 項目 | 内容 |
|---|---|
| 推奨 | **案 2**。成立しない場合（AI Search 再作成後に capability host が `name or host unknown` 等で失敗）は案 3 へ退避、それも不可なら案 1 |
| 案 2 の検証方法 | 構築初日に「AI Search 削除 → 同名・同設定で再作成 → ロール再付与 → hosted agent 実行」を試験（テストケース化）。hosted agent（MAF）は用語集検索を自前コードで AI Search に直接問い合わせるため、capability host の vector store を実際に使うのは Foundry 組み込み File Search 系のみ【推測】。影響が出る範囲は限定的と見込む |
| 起動順序（案 2） | ① Firewall＋PIP → ② UDR 次ホップ更新 → ③ PE×5・AI Search（並列）→ ④ SPL 作成・承認 → ⑤ インデクサー実行 → ⑥ 踏み台 VM 起動。Firewall 停止中は hosted agent・踏み台の外向き通信が成立しない前提を文書化（A No.9） |
| 停止順序（案 2） | hosted agent セッション停止 → AI Search（SPL 含む）→ PE → Firewall＋PIP → 踏み台 VM 停止（割り当て解除）。VNet は削除しない |
| 常設化で生じる留意点 | ・Foundry アカウント作成時のみ Firewall が必要（初回構築は Firewall を先に作成）<br>・モデルデプロイは常設（トークン従量のみ。固定費なし【推測】）<br>・Snowflake の PE は常設（再作成のたびに `SYSTEM$AUTHORIZE_PRIVATELINK`・DNS・AZURELINKID ルールの更新が必要になるため。CLAUDE.md §5「Private Link は維持」と整合） |
| 全削除（teardown） | 学習終了時のみ。削除順序は A の表（project caphost → account caphost → アカウント削除 → パージ → SAL 解放確認 → VNet）。Key Vault のソフトデリート・パージも対象 |

### 2.4 ACR を作らない案の採否

| 案 | 内容 | 月額 | 閉域性 | 評価 |
|---|---|---|---|---|
| **A. ソースコードデプロイ（zip、`python_3_13`）・ACR なし（推奨）** | azd／SDK（`azure-ai-projects` 2.3.0 以降）で踏み台 VM から zip デプロイ | 0 円 | ACR のパブリック到達リスクなし。Firewall に `mcr.microsoft.com`・`*.login.microsoft.com` の許可が必要 | ◎（コスト・閉域性・KISS） |
| B. ACR Basic | コンテナーイメージをビルドして push | 約 795 円/月 | PE 不可＝パブリック到達が必要（D-04 のリスク） | △ |
| C. ACR Premium＋PE | プライベート ACR（2026-06-25 以降作成のプロジェクトで対応） | Premium 単価は未取得【要確認】（Basic より大幅に高い【推測】） | 閉域 | ×（予算） |

- 【要確認】`remote_build` 時の依存解決（PyPI 取得）が Firewall 経由の外向き通信を要するか。`bundled`（依存同梱）モードで回避する方針【推測】（A V-01）
- 再検討の条件：コンテナーでしか動かない依存（ネイティブライブラリ等）が必要になった場合は案 B（リスク明記）

---

## 3. コスト概算（推奨：案 2、ACR なし）

### 3.1 試算の前提

| 項目 | 値 |
|---|---|
| 学習時間 | 30h/月（8 日 × 3.75h） |
| 日次層の課金時間 | 36h/月（8 日 × 4.5h：学習 3.75h＋起動・停止 0.75h）【推測】 |
| 常設層の課金時間 | 730h/月 |
| hosted agent | 1 vCPU／2 GiB、同時 1 セッション、30h/月（アイドル 15 分は学習時間内に吸収と仮定） |
| モデル呼び出し | gpt-5.4-mini、月 600 回 × 入力 4K・出力 0.5K トークン（入力 2.4M、出力 0.3M）【推測】 |
| Snowflake | X-Small、自動サスペンド 60 秒、稼働 3h/月、Business Critical 5.70 USD/クレジット、155 円/USD |
| M365 | Business Basic 1 ライセンス。899 円/ユーザー/月（年契約・税抜）を仮置き【要確認：公式価格ページを本調査で取得できず。月払い契約は割高の可能性】 |
| 単価の出典 | E（Retail Prices API、2026-12-20）、D（Snowflake Service Consumption Table 2026-12-18 発効）。URL は E・D を参照 |

### 3.2 月額概算表

| 層 | 区分 | 項目 | 計算式 | 月額（円） |
|---|---|---|---|---|
| 常設 | Azure | Snowflake 用 PE × 1 | 1.5909 × 730h | 1,161 |
| 常設 | Azure | Private DNS ゾーン × 8（cognitiveservices／openai／services.ai／documents／blob／search／vaultcore／snowflakecomputing） | 79.5475 × 8 | 636 |
| 常設 | Azure | 踏み台 VM ディスク（E4 Standard SSD） | 381.8280 × 1 | 382 |
| 常設 | Azure | Storage（Blob Hot LRS、約 1GB＋操作）【推測】 | 3.1819 × 1GB ＋ 操作 約 17 | 20 |
| 常設 | Azure | Cosmos DB サーバーレス ストレージ（約 1GB）【推測：単価はプロビジョンドと同額と仮定】 | 44.9443 × 1GB | 45 |
| 常設 | Azure | Key Vault 操作 | 4.7728 × 約 1（万回） | 5 |
| 常設 | Azure | Foundry アカウント／プロジェクト／capability host／モデルデプロイ | 固定費なし【推測】 | 0 |
| 常設 | Azure | Log Analytics／App Insights（5GB/月 以内） | 無料枠内【推測】 | 0 |
| 常設 | Azure | VNet・NSG・UDR・ピアリング（データ量わずか）・予算・Bastion Developer | 無料（ピアリングは 1.5909 円/GB） | 0 |
| **常設 小計** | | | | **2,249** |
| 日次 | Azure | Azure Firewall Basic | 62.8425 × 36h ＋ 10.3412 × 1GB | 2,273 |
| 日次 | Azure | Firewall 用 Standard PIP × 2 | 0.7955 × 2 × 36h | 57 |
| 日次 | Azure | AI Search Basic（1 SU） | 21.1596 × 36h | 762 |
| 日次 | Azure | PE × 5 ＋ SPL × 2【推測：SPL も PE 単価で課金】 | 1.5909 × 7 × 36h | 401 |
| 日次 | Azure | 踏み台 VM（B2s Linux） | 8.6548 × 36h | 312 |
| 日次 | Azure | hosted agent（1 vCPU／2 GiB） | (17.3954 ＋ 2 × 2.0651) × 30h | 646 |
| 日次 | Azure | gpt-5.4-mini（Global） | 119.3212 × 2.4M ＋ 715.9275 × 0.3M（円/1M tokens） | 501 |
| 日次 | Azure | text-embedding-3-small（インデックス再構築・クエリ） | 0.0032 円/1K × 約 30 万 tokens | 1 |
| 日次 | Azure | Cosmos DB サーバーレス RU | 45.3421 × 1M RU【推測】 | 45 |
| **日次 小計** | | | | **4,998** |
| **Azure 合計** | | | | **7,247** |
| 日次 | Snowflake | トライアル中：ウェアハウス・クラウドサービス | 無償残高から消費（約 400 USD【要確認：二次情報】、30 日） | 0 |
| 日次 | Snowflake | 終了後：X-Small 3h | 1 クレジット × 3h × 5.70 USD × 155 | 2,651 |
| 常設 | Snowflake | ストレージ（SNOWFLAKE_SAMPLE_DATA は共有 DB） | 課金対象外【推測】 | 0 |
| 常設 | M365 | Business Basic × 1 | 899 × 1【要確認】 | 899 |

### 3.3 合計と目標との差分

| 期間 | Azure | Snowflake | M365 | 合計 | 目標（5,000〜10,000）との差分 |
|---|---|---|---|---|---|
| Snowflake トライアル中（最初の 30 日） | 7,247 | 0 | 899 | **8,146** | 範囲内（上限まで 1,854） |
| Snowflake トライアル終了後 | 7,247 | 2,651 | 899 | **10,797** | **上限を約 797 超過** |
| 参考：案 1 | 約 8,090 | 同上 | 899 | 8,989／11,640 | 終了後は約 1,640 超過 |

- 最大の費目は Firewall Basic（約 2,330 円、PIP 含む）と Snowflake 用 PE の常設（1,161 円）、Snowflake ウェアハウス（終了後 2,651 円）
- 不確実性が大きい費目：モデルトークン（使い方次第で数倍）、Snowflake 稼働時間（自動サスペンドの効き方）、M365 価格

### 3.4 削減案（終了後の超過分 約 800 円の解消）

| # | 削減案 | 削減額（円/月） | 副作用 |
|---|---|---|---|
| 1 | hosted agent を 0.5 vCPU／1 GiB に縮小 | 約 −323 | 応答速度低下の可能性【推測】 |
| 2 | 踏み台 VM を B2ats v2 に変更 | 約 −241 | 性能低下（CLI 主体なら許容【推測】） |
| 3 | 踏み台ディスクを S4（Standard HDD）に変更 | 約 −137 | 起動がやや遅い |
| 4 | Snowflake ウェアハウス稼働を 2h/月に抑制（クエリをまとめる、`STATEMENT_TIMEOUT` 設定） | 約 −884 | 学習量の制約 |
| 5 | 学習日を 4 日 × 7.5h に集約（日次の起動・停止回数を半減） | 約 −313 | 学習パターンの制約 |
| 6 | 案 2 のまま Snowflake の学習を前半（トライアル中）に集中 | 終了後費用を圧縮 | トライアル期限内に Private Link 構成が必要 |

- #1〜#3 の適用で終了後 約 10,096 円、#4 を加えて約 9,212 円（目標内）
- 採用しない削減案：Firewall の常時停止（R-N02 不成立）、Snowflake PE の日次化（再承認・DNS・ネットワークルール更新の手間とロックアウト危険）、Enterprise エディション（Private Link 不可）、AI Search Free（PE 不可）

---

## 4. 残る主な【要確認】（設計書の未決事項へ引き継ぎ）

| # | 事項 | 出典 | 確認方法 |
|---|---|---|---|
| 1 | AI Search 削除・同名再作成後のプロジェクト capability host 継続利用 | A No.2 | 構築初日の試験 |
| 2 | Cosmos サーバーレスで RU 要件を満たすか | B | デプロイ時 |
| 3 | 10.0.0.0/8 のエージェントサブネット可否 | A V-03 | デプロイ時（予備アドレス案あり） |
| 4 | snet-jumpbox の外向き方式と Bastion Developer の相性 | A・E | 構築時 |
| 5 | トライアルで Business Critical 選択・Private Link 承認可否、privatelink URL で MCP が応答するか、MCP が AI 機能ゲート対象か | D | サインアップ当日 |
| 6 | M365 Business Basic の価格、`Shared` 直接公開と Teams カスタムアプリ設定の関係、M365 側タイムアウト | C・本サマリー | 公式価格ページ・実機 |
| 7 | `remote_build` の依存取得経路 | A | デプロイ時（`bundled` で回避） |
| 8 | hosted agent の Micro VM 発通信に UDR が適用されること | A | Firewall ログで実測 |
| 9 | Agent 365 ログのオプトアウトのプロパティ名 | A No.10 | 手順書作成時 |

## セルフチェック

| 観点 | 結果 |
|---|---|
| 主論点（Microsoft 管理 egress）を一次情報で確認 | 済（Learn 2 ページ、2026-12-20） |
| 計算式を全行に付記 | 済。単価は E／D の値をそのまま使用 |
| 事実と推測の区別 | 【推測】【要確認】を明記 |
| 秘密情報 | 不記載 |
| docs/ 配下への書き込み | なし |
