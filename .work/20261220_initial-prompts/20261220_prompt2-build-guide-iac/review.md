# 独立レビュー：プロンプト2 成果物（構築手順書・パラメータシート・IaC）

- レビュー日：2026-12-20／担当：独立レビュー（ファイルは編集していない）
- 対象：`docs/03_build/*.md`、`docs/04_parameters/parameter-sheet.{md,csv}`、`infra/bicep/`、`scripts/`、`snowflake/sql/`、`app/workflow/`、`data/glossary/`。突き合わせた文書：`CLAUDE.md`、指示書、`docs/01_requirements.md`、`docs/02_design.md`、`docs/adr/`、`docs/99_verification-log.md`
- 機械検査：scratchpad の `review/check.py`（B- 節の必須項目、`{P-}` 参照の存在、【要確認】【推測】の Q- 番号、`.work/` 参照、経緯の表現、相対リンク）。あわせてシートの「IaC の変数名」と Bicep・スクリプト・yaml・コード・SQL の実物を照合

## 1. 機械検査の結果（要約）

| 検査 | 結果 |
|---|---|
| 未定義の `{P-XXX-NNN}` 参照（docs・コード全体） | 0 件 |
| CSV と md の ParamID の一致 | 一致（224 件ずつ） |
| シートの `param:` の既定値と `main.bicepparam` | 不一致 0 件 |
| シートの `script:`／`env:`／`yaml:`／`azdenv:`／`code:`／`sql:` の名前が実物にあるか | すべてある |
| `output:` の名前と `main.bicep` の output | 一致（natPublicIp、resourceGroupName、aiAccountName、projectName、projectEndpoint、projectResourceId、keyVaultName、keyVaultUri、keyVaultId、vmName） |
| デプロイ名 `deploy-fdylab-jpe`、`FDYLAB_SUFFIX`、ツール名 `fdylab_sql`、PAT 名 `FDYLAB_AGENT_PAT`、シークレット名 `snowflake-pat`、エージェント名 `agent-fdylab-sql`、azd 環境名 `fdylab`、スパン名 `fdylab.e1〜e3` | 手順書・スクリプト・yaml・SQL・コードで一致 |
| 相対リンク切れ（全 md） | 0 件 |
| docs・README から `.work/` への参照 | 0 件 |
| 本文の修正の経緯の表現 | 0 件（ヒットは「作成後に変更不可」「用語集を修正した場合」など仕様の記述のみ） |
| 秘密情報らしい実値（IP、メール、JWT、GUID） | 0 件（GUID は組み込みロールの定義 ID のみ） |
| 03_build の B- 節で必須項目の欠落 | B-10-03（確認方法の見出しなし。関門表で代替）、B-20-07（CLI なし）、B-80-03（確認方法・CLI なし。チェックリストのため）、B-90-03（確認方法の見出しなし。表で代替）。T- 節は形式が別で、目的・前提・所要時間の行が全件ない |
| 【要確認】【推測】で Q- 番号のないもの（03_build ほか） | 12 件（下表 M-01） |

## 2. 指摘一覧

### 2.1 重大度：高

| # | ファイル:行 | 問題 | 修正案 |
|---|---|---|---|
| H-01 | `app/workflow/.gitignore:3,5`、`scripts/deploy-agent.{ps1,sh}`（用語集コピー・`packages/` 作成）、`docs/03_build/50_workflow.md:73-80` | 用語集のコピー先 `glossary/` と bundled 用の `packages/` を `app/workflow/.gitignore` で除外しているが、`azd deploy`（azure.ai.agent のソースコード zip 化）が `.gitignore` を尊重して除外するかが未調査（Learn の deploy-hosted-agent-code・クイックスタートに記載なし。R1 調査にもなし）【推測】。除外される場合、`main.py` は起動時に `load_glossary` で失敗し（diag も含め全モード起動不可）、IC-05 の分岐先 `bundled` も依存が入らず失敗する。同梱方式（D-15、設計書 §7.3）と IC-05 の代替の両方が同時に崩れる | ①Q- を新設（azd の zip に含めるファイルの規則。`.gitignore`／`.azdignore` の扱い）し、B-50-03 に確認手順を追加：デプロイ後に `azd ai agent code download agent-fdylab-sql --zip --dest <tmp>`（Learn 記載のコマンド）で zip に `glossary/*.md`（bundled 時は `packages/`）が含まれることを確認。②不成立時の分岐（例：Git 除外はルート `.gitignore` の `app/workflow/glossary/` 指定に移し、azd 用の除外ファイルで明示的に含める、または REST で自作 zip をアップロード）を記載。③00_overview の IC 一覧・verification-log に紐付け |

### 2.2 重大度：中

