# 構築手順書 00：全体の流れ

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 構築手順書（03_build）の入口：全体の流れ、所要時間、事前に用意するもの、課金が始まる・止まるタイミング、関門（IC-）の一覧、欠番、文書の読み方、ファイル一覧、一巡の流れ |
| 対象の構成 | 現行構成のみ（Basic 構成＋VNet 注入、単一 VNet＋NAT Gateway、Foundry PE＋Key Vault PE、Private DNS ゾーン 4 個、Bastion Developer＋Windows 踏み台、hosted agent のソースコードデプロイ、Snowflake トライアル＋ネットワークポリシー、プレイグラウンドでの利用）。拡張（EXT-）の手順は作らない（[設計書 §14](../02_design.md)） |
| 参照元 | [要件定義書](../01_requirements.md)（R-、§8 コスト、§9.2 Q-、§9.3 IC-、§10 AC-）、[設計書](../02_design.md)（§12.2 作成順序、§12.4 全削除順序）、[ADR](../adr/)（D-） |
| 参照先 | 本フォルダーの各手順書（B-、T-）、[パラメータシート](../04_parameters/parameter-sheet.md)（P-）、[裏取りログ](../99_verification-log.md)（V-、IC- の結果） |
| 確認日 | 2026-12-20 |

## 2. 文書の読み方

### 2.1 ID と参照

| 表記 | 意味 |
|---|---|
| `B-xx-yy` | 構築手順。`xx` はファイル番号（10・20・30・50・80・90） |
| `T-NN`、`OPT-01` | 結合テスト（[70_test.md](70_test.md)）。AC-（受け入れ基準）に対応 |
| `IC-NN` | 構築初日の確認項目（関門）。該当する B- に埋め込み、不成立時は代替へ分岐 |
| `{P-XXX-NNN}` | パラメータシートの値の参照。手順書には値を直接書かず、[パラメータシート](../04_parameters/parameter-sheet.md) を正とする |
| `<...>` | 学習者ごとの値・秘密情報のプレースホルダー（`<sfx>`、`<subscription-id>`、`<nat-pip>` など）。実値を文書・リポジトリ・チャットに書かない |
| 【要確認：Q-xx】【推測：Q-xx】 | 構築時に確かめる事項（[要件定義書 §9.2](../01_requirements.md)） |
| 【課金開始】【課金停止】 | その手順で課金が始まる・止まる |

### 2.2 操作する場所の凡例

| 表記 | 場所 | 操作の範囲 |
|---|---|---|
| ローカル PC | 学習者の自宅 PC（Windows／macOS・Linux）の CLI | 管理プレーン（ARM）：一括作成・全削除・踏み台の起動停止・確認。データプレーンは不可（PNA 無効） |
| Azure ポータル | ローカル PC のブラウザー | 確認、Bastion での接続、コスト分析 |
| 踏み台 VM（Bastion 経由） | Windows 踏み台の PowerShell 7 | 閉域リソースのデータプレーン：Key Vault へのシークレット投入、エージェントのデプロイ、名前解決の確認（R-N13） |
| Foundry ポータル（踏み台のブラウザー） | 踏み台の Edge | プレイグラウンド、エージェントの確認 |
| Snowsight | ブラウザー（自宅 PC。PAT の発行だけは踏み台の Edge） | Snowflake の設定・確認 |

- コマンドはローカル PC が macOS・Linux なら Bash 版（`scripts/*.sh`）、Windows なら PowerShell 版（`scripts/*.ps1`、PowerShell 7.4 以上）。踏み台は Windows のため PowerShell 版
- 画面の表記（メニュー名）は 2026-12-20 時点。画面が手順と違う場合は CLI を正とする（各手順書の冒頭にも記載）

## 3. 全体の流れ

### 3.1 設計書 §12.2 の作成順序と B- の対応

