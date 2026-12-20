# プロンプト2 改訂の変更点一覧

- 対象：`tmp/prompt-2-build-guide-iac.md`（原本：`prompt-2-build-guide-iac.orig.md`）
- 作成日：2026-12-20
- 「§10-#」は outline-v2.md §10 の食い違い番号。「U-」はユーザー決定（1：欠番、2：main.bicep 1 本、3：スクリプト名、4：事前検証の入力追加）

## 1. 変更点

| # | 節 | 変更前 | 変更後 | 理由・根拠 ID |
|---|---|---|---|---|
| 1 | 冒頭 | プロンプト1の成果物のみを前提 | Snowflake 事前検証の結果を前提に追加。対象を現行構成に限定し、拡張は設計書 §14 へのリンクのみと明記 | U-4、EXT- |
| 2 | 成果物：構築手順書 | 00〜90（CLAUDE.md §8 の構成） | 00〜90、40・60 は欠番 | U-1、§10-#4、#6 |
| 3 | 成果物：IaC | main-persistent.bicep／main-ephemeral.bicep | main.bicep 1 本＋modules。テンプレート 11 の改変と明記 | U-2、§10-#8、D-09、D-14、ADR-008 |
| 4 | 成果物：スクリプト | start・stop・deploy-agent・publish-m365・purge | deploy・destroy（パージ含む）・vm-start・vm-stop・deploy-agent。publish-m365 は作らない | U-3、§10-#9、設計書 §12.1 |
| 5 | 成果物：Snowflake | 番号付きの SQL | Cortex Analyst を任意の別番号に分離 | D-19、R-F06 |
| 6 | 成果物：ワークフロー | Dockerfile または azure.yaml | ソースコードデプロイの定義（azure.yaml 等）。Dockerfile は作らない | §10-#5、D-04 |
| 7 | 成果物：サンプルデータ | data/glossary（サンプル） | `glossary.md`・`tables.md`、hosted agent に同梱する正本 | §10-#15、D-15、設計書 §7.3 |
| 8 | 成果物：更新 | 00_README、verification-log | 設計書 §7.3（同梱方式）、CLAUDE.md §8 を追加 | 指示（§8 の確定）、設計書 §7.3 |
| 9 | Step 0 | プロンプト1の成果物の整合性チェック | 事前検証の結果を入力に追加し、Q-・IC-03 と照合。未記入は【仮定】で進め IC-03 を関門に残す | U-4 |
| 10 | Step 1 | フェーズ・手順 ID・モジュール構成 | IC- の埋め込み先、スクリプトの引数と流れ、CLAUDE.md §8 の更新案、用語集の同梱方式（推奨：deploy-agent がコピー）を追加 | §10-#15、指示 |
| 11 | Step 4 | なし | 着手前に Q-15・Q-24・Q-27 を公式で再確認 | CLAUDE.md §7、Q-15、Q-24、Q-27 |
| 12 | Step 5 | Bicep・Python・shellcheck・PowerShell | Snowflake SQL の構文確認手段を追加。デプロイ対象から M365 を削除 | §10-#16 |
| 13 | 00_overview | 全体の流れ、所要時間、事前準備、課金開始 | 設計書 §12.2 との対応、課金停止、IC- 関門一覧、欠番の説明を追加 | U-1、IC- |
| 14 | 10_azure-base | M365 テナント、ピアリング、UDR、Storage、ACR を常設層で作成 | 事前準備（M365 なし、azd 追加、クォータ確認）＋deploy による一括作成（NAT、Key Vault＋PE、Bastion Developer、踏み台、DNS 4 個ほか）。IC-01・02・08 | §10-#1、D-01、D-07、D-10、D-12、D-13、D-20 |
| 15 | 20_snowflake | Business Critical、Private Link（PE→承認→DNS） | Standard／Enterprise、ネットワークポリシー（NAT の PIP）、MCP サーバー、PAT の発行と Key Vault 投入（踏み台）。IC-03。Cortex は任意 | §10-#2、D-05、D-16、D-19、D-20 |
| 16 | 30_foundry | 日次層：Firewall、各 PE、Cosmos DB、AI Search、capability host、接続 | 一括作成に含まれる Foundry 部分の確認と理解（PNA 無効、注入、PE、プロジェクト、モデル、監視接続）。IC-09 | §10-#3、D-02、D-03、D-17 |
| 17 | 40_data-search | Blob 配置、AI Search のインデックス | 欠番（EXT-01／EXT-09 で使用予定） | U-1、§10-#4、D-15 |
| 18 | 50_workflow | ローカル実行 → ACR へプッシュ → デプロイ → 確認 | 用語集の同梱、最小エージェントで IC-05・06・07・04、RBAC 付与、deploy-agent、プレイグラウンド確認 | §10-#5、D-04、D-06、D-20 |
| 19 | 60_m365 | M365 Copilot への公開 | 欠番（EXT-02 で使用予定） | U-1、§10-#6、D-06 |
| 20 | 70_test | T- の一覧 | AC-01〜15 と OPT-01。IC- は再掲しない（IC-04＝AC-07、IC-11＝AC-10） | 要件定義書 §10、outline-v2 §4.2 |
| 21 | 80_start-stop | 日次層の作成削除、Firewall の割り当て解除 | vm-start／vm-stop、学習期間あたりのコスト確認。IC-10 | §10-#7、D-09 |
| 22 | 90_teardown | 全削除（パージ含む） | destroy、§12.4 の順序、SAL 解放待ち、Snowflake の PAT 失効、接尾辞を変えた再作成。IC-11 | D-09、設計書 §12.4〜12.6 |
| 23 | 記述ルール：操作場所 | M365 管理センター／Copilot Chat を含む | 削除。Foundry ポータル（踏み台）を追加。データプレーン操作は踏み台からと明記 | §10-#14、R-N13 |
| 24 | 記述ルール：ポータル | ポータルの操作パス | ポータルで作成できないもの（Basic＋注入）は IaC を正とし、ポータルは確認手段 | ADR-008（選択肢 D） |
| 25 | 記述ルール：関門 | なし | IC- の確認内容・Q-・判定・分岐・verification-log 追記を追加 | 指示、要件定義書 §9.3 |
| 26 | パラメータシート「層」列 | 常設・日次 | 学習期間常設・作業外停止（該当なしは —）。学習日数・作業時間・`<sfx>`・モデル・予備アドレスをパラメータ化 | §10-#12、D-09、R-N04 |
| 27 | IaC 要件：参照元 | Standard 構成＋プライベートネットワークの公式サンプル | テンプレート 11 の URL・ライセンス・コミット・改変点（設計書 §6.7） | §10-#10、D-14、Q-27 |
| 28 | IaC 要件：Bicep | なし | main.bicep 1 本＋modules、`<sfx>` の what-if（AC-11）、VM パスワードは実行時入力（Q-21） | U-2、AC-11、Q-21 |
| 29 | IaC 要件：スクリプト | 日次層の作成削除、Firewall の割り当て解除、踏み台停止、パージ | 5 スクリプトの表（実行場所・処理）。確認プロンプト・冪等性は維持 | U-3、§10-#7、#9 |
| 30 | IaC 要件：MAF | AI Search 検索 → Snowflake MCP → 要約 | 同梱用語集 → SQL 生成＋管理 MCP（`MCPStreamableHTTPTool`、PAT は KV から MI）→ 要約＋参照元。Cortex は `WORKFLOW_MODE` | §10-#11、D-15、D-16、D-19、R-F05 |
| 31 | 完了条件 | 「起動 → 学習 → 停止 → 全削除 → 再構築」 | 「一括作成 → 学習（踏み台の起動・停止）→ 全削除 → 接尾辞を変えた再作成」。IC- の組み込み、欠番、事前検証、CLAUDE.md §8 の項目を追加 | D-09、U-1、U-4 |
| 32 | 完了時の報告 | 月額コスト（月 30 時間） | 学習期間あたり（基準 3 日・1 日のみ）＋参考の月換算 | §10-#13、R-N04 |

