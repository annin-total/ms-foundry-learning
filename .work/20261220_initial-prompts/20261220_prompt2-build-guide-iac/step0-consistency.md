# Step 0：整合性チェック結果（プロンプト2 着手前）

| 項目 | 内容 |
|---|---|
| 実施日 | 2026-12-20 |
| 入力 | CLAUDE.md、prompt-2-build-guide-iac.md、docs/01_requirements.md（§4、§8、§9.2、§9.3、§10）、docs/02_design.md、docs/adr/ADR-005・016・019・020 ほか、docs/99_verification-log.md、docs/05_pre-verification/snowflake-trial-check.md（§2.2、§4〜§7）、snowflake-setup.sql |
| 位置づけ | 作業記録（揮発）。docs から参照しない。docs の修正は本書の「更新案」を元に Step 6 で実施 |
| 行番号 | 2026-12-20 時点のファイル（ブランチ `docs/prompt2-build-guide-iac`）の行番号 |

---

## 1. Q-01〜Q-33 の分類

### 1.1 分類の凡例

| 区分 | 意味 |
|---|---|
| 解消 | 事前検証（V-SF-）で事実が確定。docs の【要確認】を外す |
| 一部解消 | 確認方法・一部の事実は確定、残りは構築時 |
| 未解消（IC-） | 構築時の関門で確認 |
| 執筆時再確認 | プロンプト2 執筆時（Step 4 着手前）に公式で再確認し verification-log に記録。構築時の IC- と併用のものあり |
| 実装・運用で計測 | 実装時・学習中の実績で置き換える推測 |
| 拡張時のみ | 現行構成の対象外 |

### 1.2 一覧