| 設計書 §12.2 の順 | 内容 | 手順 ID | 操作する場所 |
|---|---|---|---|
| 準備 | ツール、サインイン、公式の再確認、クォータ、パラメータ | [B-10-01〜B-10-05](10_azure-base.md) | ローカル PC |
| 0 | 既存トライアル・オブジェクトの確認（未作成なら `snowflake/sql/` で作成） | [B-20-01〜B-20-04](20_snowflake.md) | Snowsight（Azure と並行可） |
| 1〜6 | プロバイダー登録、RG、ネットワーク、DNS、監視、Foundry 一式、Key Vault、踏み台、Bastion、学習者の RBAC、予算 | [B-10-02](10_azure-base.md)（プロバイダー）、[B-10-06](10_azure-base.md)（一括作成）、[B-10-07](10_azure-base.md)・[B-30-01〜B-30-04](30_foundry.md)（確認） | ローカル PC |
| — | 踏み台への接続と作業環境 | [B-10-08](10_azure-base.md) | 踏み台 VM |
| 7 | ネットワークルールの値を NAT の PIP に `ALTER`、ポリシー適用の確認 | [B-20-05](20_snowflake.md) | Snowsight |
| 8 | 踏み台で PAT を発行し Key Vault に投入、`tools/list` | [B-20-06](20_snowflake.md) | 踏み台 VM |
| — | 名前解決、プレイグラウンドでのモデル単体の確認 | [B-30-02](30_foundry.md)、[B-30-05](30_foundry.md) | 踏み台 VM |
| 9 | hosted agent のデプロイ（最小 diag → 本番 sql） | [B-50-01〜B-50-03](50_workflow.md)、[B-50-06](50_workflow.md) | 踏み台 VM |
| 10 | 実行 ID に Key Vault Secrets User を付与、反映待ち、送信元 IP の確認 | [B-50-04](50_workflow.md)、[B-50-05](50_workflow.md) | 踏み台 VM |
| 11 | プレイグラウンドで確認 | [B-50-07](50_workflow.md) | Foundry ポータル（踏み台） |
| — | 結合テスト（AC-01〜AC-15）と任意確認 | [T-01〜T-15、OPT-01](70_test.md) | 各所 |
| — | 学習期間中の運用 | [B-80-01〜B-80-04](80_start-stop.md) | ローカル PC、踏み台 VM |
| 全削除 1〜13 | hosted agent 削除 → Azure の全削除・パージ → Snowflake の後片付け | [B-90-01〜B-90-03](90_teardown-troubleshooting.md) | 踏み台 VM、ローカル PC、Snowsight |
| 再作成 | 接尾辞を変えた what-if と再作成の流れ | [B-90-04](90_teardown-troubleshooting.md) | ローカル PC |

### 3.2 一巡の流れ（一括作成 → 学習 → 全削除 → 再作成）

| 段階 | 手順 | 要点 |
|---|---|---|
| 1 一括作成 | B-10 → B-20 → B-30 → B-50 → 70（T-） | `deploy` 1 本で Azure を作成し、Snowflake は既存トライアルを再利用。関門（IC-）を順に通す |
| 2 学習（毎日） | B-80-01（`vm-start`）→ 学習 → B-80-02（`vm-stop`）。B-80-03 のチェックリスト、2 日目に B-80-04 | 踏み台だけを割り当て解除。他は常設（D-09） |
| 3 全削除（最終日） | B-90-01（hosted agent 削除）→ B-90-02（`destroy`）→ B-90-03（Snowflake） | RG のタグ `managedBy` を検証してから削除。パージ、SAL 解放待ち、Log Analytics の完全削除を含む。予算は残す |
| 4 再作成の確認・再学習 | B-90-04（接尾辞を変えた what-if）→ 再学習時は B-10-05 から | Snowflake のオブジェクトは残してあり、サービスユーザーの再有効化、ルールの値の置換、PAT の再発行で再開 |

## 4. 所要時間

