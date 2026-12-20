# 構築手順書 20：Snowflake

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | Snowflake トライアル（Enterprise、Azure Japan East）の確認、ウェアハウス・DB・ロール・サービスユーザー・Resource Monitor、サンプルデータ、管理 MCP サーバー、ネットワークルール・ポリシー、PAT の発行と Key Vault への投入、（任意）Cortex Analyst |
| 手順 ID | B-20-01〜B-20-07 |
| 関門 | IC-03（残り 4 点。[要件定義書 §9.3](../01_requirements.md)） |
| 参照元 | [要件定義書](../01_requirements.md)（R-F03、R-F04、R-N01、R-N06、R-N07、R-N13、IC-03、AC-04、AC-08、AC-12）、[設計書](../02_design.md) §5.3、§5.4、§7.4、§7.5、§11.2、§12.2、[ADR-005](../adr/ADR-005-snowflake-trial-public-network-policy.md)、[ADR-016](../adr/ADR-016-snowflake-mcp-direct-call.md)、[ADR-020](../adr/ADR-020-key-vault-private-mi.md)、[事前検証](../05_pre-verification/snowflake-trial-check.md) |
| 参照先 | [50_workflow.md](50_workflow.md)（B-50-03 以降）、[70_test.md](70_test.md)（T-04、T-07、T-08、T-12、OPT-01）、[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md)（PAT 失効、ルールのダミー IP 化） |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-SF-NNN}` で参照）、[snowflake/sql/](../../snowflake/sql/) |
| 画面表記の確認日 | 2026-12-20。Snowsight の画面・メニュー名は変わりやすい【要確認：Q-48】。画面が本書と違う場合は SQL（本書の「CLI」欄）を正とする |

## 2. 前提と凡例

### 2.1 本書の前提

| 項目 | 前提 |
|---|---|
| トライアル | 事前検証（2026-12-20）で作成済みの Enterprise トライアルを再利用（期限 2027-01-19 `{P-SF-005}`、無償残高 400 USD `{P-SF-006}`）。期限切れ・未作成の場合は B-20-01 の分岐で新規作成 |
| 既存オブジェクト | 事前検証で WH・DB／スキーマ・ロール・サービスユーザー・MCP サーバー・ネットワークルール（値はダミー IP `{P-SF-024}`）・ポリシー・Resource Monitor を作成済み（[事前検証 §2.2、§4](../05_pre-verification/snowflake-trial-check.md)）。SQL はすべて冪等のため、既存でも新規でも同じファイルを実行 |
| 管理者 | `{P-SF-004}`（Snowsight＋MFA、ACCOUNTADMIN）。ネットワークポリシーは適用しない（ロックアウト防止） |
| 秘密情報 | PAT の値は踏み台 VM の中だけで扱う。自宅 PC・ファイル・チャット・リポジトリ・シェル履歴に残さない（R-N07、R-N13、AC-06） |
| 識別子 | アカウント URL `{P-SF-003}`、NAT の PIP `{P-OUT-001}` は秘密情報ではないが、文書・リポジトリに書かない |

### 2.2 実行順と Azure 側との関係

| 順 | 手順 | 操作する場所 | Azure 側の前提 |
|---|---|---|---|
| 1 | B-20-01 トライアルの確認 | Snowsight（自宅 PC） | なし（Azure と並行可） |
| 2 | B-20-02 基本オブジェクト（`01_base.sql`→`02_service_user.sql`） | Snowsight（自宅 PC） | なし |
| 3 | B-20-03 サンプルデータと期待値 | Snowsight（自宅 PC） | なし |
| 4 | B-20-04 管理 MCP サーバー（`03_mcp_server.sql`） | Snowsight（自宅 PC） | なし |
| 5 | B-20-05 ネットワークルール・ポリシー（`04_network_policy.sql`） | Snowsight（自宅 PC） | [B-10-07](10_azure-base.md)（NAT の PIP が確定） |
| 6 | B-20-06 PAT の発行・Key Vault 投入・`tools/list`（`05_pat.sql`→`09_checks.sql`） | 踏み台 VM（Bastion 経由）の Edge と PowerShell | [B-10-08](10_azure-base.md)（踏み台・Key Vault・学習者の RBAC） |
| 任意 | B-20-07 Cortex Analyst（`51_optional_cortex_analyst.sql`） | Snowsight（自宅 PC） | 基本フロー完成後（[70_test.md](70_test.md) の T-01〜T-15 合格後） |

### 2.3 Snowsight の実行操作（必ず守る）

| 操作 | ショートカット | 実行される範囲 | 本書での使い分け |
|---|---|---|---|
| Run | ⌘+Enter（Windows は Ctrl+Enter） | カーソル位置の **1 文のみ**（範囲選択時は選択した文） | `ALTER`、PAT 関連、1 文ずつ確かめる手順 |
| Run All | ⌘+Shift+Enter（Windows は Ctrl+Shift+Enter） | ワークシートの全文。結果欄には **最後の文の結果だけ** が表示される | `01`〜`03`、`09` 第 1 部（末尾で `RESULT_SCAN` により結果を 1 表にまとめてある） |

- SQL ファイルは Snowsight のワークシートに内容を貼り付けて実行。`<nat-pip>` などのプレースホルダーは **ワークシート上で置換** し、リポジトリのファイルは変更しない
- ワークシートの右上のロールが `ACCOUNTADMIN` であることを確認してから実行

### 2.4 IC-03 の残り（本書で確認する関門）

| # | 確認内容 | 解消する Q- | 埋め込み先 | 不成立時の分岐 |
|---|---|---|---|---|
| ① | 期限（2027-01-19）と残高が学習期間をカバー | Q-04 | B-20-01 | 新しいトライアル（Q-37）またはカード登録で有償化 |
| ② | 事前検証で残したオブジェクトの存在と設定 | — | B-20-02〜B-20-04 | `snowflake/sql/` で作成（同じ SQL） |
| ③ | ネットワークルール `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の値を `<nat-pip>/32` へ `ALTER` | Q-36（回避の確認） | B-20-05 | ルールがなければ `04` の A（新規作成） |
| ④ | 踏み台で PAT を発行・Key Vault に投入し、踏み台から `tools/list` が HTTP 200 | — | B-20-06 | 下記 B-20-06 の「よくある失敗と対処」 |

