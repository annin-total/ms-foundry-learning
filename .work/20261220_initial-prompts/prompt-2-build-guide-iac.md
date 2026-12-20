# プロンプト2：構築手順書・パラメータシート・IaC の作成

CLAUDE.md と、プロンプト1の成果物（docs/01_requirements.md、docs/02_design.md、docs/adr/、docs/99_verification-log.md）、Snowflake の事前検証の結果（docs/05_pre-verification/snowflake-trial-check.md）を前提として、**構築手順書**、**パラメータシート**、**参考用の IaC とコード**を作成してください。

対象は現行構成（Basic 構成＋VNet 注入、単一 VNet＋NAT Gateway、Foundry PE＋Key Vault PE、Private DNS ゾーン 4 個、Bastion Developer＋Windows 踏み台、hosted agent のソースコードデプロイ、Snowflake トライアル＋ネットワークポリシー、プレイグラウンドでの利用）のみ。拡張（EXT-）の手順は作らず、設計書 §14 へのリンクにとどめる。

## 成果物

| 区分 | ファイル |
|---|---|
| 構築手順書 | docs/03_build/00〜90（下記「構築手順書のフェーズ」の構成。40・60 は欠番） |
| パラメータシート | docs/04_parameters/parameter-sheet.csv、parameter-sheet.md |
| IaC | infra/bicep/（main.bicep 1 本、modules/、params/*.bicepparam）。公式テンプレート `11-private-network-basic-vnet` の改変（ADR-014） |
| スクリプト | scripts/（deploy・destroy・vm-start・vm-stop・deploy-agent。PowerShell（.ps1）と Bash（.sh）の両方） |
| Snowflake | snowflake/sql/（番号付きの SQL。Cortex Analyst は任意の追加分として別番号） |
| ワークフロー | app/workflow/（MAF の Python 最小実装、requirements.txt、ソースコードデプロイの定義（azd の `azure.yaml`、エージェント定義など。Dockerfile は作らない）、README） |
| サンプルデータ | data/glossary/（TPC-H の用語集・データ定義。`glossary.md`、`tables.md`。hosted agent に同梱する正本） |
| 更新 | docs/00_README.md（03・04・05 の行）、docs/99_verification-log.md への追記、設計書 §7.3（同梱方式の決定）、CLAUDE.md §8（ディレクトリ構成の確定） |

## 進め方

### Step 0：整合性チェック

- 入力：プロンプト1の成果物、CLAUDE.md、docs/05_pre-verification/snowflake-trial-check.md（Snowflake の事前検証の結果）
- 未決事項・【要確認】事項（Q-）・構築初日の確認項目（IC-）・矛盾を一覧化して報告
- 事前検証の結果を、対応する Q-（Q-04、Q-05、Q-17、Q-30、Q-32、Q-33 など）と IC-03 に照合し、解消したもの・残るものを区別。結果欄が未記入の項目は、設計書の既定値を【仮定】として明記して進め、IC-03 を構築手順の関門として残す
- 手順書の作成に支障があるものは、仮定案を添えて質問

### Step 1：手順構成案の提示

- フェーズ構成、手順 ID の一覧、IC- を埋め込む手順 ID、IaC のモジュール構成、スクリプトの引数と処理の流れ、確定するディレクトリ構成（CLAUDE.md §8 の更新案）を提示
- 用語集の同梱方式を提案して決定（推奨案：deploy-agent がデプロイ直前に `data/glossary/` を `app/workflow/` 配下へコピー。コピー先は `.gitignore` に追加）
- **ここで一度ユーザーの確認を待つ**

### Step 2：パラメータシートの作成（全パラメータの唯一の正とする）

### Step 3：構築手順書の執筆

### Step 4：IaC・スクリプト・SQL・サンプルコードの作成

- 着手前に、版に依存する事項（Q-15：hosted agent・MAF のパッケージと API、azd 拡張名。Q-24：命名の略語。Q-27：テンプレート 11 のライセンスとコミット）を公式で再確認し、verification-log に記録

### Step 5：静的検証

- 実行できるものは実行：`az bicep build`／`az bicep lint`、`python -m py_compile`、`shellcheck`、PowerShell の構文チェック、Snowflake の SQL（`sqlfluff` の Snowflake 方言など、使える手段を明記）
- 実行できない場合は「未検証」と明記
- Azure・Snowflake への実際のデプロイは行わない

## 構築手順書のフェーズ

| ファイル | 内容 |
|---|---|
| 00_overview | 全体の流れ（設計書 §12.2 の作成順序と B- の対応）、所要時間、事前に用意するもの、課金が始まる・止まるタイミングの一覧、IC- の関門一覧（IC- → 埋め込み先の B- → 不成立時の分岐）、欠番の説明（「40：欠番。拡張 EXT-01／EXT-09 で使用予定」「60：欠番。拡張 EXT-02 で使用予定」） |
| 10_azure-base | 事前準備（Azure サブスクリプション、ツールの導入（Azure CLI、Bicep、azd、PowerShell）、リソースプロバイダーの登録、モデルのクォータ確認）と、`deploy` による一括作成（RG、VNet・3 サブネット・NSG、NAT Gateway・PIP、Private DNS ゾーン 4 個、Log Analytics・Application Insights、Key Vault＋PE、Bastion Developer、踏み台 VM、予算アラート、学習者の RBAC）。ネットワーク・管理系の作成結果の確認。関門：IC-01（構築前）、IC-02、IC-08 |
| 20_snowflake | トライアルの作成（Standard または Enterprise、Azure Japan East。事前検証の結果を反映）、ウェアハウス・DB・スキーマ・ロール・サービスユーザー、サンプルデータの確認、管理 MCP サーバーの作成と `tools/list`、ネットワークルール・ポリシー（NAT の PIP のみ許可）、Resource Monitor、PAT の発行と Key Vault への投入（踏み台から）。関門：IC-03。任意の追加ステップ：Cortex Analyst（D-19、OPT-01） |
| 30_foundry | 一括作成に含まれる Foundry 部分の確認と理解：Foundry アカウント（パブリックアクセス無効、ネットワーク注入）、PE と名前解決（踏み台から）、プロジェクト、モデルデプロイ、監視接続、プレイグラウンドでのモデル単体の確認。関門：IC-09 |
| 40_data-search | 欠番（ファイルは作らない） |
| 50_workflow | 用語集の作成と同梱、MAF のワークフローのローカル実行 → 最小エージェントのデプロイ（踏み台から。関門：IC-05、IC-06、IC-07、IC-04）→ 実行 ID への Key Vault Secrets User の付与 → 本番ワークフローのデプロイ（`deploy-agent`）→ プレイグラウンドでの確認 |
| 60_m365 | 欠番（ファイルは作らない） |
| 70_test | 結合テスト（受け入れ基準 AC-01〜AC-15 に対応する T- の一覧、期待結果、確認方法）と任意確認 OPT-01。IC- は再掲しない（IC-04 は AC-07、IC-11 は AC-10 と共用） |
| 80_start-stop | 作業開始・終了の運用（`vm-start`／`vm-stop`、Bastion での接続）、学習日のチェックリスト、コストの確認手順（学習期間あたりの実費と試算の比較）。関門：IC-10 |
| 90_teardown-troubleshooting | 全削除（`destroy`。設計書 §12.4 の順序、Foundry と Key Vault のパージ、SAL 解放待ち、Snowflake の PAT 失効とサービスユーザーの無効化）、接尾辞を変えた再作成の確認、トラブルシューティング（症状 → 原因 → 対処）。関門：IC-11 |

## 手順の記述ルール

各手順に次の項目を記載：

- 手順 ID（B-xx-yy）、目的、前提となる手順 ID、所要時間の目安
- **操作する場所**：ローカル PC／踏み台 VM（Bastion 経由）／Azure ポータル／Foundry ポータル（踏み台のブラウザー）／Snowsight。閉域構成のため、毎回必ず明記。データプレーンの操作（Foundry・Key Vault へのアクセス、エージェントのデプロイ、シークレットの投入）は踏み台 VM から（R-N13）
- **ポータルでの操作**：メニューのパスを「>」でつなぎ、入力値はパラメータ ID で参照（例：`{P-NET-003}`）。ポータルで作成できないもの（Basic 構成＋VNet 注入など）は IaC を正とし、ポータルは確認手段として記載
- **CLI で同じ操作をする場合のコマンド**（Azure CLI、azd、Snowflake の SQL、REST）
- 期待される結果と確認方法
- **関門（IC-）**：該当する手順では、確認内容・解消する Q-・合否の判定方法・不成立時の分岐先（予備アドレス 172.16.x、`bundled` への切り替え、Responses API、Python コネクタ、代替モデルなど。要件定義書 §9.3）を記載し、結果を verification-log に追記する旨を書く
- よくある失敗と対処
- 【課金開始】【課金停止】の表記（該当する手順のみ）
- 画面の表記は変わりやすいため、確認日を付記。画面が手順と違う場合は CLI を正とする旨を明記

## パラメータシートの列

ParamID／カテゴリ／リソース種別／項目／値（既定値）／値の決め方・制約／層（学習期間常設・作業外停止。該当しないものは —）／参照する手順 ID／IaC の変数名／機密（Y・N。Y の場合は値を書かず、Key Vault のシークレット名を書く）／根拠 URL

- 学習期間の日数・1 日の作業時間、名前の接尾辞 `<sfx>`、モデル名・版・容量、予備アドレスもパラメータとして定義

## IaC・コードの要件

- Bicep のパラメータ名は、パラメータシートの「IaC の変数名」と一致させる
- 基点は公式テンプレート `11-private-network-basic-vnet`。参照元の URL、ライセンス、取り込み時のコミット、改変点（設計書 §6.7：ACR 無効化、NAT、Key Vault＋PE、踏み台・Bastion、監視、アドレス、命名）を明記
- `main.bicep` 1 本で全 Azure リソースを作成し、`modules/` に責務ごとに分割。接尾辞 `<sfx>` を変えた what-if が通ること（AC-11）。VM の管理者パスワードなどの秘密はパラメータファイルに書かず、実行時に入力（保存先は Q-21 の結論に従う）
- スクリプト（PowerShell と Bash の両方。共通：実行前の確認プロンプト、冪等性（何度実行しても同じ結果になること）、エラー時は即時停止、値はパラメータファイルから読む）：

| スクリプト | 実行場所 | 処理 |
|---|---|---|
| `deploy.ps1`／`deploy.sh` | ローカル PC | what-if → 確認 → `main.bicep` のデプロイ、所要時間の記録（AC-09） |
| `destroy.ps1`／`destroy.sh` | ローカル PC | 設計書 §12.4 の順序で全削除。Foundry アカウントと Key Vault のパージ、SAL 解放の待機とリトライ、残存リソースの確認（AC-10） |
| `vm-start.ps1`／`vm-start.sh` | ローカル PC | 踏み台 VM の起動 |
| `vm-stop.ps1`／`vm-stop.sh` | ローカル PC | 踏み台 VM の割り当て解除（停止のみでは課金継続） |
| `deploy-agent.ps1`／`deploy-agent.sh` | 踏み台 VM | 用語集の同梱、hosted agent のソースコードデプロイ（`remote_build`。失敗時は `bundled`）、実行 ID への Key Vault Secrets User の付与 |

- MAF のワークフロー：3 つの Executor（E1 同梱した用語集の参照 → E2 SQL 生成と Snowflake 管理 MCP サーバーの照会（`MCPStreamableHTTPTool`、PAT は Key Vault から MI で取得）→ E3 要約と参照元の明記）、設計書 §8 の安全策・タイムアウト・再試行、環境変数による設定（設計書 §6.6）、Application Insights へのトレース送信、ローカルでの実行方法。Cortex Analyst は `WORKFLOW_MODE` で切り替える任意機能
- 全ファイルの冒頭に「参考実装・デプロイ未検証・確認日」をコメントで記載
- シークレットのハードコードは禁止。Key Vault またはマネージド ID を使う

## 完了条件チェックリスト

- [ ] 設計書のすべてのリソース・設定が、手順 ID とパラメータ ID に対応している
- [ ] 手順書・パラメータシート・IaC の値と変数名が一致している
- [ ] 全手順に操作場所と確認方法がある
- [ ] IC-01〜IC-11 がすべて B- の関門として組み込まれ、不成立時の分岐先がある
- [ ] 一括作成 → 学習（踏み台の起動・停止）→ 全削除 → 接尾辞を変えた再作成の一巡が手順で追える
- [ ] 欠番（40・60）が 00_overview に明記され、拡張の手順を作っていない
- [ ] Snowflake の事前検証の結果が反映されている（未記入の項目は【仮定】として明記）
- [ ] CLAUDE.md §8 が確定したディレクトリ構成に更新されている
- [ ] 静的検証の結果（成功／失敗／未検証）が記録されている
- [ ] 【要確認】事項が一覧化され、verification-log と対応している
- [ ] 秘密情報の実値が含まれていない

## 完了時の報告

作成したファイルの一覧、静的検証の結果、実際に構築する前に確認すべき【要確認】事項の上位 5 件、想定されるコスト（学習期間あたり：基準 3 日・1 日のみ。参考として月換算を併記）を、短くまとめて報告してください。