| ファイル | 手順 | 目安 | 備考 |
|---|---|---|---|
| [10_azure-base.md](10_azure-base.md) | B-10-01〜B-10-08 | 約 3 時間（うち `deploy` 60 分以内、踏み台の準備 45 分） | `deploy` の時間は【推測：Q-01】。実測を記録（AC-09） |
| [20_snowflake.md](20_snowflake.md) | B-20-01〜B-20-06 | 約 55 分（新規トライアルの場合は＋20 分） | B-20-01〜B-20-04 は Azure と並行可。B-20-05 は B-10-07 の後、B-20-06 は B-10-08 の後 |
| [30_foundry.md](30_foundry.md) | B-30-01〜B-30-05 | 約 35 分 | — |
| [50_workflow.md](50_workflow.md) | B-50-01〜B-50-07 | 約 95〜115 分 | `remote_build` が失敗し `bundled` に切り替える場合は追加 |
| [70_test.md](70_test.md) | T-01〜T-15（T-10・T-11・T-13 を除く） | 約 2〜3 時間 | T-10・T-11 は全削除時、T-13 は作業終了時 |
| [80_start-stop.md](80_start-stop.md) | B-80-01〜B-80-04 | 毎日 10〜15 分（コスト確認の日は＋15 分） | 起動から接続まで 5 分の目安は【推測：Q-25】 |
| [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) | B-90-01〜B-90-04 | 約 1〜1.5 時間 | SAL 解放待ち（`destroy` の待機上限 30 分 `{P-OPS-012}`）を含む【推測：Q-11】 |

- 初回の構築（B-10〜B-50）は合計で約 6〜7 時間の見込み【推測：Q-01】。要件定義書 §8.1 の「1 日のみ」の試算（構築 2 h）は手順に慣れた再作成時の想定で、初回は 2 日に分けるのが現実的

## 5. 事前に用意するもの

| # | もの | 条件・注意 | 関連 |
|---|---|---|---|
| 1 | Azure の従量課金サブスクリプション | 学習者が Owner。既定の Entra テナントを使用（M365 ライセンス不要） | D-01、`{P-RBAC-004}` |
| 2 | ローカル PC と CLI | Azure CLI、Bicep CLI、Git。Windows は PowerShell 7.4 以上、macOS・Linux は Bash と jq | [B-10-01](10_azure-base.md)、`{P-TOOL-001}`〜`{P-TOOL-006}` |
| 3 | Snowflake トライアル | 事前検証で作成済みの Enterprise トライアル（Azure Japan East）を再利用。**期限 2027-01-19**（`{P-SF-005}`）までに構築・学習・全削除を完了。期限後は新しいトライアルまたはカード登録 | RK-06、IC-03、[B-20-01](20_snowflake.md) |
| 4 | Snowflake 管理者ユーザー | Snowsight＋MFA（`{P-SF-004}`）。踏み台の Edge でもサインインする（PAT の発行） | [B-20-06](20_snowflake.md) |
| 5 | パスワードマネージャー | 踏み台 VM の管理者パスワード（`{P-VM-008}`）の生成・保存 | [設計書 §5.5](../02_design.md) |
| 6 | 予算の通知先メールアドレス | `deploy` の実行時に入力（`{P-COST-006}`） | R-N06 |
| 7 | 接尾辞 `<sfx>` | 英小文字・数字 1〜10 文字。再作成ごとに変える（`{P-GEN-004}`） | [B-10-05](10_azure-base.md) |
| 8 | リポジトリへのアクセス | ローカル PC と踏み台の両方でクローン | [B-10-08](10_azure-base.md) |
| 9 | 学習期間の計画 | 基準 3 日（`{P-OPS-001}`）、1 日 5 時間（`{P-OPS-003}`）。PAT の有効期限は 7 日（`{P-SF-031}`） | [要件定義書 §8](../01_requirements.md) |

## 6. 課金が始まる・止まるタイミング