| # | ファイル:行 | 問題 | 修正案 |
|---|---|---|---|
| M-01 | `docs/03_build/10_azure-base.md:84,213,294`、`20_snowflake.md:354`、`50_workflow.md:167`、`70_test.md:280,570`、`80_start-stop.md:212,213`、`90_teardown-troubleshooting.md:105,136`、`app/workflow/README.md:131` | 【要確認】【推測】に Q- 番号がない（CLAUDE.md §7、要件 §9.2 の規約「すべて Q- 番号付き」に違反）。Q-45（クリップボード）、Q-46（監査ログ列名）、Q-47（gitleaks）、Q-48（Snowsight メニュー名）は新設済みだが本文に未反映 | 20:354→【要確認：Q-45】、70:280→Q-46、70:570→Q-47、10:213・90:105→Q-48 相当（Snowsight 限定のため Q-48 を「ポータルの画面名」に広げるか新設）、残り（jq の winget ID、`build-params --stdout` 形式、チェックポイント保存先、Cost Management API、コスト反映遅延、RG 削除の依存解決、README §7）は Q- を新設または既存 Q-（Q-18 等）に寄せる |
| M-02 | `docs/99_verification-log.md:78`、`docs/02_design.md:1206` | Q- の範囲が「Q-01〜Q-44」のまま（要件 §9.2 は Q-48 まで） | 「Q-01〜Q-48」に更新 |
| M-03 | `docs/03_build/00_overview.md:80` と `:128`、`90_teardown-troubleshooting.md:161`、`01_requirements.md:438`、`02_design.md` §12.2 図 d6・§12.4 順 6 | SAL 待ちの上限が混在：`destroy` は 30 分（`{P-OPS-012}`）、00_overview §4 も 30 分だが、同じ 00_overview の IC-11 分岐・要件 IC-11・設計書は「最大約 20 分」。90 の分岐「30 分で解放されない → 最大約 20 分おいて再実行」も読み手が混乱する（既知の §12.4 差異の波及。00_overview 内部でも矛盾） | 設計書 §12.4・要件 IC-11 を「目安約 20 分、スクリプトの待機上限 30 分（P-OPS-012）」に統一し、00_overview:128 と 90:161 の分岐を「`destroy` が 30 分で打ち切ったら、時間をおいて再実行」に揃える |
| M-04 | `docs/02_design.md:1015`（§12.4 順 13）、`:1049`（§12.8） | 既知（サービスユーザー無効化が任意 vs `90_teardown.sql` は既定で無効化）に加え、同じ行の「継続利用しない場合はアカウント解約」が `90_teardown.sql:6`・B-90-03 の「トライアルは画面から解約できない」と矛盾。「再学習時はルールの値の変更だけで再開できる」も、実際は `02` での再有効化と PAT 再発行が必要（B-90-04 の流れ）で不正確 | 設計書 §12.4 順 13・§12.8 を「PAT 失効、サービスユーザー無効化、ルールのダミー IP 化。トライアルは期限で停止（画面から解約不可）。再学習時は 02 の再有効化、ルール値の置換、PAT 再発行」に揃える |
| M-05 | `docs/02_design.md` §12.4 順 8〜11 と `scripts/destroy.{sh,ps1}`（既知） | 設計書は 8〜11 を個別削除だが `destroy` は RG 一括削除。90 の対応表で説明済みだが設計書側が未追随 | 設計書 §12.4 を「8〜12：RG 一括削除（委任サブネットは 6 で先に削除）」に改訂 |
| M-06 | `docs/03_build/10_azure-base.md:509-552`（B-10-08）と `scripts/lib/common.ps1:23-26,48-52`、`scripts/deploy-agent.ps1:28,40` | `deploy-agent` は踏み台で `Assert-Tool`（`az bicep version`）と `az bicep build-params` を実行するが、B-10-08 の踏み台ツール導入に Bicep CLI がない（Azure CLI の自動導入に頼る形になり、`az bicep version` が未導入時に非 0 を返せば `deploy-agent` が冒頭で停止）【推測】。Bash 版は踏み台に `jq` も必要 | B-10-08 の導入コマンドに `az bicep install` と確認 `az bicep version` を追加し、50 §2.1 の前提にも記載 |
| M-07 | `docs/04_parameters/parameter-sheet.{csv:150,md:277}`（P-SF-035＝`AZURE_US`）と `snowflake/sql/51_optional_cortex_analyst.sql:16-17`（`'ANY_REGION'`） | クロスリージョン推論の値が不一致。SQL のコメント「Azure 向けの地域値」と書きながら値は `ANY_REGION`。B-20-07 は P-SF-035 を値として参照していない | どちらかに統一（データ所在の方針 R-N08 から `AZURE_US` を既定にするなら SQL を `'AZURE_US'` に、`ANY_REGION` ならシートを修正）。B-20-07 手順 2 に `{P-SF-035}` を明記 |
| M-08 | `docs/03_build/30_foundry.md:246` | 「`AZURE_AI_MODEL_DEPLOYMENT_NAME`（`{P-APP-012}`。`deploy-agent` の定数）も同じ名前にそろえる」とあるが、実装はパラメータファイルの `modelName` から導出（`deploy-agent.sh:64`、シート P-APP-012）。手作業は不要で、記述が実物と不一致 | 「`deploy-agent` がパラメータファイルの `modelName` から自動で設定するため追加作業は不要（ローカル実行 B-50-02 の環境変数だけ変える）」に修正。50_workflow.md:124 の固定値 `gpt-5.4-mini` と 30:221,280 の固定値も `{P-AIF-015}` 参照に |
| M-09 | `docs/03_build/70_test.md` T-01〜T-15 | 手順の記述ルール（目的・前提・所要時間・操作場所・確認方法・CLI）に対し、T- 節は「目的」「所要時間」の行が全件なく、T-01・T-03・T-09 は CLI がない（T-09 は確認方法の見出しもない）。指示書 70 の要求（T- の一覧、期待結果、確認方法）は満たすが、全手順共通ルールの観点では欠落 | 各 T- の表に「目的」「所要時間の目安」を追加（T-01・T-03 は目視のため CLI 欄に「該当なし（Responses API の代替は `azd ai agent invoke`）」と明記） |
| M-10 | 完了条件 #9、`docs/99_verification-log.md` | 静的検証の結果（bicep build/lint、py_compile・unittest、shellcheck、PSScriptAnalyzer・構文、sqlfluff の未対応 4 本）が `.work/.../progress.md` のログにしかなく、正本側（verification-log 等）に記録がない。progress の Step 5 も「未着手」 | Step 5 を実施し、verification-log（または 00_overview / NOTICE）に「ツール・版・対象・結果（成功／失敗／未検証）」の表を追加。sqlfluff が parse できない 05/09/51/90 は「未検証（構文非対応）」と明記 |
| M-11 | `app/workflow/azure.yaml:28` | `entryPoint: main.py`（文字列）。Learn の例は配列（`- python`／`- main.py`）。Q-40 で要確認として扱い済みだが、IC-05 不成立時の分岐（`azd ai agent init` の生成内容に合わせる）以外に既定を公式例へ寄せる選択肢がある | 公式例どおり配列表記を既定にし、文字列を代替として Q-40 に記録（または現状維持なら Q-40 に Learn の例と差がある旨を追記） |