- ①〜④ がすべて合格で IC-03 合格。結果（日付・合否。IP・アカウント識別子の実値は書かない）を [99_verification-log.md](../99_verification-log.md) に追記し、Q-04・Q-36 の記載を更新

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-20-01 | トライアルの期限・残高・アカウント URL の確認 | Snowsight（自宅 PC） | なし | 5 分（新規作成時 20 分） | IC-03 ① | — |
| B-20-02 | ウェアハウス・DB・ロール・Resource Monitor・サービスユーザー | Snowsight（自宅 PC） | B-20-01 | 5 分 | IC-03 ② | — |
| B-20-03 | サンプルデータの確認と質問例の期待値の取得 | Snowsight（自宅 PC） | B-20-02 | 10 分 | IC-03 ② | 無償残高から消費 |
| B-20-04 | 管理 MCP サーバー | Snowsight（自宅 PC） | B-20-02 | 5 分 | IC-03 ② | — |
| B-20-05 | ネットワークルールの値の置換とポリシーの適用確認 | Snowsight（自宅 PC）、ローカル PC（az） | B-20-02、B-10-07 | 10 分 | IC-03 ③ | — |
| B-20-06 | PAT の発行、Key Vault への投入、踏み台からの `tools/list` | 踏み台 VM（Bastion 経由） | B-20-04、B-20-05、B-10-08 | 20 分 | IC-03 ④ | — |
| B-20-07 | （任意）Cortex Analyst の追加 | Snowsight（自宅 PC） | T-01〜T-15 合格 | 30 分 | — | 【課金開始】（カード登録時） |

---

## B-20-01 トライアルの期限・残高・アカウント URL の確認

| 項目 | 内容 |
|---|---|
| 目的 | 既存トライアルが学習期間をカバーすることの確認（IC-03 ①）と、MCP の URL に使うアカウント URL の取得 |
| 前提となる手順 | なし（Azure の構築と並行可） |
| 所要時間の目安 | 5 分（期限切れで新規作成する場合 20 分） |
| 操作する場所 | Snowsight（自宅 PC のブラウザー） |
| 関連 | R-N04、D-05、Q-04、Q-37、`{P-SF-001}`、`{P-SF-002}`、`{P-SF-003}`、`{P-SF-005}`、`{P-SF-006}` |

### ポータルでの操作（Snowsight）

1. Snowsight に管理者ユーザー `{P-SF-004}` で MFA ログイン
2. 左側のナビゲーションバーの残高のタイルで、無償残高（USD）と残り日数を確認（ACCOUNTADMIN のみ表示）
3. アカウント選択メニュー（画面左下のユーザー名付近）> View account details で、エディション `{P-SF-001}` とアカウントの URL を確認

### CLI で同じ操作をする場合（SQL ワークシート、1 文ずつ Run）

```sql
USE ROLE ACCOUNTADMIN;
-- アカウント識別子（<orgname>-<account_name>）。アカウント URL は <識別子>.snowflakecomputing.com
SELECT CURRENT_ORGANIZATION_NAME() || '-' || CURRENT_ACCOUNT_NAME() AS account_identifier,
       CURRENT_REGION() AS region;
```

- アカウント URL `{P-SF-003}` は `<orgname>-<account_name>.snowflakecomputing.com`。アカウント名にアンダースコアがあればハイフンに置換（MCP クライアントの接続失敗を防ぐ）
- 値は B-50-03 で踏み台の環境変数に入れる。文書・リポジトリには書かない（パスワードマネージャーのメモ欄などに保管）

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| 残り日数 | 学習最終日（全削除の日）が期限 `{P-SF-005}` 以前 |
| 無償残高 | 見込み消費（WH 約 1.5 クレジット＝`{P-OPS-008}`）より十分大きい |
| エディション・リージョン | Enterprise、Azure Japan East（`region` が Azure Japan East を示す値） |

### 関門 IC-03 ①

| 項目 | 内容 |
|---|---|
| 確認内容 | トライアルの期限と残高が、学習期間（構築〜全削除）をカバーするか |
| 解消する Q- | Q-04（期限・残高の再確認） |
| 合否 | 学習最終日 ≦ 期限、かつ残高 > 見込み消費 → 合格 |
| 不成立時の分岐 | 下表。結果を [99_verification-log.md](../99_verification-log.md) に追記 |