| 手順 | 区分 | 対象 | 止め方 |
|---|---|---|---|
| [B-10-06](10_azure-base.md) | 【課金開始】 | NAT Gateway・PIP、PE × 2、Private DNS ゾーン × 4、Key Vault（操作）、Log Analytics（5 GB/月まで無料）、踏み台 VM（作成直後は起動状態）・OS ディスク | B-90-02（全削除） |
| [B-80-01](80_start-stop.md) | 【課金開始】 | 踏み台 VM の計算（毎日の起動） | B-80-02 |
| [B-80-02](80_start-stop.md) | 【課金停止】 | 踏み台 VM の計算（割り当て解除。ディスクは継続） | — |
| [B-20-03](20_snowflake.md) | 消費開始 | Snowflake ウェアハウス（トライアルの無償残高から。60 秒で自動停止） | B-90-03（ルールをダミー IP、PAT 失効）。トライアルは期限で停止 |
| [B-30-05](30_foundry.md) | 【課金開始】 | gpt-5.4-mini のトークン（呼び出し時のみ） | B-90-02 |
| [B-50-03](50_workflow.md) | 【課金開始】 | hosted agent のセッション（vCPU・メモリ。アイドル 15 分で自動終了） | B-90-01（エージェント削除） |
| [B-20-07](20_snowflake.md)（任意） | 【課金開始】 | Cortex Analyst（カード登録時から。Budgets で上限） | 使わなければ 0 |
| [B-90-01](90_teardown-troubleshooting.md) | 【課金停止】 | hosted agent | — |
| [B-90-02](90_teardown-troubleshooting.md) | 【課金停止】 | Azure の全リソース（予算は残るが課金なし） | — |

- 試算：学習期間 3 日で Azure 約 1,907 円、1 日のみで約 694 円（Snowflake はトライアル中 0 円）。内訳と前提は [要件定義書 §8](../01_requirements.md)、実費との比較は [B-80-04](80_start-stop.md)

## 7. 関門（IC-）の一覧

| IC- | 確認内容 | 解消する Q- | 埋め込み先 | 不成立時の分岐 |
|---|---|---|---|---|
| IC-01 | Basic＋VNet 注入＋hosted agent の公式の明記 | Q-02 | [B-10-03](10_azure-base.md) | 記載なし → IC-06 で実機確認。非対応 → EXT-01 を検討 |
| IC-02 | テンプレート 11 改変版の作成成功と所要時間 | Q-01、Q-12、Q-13 | [B-10-06](10_azure-base.md) | アドレスエラー → 予備アドレス 172.16.x。一時的エラー → 再実行 |
| IC-03 | Snowflake トライアルの残り確認（①期限・残高、②既存オブジェクト、③ルールの NAT PIP 化、④踏み台からの PAT 投入と `tools/list`） | Q-04、Q-36 | [B-20-01](20_snowflake.md)（①）、[B-20-02〜B-20-04](20_snowflake.md)（②）、[B-20-05](20_snowflake.md)（③）、[B-20-06](20_snowflake.md)（④） | 期限切れ → 新しいトライアル（Q-37）またはカード登録。オブジェクト未作成 → `snowflake/sql/` で作成 |
| IC-04 | hosted agent の送信元 IP＝NAT の PIP（AC-07・T-07 と共用） | Q-06 | [B-50-05](50_workflow.md) | 出口 IP の調査 |
| IC-05 | ソースコードデプロイ（`remote_build`）の成功 | Q-07 | [B-50-03](50_workflow.md) | `bundled` に切り替え |
| IC-06 | 最小エージェントがプレイグラウンドで応答 | Q-02、Q-03 | [B-50-03](50_workflow.md) | Responses API で呼ぶ／EXT-01 |
| IC-07 | 実行 ID の特定、Key Vault Secrets User の付与、PE 経由の到達 | Q-08 | [B-50-04](50_workflow.md) | 付与先・反映待ち・DNS リンクの確認 |
| IC-08 | Windows smalldisk イメージで踏み台を作成 | Q-10 | [B-10-06](10_azure-base.md)（事前確認 [B-10-04](10_azure-base.md)） | 別の smalldisk SKU。不可なら通常イメージ（127 GiB ディスク）と単価の確認 |
| IC-09 | gpt-5.4-mini のデプロイとクォータ | Q-14 | [B-30-04](30_foundry.md)（事前確認 [B-10-04](10_azure-base.md)） | 容量 10 に下げる／代替モデル gpt-5.4-nano（`{P-AIF-021}`） |
| IC-10 | Private DNS ゾーンの課金が日割りか | Q-09 | [B-80-04](80_start-stop.md) | 運用は変えない（影響は最大約 300 円） |
| IC-11 | 全削除（パージ・SAL 解放）の完了（AC-10・T-10 と共用） | Q-11 | [B-90-02](90_teardown-troubleshooting.md) | `destroy` が待機上限 30 分（`{P-OPS-012}`）で打ち切ったら、時間をおいて再実行（冪等） |