| Q- | 要旨 | 区分 | 根拠・残る内容 | 関連 IC-／手順 |
|---|---|---|---|---|
| Q-01 | テンプレート 11 改変版の作成成功・所要時間 | 未解消（IC-） | — | IC-02（10） |
| Q-02 | Basic＋VNet 注入＋hosted agent の組み合わせ | 未解消（IC-）＋執筆時再確認 | 執筆時に公式（テンプレート 11 README、virtual-networks）を再確認。明記がなければ IC-06 で実機確認 | IC-01（10）、IC-06（50） |
| Q-03 | プレイグラウンドで hosted agent と対話できるか | 未解消（IC-） | — | IC-06（50） |
| **Q-04** | トライアルのエディション、残高、期限 | **解消** | snowflake-trial-check.md §5.1 Q-04 行（V-SF-01、V-SF-02）：Standard／Enterprise／Business Critical を選択可、Azure Japan East あり、無償残高 400 USD、期限はサインアップ日から 30 日。**新たな制約：構築・学習期間を 2027-01-19 までに完了** | IC-03 の残り（期限・残高の再確認）は 20 |
| **Q-05** | トライアルで `CREATE MCP SERVER`・`CORTEX_USER` が使えるか | **解消** | §5.1 Q-05 行（V-SF-06〜10、V-SF-12〜13）：カード未登録で `CORTEX_USER` 付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行がすべて成功。Python コネクタ代替は不要の見込み（代替手段としては記載を残す） | — |
| Q-06 | hosted agent の外向きが NAT の PIP か | 一部解消 | 確認方法が確定：PAT による MCP 呼び出しは `LOGIN_HISTORY_BY_USER` に `FIRST_AUTHENTICATION_FACTOR=PROGRAMMATIC_ACCESS_TOKEN` と CLIENT_IP 付きで記録（§5.1 追加行）。送信元 IP の一致そのものは未確認 | IC-04（50）＝AC-07（70） |
| Q-07 | `remote_build` が NAT 経由で成功するか | 未解消（IC-） | — | IC-05（50） |
| Q-08 | hosted agent → Key Vault（PE）に MI で到達 | 未解消（IC-） | — | IC-07（50） |
| Q-09 | Private DNS ゾーンの課金が日割りか | 未解消（IC-） | — | IC-10（80） |
| Q-10 | smalldisk イメージで E4 に収まるか | 未解消（IC-） | — | IC-08（10） |
| Q-11 | 全削除（パージ・SAL 解放）の完了 | 未解消（IC-） | — | IC-11（90）＝AC-10 |
| Q-12 | 10.x 帯のエラー、snet-agent の NSG、Bastion Developer の RDP 規則 | 未解消（IC-） | — | IC-02（10） |
| Q-13 | 委任サブネット＋NAT でプロビジョニングが通るか | 未解消（IC-）＋執筆時再確認 | Bicep の `defaultOutboundAccess` の明示要否は API 版に依存（ADR-014:47） | IC-02（10） |
| Q-14 | gpt-5.4-mini のクォータ・登録要否 | 未解消（IC-） | 執筆時に退役日・提供状況のみ再確認推奨 | IC-09（30） |
| Q-15 | hosted agent・MAF のパッケージ版と API、azd 拡張名 | 執筆時再確認 | 調査 R1 で実施中 | — |
| Q-16 | M365 関連 | 拡張時のみ | — | — |
| **Q-17** | Cortex のカード要否・クロスリージョン既定値・費用 | 未解消（任意） | §5.1 Q-17 行：**未実施**（V-SF-16）。OPT-01 実施時に `SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT` から始める | 20 の任意ステップ／OPT-01（70） |
| Q-18 | 費用試算の推測値 | 一部解消 | エディションが Enterprise に確定（V-SF-01）→ トライアル終了後・Cortex 換算は Enterprise 4.30 USD を正とする。他は学習中の実績 | IC-10、AC-13 |
| Q-19 | hosted agent の実行 ID と Key Vault RBAC の付与主体・時点 | 執筆時再確認＋IC- | 調査 R1 で実施中 | IC-07（50） |
| Q-20 | 学習者に必要な Foundry RBAC ロール名 | 執筆時再確認 | 調査 R1 で実施中 | 10（学習者の RBAC） |
| Q-21 | PNA 無効 Key Vault に ARM からシークレット作成可否 | 執筆時再確認 | 調査 R2 で実施中。VM 管理者パスワードの保存先を決める | 10 |
| Q-22 | 用語集の全文投入で問題ないか | 実装・運用で計測 | Step 4 で用語集作成後にトークン数を計測 | 50 |
| Q-23 | gpt-5.4-mini の Function 列 No とコード側 MCP 呼び出し | 執筆時再確認 | 公式表の再確認。設計（tool calling 非依存）はそのまま | 50 |
| Q-24 | Foundry アカウントの CAF 略語・文字数 | 執筆時再確認 | 調査 R2 で実施中 | P- |
| Q-25 | 応答 60 秒・踏み台起動 5 分の目安 | 実装・運用で計測 | AC-14、80 で計測 | 70、80 |
| Q-26 | 拡張・代替案の単価 | 拡張時のみ | — | — |
| Q-27 | テンプレート 11 のライセンス・コミット | 執筆時再確認 | 調査 R2 で実施中。ADR-014 に記録 | — |
| Q-28 | 拡張・不採用案の動作 | 拡張時のみ | — | — |
| Q-29 | snet-pe の PE ネットワークポリシー既定値 | 執筆時再確認＋IC- | テンプレート 11 の Bicep の既定値を取り込み時に確認し P- で確定 | IC-02（10） |
| **Q-30** | BC 限定機能は不要・迷えば Enterprise | **解消** | §5.1 Q-30 行（V-SF-01）：Enterprise を選択。SQL 照会・PAT・ネットワークポリシー（適用）・MCP がすべて Enterprise トライアルで動作（§5.1 Q-05、Q-33 行） | — |
| Q-31 | 判断理由・不採用案の推測 | 対象外（成否に影響しない） | — | — |
| **Q-32** | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の有無 | **解消** | §5.1 Q-32 行（V-SF-04、V-SF-05、V-SF-12〜13）：既定で存在、8 テーブル、O_ORDERDATE 1992-01-01〜1998-08-02。質問例 #3 の期待値は §5.2 | — |
| **Q-33** | PAT が発行時のみ表示、`SHOW PARAMETERS ... IN USER` の構文 | **解消**（遮断時の挙動は新規 Q- に分離） | §5.1 Q-33 行（V-SF-06〜10、V-SF-11、V-SF-15）：値は発行ダイアログでのみ表示・再表示不可、`SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC` で `level=USER` を確認、`DESC NETWORK RULE` で value_list を確認、PAT は JWT 形式で 128 文字超 | AC-08（70） |

### 1.3 事前検証で新たに判明した【要確認】（新規 Q- の採番案）

snowflake-trial-check.md §7 の残項目。要件定義書 §9.2 に追加し、verification-log と対応させる