| 状況 | 分岐 |
|---|---|
| 期限切れ・期限内に終わらない | A：新しいトライアルを作成（同じメールアドレスで再登録できるかは【要確認：Q-37】）。B：カードを登録して有償化（Enterprise 4.30 USD／クレジット。[要件定義書 §8](../01_requirements.md)） |
| A を選んだ場合の作成手順 | [事前検証 V-SF-01〜V-SF-02](../05_pre-verification/snowflake-trial-check.md) と同じ操作で、エディション Enterprise、クラウド Microsoft Azure、リージョン Japan East（Tokyo）を選択（作成後は変更不可）。その後 B-20-02〜B-20-05 を **新規作成** の分岐で実行。アカウント URL が変わるため、B-50-03 の環境変数も新しい値にする |
| 残高不足 | カード登録で有償化するか、学習内容を減らす |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 残高のタイルが見えない | ロールが ACCOUNTADMIN ではない | 右上のロールを ACCOUNTADMIN に切り替え |
| ログインできない（期限切れ） | トライアルの期限切れ後は停止状態 | 上の分岐 A／B |

---

## B-20-02 ウェアハウス・DB・ロール・Resource Monitor・サービスユーザー

| 項目 | 内容 |
|---|---|
| 目的 | 照会用のウェアハウス・DB／スキーマ・読み取りロール・Resource Monitor とサービスユーザーを、既存なら設定の再適用、未作成なら新規作成（IC-03 ②） |
| 前提となる手順 | B-20-01 |
| 所要時間の目安 | 5 分 |
| 操作する場所 | Snowsight（自宅 PC） |
| 関連 | R-N06、R-N12、D-05、`{P-SF-007}`〜`{P-SF-012}`、`{P-SF-014}`、`{P-SF-026}`〜`{P-SF-028}` |
| 使うファイル | [snowflake/sql/01_base.sql](../../snowflake/sql/01_base.sql)、[snowflake/sql/02_service_user.sql](../../snowflake/sql/02_service_user.sql) |

### ポータルでの操作（Snowsight）

1. 新しい SQL ワークシートを開き、`01_base.sql` の全文を貼り付けて **Run All**
2. 結果欄（最後の 1 表）で RM・WH・GRANT の各行を確認
3. 新しいワークシートに `02_service_user.sql` の全文を貼り付けて **Run All**。結果欄（`SHOW USERS`）を確認

- ポータル（Compute » Warehouses など）でも作成できるが、冪等性と設定値の一致のため SQL を正とする
- 既存オブジェクトがあっても `01`・`02` は再実行してよい（`IF NOT EXISTS` と `ALTER` のみ。Resource Monitor の使用量・既存の付与は失われない。全削除で無効化したサービスユーザーは `02` が再有効化）

### CLI で同じ操作をする場合

`01_base.sql`、`02_service_user.sql` そのもの（SnowSQL 等の CLI クライアントは本構成では使わない）。

### 期待される結果と確認方法

| ファイル | 確認（結果欄） | 期待 |
|---|---|---|
| `01_base.sql` | RM 行 | `FDYLAB_RM quota=5 frequency=MONTHLY`（`{P-SF-027}`） |
| 〃 | WH 行 | `FDYLAB_WH size=X-Small auto_suspend=60 resource_monitor=FDYLAB_RM`（`{P-SF-008}`、`{P-SF-009}`） |
| 〃 | GRANT 行 | `IMPORTED PRIVILEGES`（SNOWFLAKE_SAMPLE_DATA）、`USAGE`（FDYLAB_WH、FDYLAB_DB、FDYLAB_DB.AGENT）、データベースロール `SNOWFLAKE.CORTEX_USER` を含む |
| `02_service_user.sql` | `SHOW USERS` | `FDYLAB_AGENT_SVC`：type=SERVICE、default_role=FDYLAB_READER、disabled=false、has_password=false |

### 関門 IC-03 ②（オブジェクトの存在と設定。B-20-03・B-20-04 と合わせて判定）