- 結果はすべて [裏取りログ](../99_verification-log.md) に追記し、対応する Q- の状態を更新（[要件定義書 §9.3](../01_requirements.md)）

## 8. ファイル一覧

| ファイル | 内容 | 手順 ID | 関門 |
|---|---|---|---|
| [00_overview.md](00_overview.md) | 本書。全体の流れ | — | — |
| [10_azure-base.md](10_azure-base.md) | 事前準備と Azure の一括作成、作成結果の確認、踏み台の準備 | B-10-01〜B-10-08 | IC-01、IC-02、IC-08 |
| [20_snowflake.md](20_snowflake.md) | Snowflake トライアル、オブジェクト、MCP サーバー、ネットワークルール・ポリシー、PAT の発行と Key Vault 投入、（任意）Cortex Analyst | B-20-01〜B-20-07 | IC-03 |
| [30_foundry.md](30_foundry.md) | Foundry 部分の確認（アカウント、PE と名前解決、プロジェクト、監視接続、モデル）、プレイグラウンドでのモデル単体の確認 | B-30-01〜B-30-05 | IC-09 |
| 40 | **欠番**。拡張 EXT-01／EXT-09 で使用予定（Standard 構成、AI Search による用語集の RAG） | — | — |
| [50_workflow.md](50_workflow.md) | 用語集の同梱、ローカル実行、最小エージェント（diag）、実行 ID と RBAC、送信元 IP、本番ワークフロー（sql）、プレイグラウンドでの確認 | B-50-01〜B-50-07 | IC-04、IC-05、IC-06、IC-07 |
| 60 | **欠番**。拡張 EXT-02 で使用予定（M365 Copilot Chat・Teams への公開） | — | — |
| [70_test.md](70_test.md) | 結合テスト（AC-01〜AC-15 に対応する T-01〜T-15）と任意確認 OPT-01 | T-01〜T-15、OPT-01 | IC- は再掲しない（IC-04＝T-07、IC-11＝T-10） |
| [80_start-stop.md](80_start-stop.md) | 作業の開始・終了、学習日のチェックリスト、コストの確認 | B-80-01〜B-80-04 | IC-10 |
| [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) | 全削除、Snowflake の後片付け、再作成の確認、トラブルシューティング | B-90-01〜B-90-04 | IC-11 |

関連する成果物：

| 区分 | 場所 |
|---|---|
| パラメータシート | [docs/04_parameters/](../04_parameters/parameter-sheet.md) |
| IaC | [infra/bicep/](../../infra/bicep/)（出典・改変点は [NOTICE.md](../../infra/bicep/NOTICE.md)） |
| スクリプト | [scripts/](../../scripts/)（deploy、destroy、vm-start、vm-stop、deploy-agent。`.ps1` と `.sh`） |
| Snowflake の SQL | [snowflake/sql/](../../snowflake/sql/) |
| ワークフロー | [app/workflow/](../../app/workflow/README.md) |
| 用語集・データ定義 | [data/glossary/](../../data/glossary/) |

## セルフチェック（完了条件チェックリストのうち本書の分）

| # | 完了条件 | 結果 |
|---|---|---|
| 1 | 設計書 §12.2 の作成順序と B- の対応 | 済：§3.1 |
| 2 | 所要時間、事前に用意するもの、課金の開始・停止の一覧 | 済：§4、§5、§6 |
| 3 | IC-01〜IC-11 がすべて B- に埋め込まれ、不成立時の分岐がある | 済：§7（各手順書の関門の記載と一致） |
| 4 | 一括作成 → 学習 → 全削除 → 接尾辞を変えた再作成の一巡が追える | 済：§3.2 |
| 5 | 欠番（40・60）の明記、拡張の手順を作っていない | 済：§8 |
| 6 | 文書の読み方（操作場所の凡例、`{P-XXX-NNN}`、確認日） | 済：§2 |
| 7 | 秘密情報の実値なし | 済 |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