## 2. outline-v2 §10 の 16 件の反映先

| §10-# | 反映先（本表の #） |
|---|---|
| 1 | 14 |
| 2 | 15 |
| 3 | 16 |
| 4 | 2、17 |
| 5 | 6、18 |
| 6 | 2、19 |
| 7 | 21、29 |
| 8 | 3 |
| 9 | 4、29 |
| 10 | 27 |
| 11 | 30 |
| 12 | 26 |
| 13 | 32 |
| 14 | 23 |
| 15 | 7、10 |
| 16 | 12 |

## 3. 改訂側で決めたこと（ユーザー確認の候補）

| 項目 | 決定内容 | 代替 |
|---|---|---|
| 40 の欠番の拡張先 | EXT-01／EXT-09（AI Search は Standard 構成と RAG で使う） | EXT-09 のみ |
| main.bicep の実行単位 | 10 で 1 回実行し、Foundry 部分は 30 で確認・解説 | main.bicep にモジュール単位の有効化フラグを持たせ、フェーズごとに段階実行 |
| PAT の発行・投入の置き場 | 20_snowflake の末尾（Key Vault と踏み台が 10 で作成済みのため） | 50_workflow の冒頭 |
| 用語集の同梱方式 | Step 1 で決定（推奨：deploy-agent がデプロイ直前にコピー、コピー先は .gitignore） | シンボリックリンク、`app/workflow/` を正本にする |
| Key Vault Secrets User の付与 | deploy-agent に含める | 手順書の手作業（実行 ID が判明してから） |