| 項目 | 内容 |
|---|---|
| 確認内容 | 事前検証で残したオブジェクトが期待どおりの設定で存在するか（ない場合は本手順で作成されたか） |
| 合否 | 上表がすべて期待どおり |
| 不成立時の分岐 | 下の「よくある失敗と対処」で修正して再実行。結果を verification-log に追記 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER` が失敗 | トライアルの AI 機能ゲート（事前検証ではカード未登録で成功） | `01_base.sql` 内のコメント行（`CORTEX_AGENT_USER`）に差し替えて再実行。それも失敗する場合はカード登録を検討し、不可なら Python コネクタへの切り替え（R-F03、[設計書 §8.3](../02_design.md)） |
| 結果欄に `SHOW USERS` 以外が見えない／RM が見えない | Run All は最後の文の結果だけを表示 | `01` は末尾の 1 表で確認。個別に見たい場合は対象の `SHOW` を 1 文 Run |
| `CREATE RESOURCE MONITOR` が権限エラー | ロールが ACCOUNTADMIN 以外 | ACCOUNTADMIN で再実行 |

---

## B-20-03 サンプルデータの確認と質問例の期待値の取得

| 項目 | 内容 |
|---|---|
| 目的 | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の存在確認（IC-03 ②）と、受け入れテスト T-01 で使う質問例 #1・#2・#3 の期待値の取得 |
| 前提となる手順 | B-20-02 |
| 所要時間の目安 | 10 分 |
| 操作する場所 | Snowsight（自宅 PC） |
| 関連 | R-F04、`{P-SF-013}`、[要件定義書 §5.2](../01_requirements.md)、AC-01 |
| 課金 | ウェアハウスが起動（無償残高から消費。`AUTO_SUSPEND=60` で自動停止） |

### ポータルでの操作（Snowsight）

1. SQL ワークシートで下の確認 SQL を 1 文ずつ Run（Catalog » Database Explorer で `SNOWFLAKE_SAMPLE_DATA` を開いても確認可）
2. [要件定義書 §5.2](../01_requirements.md) の「期待される SQL の概要」#1、#2、#3 を、テーブル名に `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.` を付けて 1 文ずつ Run
3. 結果を学習メモ（リポジトリ外）に控える。T-01 の期待値として使う

### CLI で同じ操作をする場合（1 文ずつ Run）

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE FDYLAB_WH;
SHOW TABLES IN SCHEMA SNOWFLAKE_SAMPLE_DATA.TPCH_SF1;
SELECT MIN(O_ORDERDATE), MAX(O_ORDERDATE) FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS;
-- 質問例 #3（市場セグメント別の顧客数と平均注文額）
SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount
  FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c
  LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY
  GROUP BY c.C_MKTSEGMENT ORDER BY c.C_MKTSEGMENT;
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| テーブル | CUSTOMER、LINEITEM、NATION、ORDERS、PART、PARTSUPP、REGION、SUPPLIER の 8 個 |
| 注文日の範囲 | 1992-01-01〜1998-08-02 |
| 質問例 #3 | [事前検証 §5.2](../05_pre-verification/snowflake-trial-check.md) と同じ値（5 区分。customers の合計 150,000） |
| 質問例 #1、#2 | 結果を控える（事前検証では未記録。T-01 の期待値） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `SNOWFLAKE_SAMPLE_DATA` がない | 新しいトライアルで共有 DB が未作成 | `CREATE DATABASE SNOWFLAKE_SAMPLE_DATA FROM SHARE SFC_SAMPLES.SAMPLE_DATA;` を Run し、`01_base.sql` を再実行（`IMPORTED PRIVILEGES` の付与）。[事前検証 V-SF-04](../05_pre-verification/snowflake-trial-check.md) |
| ウェアハウスが動かない | Resource Monitor の上限到達で SUSPEND | `SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';` で used_credits を確認。必要なら `01_base.sql` の上限値（2 か所）を上げて再実行 |

---

## B-20-04 管理 MCP サーバー

| 項目 | 内容 |
|---|---|
| 目的 | Snowflake 管理の MCP サーバー（`SYSTEM_EXECUTE_SQL`、`read_only`）を定義し、`FDYLAB_READER` に USAGE を付与（IC-03 ②） |
| 前提となる手順 | B-20-02 |
| 所要時間の目安 | 5 分 |
| 操作する場所 | Snowsight（自宅 PC） |
| 関連 | R-F03、R-N12、D-16、`{P-SF-015}`〜`{P-SF-018}`、[設計書 §7.5](../02_design.md) |
| 使うファイル | [snowflake/sql/03_mcp_server.sql](../../snowflake/sql/03_mcp_server.sql) |

### ポータルでの操作（Snowsight）

1. SQL ワークシートに `03_mcp_server.sql` の全文を貼り付けて **Run All**（`CREATE OR REPLACE` と `GRANT` を必ず続けて実行）
2. 結果欄（`DESC MCP SERVER`）を確認

- 既存でも再実行してよい（再定義と再付与。ツール名・設定は同じ）
- B-20-07（Cortex Analyst）を実施済みの場合、`03` を再実行するとアナリストツールが消える。その場合は `51` の手順 4 を使う

### CLI で同じ操作をする場合

`03_mcp_server.sql` そのもの。

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `DESC MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP` | ツール 1 個：name `fdylab_sql`（`{P-SF-016}`）、type `SYSTEM_EXECUTE_SQL`、`read_only: true`、`query_timeout: 45`（`{P-SF-018}`）、warehouse `FDYLAB_WH` |
| `SHOW GRANTS TO ROLE FDYLAB_READER;`（1 文 Run） | MCP サーバーへの USAGE（`granted_on` は `CORTEX_AGENT_SERVER` と表示され得る） |

- 疎通（`tools/list`）は PAT 発行後に踏み台から確認（B-20-06）

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| hosted agent・踏み台から MCP が認可エラー | `CREATE OR REPLACE` の後に GRANT が実行されず USAGE が消えた | `03_mcp_server.sql` を Run All で再実行 |
| `CREATE MCP SERVER` が失敗 | AI 機能ゲート（事前検証では成功） | B-20-02 の `CORTEX_USER` の対処と同じ。最終手段は Python コネクタ（R-F03） |

---

## B-20-05 ネットワークルールの値の置換とポリシーの適用確認

