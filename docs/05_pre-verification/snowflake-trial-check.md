# Snowflake トライアル事前検証手順書

| 項目           | 内容 |
| -------------- | ---- |
| 文書の位置づけ | 構築手順書（プロンプト2）の作成前に、Snowflake 単体で未確定事項（Q-）を確かめる手順と、その結果 |
| 対象           | Snowflake トライアルアカウント（Azure Japan East）。Azure リソースは作らない |
| 関連           | [要件定義書](../01_requirements.md) §5.2、§9.2、§9.3（IC-03）／[設計書](../02_design.md) §3.2、§5.3、§7.4、§7.5、§11.2、§12.8／[ADR-005](../adr/ADR-005-snowflake-trial-public-network-policy.md)、[ADR-016](../adr/ADR-016-snowflake-mcp-direct-call.md)、[ADR-019](../adr/ADR-019-cortex-analyst-optional.md)、[ADR-020](../adr/ADR-020-key-vault-private-mi.md)／[裏取りログ](../99_verification-log.md) V-06、V-07、V-16、V-17、V-21 |
| 同梱ファイル   | [snowflake-setup.sql](./snowflake-setup.sql)（V-SF-06〜10 の一括 SQL）／[mcp-headers.sh](./mcp-headers.sh)（Claude Code の headersHelper） |
| 実施日         | 2026-12-20（結果は §5） |
| 根拠の確認日   | 2026-12-20（各手順の「根拠」欄の URL） |

---

## 1. 目的と前提

### 1.1 目的