### 2.3 重大度：低

| # | ファイル:行 | 問題 | 修正案 |
|---|---|---|---|
| L-01 | `docs/03_build/70_test.md` T-11、`90_teardown-troubleshooting.md` B-90-04 | T-11 は `deploy` を使うが、what-if 前にパスワード・メールの入力が必要なことを書いていない（B-90-04 には記載あり） | T-11 の手順 2 に「パスワード・メールはダミー値でよい（B-90-04 の表）」を追記 |
| L-02 | `snowflake/sql/90_teardown.sql:12` | `REMOVE PROGRAMMATIC ACCESS TOKEN` は PAT が既に失効・存在しないとエラーになり得て、第 1 部の再実行が冪等でない（B-90-03 の失敗表で対処は記載） | 先に `SHOW USER PROGRAMMATIC ACCESS TOKENS` で存在を確認する旨をコメントに追記 |
| L-03 | `scripts/deploy-agent.{sh:146,ps1:141}`、`app/workflow/workflow/diag.py:51` | 反映待ちの判定 `status: pat=ok` は `pat=ok mcp=ng` でも一致し「成功」で終了する（意図は PAT の判定だが、ログの文言が MCP 成功と誤読されやすい） | 成功ログに mcp の結果（ok/ng）も表示するか、`mcp=ng` の場合は警告を出す |
| L-04 | `infra/bicep/main.bicep:73` | `budgetStartDate` が `utcNow` 既定のため、月をまたいで `deploy` を再実行すると予算の開始日が変わる（予算 API が開始日の変更を拒否する可能性）【推測】 | B-10-06 の失敗表の「予算の作成エラー」に月またぎの再実行を追記、または開始日をパラメータで固定可能に |
| L-05 | `docs/04_parameters/parameter-sheet.csv`（P-KV-007 `var:keyVaultEnablePurgeProtection（省略）`） | IaC の変数名に実在しない var 名を記載（Bicep は省略しているため var がない） | 「—（指定しない）」に修正 |
| L-06 | `docs/03_build/10_azure-base.md:252` | smalldisk の代替例 `2025-datacenter-azure-edition-smalldisk` は Azure Edition（Trusted Launch／Gen2 前提）で、現在の VM 定義（securityProfile なし）でそのまま作成できるか未確認【推測】 | 代替 SKU に切り替える場合の注意（セキュリティの種類）を Q-10 に追記 |
| L-07 | `docs/03_build/20_snowflake.md` B-20-07 手順 5 | `azure.yaml` のコメントを外す（コミットしない）運用で、`git status` が clean でなくなる。sql に戻したときに戻す手順がない | 手順 6 に「比較後は `azure.yaml` の変更を `git restore` で戻す」を追記 |