| 項目 | 内容 |
|---|---|
| 目的 | サービスユーザー `FDYLAB_AGENT_SVC` が NAT の PIP からのみ認証できる状態にする（R-N01、IC-03 ③） |
| 前提となる手順 | B-20-02、[B-10-07](10_azure-base.md)（NAT の PIP が確定） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC（az。PIP の取得）、Snowsight（自宅 PC） |
| 関連 | R-N01、R-N02、D-05、D-12、Q-36、`{P-SF-022}`〜`{P-SF-025}`、`{P-OUT-001}` |
| 使うファイル | [snowflake/sql/04_network_policy.sql](../../snowflake/sql/04_network_policy.sql) |

### 手順

1. ローカル PC で NAT の PIP を取得（画面に表示するだけ。ファイル・文書に保存しない）

   ```bash
   az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.natPublicIp.value -o tsv
   ```

   - デプロイ名は `{P-GEN-007}`。Azure ポータルでは パブリック IP アドレス > `{P-NET-026}` > 概要 > IP アドレス でも確認可

2. Snowsight の SQL ワークシートに `04_network_policy.sql` を貼り付け、`<nat-pip>` をワークシート上で置換
3. **既存ルールがある場合（主）**：B の `ALTER NETWORK RULE ... SET VALUE_LIST` にカーソルを置いて **Run**（1 文のみ）。続けて直後の `DESC NETWORK RULE` を Run
4. **ルールがない場合（新規トライアル）**：A の `CREATE NETWORK RULE IF NOT EXISTS` を Run し、`DESC NETWORK RULE` を Run（B は不要）
5. C の 2 文（`CREATE NETWORK POLICY IF NOT EXISTS`、`ALTER USER ... SET NETWORK_POLICY`）を 1 文ずつ Run し、続けて `SHOW PARAMETERS ...`、`DESC NETWORK POLICY` を Run

- **Run All は使わない**（A と B が両方実行される）
- `SET VALUE_LIST` は追加ではなく置換。ポリシーが参照中のルールに `CREATE OR REPLACE` は使わない（再実行可否が【要確認：Q-36】のため）
- ポリシーはサービスユーザーにのみ適用し、アカウント・管理者ユーザーには適用しない（ロックアウト防止）

### CLI で同じ操作をする場合

上記の SQL そのもの（`04_network_policy.sql` の A または B と C）。

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` | value_list が `<nat-pip>/32` のみ（ダミー IP `192.0.2.1/32` が残っていない） |
| `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC` | key=NETWORK_POLICY、value=FDYLAB_NP_AGENT、level=USER |
| `DESC NETWORK POLICY FDYLAB_NP_AGENT` | allowed_network_rule_list に `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` |

### 関門 IC-03 ③

| 項目 | 内容 |
|---|---|
| 確認内容 | 既存ルールの値を `ALTER` でダミー IP から `<nat-pip>/32` に置換できたか（`CREATE OR REPLACE` を使わない回避策の確認） |
| 解消する Q- | Q-36（回避策で足りることの確認。`CREATE OR REPLACE` の可否自体は未確認のまま） |
| 合否 | 上表 3 行がすべて期待どおり → 合格 |
| 不成立時の分岐 | ルールがない → 手順 4（A）。値が変わらない → 下表。結果を verification-log に追記 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `ALTER` を実行したのに値が変わらない | Run がカーソル位置の別の文（`USE ROLE` など）だけを実行した | 対象の文にカーソルを置いて Run し、必ず `DESC` で確認 |
| `DESC` の値に `/32` がない、IPv6 になっている | 置換ミス | NAT の PIP は IPv4。`<nat-pip>/32` の形で再度 `ALTER` |
| 再構築後に hosted agent・踏み台から認証エラー | 接尾辞を変えて再作成し NAT の PIP が変わった | 新しい PIP で本手順を再実行 |

---

## B-20-06 PAT の発行、Key Vault への投入、踏み台からの `tools/list`

| 項目 | 内容 |
|---|---|
| 目的 | サービスユーザーの PAT を踏み台 VM で発行し、値をどこにも残さず Key Vault `snowflake-pat` に投入。踏み台（NAT 経由）から MCP の `tools/list` が通ることを確認（IC-03 ④） |
| 前提となる手順 | B-20-04、B-20-05、[B-10-08](10_azure-base.md)（踏み台の準備、az ログイン）。学習者に Key Vault Secrets Officer（`{P-RBAC-003}`。B-10-06 で付与済み） |
| 所要時間の目安 | 20 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由）：Edge で Snowsight、PowerShell 7 で Key Vault・MCP |
| 関連 | R-N01、R-N07、R-N13、D-16、D-20、`{P-SF-029}`〜`{P-SF-032}`、`{P-KV-001}`、`{P-KV-008}`、`{P-SF-020}`、`{P-SF-021}`、[設計書 §5.4](../02_design.md) |
| 使うファイル | [snowflake/sql/05_pat.sql](../../snowflake/sql/05_pat.sql)、[snowflake/sql/09_checks.sql](../../snowflake/sql/09_checks.sql) 第 1 部 |

### 秘密情報の扱い（本手順の全体に適用）

| 規則 | 理由 |
|---|---|
| PAT の発行・投入・確認は **踏み台の中だけ** で行う（自宅 PC の Snowsight で発行しない） | PAT を自宅 PC に出さない（R-N13、AC-06） |
| 値をコマンドラインの引数に渡さない。ファイル・メモ・チャットに貼らない | シェル履歴・プロセス引数・ディスクに残さない（`az keyvault secret set --value` はプロセス引数に値が出るため使わない） |
| PAT を扱う処理は 1 つのスクリプトブロック（`& { ... }`）にまとめ、終了後に PowerShell を閉じる | 変数をセッションに残さない |
| Key Vault・MCP の応答は必要な項目だけを表示する（シークレットの値・応答オブジェクト全体を出さない） | Key Vault の設定 API の応答本文には値が含まれる |
| 踏み台の Windows のクリップボード履歴（Win+V）を無効にしてからコピーし、投入後（失敗時も）は踏み台と自宅 PC の両方のクリップボードを消去 | 履歴に値が残る。Bastion のクリップボード共有で自宅 PC に伝わる可能性がある【要確認：Q-45】 |

### ポータルでの操作（Snowsight、踏み台の Edge）

1. 踏み台のクリップボード履歴が無効であることを確認：設定 > システム > クリップボード > クリップボードの履歴 がオフ（確認日 2026-12-20）。PowerShell では `Get-ItemProperty HKCU:\Software\Microsoft\Clipboard -Name EnableClipboardHistory -ErrorAction SilentlyContinue` が値なしまたは 0
2. 踏み台の Edge で Snowsight に管理者ユーザー `{P-SF-004}`（MFA）でログイン
3. SQL ワークシートで `05_pat.sql` の「発行前の確認」（`SHOW PARAMETERS ...`）を Run。level=USER の行があること（ポリシー未適用だとサービスユーザーの PAT は発行・使用できない）
4. Governance & security > Users & roles > `FDYLAB_AGENT_SVC` > Programmatic access tokens > Generate new token（メニュー名は変わり得る【要確認：Q-48】）
5. ダイアログに入力：Name `{P-SF-029}`（`FDYLAB_AGENT_PAT`）、Role restriction `{P-SF-030}`（`FDYLAB_READER`）、Expires in `{P-SF-031}`（既定 7 日。学習日数＋4 日）、Comment 任意
6. Generate を選び、表示された値を **コピーだけ** する（ダウンロードしない）。ダイアログを閉じると再表示できない
7. 続けて下の PowerShell の手順 1 を実行。完了後にダイアログを閉じる

### CLI で同じ操作をする場合

| 操作 | 方法 |
|---|---|
| PAT の発行（SQL 版） | **非推奨**。`05_pat.sql` のコメント内の `ALTER USER ... ADD PROGRAMMATIC ACCESS TOKEN` は、値が結果表の token_secret 列に表示され、クエリ結果のキャッシュ・ワークシートの履歴に残るため使わない。画面で発行できない場合に限り、踏み台の Snowsight で実行して直後に結果とワークシートを閉じる |
| Key Vault への投入・確認・疎通 | 下の PowerShell（踏み台の PowerShell 7）。投入は Key Vault の REST API（Set Secret、`PUT {vaultUri}secrets/snowflake-pat?api-version=7.4`、本文 `value`・`attributes.exp`（UNIX 時刻））に、`az account get-access-token --resource https://vault.azure.net` のトークンで送る |

