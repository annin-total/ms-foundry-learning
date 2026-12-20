# CLAUDE.md — 閉域 Microsoft Foundry 体験学習環境（共通コンテキスト）

## 0. 本ファイルの位置づけ

- 本リポジトリ内の全作業に適用する共通前提。個別タスクは「プロンプト1（要件定義書・設計書）」「プロンプト2（構築手順書・パラメータシート・IaC）」で指示
- 指示の優先順位：ユーザーの最新指示 ＞ 本ファイル ＞ 各プロンプト内の既定値
- §2〜§5 は 2026-12-20 確定の要約。正本は `docs/01_requirements.md`（R-）、`docs/02_design.md`（設計）、`docs/adr/`（D-）。食い違う場合は docs を正とし、本ファイルを追随させる
- 確定事項を覆す場合は ADR を追加・改訂してから本ファイルを更新

## 1. 目的・スコープ

### 1.1 目的

- 閉域（VNet）構成の Microsoft Foundry を、個人学習として一通り構築・体験
- 踏み台 VM のブラウザーから Foundry ポータルのプレイグラウンドで、自作のシンプルな AI ワークフロー（Microsoft Agent Framework、以下 MAF。hosted agent として稼働）を呼び出し、Snowflake MCP 経由でデータを照会して回答する一連の流れを体験
- 学習スタイル：単発（数日）。学習期間中は常設し、終了時に全削除。拡張を学ぶときに再作成

### 1.2 スコープ

| 区分 | 内容 |
|---|---|
| 対象 | Azure（単一 VNet、Foundry Basic 構成＋VNet 注入、PE、Private DNS、NAT Gateway、Key Vault、Bastion Developer＋踏み台 VM、Application Insights）、Snowflake（Enterprise のトライアル、パブリック端点＋ネットワークポリシー、Snowflake 管理の MCP サーバー） |
| 対象（任意） | Snowflake Cortex Analyst（基本フロー完成後の追加ステップ） |
| 対象外 | 本番／開発の環境分離、高可用性、DR、CMK、オンプレミス接続 |
| 将来拡張（設計書の拡張ポイント EXT- で扱う） | Standard 構成（Cosmos DB・Storage・AI Search の BYO。優先度・高）、M365 Copilot Chat／Teams への公開、Azure Firewall、ハブ＆スポーク、Snowflake Business Critical＋Private Link、閉域 Web UI ほか |

## 2. 確定要件（要約。正本は docs/01_requirements.md）

### 2.1 機能要件

