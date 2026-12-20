# CLAUDE.md — 閉域 Microsoft Foundry 体験学習環境（共通コンテキスト）

## 0. 本ファイルの位置づけ

- 本リポジトリ内の全作業に適用する共通前提。個別タスクは「プロンプト1（要件定義書・設計書）」「プロンプト2（構築手順書・パラメータシート・IaC）」で指示
- 指示の優先順位：ユーザーの最新指示 ＞ 本ファイル ＞ 各プロンプト内の既定値
- 本ファイルの「叩き台」は検証前の仮説。裏取りの結果、覆る場合は ADR に記録して変更可

## 1. 目的・スコープ

### 1.1 目的

- 閉域（VNet）構成の Microsoft Foundry を、個人学習として一通り構築・体験
- M365 Copilot Chat（無料版）から、自作のシンプルな AI ワークフロー（Microsoft Agent Framework、以下 MAF）を呼び出し、Snowflake MCP 経由でデータを照会して回答する一連の流れを体験

### 1.2 スコープ

| 区分 | 内容 |
|---|---|
| 対象 | Azure（ハブ＆スポーク VNet、Foundry Standard 構成＋プライベートネットワーク、周辺 PaaS）、Snowflake（トライアル、Azure Private Link、Snowflake 管理の MCP サーバー）、M365 Copilot Chat への公開 |
| 対象外 | 本番／開発の環境分離、高可用性、DR、CMK、オンプレミス接続 |
| 将来拡張（設計書の「拡張ポイント」節のみで扱う） | 同じワークフローを、自作 UI の Web サイトとして閉域で公開 |

## 2. 確定要件

### 2.1 機能要件

| ID | 要件 |
|---|---|
| R-F01 | M365 Copilot Chat（無料版）からエージェントを呼び出し、回答を取得 |
| R-F02 | ワークフローは MAF で実装する 3 ステップ構成：① AI Search で用語集・データ定義を検索 → ② Snowflake MCP でデータを照会 → ③ 要約して回答 |
| R-F03 | Snowflake MCP は「Snowflake 管理の MCP サーバー」を第一候補とする。Private Link 経由で使えない場合は、OSS 版の MCP サーバーを Azure Container Apps（spoke-snowflake）で動かす構成に切り替え |
| R-F04 | データは SNOWFLAKE_SAMPLE_DATA.TPCH_SF1（Snowflake の配布サンプル）と、Blob に置く用語集・データ定義（Markdown または PDF）。後者を AI Search でインデックス化 |

### 2.2 非機能要件

| ID | 要件 |
|---|---|
| R-N01 | 閉域：Foundry、Cosmos DB、Storage、AI Search、Key Vault はパブリックアクセスを無効にし、プライベートエンドポイント（PE）と Private DNS で接続。Snowflake は Private Link を使い、ネットワークポリシーでパブリック経路を遮断 |
| R-N02 | ネットワーク：ハブ＆スポーク（hub / spoke-foundry / spoke-snowflake）。Foundry から Snowflake への通信は、ハブの Azure Firewall 経由（UDR で制御） |
| R-N03 | 停止の容易さ：学習時以外は停止または削除できること。再構築はスクリプト 1 本程度で実行できること |
| R-N04 | コスト：月 5,000〜10,000 円以内を目標とする（上限ではない）。想定学習時間は月 30 時間（仮定値。パラメータ化する） |
| R-N05 | 監視：Application Insights と Log Analytics |
| R-N06 | コスト管理：Cost Management の予算アラート（5,000 円・10,000 円）、Snowflake の Resource Monitor |
| R-N07 | ID：Entra ID を使用。マネージド ID を優先し、シークレットは Key Vault に格納 |
| R-N08 | リージョン：Japan East。未提供の機能がある場合は、根拠を付けて代替リージョンを提示 |

## 3. 確定済みの設計判断