手順 1：PAT の受け取り・検証・投入（1 つのスクリプトブロック。貼り付けた値は画面に表示されない）

```powershell
& {
    $vaultUri = az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.keyVaultUri.value -o tsv  # {P-OUT-008}
    $sec = Read-Host -AsSecureString 'PAT を貼り付けて Enter'
    $pat = [System.Net.NetworkCredential]::new('', $sec).Password
    $dots = ($pat.ToCharArray() | Where-Object { $_ -eq '.' }).Count
    if ($pat.Length -le 128 -or $dots -ne 2) {
        cmd /c "echo off | clip"
        throw "PAT の形式が不正のため投入しない（length=$($pat.Length) dots=$dots）"
    }
    $token = az account get-access-token --resource https://vault.azure.net --query accessToken -o tsv
    $exp = [DateTimeOffset]::UtcNow.AddDays(7).ToUnixTimeSeconds()   # 7 は {P-SF-031}
    $body = @{ value = $pat; attributes = @{ enabled = $true; exp = $exp } } | ConvertTo-Json -Compress
    $res = Invoke-RestMethod -Method Put -Uri "${vaultUri}secrets/snowflake-pat?api-version=7.4" `
        -Headers @{ Authorization = "Bearer $token" } -ContentType 'application/json' -Body $body
    "投入完了：length=$($pat.Length) dots=$dots expires=$([DateTimeOffset]::FromUnixTimeSeconds($res.attributes.exp).UtcDateTime.ToString('u'))"
    cmd /c "echo off | clip"
}
```

- 期待：`投入完了：length=<128 より大きい値> dots=2 expires=<発行日＋{P-SF-031} 日>`（事前検証では PAT は約 218 文字）
- 形式が不正で止まった場合（貼り付けの切り詰め・欠落）：クリップボードは消去済み。Snowsight のダイアログが開いていれば値を再コピーし、ブロック内の `Read-Host` の 2 行を `$pat = (Get-Clipboard -Raw).Trim()` に置き換えて再実行。ダイアログを閉じていれば旧 PAT を失効（`05_pat.sql` の REMOVE）して再発行
- 自宅 PC のクリップボードも消去（macOS：`pbcopy < /dev/null`、Windows：`cmd /c "echo off | clip"`）
- スクリプトブロック内の変数（`$pat`、`$sec`、`$token`、`$body`、`$res`）はブロックの終了で破棄される。手順 3 の後に PowerShell を閉じる

手順 2：投入した値の長さと形式を確認（値は表示しない）

```powershell
$kv = az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.keyVaultName.value -o tsv  # {P-OUT-007}
az keyvault secret show --vault-name $kv --name snowflake-pat --query value -o tsv |
  ForEach-Object { "length=$($_.Length) dots=$(($_ -split '\.').Count - 1)" }