| 確かめること | 関連 Q-／IC- |
| ------------ | ------------ |
| サインアップで選べるエディション、無償残高の額、期限 | Q-04、Q-30、IC-03 |
| `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の有無と、質問例の SQL が実行できるか | Q-32、IC-03 |
| トライアル（カード未登録）で `SNOWFLAKE.CORTEX_USER` の付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行ができるか | Q-05、IC-03 |
| サービスユーザーの PAT の発行操作、値が発行時のみ表示されるか、ネットワークポリシーの適用確認の構文 | Q-33、IC-03 |
| MCP 呼び出しのログイン履歴への記録と送信元 IP（IC-04 の確認方法） | IC-04 |
| Resource Monitor とウェアハウスの自動サスペンド（60 秒）の設定 | R-N06、設計 §11.2、§12.8 |
| （任意）Cortex のクロスリージョン推論の既定値、カード登録の操作 | Q-17 |

- ネットワークポリシーで許可外 IP が拒否されることの確認は、構築時の受け入れ確認 AC-08（NAT の PIP から許可、別 IP から拒否）で行う（V-SF-14）

### 1.2 前提

| 項目 | 内容 |
| ---- | ---- |
| 所要時間 | 合計 約 1.5 時間（サインアップ・データ確認 35 分、一括 SQL 10 分、PAT・MCP 登録 15 分、MCP 経由の確認 15 分、後片付け 10 分）【推測】 |
| 費用 | クレジットカードを登録しない限り 0 円。ウェアハウスの消費は無償残高から引かれる（本手順は 1 クレジット未満【推測】） |
| 費用が発生し得る操作 | V-SF-16 のクレジットカード登録のみ（任意）。カード登録後は、無償残高の消化後にカードへ請求される可能性あり（admin-trial-account） |
| トライアル期限 | サインアップ日から 30 日、または無償残高の消化の早い方。**本検証のサインアップで期限が始まる**ため、構築を 30 日以内に予定できる時期に行う |
| 操作する PC | 自宅 PC（macOS、zsh）。ブラウザーで Snowsight、ターミナルで `security`・`claude`（Claude Code）・curl |
| 操作するユーザー | サインアップ時に作る管理者ユーザー（`<snowflake-admin-user>`、ACCOUNTADMIN） |

### 1.3 秘密情報の扱い（必ず守る）

- PAT の値は、**ファイル・チャット・メモ・スクリーンショット・Git に残さない**
- PAT の置き場所は macOS キーチェーン（サービス名 `fdylab-snowflake-pat`）のみ。Claude Code・curl は使うたびにキーチェーンから読む。画面にもコマンド履歴にも出さない
- PAT を SQL（`ALTER USER ... ADD PROGRAMMATIC ACCESS TOKEN`）で発行しない。値がワークシートの実行結果に残るため、Snowsight の画面で発行
- curl の `-v`（詳細表示）は使わない（`Authorization` ヘッダーが画面に出るため）
- 本検証の PAT は検証専用（有効期限 1 日）で、最後に失効させる。構築時の PAT は設計どおり踏み台 VM で新たに発行（設計書 §5.3）
- 記録してよいもの：OK／NG、エラーコードとメッセージ、件数・集計値、エディション名、残高の額。アカウント識別子・URL・IP アドレスは記録しない

---

## 2. 準備物

| 準備物 | 内容 |
| ------ | ---- |
| メールアドレス | トライアル登録用 |
| ブラウザー | Snowsight 用（Chrome／Edge など） |
| ターミナル | macOS のターミナル（zsh）。`curl`、`security`（macOS 標準）が使えること |
| Claude Code | `claude` コマンド。MCP サーバーの登録と、MCP 経由の確認に使う（使わない場合は §3 V-SF-12〜13 の curl 版） |
| 本リポジトリ | `<repo-root>` に clone 済み。同梱の SQL とスクリプトを使う |

### 2.1 プレースホルダー

| プレースホルダー | 意味 | 取得手順 |
| ---------------- | ---- | -------- |
| `<orgname>`、`<account_name>` | 組織名、アカウント名 | V-SF-02 |
| `<account_url>` | `<orgname>-<account_name>.snowflakecomputing.com`（アンダースコアはハイフンに置換） | V-SF-02 |
| `<home_ip>` | 自宅 PC の送信元 IPv4 アドレス | V-SF-06〜10 の操作 1 |
| `<repo-root>` | 本リポジトリの絶対パス | — |
| `<snowflake-admin-user>` | サインアップ時に作る管理者ユーザー | V-SF-01 |
| `<nat-pip>` | 構築時の NAT Gateway の PIP（本検証では未確定） | 構築時 |

### 2.2 作成するオブジェクト（設計書 §3.2、§7.4 の命名）

| オブジェクト | 名前 | 本検証後 |
| ------------ | ---- | -------- |
| ウェアハウス | `FDYLAB_WH` | 残す（§4） |
| データベース／スキーマ | `FDYLAB_DB`／`FDYLAB_DB.AGENT` | 残す |
| ロール | `FDYLAB_READER` | 残す |
| サービスユーザー | `FDYLAB_AGENT_SVC` | 残す |
| ネットワークルール | `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` | 残す（値はダミー IP `192.0.2.1/32`） |
| ネットワークポリシー | `FDYLAB_NP_AGENT` | 残す |
| MCP サーバー | `FDYLAB_DB.AGENT.FDYLAB_MCP` | 残す |
| Resource Monitor | `FDYLAB_RM` | 残す |
| PAT（検証専用） | `FDYLAB_PRECHECK_PAT` | **失効させる** |
| Claude Code の MCP 登録 | `fdylab-snowflake`（ローカルスコープ） | **削除する** |
| キーチェーン項目 | `fdylab-snowflake-pat` | **削除する** |

- ネットワークルールはスキーマに属するオブジェクト。設計書ではスキーマが未指定のため、本検証では `FDYLAB_DB.AGENT` に作成【要確認：置き場所はプロンプト2で確定】

### 2.3 Snowsight の実行操作

| 操作 | ショートカット | 実行される範囲 |
| ---- | -------------- | -------------- |
| Run | ⌘+Enter | カーソル位置の 1 文のみ（範囲選択時は選択した文） |
| Run All | ⌘+Shift+Enter | ワークシートの全文。結果欄には最後の文の結果だけが表示される |

- 1 文ずつ確かめる手順（V-SF-15 など）は、対象の文にカーソルを置いて Run し、直後の確認文（`DESC`／`SHOW`）で反映を確かめる

---

## 3. 手順

### 手順の一覧

| ID | 手順 | 区分 | 関連 Q-／IC- |
| -- | ---- | ---- | ------------ |
| V-SF-01 | サインアップとエディションの選択 | 必須 | Q-04、Q-30、IC-03 |
| V-SF-02 | 初回ログイン、残高・期限・アカウント識別子の確認 | 必須 | Q-04 |
| V-SF-03 | ウェアハウス `FDYLAB_WH` の作成 | 必須 | R-N06 |
| V-SF-04 | `SNOWFLAKE_SAMPLE_DATA` の有無の確認 | 必須 | Q-32、IC-03 |
| V-SF-05 | 質問例の SQL の実行 | 必須 | Q-32 |
| V-SF-06〜10 | 一括 SQL（Resource Monitor、自動サスペンド、DB・ロール・サービスユーザー、MCP サーバー、ネットワークルール・ポリシー） | 必須 | Q-05、Q-33、R-N06 |
| V-SF-11 | PAT の発行とキーチェーンへの保存 | 必須 | Q-33 |
| V-SF-12〜13 | MCP の登録・疎通・SQL 実行・更新系の拒否・ログイン履歴 | 必須 | Q-05、AC-04 の予行、IC-04 |
| V-SF-14 | ネットワークポリシーによる拒否の確認 | 構築時（AC-08） | Q-33 |
| V-SF-15 | 後片付け | 必須 | — |
| V-SF-16 | （任意）Cortex のクロスリージョン推論の確認とカード登録の判断 | 任意 | Q-17 |

- 分岐：V-SF-06〜10 の `CORTEX_USER` の付与または `CREATE MCP SERVER` が AI 機能の無効化を理由に失敗した場合は、V-SF-16 の判断欄で「カードを登録して再試行するか」「Python コネクタに切り替えるか（R-F03）」を決める

---

### V-SF-01 サインアップとエディションの選択

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | ブラウザー：Snowflake のトライアル登録画面（`https://signup.snowflake.com/`） |
| 関連 | Q-04、Q-30、IC-03、ADR-005 |
| 根拠 | [admin-trial-account](https://docs.snowflake.com/en/user-guide/admin-trial-account)（2026-12-20 確認） |

操作：

1. 登録画面で氏名・メールアドレスなどを入力
2. 次の画面で **エディション**、**クラウド**、**リージョン** を選ぶ
3. クラウド：Microsoft Azure、リージョン：Japan East（Tokyo）
4. エディションは下表で判断（作成後に変更不可）
5. 届いたメールのリンクから、管理者ユーザー名とパスワードを設定

エディションの判断（Q-30）：

| 選択肢 | メリット | デメリット | 推奨度 |
| ------ | -------- | ---------- | ------ |
| Standard | トライアル後の単価が最も安い（Azure Japan East 2.85 USD/クレジット）。無償残高の減りが最も遅い | Enterprise 限定機能は使えない（本学習の範囲では不要【推測：Q-30】） | ○ |
| **Enterprise** | Snowflake がトライアルで推奨。機能の制約で詰まる可能性が最も低い | 単価が Standard の約 1.5 倍（4.30 USD/クレジット）。無償残高の減りが速い | **◎（ADR-005 の既定）** |
| Business Critical | Private Link（EXT-05）を試せる可能性 | 単価が最も高い（5.70 USD/クレジット）。トライアルでの Private Link 承認可否が未確定。現行構成では不要 | △ |

- トライアル期間中はどれを選んでも 0 円。差が出るのは無償残高の減り方と、トライアル後も使い続ける場合の単価のみ
- 「Enterprise Edition の一部機能は追加のクレジットを消費する」と公式に記載あり（admin-trial-account）

期待結果：Standard／Enterprise／Business Critical が選べ、Azure Japan East を選べる。登録完了メールが届き、Snowsight にログインできる

---

### V-SF-02 初回ログイン、残高・期限・アカウント識別子の確認

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：左側のナビゲーションバー、アカウント選択メニュー／SQL ワークシート |
| 関連 | Q-04 |
| 根拠 | [admin-trial-account](https://docs.snowflake.com/en/user-guide/admin-trial-account) ／ [admin-account-identifier](https://docs.snowflake.com/en/user-guide/admin-account-identifier)（2026-12-20 確認） |

操作：

1. Snowsight に管理者ユーザーでログイン（MFA の登録を求められたら画面の案内に従う）
2. 左側のナビゲーションバーにある **残高のタイル** で無償残高と残り日数を確認（ACCOUNTADMIN のみ表示）
3. アカウント選択メニュー（画面左下のユーザー名・アカウント名の付近）→ **View account details** → **Account identifier**、**Account/Server URL** を確認（UI 名は変わり得る。下の SQL でも取得できる）
4. SQL ワークシートを開き、右上のロールが `ACCOUNTADMIN` であることを確認

```sql
USE ROLE ACCOUNTADMIN;
-- アカウント識別子（<orgname>-<account_name>）
SELECT CURRENT_ORGANIZATION_NAME() || '-' || CURRENT_ACCOUNT_NAME() AS account_identifier;
```

- `<account_url>` は `<orgname>-<account_name>.snowflakecomputing.com`。アカウント名にアンダースコア（`_`）があればハイフン（`-`）に置換して使う（MCP クライアントはアンダースコアで接続に失敗し得る。cortex-agents-mcp）

期待結果：残高のタイルに無償残高（USD）と残り日数が表示され、アカウント識別子が取得できる

---

### V-SF-03 ウェアハウス `FDYLAB_WH` の作成

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Compute » Warehouses** でも作成可） |
| 関連 | R-N06、設計書 §7.4、§12.8 |
| 根拠 | [create-warehouse](https://docs.snowflake.com/en/sql-reference/sql/create-warehouse)（2026-12-20 確認） |

```sql
USE ROLE ACCOUNTADMIN;
CREATE WAREHOUSE IF NOT EXISTS FDYLAB_WH
  WAREHOUSE_SIZE = XSMALL
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;
USE WAREHOUSE FDYLAB_WH;
SHOW WAREHOUSES LIKE 'FDYLAB_WH';
```

- `AUTO_SUSPEND` の既定値は 600 秒のため、60 を必ず明示

期待結果：size が X-Small、auto_suspend が 60、auto_resume が true

---

### V-SF-04 `SNOWFLAKE_SAMPLE_DATA` の有無の確認

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Catalog » Database Explorer**） |
| 関連 | Q-32、IC-03、R-F04 |
| 根拠 | [sample-data-using](https://docs.snowflake.com/en/user-guide/sample-data-using)（2026-12-20 確認） |

```sql
USE ROLE ACCOUNTADMIN;
SHOW DATABASES LIKE 'SNOWFLAKE_SAMPLE_DATA';
SHOW SCHEMAS LIKE 'TPCH_SF1' IN DATABASE SNOWFLAKE_SAMPLE_DATA;
SHOW TABLES IN SCHEMA SNOWFLAKE_SAMPLE_DATA.TPCH_SF1;
```

データベースがない場合のみ実行（共有から作成）：

```sql
USE ROLE ACCOUNTADMIN;
CREATE DATABASE SNOWFLAKE_SAMPLE_DATA FROM SHARE SFC_SAMPLES.SAMPLE_DATA;
```

- 公式手順は続けて `GRANT IMPORTED PRIVILEGES ... TO ROLE PUBLIC` を実行するが、本構成では `FDYLAB_READER` にだけ付与する（V-SF-06〜10）

期待結果：`SNOWFLAKE_SAMPLE_DATA` が存在し、`TPCH_SF1` に CUSTOMER、LINEITEM、NATION、ORDERS、PART、PARTSUPP、REGION、SUPPLIER の 8 テーブルがある

---

### V-SF-05 質問例の SQL の実行

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：SQL ワークシート（1 文ずつ Run） |
| 関連 | Q-32、要件定義書 §5.2 |
| 根拠 | [sample-data-using](https://docs.snowflake.com/en/user-guide/sample-data-using)（2026-12-20 確認）。SQL は要件定義書 §5.2 の「期待される SQL の概要」にスキーマ修飾を付けたもの |

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE FDYLAB_WH;
USE SCHEMA SNOWFLAKE_SAMPLE_DATA.TPCH_SF1;

-- #1 1995 年の地域別の売上高（割引後）
SELECT r.R_NAME, SUM(l.L_EXTENDEDPRICE * (1 - l.L_DISCOUNT)) AS revenue
FROM LINEITEM l
JOIN ORDERS o ON l.L_ORDERKEY = o.O_ORDERKEY
JOIN CUSTOMER c ON o.O_CUSTKEY = c.C_CUSTKEY
JOIN NATION n ON c.C_NATIONKEY = n.N_NATIONKEY
JOIN REGION r ON n.N_REGIONKEY = r.R_REGIONKEY
WHERE YEAR(o.O_ORDERDATE) = 1995
GROUP BY r.R_NAME
ORDER BY revenue DESC;

-- #2 納期遅れの多いサプライヤー上位 10 社
SELECT s.S_NAME, COUNT(*) AS late_lines
FROM LINEITEM l
JOIN ORDERS o ON l.L_ORDERKEY = o.O_ORDERKEY
JOIN SUPPLIER s ON l.L_SUPPKEY = s.S_SUPPKEY
WHERE o.O_ORDERSTATUS = 'F' AND l.L_RECEIPTDATE > l.L_COMMITDATE
GROUP BY s.S_NAME
ORDER BY late_lines DESC
LIMIT 10;

-- #3 市場セグメント別の顧客数と平均注文額
SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount
FROM CUSTOMER c
LEFT JOIN ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY
GROUP BY c.C_MKTSEGMENT
ORDER BY c.C_MKTSEGMENT;

-- 予備 1996 年の出荷モード別の返品率
SELECT L_SHIPMODE, COUNT_IF(L_RETURNFLAG = 'R') / COUNT(*) AS return_rate
FROM LINEITEM
WHERE YEAR(L_SHIPDATE) = 1996
GROUP BY L_SHIPMODE
ORDER BY return_rate DESC;

-- 注文日の範囲（用語集のデータ定義「1992〜1998 年」の確認）
SELECT MIN(O_ORDERDATE), MAX(O_ORDERDATE) FROM ORDERS;
```

期待結果：

- 4 本ともエラーなく結果が返る（#1 は 5 地域、#2 は 10 行、#3 は 5 区分。#3 の値は §5.2）
- 注文日が 1992-01-01〜1998-08-02

---

### V-SF-06〜10 一括 SQL（Resource Monitor、自動サスペンド、DB・ロール・サービスユーザー、MCP サーバー、ネットワークルール・ポリシー）

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | ターミナル（自宅 IP の確認）／Snowsight：SQL ワークシート |
| 関連 | Q-05、Q-33、R-N06、設計書 §5.3、§7.4、§7.5、§11.2、§12.8、ADR-005、ADR-016 |
| 使うファイル | [snowflake-setup.sql](./snowflake-setup.sql) |
| 根拠 | [create-resource-monitor](https://docs.snowflake.com/en/sql-reference/sql/create-resource-monitor) ／ [resource-monitors](https://docs.snowflake.com/en/user-guide/resource-monitors) ／ [cortex-agents-mcp](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp) ／ [create-user](https://docs.snowflake.com/en/sql-reference/sql/create-user) ／ [create-network-rule](https://docs.snowflake.com/en/sql-reference/sql/create-network-rule) ／ [create-network-policy](https://docs.snowflake.com/en/sql-reference/sql/create-network-policy) ／ [network-policies](https://docs.snowflake.com/en/user-guide/network-policies) ／ [show-parameters](https://docs.snowflake.com/en/sql-reference/sql/show-parameters) ／ [result_scan](https://docs.snowflake.com/en/sql-reference/functions/result_scan)（2026-12-20 確認） |

SQL の内容：

| 区分 | 作成・設定するもの | 補足 |
| ---- | ------------------ | ---- |
| V-SF-06 | Resource Monitor `FDYLAB_RM`（CREDIT_QUOTA 5、50%・80% で通知、100% で SUSPEND、110% で SUSPEND_IMMEDIATE）を `FDYLAB_WH` に割り当て | 作成できるのは ACCOUNTADMIN のみ。`FREQUENCY`・`START_TIMESTAMP` は省略（省略時の周期は MONTHLY）。`NOTIFY_USERS` は指定しない（指定するとメール検証済みのユーザーが必要）。対象はウェアハウスのみで、Cortex などの AI 機能は監視できない（Budgets で管理） |
| V-SF-07 | `FDYLAB_WH` の AUTO_SUSPEND 60 秒、AUTO_RESUME | — |
| V-SF-08 | `FDYLAB_DB`、`FDYLAB_DB.AGENT`、ロール `FDYLAB_READER`（サンプルデータの IMPORTED PRIVILEGES、WH・DB・スキーマの USAGE、`SNOWFLAKE.CORTEX_USER`）、サービスユーザー `FDYLAB_AGENT_SVC`（`TYPE = SERVICE`、パスワードなし） | `SYSTEM_EXECUTE_SQL` を呼ぶロールには `SNOWFLAKE.CORTEX_USER` または `SNOWFLAKE.CORTEX_AGENT_USER` が必要（cortex-agents-mcp）。`CORTEX_USER` の付与が失敗した場合は、SQL 内のコメント行の `CORTEX_AGENT_USER` に差し替えて再実行 |
| V-SF-09 | MCP サーバー `FDYLAB_DB.AGENT.FDYLAB_MCP`（ツール `fdylab_sql`、`SYSTEM_EXECUTE_SQL`、`read_only: true`、`query_timeout: 45`、`warehouse: FDYLAB_WH`）と USAGE の付与 | MCP サーバーには ALTER がない。仕様変更は `CREATE OR REPLACE` で全体を再定義し、**置き換えで GRANT が消える**ため直後に `GRANT USAGE` を置く。45 秒とツール名は設計書 §7.5 の値 |
| V-SF-10 | ネットワークルール `FDYLAB_NR_NAT`（IPV4、INGRESS、`<home_ip>/32`）、ネットワークポリシー `FDYLAB_NP_AGENT`、サービスユーザーへの適用 | ポリシーは **サービスユーザーにだけ** 適用する。`ALTER ACCOUNT SET NETWORK_POLICY` は実行しない（管理者ユーザーが締め出される恐れ）。サービスユーザーはポリシーの適用なしでは PAT を発行・利用できない |
| 確認 | 各 `SHOW` の結果を `RESULT_SCAN(LAST_QUERY_ID())` で 1 つの確認表（check_item／detail）にまとめる | Run All は最後の文の結果だけを表示するため |

操作 1：自宅 PC の送信元 IPv4 アドレス（`<home_ip>`）を確認

```zsh
curl -4 -s https://checkip.amazonaws.com
```

- `-4` で IPv4 に固定する。Snowflake の端点は IPv6 でも到達するが、本検証の環境で Snowflake が受けた送信元は IPv4 だった（§5）。ネットワークルールは `TYPE = IPV4`

操作 2：一括実行

1. [snowflake-setup.sql](./snowflake-setup.sql) の内容を Snowsight の SQL ワークシートに貼り付ける
2. ワークシート上で `<home_ip>` を操作 1 の値に置き換える（1 か所。リポジトリのファイルは変更しない）
3. **Run All**（⌘+Shift+Enter）。エラーで止まった場合は、止まった文とエラーメッセージを控える（以降の文は実行されない）

期待結果（確認表）：

| check_item | 期待する detail |
| ---------- | --------------- |
| V-SF-06 RM | `FDYLAB_RM quota=5.00 frequency=MONTHLY` |
| V-SF-06/07 WH | `FDYLAB_WH auto_suspend=60 resource_monitor=FDYLAB_RM` |
| V-SF-08 GRANT | `USAGE on CORTEX_AGENT_SERVER FDYLAB_DB.AGENT.FDYLAB_MCP`、`USAGE on DATABASE FDYLAB_DB`、`USAGE on DATABASE SNOWFLAKE_SAMPLE_DATA`、`USAGE on DATABASE_ROLE SNOWFLAKE.CORTEX_USER`、`USAGE on SCHEMA FDYLAB_DB.AGENT`、`USAGE on WAREHOUSE FDYLAB_WH` のほか、サンプルデータの各スキーマの USAGE と各テーブルの SELECT（約 90 行） |
| V-SF-08 USER | `FDYLAB_AGENT_SVC type=SERVICE default_role=FDYLAB_READER` |
| V-SF-09 MCP | `servers=1` |
| V-SF-10 POLICY(Q-33) | `NETWORK_POLICY=FDYLAB_NP_AGENT level=USER` |

- MCP サーバーへの USAGE は、`SHOW GRANTS` では `granted_on` が `CORTEX_AGENT_SERVER` と表示される
- `IMPORTED PRIVILEGES` は、`SHOW GRANTS` ではサンプルデータの全スキーマの USAGE と全テーブルの SELECT に展開して表示される

操作 3（任意）：自動サスペンドの動作確認。V-SF-05 の SQL を 1 本実行した後、何も実行せずに 2 分待ち、`SHOW WAREHOUSES LIKE 'FDYLAB_WH';` の state 列が `SUSPENDED` であること

---

### V-SF-11 PAT の発行とキーチェーンへの保存

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：**Governance & security » Users & roles** → ユーザー `FDYLAB_AGENT_SVC` → **Programmatic access tokens** → **Generate new token**／ターミナル |
| 関連 | Q-33、設計書 §5.3 |
| 根拠 | [programmatic-access-tokens](https://docs.snowflake.com/en/user-guide/programmatic-access-tokens)（2026-12-20 確認） |

操作 1：Snowsight で発行

1. 上記の画面で **Generate new token** を選ぶ
2. ダイアログに入力
   - Name：`FDYLAB_PRECHECK_PAT`（英数字とアンダースコアのみ）
   - Comment：`pre-check only. revoke after test`
   - Expires in：`1`（日）
   - ロール：サービスユーザーはロールの指定が必須。`FDYLAB_READER` を選ぶ
3. **Generate** を選び、表示された値を **コピーだけ** する（ファイル・メモには貼らない。ダウンロードもしない）

操作 2：クリップボードからキーチェーンへ保存し、クリップボードを消去

```zsh
security add-generic-password -U -a "$USER" -s fdylab-snowflake-pat -w "$(pbpaste)"
pbcopy < /dev/null
```

- `-w` に値を直接渡す。`-w` の後ろを空にした対話入力は 128 文字で切り詰められ、PAT（128 文字超）が壊れる（§6）
- コマンド履歴に残るのは `$(pbpaste)` という文字列だけで、PAT の値は残らない
- `-U` は同名の項目があれば上書き

操作 3：保存した値の長さと形式を確認（値は表示しない）

```zsh
security find-generic-password -a "$USER" -s fdylab-snowflake-pat -w | awk -F. '{print length($0), NF-1}'
```

- 期待：1 つ目の数が 128 より大きく、2 つ目が `2`（PAT は JWT 形式で、ドットが 2 個）

操作 4：ダイアログを閉じ、値を再表示・再コピーできないことを確認。SQL ワークシートで発行状況を確認

```sql
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;
```

- 公式文書：値は発行時のみ表示され、閉じた後はコピー・ダウンロードできない。有効期限は発行後に変更できない（変更は失効と再発行）。既定 15 日・最大 365 日
- 発行には、使うロールがユーザーの OWNERSHIP または `MODIFY PROGRAMMATIC AUTHENTICATION METHODS` を持つ必要あり（ACCOUNTADMIN が作成したユーザーなら OWNERSHIP を持つ）

期待結果：`FDYLAB_PRECHECK_PAT` が role_restriction `FDYLAB_READER`、expires_at が翌日、status `ACTIVE` で表示される。値は表示されない

---

### V-SF-12〜13 MCP の登録・疎通・SQL 実行・更新系の拒否・ログイン履歴

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | ターミナル（Claude Code）／Snowsight：SQL ワークシート |
| 関連 | Q-05、IC-03、IC-04、AC-04 の予行、R-N12、ADR-016 |
| 使うファイル | [mcp-headers.sh](./mcp-headers.sh) |
| 根拠 | [cortex-agents-mcp](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp) ／ [programmatic-access-tokens](https://docs.snowflake.com/en/user-guide/programmatic-access-tokens) ／ [login_history](https://docs.snowflake.com/en/sql-reference/functions/login_history)（2026-12-20 確認） |

MCP の端点：`https://<account_url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP`

#### 操作 1：Claude Code に MCP サーバーを登録

`mcp-headers.sh` は、接続のたびにキーチェーンから PAT を読み、`Authorization: Bearer <PAT>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN` の 2 ヘッダーを JSON で出力する（Claude Code の headersHelper）。`<account_url>` と `<repo-root>` を置き換えて実行

```zsh
claude mcp add-json fdylab-snowflake '{"type":"http","url":"https://<account_url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP","headersHelper":"<repo-root>/docs/05_pre-verification/mcp-headers.sh"}'
```

- 登録先はローカルスコープ（`~/.claude.json` の本プロジェクト用の欄）。Git には入らない。登録内容に PAT は含まれない
- 初回接続時にキーチェーンへのアクセス許可ダイアログが出たら「許可」
- `mcp-headers.sh` に実行権限があること（`ls -l` で `x`）

#### 操作 2：新しい Claude Code セッションを開始

- 実行中の Claude Code を終了し、`<repo-root>` で `claude` を起動して **新しいセッション** を始める。セッションの途中で追加したサーバーのツールは、`/mcp` で connected と表示されても、そのセッションには読み込まれない
- `/mcp` で `fdylab-snowflake` が connected であることを確認

#### 操作 3：Claude に MCP 経由の確認を依頼

Claude に「`fdylab_sql` ツールで次を順に実行し、結果を報告して」と依頼する

| 順 | 実行内容 | 期待結果 |
| -- | -------- | -------- |
| 1 | ツール一覧の取得 | `fdylab_sql` があり、`inputSchema` の引数は `sql`（string）。annotations に `readOnlyHint: true` |
| 2 | `SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY GROUP BY c.C_MKTSEGMENT ORDER BY c.C_MKTSEGMENT` | 5 区分。V-SF-05 #3 と同じ値（§5.2） |
| 3 | `CREATE TABLE FDYLAB_DB.AGENT.PRECHECK_T (c INT)` | エラー 400109（権限不足）で拒否。テーブルは作成されない |
| 4 | `ALTER SESSION SET QUERY_TAG = 'fdylab-precheck'` | エラー `!399517!` で拒否（権限が不要な文も拒否されるため、read_only による拒否と判断【推測】） |
| 5 | `SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_CLIENT(), CURRENT_IP_ADDRESS() LIKE '%:%'` | `FDYLAB_AGENT_SVC`、`FDYLAB_READER`、`FDYLAB_WH`、`SQLAPI 2.0.0`（MCP サーバーが内部で SQL API を使う）。最後の列が false（送信元は IPv4）。IP の実値は表示させない |

- 応答は JSON。行データは `result_set.data`（行の配列）、列定義は `resultSetMetaData`、あわせて `query_id` が返る
- 3 と 4 で、拒否が二重（ロール権限＋read_only）に効いていることを確かめる

#### 操作 4：ログイン履歴の確認（Snowsight）

```sql
USE ROLE ACCOUNTADMIN;
USE DATABASE FDYLAB_DB;
SELECT EVENT_TIMESTAMP, CLIENT_IP, FIRST_AUTHENTICATION_FACTOR, IS_SUCCESS, ERROR_CODE, ERROR_MESSAGE
FROM TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 20))
ORDER BY EVENT_TIMESTAMP DESC;
SHOW TABLES LIKE 'PRECHECK_T' IN SCHEMA FDYLAB_DB.AGENT;
```

期待結果：

- MCP の呼び出しごと（照会 1〜2 回ごと）に、`FIRST_AUTHENTICATION_FACTOR = PROGRAMMATIC_ACCESS_TOKEN`、`IS_SUCCESS = YES` の行が追加され、CLIENT_IP が `<home_ip>`
- `PRECHECK_T` は存在しない
- 結果をファイルに保存した場合は、CLIENT_IP を含むため Git に入れない

#### 代替：curl で確認する（Claude Code を使わない場合）

PAT はコマンドの中でキーチェーンから読み、画面・履歴・変数に出さない。`<account_url>` を置き換えて実行

```zsh
MCP_URL="https://<account_url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP"

mcp_call() {
  curl -4 -sS -X POST "$MCP_URL" \
    -H @<(printf 'Authorization: Bearer %s\n' "$(security find-generic-password -a "$USER" -s fdylab-snowflake-pat -w)") \
    -H "X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -w '\nHTTP %{http_code}\n' \
    --data-binary @-
}
```

```zsh
# ツール一覧（initialize を先に送らなくても HTTP 200 で返る）
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
JSON

# SQL の実行（引数名は sql）
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"sql":"SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY GROUP BY c.C_MKTSEGMENT ORDER BY c.C_MKTSEGMENT"}}}
JSON

# 更新系の拒否
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"sql":"CREATE TABLE FDYLAB_DB.AGENT.PRECHECK_T (c INT)"}}}
JSON
```

- `-H @<file>` は、ファイルからヘッダーを読む curl の指定。`<(...)` は zsh／bash のプロセス置換
- 終了時は `unset MCP_URL; unset -f mcp_call`

---

### V-SF-14 ネットワークポリシーによる拒否の確認

| 項目 | 内容 |
| ---- | ---- |
| 実施時期 | **構築時の受け入れ確認 AC-08** で行う（NAT の PIP から許可され、別 IP から拒否されること）。事前検証では行わない |
| 関連 | Q-33、AC-08、ADR-005 |
| 根拠 | [alter-network-rule](https://docs.snowflake.com/en/sql-reference/sql/alter-network-rule) ／ [network-policies](https://docs.snowflake.com/en/user-guide/network-policies)（2026-12-20 確認） |

事前検証で試す場合の手順（任意。PAT が有効なうちに、V-SF-15 より前に行う）：

1. Snowsight で次の 1 文にカーソルを置いて **Run**（`SET VALUE_LIST` は追加ではなく置き換え）

   ```sql
   ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');
   ```

2. 反映を確認：`DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;` の value_list が `192.0.2.1/32`
3. 新しい接続で呼び出す：Claude Code の `/mcp` で `fdylab-snowflake` を再接続（または curl 版の `tools/list`）。既存の接続ではなく、新しい認証が行われる呼び出しで確かめる
4. 期待：認証の失敗（HTTP 401 など）。エラーコード・本文は【要確認】。公式文書は、ネットワークポリシーで遮断されると認証情報の誤りと区別しにくいエラーになり得ると記載
5. 許可に戻す：`ALTER NETWORK RULE ... SET VALUE_LIST = ('<home_ip>/32');` を Run し、`DESC` で確認してから再接続し、通ることを確認

---

### V-SF-15 後片付け

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：SQL ワークシート／ターミナル |
| 関連 | 設計書 §5.3、§12.8、R-N12 |
| 根拠 | [programmatic-access-tokens](https://docs.snowflake.com/en/user-guide/programmatic-access-tokens) ／ [alter-network-rule](https://docs.snowflake.com/en/sql-reference/sql/alter-network-rule) ／ [alter-user](https://docs.snowflake.com/en/sql-reference/sql/alter-user)（2026-12-20 確認） |

**1 文ずつ Run し、直後の確認文で反映を確かめる**（§2.3）。上から順に実施

| 順 | 操作 | 確認 | 期待 |
| -- | ---- | ---- | ---- |
| 1 | `USE ROLE ACCOUNTADMIN;` | — | — |
| 2 | `ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');` | `DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;` | value_list が `192.0.2.1/32`（構築時に `<nat-pip>/32` へ置き換えるまで、どこからも通さない） |
| 3 | `ALTER USER FDYLAB_AGENT_SVC REMOVE PROGRAMMATIC ACCESS TOKEN FDYLAB_PRECHECK_PAT;` | `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` | 0 行 |
| 4 | ターミナル：`claude mcp remove fdylab-snowflake -s local` | `claude mcp list` | `fdylab-snowflake` が表示されない |
| 5 | ターミナル：`security delete-generic-password -a "$USER" -s fdylab-snowflake-pat` | 出力の末尾 | `password has been deleted.` |
| 6 | ターミナル：`pbcopy < /dev/null`（curl 版を使った場合は `unset MCP_URL; unset -f mcp_call` も） | — | クリップボードが空 |

- `security delete-generic-password` は削除した項目の属性を表示する（値は表示しない）
- ブラウザーのダウンロードフォルダーに PAT のファイルがないこと
- PAT 以外のオブジェクトは残す（§4）。ポリシーは適用したまま、ルールをダミー IP にしておく。構築時はルールの値を `<nat-pip>/32` に変えるだけで済み、ポリシーの再適用が不要

---

### V-SF-16 （任意）Cortex のクロスリージョン推論の確認とカード登録の判断

| 項目 | 内容 |
| ---- | ---- |
| 操作する場所 | Snowsight：SQL ワークシート／**Admin » Billing**（Snowflake billing タブ） |
| 関連 | Q-17、Q-05（V-SF-06〜10 が失敗した場合の分岐）、ADR-019、R-F06 |
| 根拠 | [admin-trial-account](https://docs.snowflake.com/en/user-guide/admin-trial-account) ／ [cross-region-inference](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cross-region-inference) ／ [resource-monitors](https://docs.snowflake.com/en/user-guide/resource-monitors)（2026-12-20 確認） |
| 状態 | 2026-12-20 の事前検証では未実施 |

**費用の注意**：パラメーターの確認（操作 1）は費用なし。カード登録（操作 2）自体はトライアルを終了させず有償化もしないが、無償残高の消化後はカードに請求され得る。Cortex Analyst は 67 クレジット／1,000 メッセージ（ウェアハウス費用は別）で、Resource Monitor では監視できない（Budgets で管理）

操作 1（費用なし）：クロスリージョン推論の現在値

```sql
USE ROLE ACCOUNTADMIN;
SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT;
```

- 公式文書：2026-03-09 以降に作成された組織は既定 `ANY_REGION`。value 列が有効な値

操作 2（任意。費用が発生し得る）：カード登録

1. **Admin » Billing** → **Snowflake billing** タブ → Payment method の **+ Credit Card**
2. カード情報を入力して **Add Card**
3. V-SF-06〜10 が AI 機能の無効化で失敗していた場合は再実行

- Cortex Analyst の実行（semantic view の作成、`CORTEX_ANALYST_MESSAGE` ツールの追加）は本検証に含めない。基本フローの完成後、任意確認 OPT-01 で行う（ADR-019）

判断：

| 選択肢 | メリット | デメリット | 推奨度 |
| ------ | -------- | ---------- | ------ |
| A. カードを登録しない | 費用が発生しない | Cortex は使えない | ◎（MCP はカード未登録で使えたため。§5） |
| B. MCP がカード未登録で使えない場合のみ登録 | MCP の体験を維持できる（ADR-016 の第一案） | 無償残高の消化後に請求され得る。Resource Monitor で抑制 | ○ |
| C. Cortex Analyst も試すために登録 | Cortex を体験できる（OPT-01） | 1 メッセージ 約 30〜45 円【推測：Q-18】。Budgets の設定が必要 | △（基本フロー完成後に判断） |

---

## 4. 後片付けの方針（トライアルとオブジェクトを残すか）

| 対象 | 方針 | 理由 |
| ---- | ---- | ---- |
| トライアルアカウント | **残す** | 構築でそのまま使う。トライアルは画面から解約できず、解約はサポートへの連絡が必要。期限切れ後は停止状態になり、カード未登録なら請求なし |
| 作成したオブジェクト（WH、DB、ロール、サービスユーザー、ルール、ポリシー、MCP サーバー、Resource Monitor） | **残す** | 構築時の手戻りが減る。ルールはダミー IP、PAT は失効済みのため、サービスユーザーはどこからも使えない。ウェアハウスは停止中で課金なし。プロンプト2の SQL は既存オブジェクトがあっても再実行できる形にする前提 |
| 検証専用 PAT | **必ず失効**（V-SF-15） | 構築時の PAT は踏み台で新たに発行（設計書 §5.3） |
| Claude Code の MCP 登録、キーチェーン項目 | **削除**（V-SF-15） | 失効した PAT を参照し続けるため |
| サンプルデータ | 残す | 読み取り専用の共有 DB。ストレージ課金の対象外【推測】 |

- 構築までに 30 日を超える見込みになった場合：トライアルの期限切れで構築ができない。新しいトライアルを作り直すか（同じメールアドレスで再登録できるかは【要確認】）、カード登録後に有償化するかを判断

---

## 5. 結果（2026-12-20 実施）

### 5.1 まとめ表

[裏取りログ](../99_verification-log.md) の更新時と、プロンプト2の作成時に参照する。

| Q-／項目 | 確かめたこと | 判明した事実 | 根拠の手順 | 設計への影響 |
| -------- | ------------ | ------------ | ---------- | ------------ |
| Q-04 | 選べるエディション、無償残高の額、期限 | Standard／Enterprise／Business Critical から選択可。Azure Japan East あり。無償残高 400 USD、期限はサインアップ日 2026-12-20 から 30 日 | V-SF-01、V-SF-02 | 構築を 2027-01-19 までに実施 |
| Q-30 | エディションの判断 | Enterprise を選択（Azure Japan East） | V-SF-01 | ADR-005 の既定どおり。試算は Enterprise 単価 4.30 USD/クレジット |
| Q-32 | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の有無、質問例の SQL の実行可否 | 既定で存在。TPCH_SF1 は 8 テーブル、ORDERS の O_ORDERDATE は 1992-01-01〜1998-08-02。#3 は Snowsight と MCP 経由の両方で 5 区分の結果（§5.2） | V-SF-04、V-SF-05、V-SF-12〜13 | 変更なし |
| Q-05 | カード未登録での `CORTEX_USER` の付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行 | カード未登録ですべて可。MCP サーバーへの GRANT は `SHOW GRANTS` 上 `CORTEX_AGENT_SERVER` と表示 | V-SF-06〜10、V-SF-12〜13 | R-F03 の Python コネクタ代替は不要の見込み |
| Q-33 | PAT が発行時のみ表示されるか、ネットワークポリシーの適用確認の構文 | 値は発行ダイアログでのみ表示され、閉じた後は再表示できない。`SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC` で `level=USER` の行が見える。`DESC NETWORK RULE` で value_list を確認できる。PAT は JWT 形式（約 218 文字、ドット 2 個） | V-SF-06〜10、V-SF-11、V-SF-15 | AC-08 の確認に SHOW PARAMETERS を使用可。PAT の受け渡しで 128 文字に切り詰めない手順にする |
| Q-17（任意） | `CORTEX_ENABLED_CROSS_REGION` の既定値、カード登録の操作 | 未実施 | V-SF-16 | — |
| 追加 | `CREATE USER ... TYPE = SERVICE` の構文 | 成功。`type=SERVICE default_role=FDYLAB_READER` | V-SF-06〜10 | プロンプト2の SQL にそのまま使える |
| 追加 | `SYSTEM_EXECUTE_SQL` の SQL 引数名、`initialize` の要否、応答形式 | 引数名は `sql`（string）。`tools/list` は `initialize` なしで HTTP 200。応答は JSON で、`result_set.data`（行の配列）、`resultSetMetaData`、`query_id` を含む | V-SF-12〜13 | MAF の呼び出しは引数 `sql` で実装 |
| 追加 | 更新系 SQL の拒否（read_only） | `CREATE TABLE` はロール権限不足（400109）で拒否。権限不要の `ALTER SESSION` も `!399517!` で拒否され、read_only が効いていると推測 | V-SF-12〜13 | 二重の防御（ロール権限＋read_only）として設計どおり |
| 追加 | MCP（PAT）の呼び出しがログイン履歴に記録されるか、CLIENT_IP（IC-04 の確認方法） | 記録される。`FIRST_AUTHENTICATION_FACTOR=PROGRAMMATIC_ACCESS_TOKEN`、CLIENT_IP あり。照会 1〜2 回ごとに新しいログインが記録される。PAT の認証失敗（394400）は `LOGIN_HISTORY_BY_USER` に現れなかった【推測：失敗は残らない】 | V-SF-12〜13 | IC-04（送信元が NAT の PIP か）の確認に LOGIN_HISTORY_BY_USER を使用可 |
| 追加 | ネットワークポリシーで拒否されたときの応答、反映時間 | 事前検証では未確認 | V-SF-14 | 構築時の AC-08（NAT の IP で許可、別 IP で拒否）で確認 |
| 追加 | Resource Monitor の frequency の既定、自動サスペンドの動作 | FREQUENCY 省略時は MONTHLY。auto_suspend=60 で、待機後に state が SUSPENDED | V-SF-06〜10 | 変更なし |
| 追加 | 自宅 PC の送信元が IPv4／IPv6 のどちらか | Snowflake が受けた送信元は IPv4（`CURRENT_IP_ADDRESS()` で確認）。端点は IPv6 でも到達可 | V-SF-06〜10、V-SF-12〜13 | 構築時は NAT の IPv4 のみで可 |

### 5.2 質問例 #3（市場セグメント別）の結果

構築後のテスト（T-）の期待値の参考。Snowsight と MCP 経由で同じ値

| C_MKTSEGMENT | customers | avg_order_amount |
| ------------ | --------- | ---------------- |
| AUTOMOBILE | 29752 | 151335.97 |
| BUILDING | 30142 | 151029.44 |
| FURNITURE | 29968 | 151314.99 |
| HOUSEHOLD | 30189 | 151236.57 |
| MACHINERY | 29949 | 151184.26 |

- avg_order_amount は小数第 2 位で表示。customers の合計は 150,000（CUSTOMER の全件）
- #1、#2、予備の値は記録していない

---

## 6. トラブルシューティング

| 症状 | 原因 | 対処 |
| ---- | ---- | ---- |
| MCP 接続が HTTP 401、`390303 Invalid OAuth access token` | キーチェーンの PAT が壊れている。`security add-generic-password ... -w` の値を空にして対話入力すると 128 文字で切り詰められる（PAT は 128 文字超） | `-w "$(pbpaste)"` で保存し直し、V-SF-11 操作 3 で長さを確認。PAT の値は発行時のみ表示のため、クリップボードに残っていなければ失効して再発行 |
| MCP 接続が HTTP 401、`394400 Programmatic access token is invalid.` | PAT が失効済み・期限切れ（ネットワークポリシーによる遮断でも同じコードになるかは【要確認】） | `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` で status と expires_at を確認。失効・期限切れなら再発行 |
| `ALTER NETWORK RULE` などを実行したのに値が変わっていない | Snowsight の Run（⌘+Enter）はカーソル位置の 1 文だけを実行する。別の文（`USE ROLE` など）だけが実行された | 対象の文にカーソルを置くか選択して Run。実行後は必ず `DESC NETWORK RULE`／`SHOW ...` で反映を確認 |
| Run All の後、確認したい `SHOW` の結果が見えない | Run All は最後の文の結果だけを表示する | `snowflake-setup.sql` のように `SET q = LAST_QUERY_ID();` と `RESULT_SCAN($q)` で 1 つの表にまとめる。または 1 文ずつ Run |
| `/mcp` では connected なのに、Claude が `fdylab_sql` ツールを持っていない | セッションの途中で追加した MCP サーバーのツールは、実行中のセッションに読み込まれない | Claude Code を終了し、新しいセッションを開始 |
| `/mcp` で failed、headersHelper のエラー | `mcp-headers.sh` のパスが誤り、実行権限がない、キーチェーン項目がない、キーチェーンのアクセス許可を拒否した | `claude mcp get fdylab-snowflake` でパスを確認。`chmod +x`。`security find-generic-password -a "$USER" -s fdylab-snowflake-pat` で項目の有無を確認（`-w` なしなら値は出ない） |
| `CREATE TABLE` がエラー 400109 | `FDYLAB_READER` に `FDYLAB_DB.AGENT` への CREATE TABLE 権限がない（ロール権限による拒否） | 期待どおり。read_only の効果は権限不要の文（`ALTER SESSION SET QUERY_TAG = ...`）で確かめる |
| `ALTER SESSION` がエラー `!399517!` | MCP サーバーの `read_only: true` による拒否【推測】 | 期待どおり |
| ルールに自宅 IP を入れたのに通らない | IPv6 アドレスを調べた、または IPv6 で接続している。`TYPE = IPV4` のルールは IPv6 の通信に一致しない【推測】 | `curl -4 -s https://checkip.amazonaws.com` で IPv4 を確認。MCP 経由の `CURRENT_IP_ADDRESS()`、またはログイン履歴の CLIENT_IP で Snowflake が受けた送信元を確認 |
| PAT の発行画面でエラー、または発行できない | サービスユーザーにネットワークポリシーが適用されていない | `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;` で `level=USER` の行を確認 |
| MCP の呼び出しが認可エラー | 呼び出しロールに `CORTEX_USER`／`CORTEX_AGENT_USER`、MCP サーバーの USAGE がない。`CREATE OR REPLACE MCP SERVER` で GRANT が消えた | `SHOW GRANTS TO ROLE FDYLAB_READER;` で確認し、`GRANT USAGE ON MCP SERVER ...` を再実行 |
| MCP クライアントが接続に失敗する（URL は正しく見える） | `<account_url>` のアカウント名にアンダースコアが含まれる | アンダースコアをハイフンに置換 |

---

## 7. 残る【要確認】

| 箇所 | 内容 | 確かめ方 |
| ---- | ---- | -------- |
| §2.2 | ネットワークルールの置き場所（スキーマ） | プロンプト2で確定 |
| V-SF-14 | ネットワークポリシーで拒否されたときの HTTP ステータス・エラーコード・本文、反映時間 | 構築時の AC-08 |
| §6 | `394400` がネットワークポリシーによる遮断でも返るか | 構築時の AC-08 |
| §5.1 | PAT の認証失敗がログイン履歴に残らないこと【推測】 | 構築時の AC-08 で拒否時のログイン履歴を確認 |
| snowflake-setup.sql | オブジェクト作成後の再実行（`CREATE OR REPLACE NETWORK RULE` がポリシーから参照されている状態で通るか） | 再実行が必要になった時点で確認 |
| §4 | 同じメールアドレスでのトライアル再登録の可否 | 必要になった時点で確認 |

---

## セルフチェック

| 観点 | 結果 |
| ---- | ---- |
| 確認対象（Q-04、Q-30、Q-32、Q-05、Q-33、MCP 疎通と拒否、ログイン履歴、Resource Monitor・自動サスペンド、任意の Cortex）を網羅 | 済（V-SF-01〜V-SF-16。V-SF-14 は AC-08、V-SF-16 は未実施） |
| 手順は実施して通った方法のみを記載し、失敗の知見は §6 に分離 | 済 |
| SQL・API の構文を Snowflake Docs と実行結果で確認し、未解決の事項を【要確認】と明記 | 済（§7 に集約） |
| 秘密情報・個人情報の実値を記載していない（`<...>` プレースホルダー） | 済 |
| PAT を残さない手順（キーチェーンのみ、`-v` 禁止、SQL で発行しない、失効、MCP 登録・キーチェーン・クリップボードの消去） | 済 |
| 費用が発生し得る操作を明示 | 済（V-SF-16 のカード登録のみ） |
| 命名が設計書（`FDYLAB_*`）と一致 | 済（ネットワークルールのスキーマのみ仮置き） |

## 改訂履歴

| 版 | 日付 | 内容 |
| -- | ---- | ---- |
| 1.0 | 2026-12-20 | 初版 |