| ID | 判断 |
|---|---|
| D-01 | テナント：個人の M365 テナント（Business Basic など 1 ライセンス）と、同じ Entra テナントに紐づく個人の Azure 従量課金サブスクリプション |
| D-02 | Agent Service：Standard 構成＋プライベートネットワーク（自前の VNet を使う）。Cosmos DB（サーバーレス）、Storage、AI Search（Basic）、Key Vault を自前で用意 |
| D-03 | エージェント種別：hosted agent（MAF のワークフロー）。ネットワーク注入は Foundry アカウントの作成時に設定 |
| D-04 | ACR：Basic SKU。hosted agent の要件でパブリックエンドポイントからの到達が必要な場合は、リスクとして明記 |
| D-05 | Snowflake：トライアル、Business Critical エディション、Azure Japan East、Azure Private Link |
| D-06 | M365 連携：Foundry から直接公開（REST API、`enable_m365_public_endpoint`、Individual スコープを優先）。Azure Bot Service のリソースは作らない（最新の公式手順に従う） |
| D-07 | 管理用のアクセス：Azure Bastion（Developer SKU）＋ハブに置いた踏み台 VM |
| D-08 | IaC：Bicep と Azure CLI。起動・停止スクリプトは PowerShell と Bash の両方 |
| D-09 | リソースの階層：常設層と日次作成削除層に分ける（§5） |
| D-10 | 名前解決：Azure Private DNS ゾーンを全 VNet にリンク（オンプレミスがないため DNS Private Resolver は使わない） |
| D-11 | ワークフローの実装言語：Python（MAF） |

## 4. 想定アーキテクチャ（叩き台。設計工程で妥当性を検証）

### 4.1 アドレス設計案

| VNet | アドレス案 | サブネット案 |
|---|---|---|
| vnet-hub | 10.0.0.0/22 | AzureFirewallSubnet、AzureFirewallManagementSubnet（Firewall Basic で必須かは要確認）、snet-jumpbox |
| vnet-spoke-foundry | 10.1.0.0/22 | snet-agent（/24、Microsoft.App/environments に委任）、snet-pe（/24） |
| vnet-spoke-snowflake | 10.2.0.0/24 | snet-pe-snowflake（/26）、snet-mcp（予備。OSS 版 MCP を Container Apps で動かす場合に使用） |

### 4.2 通信経路

- エージェントの実行基盤（snet-agent） → UDR → ハブの Firewall → spoke-snowflake の PE → Snowflake
- 外向きの通信は最小限だけ Firewall で許可（例：AzureActiveDirectory サービスタグ、Teams サインイン用の `*.azureml.ms`）
- M365 からの受信は、Foundry が管理する限定公開の Activity ルートのみ

## 5. 常設層と日次作成削除層（案）

| 層 | 対象 |
|---|---|
| 常設層 | リソースグループ、VNet・サブネット・NSG・UDR・ピアリング、Private DNS ゾーン、Log Analytics、Storage（データの原本）、Key Vault、ACR、予算 |
| 日次作成削除層 | Foundry（アカウント、プロジェクト、capability host、モデル、エージェント）、Cosmos DB、AI Search、Azure Firewall、各 PE、Application Insights（要検討）、踏み台 VM（停止で対応） |
| Snowflake | ウェアハウスは 60 秒で自動サスペンド。Private Link は維持 |

必ず扱う論点：ソフトデリートとパージ（Foundry／Cognitive Services、Key Vault）、capability host とネットワーク注入は作成後に変更できないこと、削除の順序（VNet は最後）、再作成時に名前が衝突しないこと。

## 6. 仕様が変わりやすく、必ず裏取りする項目