| 新 Q-（案） | 内容 | 確認時点 | 根拠 |
|---|---|---|---|
| Q-34 | ネットワークポリシーで拒否されたときの HTTP ステータス・エラーコード・本文、反映時間。`394400` が遮断でも返るか | 構築時 AC-08（70） | §7、§6 の 394400 行 |
| Q-35 | PAT の認証失敗が `LOGIN_HISTORY_BY_USER` に残らない【推測】 | 構築時 AC-08 | §5.1 追加行、§7 |
| Q-36 | ポリシーから参照中のネットワークルールに対する `CREATE OR REPLACE NETWORK RULE` の再実行可否 | 20 の SQL 設計（回避策：`ALTER NETWORK RULE ... SET VALUE_LIST` を使う） | §7、snowflake-setup.sql 冒頭コメント |
| Q-37 | 同じメールアドレスでのトライアル再登録の可否 | 期限切れ時のみ | §4、§7 |
| Q-38 | `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` ヘッダーの要否（事前検証は Bearer と併用して成功。Bearer のみでの動作は未確認） | 執筆時（Snowflake Docs）／実装時 | V-SF-12〜13 操作 1、mcp-headers.sh |
| Q-39 | `read_only` による拒否のエラー `!399517!` の意味【推測】 | 任意（AC-04 は 400109 と合わせて判定） | §5.1 追加行 |

- 注：Q-35・Q-39 は推測。Q-36 は回避策を手順に入れれば関門にしない

### 1.4 解消した Q- に伴う docs の更新案