```

手順 3：MCP 呼び出しの関数を定義し、`tools/list` を確認（PAT は関数内で Key Vault から取得し、ステータスと本文だけを返す）

```powershell
$mcpUrl = 'https://<snowflake-account-url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP'  # {P-SF-020}
function Invoke-FdyMcp([string]$Body) {
    $pat = az keyvault secret show --vault-name $kv --name snowflake-pat --query value -o tsv
    $headers = @{
        Authorization = "Bearer $pat"
        'X-Snowflake-Authorization-Token-Type' = 'PROGRAMMATIC_ACCESS_TOKEN'
        Accept = 'application/json, text/event-stream'
    }
    $res = Invoke-WebRequest -Method Post -Uri $mcpUrl -Headers $headers -ContentType 'application/json' -Body $Body -SkipHttpErrorCheck
    [pscustomobject]@{ Status = [int]$res.StatusCode; Content = [string]$res.Content }
}
$r = Invoke-FdyMcp '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
$r.Status
($r.Content | ConvertFrom-Json).result.tools | Select-Object name
Remove-Variable r
exit
```

- `<snowflake-account-url>` は B-20-01 で取得した `{P-SF-003}`。`$kv`・`$mcpUrl`・`Invoke-FdyMcp` は [70_test.md](70_test.md) の T-04・T-08 でも使う（新しい PowerShell で手順 2 の 1 行目と本手順の定義を再実行）
- 関数は応答オブジェクト全体（要求ヘッダーの情報を含み得る）を返さず、ステータスと本文だけを返す
- 認証ヘッダーは事前検証で成功した 2 つを併用（`{P-SF-021}`。2 つ目の要否は【要確認：Q-38】）

手順 4：発行状況の確認（Snowsight、1 文 Run）。`09_checks.sql` 第 1 部を Run All で全体確認

```sql
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;
```

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| 手順 1・手順 2 の出力 | length が 128 超、dots=2、expires が発行日＋`{P-SF-031}` 日 |
| 手順 3 の HTTP ステータス | 200 |
| 手順 3 のツール | `fdylab_sql` を含む |
| 手順 4 | name `FDYLAB_AGENT_PAT`、role_restriction `FDYLAB_READER`、expires_at が発行日＋`{P-SF-031}` 日、status `ACTIVE`（値は表示されない） |
| `09_checks.sql` 第 1 部 | 各行の「期待」と一致（RULE 行は `<nat-pip>/32` のみ） |

### 関門 IC-03 ④

| 項目 | 内容 |
|---|---|
| 確認内容 | 踏み台で発行した PAT が Key Vault に切り詰めなく格納され、踏み台（NAT の PIP）から PAT で MCP の `tools/list` が成功するか |
| 解消する Q- | —（ADR-016 の IC-03 定義の確認。Q-38 は 2 ヘッダー併用で回避。Q-45 はこの時に自宅 PC のクリップボード履歴を確認して記録） |
| 合否 | 手順 2 が期待どおり、かつ手順 3 が HTTP 200 で `fdylab_sql` を含む → 合格。IC-03 ①〜④ の合格で IC-03 合格 |
| 不成立時の分岐 | 下表で原因を切り分け。MCP 自体が使えない場合は Python コネクタへの切り替え（R-F03、[設計書 §8.3](../02_design.md)）。結果を [99_verification-log.md](../99_verification-log.md) に追記 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 手順 1 が「PAT の形式が不正」で停止 | 貼り付けの切り詰め・欠落 | 手順 1 の注記（`Get-Clipboard` での再実行、または失効して再発行） |
| PAT の発行画面でエラー | ネットワークポリシーが未適用 | B-20-05 の `SHOW PARAMETERS` で level=USER を確認 |
| 手順 1 の `Invoke-RestMethod` が 403（Forbidden） | 学習者に Key Vault Secrets Officer がない、反映待ち | `{P-RBAC-003}` の割り当てを確認し、数分待って手順 1 から再実行（ダイアログを閉じていれば再発行） |
| 手順 1 が接続エラー・名前解決エラー | 自宅 PC で実行している、または踏み台の DNS が Private DNS を引いていない | 踏み台で実行。`Resolve-DnsName <kv-name>.vault.azure.net` がプライベート IP（snet-pe の範囲）を返すか確認（[30_foundry.md](30_foundry.md) B-30-02） |
| 手順 1 が 401 | トークンの対象（resource）の誤り、`az login` の期限切れ | `--resource https://vault.azure.net` を確認し、`az login` をやり直す |
| `tools/list` が HTTP 401（`390303`） | PAT が壊れている（切り詰め） | 手順 2 で長さを確認。再発行して投入し直す |
| `tools/list` が HTTP 401（`394400`） | PAT の失効・期限切れ、またはネットワークポリシーによる遮断（区別できない可能性。【要確認：Q-34】） | 手順 4 で status・expires_at を確認。`DESC NETWORK RULE` の value_list が NAT の PIP か確認 |
| `ConvertFrom-Json` が失敗 | 応答がイベントストリーム形式 | `$r.Content` の `data:` 行の JSON を確認（値に PAT は含まれない） |
| MCP クライアントの接続失敗（URL は正しく見える） | アカウント名のアンダースコア | ハイフンに置換 |