| ID | 要件 |
|---|---|
| R-F01 | 踏み台 VM のブラウザーで Foundry ポータルのプレイグラウンドから hosted agent に質問し回答を取得（不可の場合は踏み台から Responses API） |
| R-F02 | MAF の 3 ステップ構成：① 同梱した用語集・データ定義を参照 → ② Snowflake MCP でデータを照会 → ③ 要約して回答 |
| R-F03 | Snowflake 管理の MCP サーバー（`SYSTEM_EXECUTE_SQL`、`read_only`）を MAF から直接呼ぶ。使えない場合は Python コネクタに切り替え |
| R-F04 | データ：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` と、hosted agent のパッケージに同梱する用語集・データ定義（Markdown） |
| R-F05 | 回答本文に参照元（用語名、テーブル名、実行した SQL）をテキストで含める |
| R-F06 | （任意）Cortex Analyst ツールを同じ MCP サーバーに追加 |

### 2.2 非機能要件

| ID | 要件 |
|---|---|
| R-N01 | 閉域：Foundry はパブリックアクセス無効＋PE＋Private DNS＋エージェントの VNet 注入（必須）。Key Vault もパブリックアクセス無効＋PE。Snowflake はパブリック端点＋サービスユーザー単位のネットワークポリシー（NAT の IP のみ許可） |
| R-N02 | ネットワーク：単一 VNet（snet-agent／snet-pe／snet-jumpbox）。外向きは NAT Gateway＋固定パブリック IP |
| R-N03 | 運用：学習開始時に一括作成、終了時に一括全削除（パージ含む）。踏み台 VM のみ作業外停止。再作成時に名前が衝突しない |
| R-N04 | コスト：月 5,000〜10,000 円を目標（上限ではない）。学習期間あたり（基準 3 日・作業 1 日 5 時間／1 日のみ）で試算。日数・時間はパラメータ |
| R-N05 | 監視：Application Insights と Log Analytics（取り込みはパブリック経由を許容） |
| R-N06 | コスト管理：予算アラート（5,000 円・10,000 円）、Snowflake の Resource Monitor（Cortex 使用時は Budgets も） |
| R-N07 | ID：Entra ID を使用。マネージド ID を優先し、シークレット（Snowflake PAT）は Key Vault に格納 |
| R-N08 | リージョン：Japan East。モデル推論は Global Standard（処理地が国外になり得る） |
| R-N09〜R-N13 | 可用性（要求なし）、性能目安、ログ保持、セキュリティ、操作経路（閉域リソースのデータプレーン操作は踏み台から）。詳細は docs/01_requirements.md |

## 3. 確定済みの設計判断（要約。正本は docs/adr/）

| ID | 判断 |
|---|---|
| D-01 | テナント：個人の Azure 従量課金サブスクリプションとその既定の Entra テナント。M365 ライセンスは持たない（拡張時に追加） |
| D-02 | Agent Service：Basic 構成＋BYO VNet 注入。Cosmos DB・Storage・AI Search は使わない |
| D-03 | エージェント種別：hosted agent（MAF のワークフロー）。ネットワーク注入は Foundry アカウントの作成時に設定 |
| D-04 | デプロイ：ソースコードデプロイ。ACR は作らない |
| D-05 | Snowflake：Enterprise のトライアル（期限 2027-01-19）、Azure Japan East、パブリック端点＋ネットワークポリシー |
| D-06 | 利用画面：踏み台ブラウザーの Foundry プレイグラウンド。M365・Teams 公開、自作 Web は拡張 |
| D-07 | 管理用のアクセス：Bastion Developer＋同一 VNet の踏み台 VM（Windows） |
| D-08 | IaC：Bicep と Azure CLI。スクリプトは PowerShell と Bash の両方 |
| D-09 | ライフサイクル：学習期間中は全部常設、終了時に全削除。踏み台 VM のみ作業外停止 |
| D-10 | 名前解決：Azure Private DNS ゾーン（Foundry 用 3 個、Key Vault 用 1 個）を VNet にリンク。DNS Private Resolver は使わない |
| D-11 | ワークフローの実装言語：Python（MAF） |
| D-12 | 外向き通信：NAT Gateway＋固定パブリック IP。UDR・Firewall は使わない |
| D-13 | 単一 VNet とアドレス設計（§4） |
| D-14 | IaC の基点：公式テンプレート `11-private-network-basic-vnet` を改変 |
| D-15 | 用語集・データ定義：Markdown を hosted agent のパッケージに同梱（正本は `data/glossary/`） |
| D-16 | Snowflake 呼び出し：MAF の MCP クライアントで管理 MCP サーバーを直接呼ぶ。認証はサービスユーザー＋PAT |
| D-17 | モデル：gpt-5.4-mini（Global Standard）。埋め込みモデルは使わない |
| D-18 | 監視：Application Insights（ワークスペースベース）＋Log Analytics＋予算アラート |
| D-19 | Cortex Analyst：任意の追加ステップ |
| D-20 | 秘密情報：Key Vault（パブリックアクセス無効＋PE）、hosted agent の MI でコードから取得。シークレットの投入は踏み台から |

## 4. アーキテクチャ（要約。正本は docs/02_design.md）

### 4.1 アドレス設計

| 対象 | アドレス | 予備案 | 用途 |
|---|---|---|---|
| vnet-fdylab-jpe | 10.1.0.0/22 | 172.16.0.0/22 | 単一 VNet |
| snet-agent | 10.1.0.0/24 | 172.16.0.0/24 | `Microsoft.App/environments` に委任、NAT 関連付け |
| snet-pe | 10.1.1.0/24 | 172.16.1.0/24 | PE（Foundry、Key Vault） |
| snet-jumpbox | 10.1.2.0/27 | 172.16.2.0/27 | 踏み台 VM、NAT 関連付け |

### 4.2 通信経路

- 操作：自宅 PC → Bastion Developer → 踏み台 VM → PE → Foundry／Key Vault
- エージェント → Foundry のモデル：VNet 内の PE 経由
- エージェント → Snowflake MCP：NAT Gateway の固定パブリック IP → Snowflake のパブリック端点（ネットワークポリシーで NAT の IP のみ許可）
- パブリックになるもの：Snowflake の端点、NAT の外向き、Application Insights の取り込み、ARM 管理プレーン

## 5. ライフサイクル

| 区分 | 対象 |
|---|---|
| 学習期間中は常設 | 全リソース（終了時に一括削除） |
| 作業外は停止 | 踏み台 VM（割り当て解除） |
| Snowflake | ウェアハウスは 60 秒で自動サスペンド |

必ず扱う論点：ソフトデリートとパージ（Foundry／Cognitive Services、Key Vault）、ネットワーク注入は作成後に変更できないこと、削除の順序（委任サブネットの解放待ち、VNet は最後）、再作成時に名前が衝突しないこと。

## 6. 仕様が変わりやすく、必ず裏取りする項目

結果は `docs/99_verification-log.md` に集約。

| ID | 項目 | 備考 |
|---|---|---|
| V-01 | hosted agent の提供状況と Japan East での提供有無 | |
| V-02 | プライベートネットワーク構成の手順と公式テンプレート（Bicep） | |
| V-03 | エージェント用サブネットの要件（サイズ、委任、使えるアドレス範囲、NSG・UDR の制約） | |
| V-04 | Cosmos DB の最低スループット要件、サーバーレス対応 | 拡張時のみ（Standard 構成） |
| V-05 | VNet 構成での M365 公開手順、Copilot Chat（無料版）での利用可否 | 拡張時のみ |
| V-06 | Snowflake 管理の MCP サーバーの認証方式と接続方法 | |
| V-07 | Snowflake トライアルの条件、Private Link の自己構成可否 | Private Link は拡張時のみ |
| V-08 | Azure Firewall Basic の要件と停止の可否 | 拡張時のみ |
| V-09 | Bastion Developer SKU の制約 | |
| V-10 | AI Search Basic の PE と閉域インデクサー | 拡張時のみ |
| V-11 | 使うモデルの提供状況と退役日 | |
| V-12 | エージェントの外向き通信の出口となるサブネット | |
| V-13 | Japan East での価格と Snowflake のクレジット単価 | |
| V-14〜V-25 | Basic 構成＋VNet 注入＋hosted agent の組み合わせ、NAT 経由の外向きとネットワークポリシー、トライアルでの MCP 可否、Cortex の条件ほか | 定義は verification-log |

## 7. 調査・記述のルール

- 一次情報を優先：Microsoft Learn、Snowflake Docs、公式 GitHub サンプル。Microsoft Learn MCP や Web 検索を活用
- 根拠には URL と確認日（YYYY-MM-DD）を付記し、`docs/99_verification-log.md` に集約
- 裏取りできない事項は【要確認】、推測は【推測】と明記し、断定しない
- API 名、SKU、価格、制約は記憶だけで書かない
- 文体：日本語、体言止め、MECE、表を多用。用語は初出時に短く説明
- 秘密情報（キー、パスワード、トークン、テナント ID などの実値）は書かない。`<...>` 形式のプレースホルダーを使う
- ID 体系と相互参照：R-（要件）→ D-／ADR-（設計判断）→ B-（構築手順）→ P-（パラメータ）→ T-（テスト）。各文書で参照元と参照先の ID を必ず記載
- 命名規約：Azure CAF の略語に準拠。プレフィックスは `fdylab`（パラメータ化）、リージョン略称は `jpe`。例：`rg-fdylab-jpe`、`vnet-fdylab-jpe`。グローバル一意の名前には接尾辞 `<sfx>` を付ける

## 8. ディレクトリ構成

```
docs/
  00_README.md
  01_requirements.md
  02_design.md
  adr/ADR-001-*.md ...
  03_build/                    （構築手順書。40・60 は欠番）
    00_overview.md  10_azure-base.md  20_snowflake.md  30_foundry.md
    50_workflow.md  70_test.md  80_start-stop.md  90_teardown-troubleshooting.md
  04_parameters/
    parameter-sheet.csv
    parameter-sheet.md         （全パラメータの唯一の正）
  05_pre-verification/
    snowflake-trial-check.md   （構築前の Snowflake 事前検証。結果を含む）
    snowflake-setup.sql        （事前検証の一括作成 SQL）
    mcp-headers.sh             （Claude Code から Snowflake MCP に接続する補助）
  99_verification-log.md