| ID | 項目 |
|---|---|
| V-01 | hosted agent の提供状況（GA かプレビューか）と、Japan East での提供有無 |
| V-02 | Standard 構成＋プライベートネットワークの手順と公式テンプレート（Bicep） |
| V-03 | エージェント用サブネットの要件（サイズ、委任、使えるアドレス範囲、NSG・UDR の制約） |
| V-04 | Cosmos DB の最低スループット要件、サーバーレスモードへの対応 |
| V-05 | VNet 構成での M365 公開手順、Copilot Chat（無料版）で使えるか、従量課金が必要か |
| V-06 | Snowflake 管理の MCP サーバーを Private Link 経由で使えるか、その認証方式（OAuth／PAT など）、Foundry の MCP ツールとの接続方法 |
| V-07 | Snowflake のトライアル（Business Critical）で、Azure Private Link を自分で構成できるか（`SYSTEM$GET_PRIVATELINK_CONFIG`、`SYSTEM$AUTHORIZE_PRIVATELINK` など）、トライアルの期限とクレジット |
| V-08 | Azure Firewall Basic の要件（管理用サブネット）と、割り当て解除（deallocate）による停止の可否・課金への影響 |
| V-09 | Bastion Developer SKU の制約（ピアリング先の VM に接続できるか、対応リージョン） |
| V-10 | AI Search Basic のプライベートエンドポイント、インデクサーから閉域の Blob へ接続する方式（共有プライベートリンクなど） |
| V-11 | 使うモデル（チャット用・埋め込み用）の提供状況と退役日（例：gpt-4.1 系は退役済みの可能性あり） |
| V-12 | エージェントの MCP ツール通信が、どのサブネットから出ていくか（UDR・Firewall の設計に影響） |
| V-13 | Japan East での価格（Azure Retail Prices API または料金計算ツール）と Snowflake のクレジット単価 |

## 7. 調査・記述のルール

- 一次情報を優先：Microsoft Learn、Snowflake Docs、公式 GitHub サンプル。Microsoft Learn MCP や Web 検索を活用
- 根拠には URL と確認日（YYYY-MM-DD）を付記し、`docs/99_verification-log.md` に集約
- 裏取りできない事項は【要確認】、推測は【推測】と明記し、断定しない
- API 名、SKU、価格、制約は記憶だけで書かない
- 文体：日本語、体言止め、MECE、表を多用。用語は初出時に短く説明
- 秘密情報（キー、パスワード、トークン、テナント ID などの実値）は書かない。`<...>` 形式のプレースホルダーを使う
- ID 体系と相互参照：R-（要件）→ D-／ADR-（設計判断）→ B-（構築手順）→ P-（パラメータ）→ T-（テスト）。各文書で参照元と参照先の ID を必ず記載
- 命名規約：Azure CAF の略語に準拠。プレフィックスは `fdylab`（パラメータ化）、リージョン略称は `jpe`。例：`rg-fdylab-persist-jpe`、`vnet-hub-fdylab-jpe`

## 8. ディレクトリ構成

```
docs/
  00_README.md
  01_requirements.md
  02_design.md
  adr/ADR-001-*.md ...
  03_build/
    00_overview.md
    10_azure-base.md
    20_snowflake.md
    30_foundry.md
    40_data-search.md
    50_workflow.md
    60_m365.md
    70_test.md
    80_start-stop.md
    90_teardown-troubleshooting.md
  04_parameters/
    parameter-sheet.csv
    parameter-sheet.md
  99_verification-log.md
infra/bicep/
  main-persistent.bicep
  main-ephemeral.bicep
  modules/
  params/*.bicepparam
scripts/
  start.ps1 / start.sh
  stop.ps1 / stop.sh
  deploy-agent.*
  publish-m365.*
  purge.*
snowflake/sql/
  01_*.sql ...
app/workflow/
  （MAF の Python 実装）
data/glossary/
  （用語集・データ定義のサンプル）
```

## 9. 作業の進め方

- 大きな作業は、計画 → ユーザー確認 → 実行の順で進める
- ブロッカーでない不明点は、仮定を明記して先に進める。ブロッカーは 1 回の質問にまとめる
- Azure・Snowflake・M365 への実際の変更（デプロイ、作成、削除）は行わない。文書とコードの作成のみ
- 各成果物の末尾にセルフチェックの結果を記載
