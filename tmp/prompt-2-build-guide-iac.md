# プロンプト2：構築手順書・パラメータシート・IaC の作成

CLAUDE.md と、プロンプト1の成果物（docs/01_requirements.md、docs/02_design.md、docs/adr/、docs/99_verification-log.md）を前提として、**構築手順書**、**パラメータシート**、**参考用の IaC とコード**を作成してください。

## 成果物

| 区分 | ファイル |
|---|---|
| 構築手順書 | docs/03_build/00〜90（CLAUDE.md §8 の構成） |
| パラメータシート | docs/04_parameters/parameter-sheet.csv、parameter-sheet.md |
| IaC | infra/bicep/（main-persistent.bicep、main-ephemeral.bicep、modules/、params/*.bicepparam） |
| スクリプト | scripts/（start・stop・deploy-agent・publish-m365・purge。PowerShell と Bash の両方） |
| Snowflake | snowflake/sql/（番号付きの SQL） |
| ワークフロー | app/workflow/（MAF の Python 最小実装、requirements.txt、Dockerfile または azure.yaml、README） |
| サンプルデータ | data/glossary/（TPC-H の用語集・データ定義） |
| 更新 | docs/00_README.md、docs/99_verification-log.md への追記 |

## 進め方

### Step 0：整合性チェック

- プロンプト1の成果物を読み込み、未決事項・【要確認】事項・矛盾を一覧化して報告
- 手順書の作成に支障があるものは、仮定案を添えて質問

### Step 1：手順構成案の提示

- フェーズ構成、手順 ID の一覧、IaC のモジュール構成を提示
- **ここで一度ユーザーの確認を待つ**

### Step 2：パラメータシートの作成（全パラメータの唯一の正とする）

### Step 3：構築手順書の執筆

### Step 4：IaC・スクリプト・SQL・サンプルコードの作成

### Step 5：静的検証

- 実行できるものは実行：`az bicep build`／`az bicep lint`、`python -m py_compile`、`shellcheck`、PowerShell の構文チェック
- 実行できない場合は「未検証」と明記
- Azure・Snowflake・M365 への実際のデプロイは行わない

## 構築手順書のフェーズ

| ファイル | 内容 |
|---|---|
| 00_overview | 全体の流れ、所要時間、事前に用意するもの、課金が始まるタイミングの一覧 |
| 10_azure-base | 事前準備（M365 テナント、Azure サブスクリプション、ツールの導入、リソースプロバイダーの登録）と常設層（RG、VNet、ピアリング、NSG、UDR、DNS ゾーン、Log Analytics、Storage、Key Vault、ACR、予算アラート） |
| 20_snowflake | トライアルの作成（Business Critical、Azure Japan East）、ウェアハウス・ロール・ユーザー、サンプルデータの確認、Private Link（PE の作成 → 承認 → DNS）、ネットワークポリシー、MCP サーバーの作成、Resource Monitor |
| 30_foundry | 日次層：Firewall、各 PE、Cosmos DB、AI Search、Foundry アカウント（ネットワーク注入あり）、プロジェクト、capability host、モデル、接続、Application Insights |
| 40_data-search | Blob へのデータ配置、AI Search のインデックスとインデクサー |
| 50_workflow | MAF のワークフロー開発：ローカル実行 → ACR へプッシュ → hosted agent としてデプロイ → 動作確認 |
| 60_m365 | M365 Copilot への公開（REST、Individual スコープ）と、Copilot Chat での確認 |
| 70_test | 結合テスト（受け入れ基準に対応する T- の一覧、期待結果、確認方法） |
| 80_start-stop | 起動・停止の運用（スクリプトの使い方、学習日のチェックリスト、コストの確認手順） |
| 90_teardown-troubleshooting | 全削除（パージを含む）と、トラブルシューティング（症状 → 原因 → 対処） |

## 手順の記述ルール

各手順に次の項目を記載：

- 手順 ID（B-xx-yy）、目的、前提となる手順 ID、所要時間の目安
- **操作する場所**：ローカル PC／踏み台 VM（Bastion 経由）／Azure ポータル／Snowsight／M365 管理センター／Copilot Chat。閉域構成のため、毎回必ず明記
- **ポータルでの操作**：メニューのパスを「>」でつなぎ、入力値はパラメータ ID で参照（例：`{P-NET-003}`）
- **CLI で同じ操作をする場合のコマンド**（Azure CLI、Snowflake の SQL、REST）
- 期待される結果と確認方法
- よくある失敗と対処
- 【課金開始】【課金停止】の表記（該当する手順のみ）
- 画面の表記は変わりやすいため、確認日を付記。画面が手順と違う場合は CLI を正とする旨を明記

## パラメータシートの列

ParamID／カテゴリ／リソース種別／項目／値（既定値）／値の決め方・制約／層（常設・日次）／参照する手順 ID／IaC の変数名／機密（Y・N。Y の場合は値を書かず、Key Vault のシークレット名を書く）／根拠 URL

## IaC・コードの要件

- Bicep のパラメータ名は、パラメータシートの「IaC の変数名」と一致させる
- Foundry の Standard 構成＋プライベートネットワーク部分は公式サンプルを参照し、参照元の URL、ライセンス、改変点を明記
- 起動・停止スクリプト：日次層の作成と削除、Firewall の割り当て解除と再割り当て（使う場合）、踏み台 VM の停止、パージ、実行前の確認プロンプト、冪等性（何度実行しても同じ結果になること）
- MAF のワークフロー：3 つの Executor（AI Search 検索 → Snowflake MCP 照会 → 要約）、環境変数による設定、Application Insights へのトレース送信、ローカルでの実行方法
- 全ファイルの冒頭に「参考実装・デプロイ未検証・確認日」をコメントで記載
- シークレットのハードコードは禁止。Key Vault またはマネージド ID を使う

## 完了条件チェックリスト

- [ ] 設計書のすべてのリソース・設定が、手順 ID とパラメータ ID に対応している
- [ ] 手順書・パラメータシート・IaC の値と変数名が一致している
- [ ] 全手順に操作場所と確認方法がある
- [ ] 起動 → 学習 → 停止 → 全削除 → 再構築の一巡が手順で追える
- [ ] 静的検証の結果（成功／失敗／未検証）が記録されている
- [ ] 【要確認】事項が一覧化され、verification-log と対応している
- [ ] 秘密情報の実値が含まれていない

## 完了時の報告

作成したファイルの一覧、静的検証の結果、実際に構築する前に確認すべき【要確認】事項の上位 5 件、想定される月額コスト（月 30 時間の利用想定）を、短くまとめて報告してください。