- PAT の再発行（失効・期限切れ・学習の延長）も本手順の繰り返し。旧 PAT は `05_pat.sql` の REMOVE で失効（同一ユーザーの PAT は最大 15 件）

---

## B-20-07 （任意）Cortex Analyst の追加

| 項目 | 内容 |
|---|---|
| 目的 | semantic view と `CORTEX_ANALYST_MESSAGE` ツールを同じ MCP サーバーに追加し、基本フローと比較（R-F06、D-19、OPT-01） |
| 前提となる手順 | [70_test.md](70_test.md) の T-01〜T-15 合格（基本フローの完成）。カード登録（トライアルの AI 機能の有効化）とクロスリージョン推論の許容（R-N08） |
| 所要時間の目安 | 30 分 |
| 操作する場所 | Snowsight（自宅 PC）。ワークフローの切り替えは踏み台 VM |
| 関連 | R-F06、D-19、Q-17、`{P-SF-033}`〜`{P-SF-036}`、[設計書 §8.6](../02_design.md) |
| 使うファイル | [snowflake/sql/51_optional_cortex_analyst.sql](../../snowflake/sql/51_optional_cortex_analyst.sql) |
| 課金 | 【課金開始】カード登録後、Cortex Analyst は 67 クレジット／1,000 メッセージ（約 45 円／メッセージ。Enterprise 換算） |

### 手順

1. Snowsight で `51_optional_cortex_analyst.sql` の手順 1（`SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT`）を Run。現在値を控える（【要確認：Q-17】）
2. カード登録とクロスリージョン推論の許容を判断し、許容する場合は `51` の手順 1 のコメント内の `ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION'` を Run（値は `{P-SF-035}`。推論の処理地が国外になり得る。R-N08）。許容しない場合は本手順を中止
3. Snowsight の Budgets で上限 `{P-SF-036}` を設定（Resource Monitor は Cortex を対象にしない）
4. `51` の手順 2〜4 を 1 文ずつ Run し、直後の確認文で反映を確認（手順 4 は `CREATE OR REPLACE` のため、続けて GRANT を必ず実行）
5. 踏み台で `app/workflow/azure.yaml` の `SNOWFLAKE_MCP_ANALYST_TOOL` 行のコメントを外し（コミットしない）、`azd env set SNOWFLAKE_MCP_ANALYST_TOOL fdylab_analyst` を `app/workflow` で実行してから `./scripts/deploy-agent.ps1 -Mode cortex_analyst` を実行（[50_workflow.md](50_workflow.md) B-50-06 と同じ流れ）
6. 確認は [70_test.md](70_test.md) の OPT-01。比較後は `-Mode sql` で再デプロイし、`git restore app/workflow/azure.yaml` で `azure.yaml` の変更を戻す

### CLI で同じ操作をする場合

`51_optional_cortex_analyst.sql` そのもの（1 文ずつ Run）と、踏み台での `azd env set`・`deploy-agent`（手順 5）。

### 期待される結果と確認方法

| 確認 | 期待 |
|---|---|
| `SHOW SEMANTIC VIEWS IN SCHEMA FDYLAB_DB.AGENT` | `TPCH_SV` |
| `DESC MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP` | ツール 2 個（`fdylab_sql`、`fdylab_analyst`） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| Cortex Analyst がエラー（地域・機能） | クロスリージョン推論が無効、カード未登録 | 手順 1・2 の設定を見直す。`ANY_REGION` 以外の地域値（Azure 向けの値）で足りるかは【要確認：Q-17】 |
| `fdylab_sql` が消えた | `03_mcp_server.sql` を後から再実行した | `51` の手順 4 を再実行 |

---

## 4. 拡張との関係

- Snowflake Business Critical＋Private Link など拡張の手順は作らない。[設計書 §14](../02_design.md) を参照

## セルフチェック（完了条件チェックリストのうち本書の分）

| 観点 | 結果 |
|---|---|
| 全手順に操作場所と確認方法がある | 済（B-20-01〜B-20-07） |
| IC-03 が B- の関門として組み込まれ、不成立時の分岐先がある | 済（①B-20-01、②B-20-02〜04、③B-20-05、④B-20-06） |
| Snowflake の事前検証の結果の反映 | 済（既存オブジェクトの再利用、Run／Run All の注意、PAT の長さ確認、2 ヘッダー、`ALTER` による置換、質問例 #3 の期待値。未記録の #1・#2 は B-20-03 で取得） |
| 値の参照 | パラメータ ID（`{P-SF-NNN}` ほか）と `snowflake/sql/` のファイル名で参照 |
| 拡張の手順を作っていない | 済（§4） |
| 秘密情報の実値 | なし（アカウント URL・PIP・PAT は `<...>` またはパラメータ ID） |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