| # | ファイル:行 | 現状の要旨 | 更新案 |
|---|---|---|---|
| U-01 | docs/01_requirements.md:129（§4 前提） | 残高は公式に明記なし（400 USD は二次情報）【要確認：Q-04】 | 「無償残高 400 USD、期限 30 日（2026-12-20 の事前検証で確認。05_pre-verification §5）」。トライアル開始日と期限（2027-01-19）は学習計画の制約として追記 |
| U-02 | docs/01_requirements.md:153（§5.2） | 既定で存在する前提【要確認：Q-32】、ない場合は IC-03 で共有から作成 | 「既定で存在（事前検証で確認）」。共有からの作成の記述は削除 |
| U-03 | docs/01_requirements.md:195（R-F03） | 使えない場合は Python コネクタ【要確認：Q-05】 | マーカーを外す。「トライアル（カード未登録）で利用可を確認済み。Python コネクタは障害時の代替」 |
| U-04 | docs/01_requirements.md:358、362（RK-02、RK-06） | MCP 不可リスク、期限切れリスク | RK-02 は「発生確率：低（事前検証で利用可）」へ。RK-06 に期限日（2027-01-19）を明記 |
| U-05 | docs/01_requirements.md:373、374、399、401、402（Q-04、Q-05、Q-30、Q-32、Q-33） | 要確認／推測 | 種別を「解消」とし、結論と根拠（05_pre-verification §5.1、V-SF-xx）を記入。行は残す（ID の欠番を作らない） |
| U-06 | docs/01_requirements.md:386（Q-17） | 要確認 | 「事前検証で未実施（V-SF-16）。OPT-01 時に確認」を追記 |
| U-07 | docs/01_requirements.md:415（IC-03） | エディション一覧・サンプル有無・CORTEX_USER・CREATE MCP SERVER の可否 | §2.2 の「IC-03 の残り」に置き換え。解消する Q- は「Q-04（期限・残高の再確認）、Q-36（回避策の確認）」 |
| U-08 | docs/01_requirements.md:440（AC-08） | `SHOW PARAMETERS ...`【要確認：Q-33】、`DESCRIBE NETWORK POLICY`、`LOGIN_HISTORY` | マーカーを外す。`DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の value_list を追加。ログインは `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` を主とする。遮断時の応答は【要確認：Q-34】 |
| U-09 | docs/01_requirements.md:300、305（§8.4 R-F06） | Cortex 換算は Standard 2.85 USD と仮定、約 30 円／メッセージ | Enterprise 4.30 USD を正とし「100 メッセージ 約 4,465 円、1 メッセージ 約 45 円」。Standard 値は削除 |
| U-10 | docs/01_requirements.md:270〜271、284〜285（§8.2、§8.3） | トライアル終了後の Std／Ent 両方を併記 | Enterprise を正とし、Standard 行は削除または「参考」に格下げ |
| U-11 | docs/02_design.md:408（§5.3 ロール） | `CORTEX_USER` または `CORTEX_AGENT_USER`、AI 機能ゲートは【要確認：Q-05】 | `SNOWFLAKE.CORTEX_USER`（トライアル・カード未登録で付与可を確認）。`CORTEX_AGENT_USER` は代替として注記 |
| U-12 | docs/02_design.md:414（§5.3 認証ヘッダー）、619（§7.5 認証）、689（§8.3） | `Authorization: Bearer <pat>` のみ | `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` を併記（事前検証で成功した組み合わせ。要否は【要確認：Q-38】） |
| U-13 | docs/02_design.md:415（§5.3） | 遮断時のエラーは `invalid_client` | §3 の C-01 参照 |
| U-14 | docs/02_design.md:430（§5.4 順 2） | 発行時に表示される値をコピー【要確認：Q-33】 | マーカーを外し「値は発行ダイアログでのみ表示（再表示不可）。PAT は 128 文字超の JWT 形式のため、投入後に長さとドット 2 個を確認」 |
| U-15 | docs/02_design.md:601（§7.4 ロール）、621（§7.5 トライアルでの可否） | 【要確認：Q-05】 | 「トライアル（カード未登録）で可を確認済み」 |
| U-16 | docs/02_design.md:609（§7.4 エディション） | Standard または Enterprise、選択肢は【要確認：Q-04】 | 「Enterprise（Azure Japan East）。トライアルでは Standard／Enterprise／BC を選択可」 |
| U-17 | docs/02_design.md:616（§7.5 ツール） | query_timeout 45・ツール名 `fdylab_sql` は P- で確定 | P- で確定後、P- ID を参照する形へ。SYSTEM_EXECUTE_SQL の引数名 `sql`、応答（`result_set.data`、`resultSetMetaData`、`query_id`）、`initialize` なしでも `tools/list` が 200 を追記 |
| U-18 | docs/02_design.md:863〜864（§10.5） | `LOGIN_HISTORY`、`SHOW PARAMETERS ...`【要確認：Q-33】 | `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER`（即時性。`ACCOUNT_USAGE.LOGIN_HISTORY` は遅延あり【要確認】）を主に。マーカーを外す |
| U-19 | docs/02_design.md:887（§11.2） | 残高と期限を確認【要確認：Q-04】 | 「無償残高 400 USD、期限 2027-01-19」 |
| U-20 | docs/02_design.md:930、965（§12.2 手順 0） | Snowflake トライアル作成〜MCP サーバー作成（30 分程度） | §3 の C-04 参照 |
| U-21 | docs/adr/ADR-005:25、30、38 | 迷えば Enterprise【推測：Q-30】、残高は構築初日に確認【要確認：Q-04】 | 決定を「Enterprise トライアル（Azure Japan East）」に確定。影響欄に事前検証の結果と期限を記載。改訂履歴に追記 |
| U-22 | docs/adr/ADR-016:20、41 | トライアルで MCP が無効か未確認【要確認：Q-05】、IC-03 で確認 | 「トライアル（カード未登録）で利用可を確認済み」。IC-03 の記述は §2.2 の残りに合わせる |
| U-23 | docs/adr/ADR-019:31、36 | 約 30 円【推測：Q-18】、`CORTEX_ENABLED_CROSS_REGION`【要確認：Q-17】 | 約 45 円（Enterprise）。Q-17 は未実施のまま |
| U-24 | docs/99_verification-log.md:37（V-06）、38（V-07）、54（V-16） | 400 USD は二次情報、MCP の AI 機能ゲート対象かは記載なし、遮断時 `invalid_client` | 事前検証の結果を追記（新しい行 V-23「Snowflake トライアル事前検証（実機）」を起こし、V-06・V-07・V-16 から参照する案を推奨）。`invalid_client` は C-01 に従い修正 |
| U-25 | CLAUDE.md:62（D-05）、§2 | Standard または Enterprise | 「Enterprise のトライアル」に追随（docs 更新後） |

---

## 2. IC-01〜IC-11 の埋め込み先

### 2.1 一覧

| IC- | 内容 | 埋め込み先フェーズ | 事前検証での消化 | 構築時に残る確認 | 不成立時の分岐 |
|---|---|---|---|---|---|
| IC-01 | Basic＋VNet 注入＋hosted agent の公式明記 | 10_azure-base（事前準備、構築前） | なし | 公式文書の再確認（執筆時にも実施） | IC-06 で実機確認 → 不可なら EXT-01 |
| IC-02 | テンプレート 11 改変版の作成成功・所要時間 | 10_azure-base（deploy） | なし | 作成結果、所要時間、アドレスエラー、NSG・PE ポリシー | 172.16.x の予備アドレス |
| IC-03 | Snowflake トライアルの条件・MCP 可否 | 20_snowflake | **大部分を消化**（§2.2） | 期限・残高、既存オブジェクトの状態、ネットワークルールの NAT PIP 化、踏み台からの `tools/list` | 期限切れ：新トライアル作成（Q-37）またはカード登録で有償化 |
| IC-04 | hosted agent の送信元 IP＝NAT の PIP | 50_workflow（最小エージェント後）。70_test で AC-07 と共用 | 確認方法（`LOGIN_HISTORY_BY_USER` の CLIENT_IP）を確立 | 実際の CLIENT_IP の一致 | 出口 IP の調査 |
| IC-05 | `remote_build` の成功 | 50_workflow | なし | デプロイ成否 | `bundled` |
| IC-06 | 最小 MAF サンプルがプレイグラウンドで応答 | 50_workflow | なし | プレイグラウンドでの応答 | Responses API／EXT-01 |
| IC-07 | 実行 ID 特定、Key Vault Secrets User 付与、MI で到達 | 50_workflow | なし | 実行 ID、RBAC、PE・DNS 経由の取得 | RBAC 付与先・反映待ち・DNS リンクの確認 |
| IC-08 | smalldisk イメージの踏み台作成 | 10_azure-base | なし | VM 作成成否 | 127 GB ディスク |
| IC-09 | gpt-5.4-mini のデプロイ・クォータ | 30_foundry | なし | デプロイ成否 | 代替モデル（ADR-017） |
| IC-10 | Private DNS ゾーンの日割り課金 | 80_start-stop（2 日目のコスト確認） | なし | Cost Management | 運用は変えない |
| IC-11 | 全削除の完了 | 90_teardown（70_test の AC-10 と共用） | なし | パージ・SAL 解放・残存確認 | 約 20 分待って再実行 |

### 2.2 IC-03 の残り（構築時の関門として再定義する内容）

| # | 確認内容 | 理由 | 合否 |
|---|---|---|---|
| 1 | トライアルの期限（2027-01-19）と残高が学習期間をカバー | サインアップ済みで期限が進行中 | 学習最終日 ≦ 期限、残高 > 見込み消費 |
| 2 | 事前検証で残したオブジェクト（WH、DB／スキーマ、ロール、サービスユーザー、MCP サーバー、ネットワークルール・ポリシー、Resource Monitor）の存在と設定 | 事前検証 §4 で「残す」方針 | 確認 SQL（snowflake-setup.sql の確認表と同等）が期待どおり |
| 3 | ネットワークルール `FDYLAB_NR_NAT` の値をダミー IP から `<nat-pip>/32` へ変更（`ALTER NETWORK RULE ... SET VALUE_LIST`） | Azure の NAT PIP 確定後でないとできない。`CREATE OR REPLACE` の再実行は未検証（Q-36） | `DESC NETWORK RULE` の value_list |
| 4 | 踏み台で PAT を発行・Key Vault に投入し、踏み台から `tools/list` が 200 | ADR-016:41 の IC-03 定義（踏み台からの `tools/list`）に該当。踏み台は NAT から出るためポリシーの許可範囲 | HTTP 200、`fdylab_sql` が一覧にある |
| — | （消化済み）エディション一覧、サンプルデータの有無、`CORTEX_USER`、`CREATE MCP SERVER`、MCP 経由の SQL・更新系拒否 | — | 再確認不要（オブジェクト再作成時のみ再実行） |

- 実施順：#1・#2 は 20 の前半（Azure と並行可）、#3 は 10 の NAT PIP 確定後、#4 は 10 の Key Vault・踏み台の完成後。20 を「前半（既存確認）」「後半（NAT 連携・PAT）」に分けるか、#4 を 50 の冒頭に置くかは Step 1 で決定

---

## 3. 文書間の矛盾・食い違い

重要度：高＝手順・コードの誤りにつながる、中＝記述の不整合で混乱を招く、低＝表記・補足

| # | 重要度 | 箇所 | 内容 | 修正案 |
|---|---|---|---|---|
| C-01 | 高 | docs/02_design.md:415（§5.3）、667（§8.2 E2b）／ADR-005:13、20／99_verification-log.md:37（V-06） | 「ネットワークポリシー遮断時のエラーは `invalid_client`」と断定。事前検証では PAT の失効・期限切れで HTTP 401 `394400`、壊れた PAT で `390303` を観測。遮断時のコードは未確認（Q-34）。E2b のエラー分類（`invalid_client`・403 は即時エラー、401 は PAT 再取得）が実際のコードと合わない恐れ | 断定を外し「遮断時は認証エラー（HTTP 401 等）となり PAT の誤りと区別しにくい【要確認：Q-34】。観測済み：394400（失効・期限切れ）、390303（PAT の破損）」。E2b は「401 → PAT 再取得で 1 回再実行 → なお 401 ならポリシー遮断か PAT 失効として即時エラー（エラーコードをトレースに記録）」に変更 |
| C-02 | 高 | docs/02_design.md:414、619、689／ADR-016:38 | 認証ヘッダーが `Authorization: Bearer` のみ。事前検証は `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` を併用して成功 | 2 ヘッダーを設計とコードの既定にする。要否は Q-38 |
| C-03 | 高 | docs/02_design.md:965（§12.2 手順 0）、930（図 c0）／01_requirements.md:415（IC-03） | 手順 0 は「トライアル作成〜MCP サーバー作成（構築時）」。実際はトライアル・オブジェクトとも作成済みで残置（事前検証 §4）。トライアル期限も進行中 | 手順 0 を「既存トライアル・オブジェクトの確認（IC-03 の残り）。期限切れ・未作成時のみ snowflake/sql/ で作成」に変更。手順 7 を `ALTER NETWORK RULE ... SET VALUE_LIST` に |
| C-04 | 高 | 01_requirements.md:362（RK-06）、§8 学習期間の前提／ADR-005:43 | 学習期間を「トライアル内に設定」とだけ記載。期限は 2027-01-19 に確定 | RK-06 と 00_overview の「事前に用意するもの」に期限日を明記。期限後の分岐（新トライアル／カード登録）を 20 に記載 |
| C-05 | 中 | docs/02_design.md:§3.2（205〜214 行付近）、§7.4（608 行付近）／事前検証 §2.2 | ネットワークルールのスキーマが設計で未指定。事前検証は `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` に作成 | 設計の名前を完全修飾 `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` に統一（§4 の D-1） |
| C-06 | 中 | 01_requirements.md:375（Q-06）、439（AC-07）、440（AC-08）／02_design.md:863／ADR-012:39／ADR-018:38 | 送信元 IP の確認先が `LOGIN_HISTORY`（ビュー名のみ）。事前検証は `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` を使用。`SNOWFLAKE.ACCOUNT_USAGE.LOGIN_HISTORY` は反映に遅延がある【要確認】 | 確認 SQL を `TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 20))` に統一（`USE DATABASE` が必要） |
| C-07 | 中 | 01_requirements.md:440（AC-08）、02_design.md:864 | 許可 IP の確認が `DESCRIBE NETWORK POLICY` のみ。ポリシーはルール名を返すだけで IP は `DESC NETWORK RULE` で見る（事前検証 §5.1 Q-33 行） | `DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の value_list を追加 |
| C-08 | 中 | 01_requirements.md:300、305／ADR-019:31／事前検証 V-SF-16（30〜45 円） | Cortex Analyst の円換算が Standard 単価前提（約 30 円）。エディションは Enterprise | 4.30 USD で再計算（約 45 円／メッセージ） |
| C-09 | 中 | 02_design.md:408、601／事前検証 §5.1 | ロールが「CORTEX_USER または CORTEX_AGENT_USER」。CORTEX_USER で動作確認済み | CORTEX_USER に確定（U-11） |
| C-10 | 中 | 02_design.md:431（§5.4 順 3） | 踏み台で `Read-Host -AsSecureString` → `az keyvault secret set`。PAT 128 文字超の切り詰め（事前検証 §6、macOS `security` の事象）は Windows では未確認。また平文化した値を `--value` で渡すとプロセス引数に一時的に現れる | 投入後に「長さ > 128 かつドット 2 個」を値を表示せず確認する手順を追加。`--value` の扱い（プロセス引数への露出）は許容範囲として明記するか、代替（`--file` はファイル保存禁止と衝突）を Step 1 で判断 |
| C-11 | 中 | 99_verification-log.md 全体 | 事前検証（実機）の結果が未反映。V-06・V-07・V-16 は二次情報・未確認のまま | V-23 を新設し、V-06・V-07・V-16 の【要確認】列から参照（U-24） |
| C-12 | 中 | ADR-016:41 と 01_requirements.md:415（IC-03） | IC-03 のタイミング：要件は「Snowflake 準備時」、ADR は「踏み台からの PAT 付き `tools/list`」（Azure 構築後でないと不可） | §2.2 の分割（#1・#2 は準備時、#4 は踏み台完成後）で両者を整合 |
| C-13 | 低 | 01_requirements.md:135、246／99_verification-log.md:23 と 01_requirements.md:387（Q-18） | 為替：本文は 1 USD＝155 円、Q-18 に「Retail Prices API の JPY の換算レート（約 159 円/USD）」 | 別物（Azure の API 内部レートと、Snowflake の USD 換算用パラメータ）である旨を §8.1 に 1 行明記。パラメータシートには 155 を P- として定義 |
| C-14 | 低 | 02_design.md:618（§7.5 プロトコル） | 「MCP 2025-11-25」と記載。事前検証では未確認（`initialize` なしで `tools/list` が 200 という事実のみ） | 根拠 URL を verification-log で確認し、なければ【要確認】を付与 |
| C-15 | 低 | 02_design.md:1003、1037（§12.4 手順 13、§12.8）／事前検証 §4、V-SF-15 | 全削除で「PAT 失効、サービスユーザー無効化」。事前検証の後片付けは「ルールをダミー IP、PAT 失効、オブジェクトは残す」。どちらで終えるかが未統一 | 90 で「PAT 失効＋ルールをダミー IP に戻す（＋任意でサービスユーザー無効化）」に統一。再学習時はルール値の変更だけで再開できる |
| C-16 | 低 | CLAUDE.md:62（D-05）、§2／ADR-005 | エディションが「Standard または Enterprise」のまま | Enterprise に追随（U-25） |
| C-17 | 低 | 事前検証 snowflake-setup.sql:12（`CREATE OR REPLACE RESOURCE MONITOR`） | 構築時に同 SQL を再実行すると Resource Monitor が作り直され使用量がリセットされる【推測】 | snowflake/sql/ では `CREATE RESOURCE MONITOR IF NOT EXISTS` 相当＋`ALTER` を検討（構文は執筆時に Snowflake Docs で確認） |