infra/bicep/
  main.bicep                   （targetScope=subscription。RG・予算を含む全 Azure リソース）
  modules/                     （network、dns、monitoring、foundry、keyvault、jumpbox、rbac、budget）
  params/main.bicepparam       （接尾辞は環境変数 FDYLAB_SUFFIX）
  NOTICE.md                    （テンプレート 11 の出典・ライセンス・改変点）
scripts/
  deploy.* destroy.* vm-start.* vm-stop.*   （ローカル PC で実行。.ps1 と .sh）
  deploy-agent.*                            （踏み台 VM で実行）
  lib/common.*
snowflake/sql/
  01_base.sql 02_service_user.sql 03_mcp_server.sql 04_network_policy.sql
  05_pat.sql 09_checks.sql 90_teardown.sql
  51_optional_cortex_analyst.sql            （任意。OPT-01）
app/workflow/
  azure.yaml main.py requirements.txt README.md
  workflow/                    （MAF の Executor、MCP 呼び出し、SQL ガード、diag ほか）
  tests/
  glossary/                    （deploy-agent がデプロイ直前に data/glossary からコピー。Git 管理外）
data/glossary/
  glossary.md tables.md        （用語集・データ定義の正本。hosted agent に同梱）
.work/<日付_作業名>/  （指示書・調査メモなどの作業記録。正本ではなく、docs から参照しない）
```

## 9. 作業の進め方

- 大きな作業は、計画 → ユーザー確認 → 実行の順で進める
- ブロッカーでない不明点は、仮定を明記して先に進める。ブロッカーは 1 回の質問にまとめる
- Azure・Snowflake・M365 への実際の変更（デプロイ、作成、削除）は行わない。文書とコードの作成のみ
- 各成果物の末尾にセルフチェックの結果を記載