件数：高 1、中 11、低 7（計 19）。

## 3. 完了条件チェックリストの判定

| # | 完了条件 | 判定 | 根拠 |
|---|---|---|---|
| 1 | 設計書のすべてのリソース・設定が、手順 ID とパラメータ ID に対応している | 済 | 設計書 §3.1・§3.2 の全リソースが Bicep・SQL にあり、シート 224 件が B- を参照。未定義の P- 参照 0 件 |
| 2 | 手順書・パラメータシート・IaC の値と変数名が一致している | 一部 | 名前・既定値の機械照合は全件一致。ただし M-07（P-SF-035 と 51 SQL）、M-08（30:246 の「deploy-agent の定数」）、L-05 が不一致 |
| 3 | 全手順に操作場所と確認方法がある | 一部 | B- は全件に操作場所あり。確認方法は B-10-03・B-90-03 が表で代替、B-80-03 は見出しなし（チェックリスト）。T- は目的・所要時間の行なし（M-09） |
| 4 | IC-01〜IC-11 がすべて B- の関門として組み込まれ、不成立時の分岐先がある | 済 | IC-01 B-10-03、IC-02・IC-08 B-10-06、IC-03 B-20-01〜06、IC-04 B-50-05、IC-05・06 B-50-03、IC-07 B-50-04、IC-09 B-30-04、IC-10 B-80-04、IC-11 B-90-02。全件に分岐と記録先あり（IC-11 の待ち時間表記は M-03） |
| 5 | 一括作成 → 学習 → 全削除 → 接尾辞を変えた再作成の一巡が手順で追える | 済（条件付き） | 00_overview §3.2、B-80-01/02、B-90-01〜04（再作成の流れ表で Snowflake の再有効化・PAT 再発行・実行 ID 再付与まで記載）。ただし H-01 が現実化すると B-50-03 で一巡が止まる |
| 6 | 欠番（40・60）が 00_overview に明記され、拡張の手順を作っていない | 済 | 00_overview §8 の 40・60 行、各書の「拡張との関係」が設計書 §14 へのリンクのみ |
| 7 | Snowflake の事前検証の結果が反映されている（未記入は【仮定】） | 済 | Enterprise・期限 2027-01-19、既存オブジェクト再利用、Run／Run All、PAT 長さ確認、2 ヘッダー、ALTER による置換、#3 の期待値。未記録の #1・#2 は B-20-03 で取得 |
| 8 | CLAUDE.md §8 が確定したディレクトリ構成に更新されている | 済 | CLAUDE.md §8 に 03_build のファイル名、infra・scripts・snowflake・app・data の構成を記載。実物と一致 |
| 9 | 静的検証の結果（成功／失敗／未検証）が記録されている | 未 | `.work` の progress.md のみ。正本側に記録なし、Step 5 未着手（M-10） |
| 10 | 【要確認】事項が一覧化され、verification-log と対応している | 一部 | 要件 §9.2 は Q-01〜Q-48 だが、03_build に番号なしの【要確認】【推測】が 12 件（M-01）、verification-log・設計書の範囲表記が Q-44 のまま（M-02） |
| 11 | 秘密情報の実値が含まれていない | 済 | 機械検査で IP・メール・トークン・識別子の実値なし。秘密はすべて `<...>` またはパラメータ ID |

## 4. 一巡（観点 6）の追跡結果

| 段階 | 追える手順 | 所見 |
|---|---|---|
| 一括作成 | B-10-01〜08 → B-20-01〜06 → B-30-01〜05 → B-50-01〜07 → T- | 前提の順序と場所は一貫。踏み台での Bicep CLI（M-06）と zip の同梱（H-01）が詰まり得る点 |
| 学習（起動・停止） | B-80-01〜04 | `vm-start`／`vm-stop` は出力→命名規則の順で VM 名を解決し、接尾辞不要。割り当て解除の状態を検査して非 0 終了 |
| 全削除 | B-90-01（agent 削除）→ B-90-02（`destroy`）→ B-90-03（`90_teardown.sql`） | スクリプトは冪等（RG なしでもパージ漏れを処理）、残存確認で非 0 終了。設計書との差は M-03〜M-05 |
| 再作成 | B-90-04（what-if で N）→ 再作成の流れ表 → B-10-05 以降 | 接尾辞、Snowflake の再有効化（02）、ルール値の置換、PAT 再発行、実行 ID の再付与まで記載あり |