- 合計 17 件（高 4、中 8、低 5）

---

## 4. 未決事項（プロンプト2 で決めるもの）

grep（`P- で`、`プロンプト2`、`【要確認`、`【推測`、`【仮定`）と事前検証 §7 から抽出。【仮定】は docs に 0 件

| # | 項目 | 出典（ファイル:行） | 推奨案 | 決定の時点 |
|---|---|---|---|---|
| D-1 | ネットワークルールの置き場所 | 事前検証 §2.2、§7／02_design.md §3.2 | `FDYLAB_DB.AGENT`（事前検証どおり。既存オブジェクトを再利用） | Step 1 |
| D-2 | MCP のツール名 | 02_design.md:616 | `fdylab_sql`（作成済み） | Step 2（P-） |
| D-3 | `query_timeout` | 02_design.md:616、682 | 45 秒（作成済み。§8.2 の時間予算と整合） | Step 2 |
| D-4 | PAT の有効期限 | 02_design.md:410 付近（§5.3 PAT 行） | 学習日数＋4 日（基準 3 日なら 7 日）。上限 365 日。P- で日数パラメータから算出 | Step 2 |
| D-5 | 踏み台 VM の Windows コンピューター名（15 文字以内） | 02_design.md:176 | `vmfdyjump`（9 文字）など。プレフィックスから派生 | Step 2 |
| D-6 | 踏み台 VM の管理者ユーザー名・パスワードの保存先 | 02_design.md §5.5（445 行付近）、Q-21 | ユーザー名は P-（実値は既定値として非機密）、パスワードは実行時入力＋パスワードマネージャー（Q-21 の結論で Key Vault 可否を決める） | R2 の結果後 |
| D-7 | 名前の接尾辞 `<sfx>` の規則 | 02_design.md:175 | 英小文字・数字 4〜5 文字、再作成ごとに変更 | Step 2 |
| D-8 | Foundry アカウントの略語 | 02_design.md §3.1、§6.1（Q-24） | R2 の結果に従う（現行案 `aif`） | R2 の結果後 |
| D-9 | snet-pe の PE ネットワークポリシー設定値 | 02_design.md:275（Q-29） | `Enabled`（NSG を PE に効かせる） | Step 2（テンプレート 11 の既定値を確認） |
| D-10 | 診断設定のカテゴリ（グループ）名 | 02_design.md:810 | Foundry：`audit`／`allLogs` のカテゴリグループ、Key Vault：`audit`。公式で確認 | Step 4 |
| D-11 | 各タイムアウト・上限（E2a 30 秒、E2b 50 秒、E3 30 秒、全体 240 秒、`SQL_MAX_ROWS` 100） | 02_design.md:682 | 設計値をそのまま P- 化 | Step 2 |
| D-12 | 用語集の同梱方式（コピーか参照か） | 02_design.md:577 | deploy-agent がデプロイ直前に `data/glossary/` を `app/workflow/` 配下へコピー、コピー先は `.gitignore`（指示書の推奨案） | Step 1 |
| D-13 | スクリプト構成・IaC モジュール構成・03_build のファイル分割 | 02_design.md:923、CLAUDE.md:141、158 | Step 1 で提示 | Step 1 |
| D-14 | 秘密情報スキャンのツール（AC-15） | 01_requirements.md:447 | gitleaks（ローカル実行、設定ファイルなし）。代替 `git secrets` | Step 2 |
| D-15 | MAF の実装クラス・メソッド名、ホスティングパッケージの版、azd 拡張名、注入される環境変数名 | 02_design.md:225〜226、233、658、822（Q-15） | R1 の結果に従い版を固定 | R1 の結果後 |
| D-16 | hosted agent の実行 ID と RBAC 付与方法（Bicep 事前付与かデプロイ後 CLI か） | 02_design.md §5.2（Q-19、Q-20） | R1 の結果に従う。不明ならデプロイ後 CLI（設計どおり） | R1 の結果後 |
| D-17 | 予算アラートの通知先 | 02_design.md §11.1（`<notify-email>`） | P- で機密 N・プレースホルダー、実行時入力 | Step 2 |
| D-18 | Log Analytics の日次上限、Key Vault のソフトデリート保持日数、アイドルタイムアウト、Resource Monitor のクォータ | 02_design.md §10.1、§12.5、§6.6、§11.2 | 0.2 GB/日、7 日（最小値）、15 分、5 クレジット | Step 2 |
| D-19 | Snowflake SQL の冪等化方針（既存オブジェクトの再利用、ルールは ALTER、MCP サーバーは CREATE OR REPLACE＋GRANT） | 事前検証 §4、§7、C-17 | 推奨どおり | Step 4 |
| D-20 | MCP 認証ヘッダー（2 ヘッダー併用） | C-02、Q-38 | 併用 | Step 4 |
| D-21 | E2b のエラー分類（401／394400／遮断の扱い） | C-01 | C-01 の修正案 | Step 4（設計書の更新を含む） |
| D-22 | 新規 Q-34〜Q-39 の採番と verification-log の V-23 新設 | §1.3、C-11 | 採番する | Step 6 |

---

## 5. 手順書作成に支障があるもの（ブロッカー）と仮定案

| # | 内容 | 影響 | 仮定案（推奨） | 質問の要否 |
|---|---|---|---|---|
| BL-01 | 構築・学習の実施日。トライアル期限 2027-01-19 | 20 の前提（既存トライアル再利用か新規作成か）、PAT 有効期限 | 【仮定】期限内に構築・学習を終える。手順は既存トライアル再利用を主、期限切れ時の新規作成を分岐として併記 | ユーザーに予定日の確認を推奨（ブロッカーではない） |
| BL-02 | 事前検証で残したオブジェクトを構築でそのまま使うか、作り直すか | snowflake/sql/ と 20 の書き方 | 【仮定】再利用。snowflake/sql/ は冪等（IF NOT EXISTS、ルールは ALTER）で、新規トライアルでも同じ SQL で作れる形 | Step 1 で確認 |
| BL-03 | ネットワークポリシー遮断時の応答コード（Q-34） | E2b のエラー処理、90 のトラブルシューティング | 【仮定】HTTP 401 系で 394400 と区別できない前提。切り分けは `LOGIN_HISTORY_BY_USER` と `DESC NETWORK RULE` | 不要（AC-08 で確認） |
| BL-04 | 認証ヘッダーの要否（Q-38） | MAF コード | 【仮定】2 ヘッダー併用（検証済みの組み合わせ） | 不要 |
| BL-05 | 版依存事項（Q-15、Q-19、Q-20、Q-21、Q-24、Q-27） | IaC・deploy-agent・RBAC・命名 | 調査 R1／R2 の結果待ち。結果が出ない項目は【要確認】のまま、設計書の既定（デプロイ後 CLI で RBAC、パスワードはパスワードマネージャー、`aif`）で記述 | 結果待ち（監督判断） |
| BL-06 | IC-03 の残り #4（踏み台からの `tools/list`）を 20 と 50 のどちらに置くか | フェーズ構成 | 【仮定】20 の後半（踏み台完成後）に置き、50 は PAT が Key Vault にある前提で開始 | Step 1 で提示 |
| BL-07 | 設計書・要件定義書の更新（U-01〜U-25、C-01〜C-17）を本タスクで行うか | 指示書の「更新」欄は README、verification-log、設計書 §7.3、CLAUDE.md §8 のみ | 【推奨】高・中の矛盾（C-01〜C-12）と解消 Q- のマーカー除去は Step 6 で併せて実施（手順書と設計書の食い違いを残さないため）。範囲拡大のためユーザー承認を得る | **要確認（範囲の拡大）** |

- 手順書の執筆を止めるブロッカーはなし。BL-07 は範囲の判断のため、Step 1 の確認時にまとめて質問するのが妥当

---

## セルフチェック

| 観点 | 結果 |
|---|---|
| Q-01〜Q-33 を全件分類 | 済（§1.2） |
| 解消 Q-（Q-04、Q-05、Q-30、Q-32、Q-33）の根拠と更新先 | 済（§1.2、§1.4） |
| Q-17 の扱い | 済（未実施、OPT-01 時） |
| IC-01〜IC-11 の埋め込み先と IC-03 の残り | 済（§2） |
| 矛盾の箇所と修正案 | 済（§3、17 件） |
| P-／プロンプト2／【要確認】【推測】【仮定】の grep | 済（§4。【仮定】は 0 件） |
| 秘密情報（アカウント識別子・IP・トークン・ユーザー名）の実値 | なし |
| docs の変更 | なし（本ファイルのみ作成） |
