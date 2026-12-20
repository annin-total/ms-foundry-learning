# Snowflake トライアル事前検証手順書

| 項目 | 内容 |
|---|---|
| 文書の位置づけ | 構築手順書（プロンプト2）の作成前に、学習者が Snowflake 単体で未確定事項（Q-）を確かめるための手順書 |
| 対象 | Snowflake トライアルアカウント（Azure Japan East）。Azure リソースは作らない |
| 関連 | [要件定義書](../01_requirements.md) §5.2、§9.2、§9.3（IC-03）／[設計書](../02_design.md) §3.2、§5.3、§7.4、§7.5、§11.2、§12.8／[ADR-005](../adr/ADR-005-snowflake-trial-public-network-policy.md)、[ADR-016](../adr/ADR-016-snowflake-mcp-direct-call.md)、[ADR-019](../adr/ADR-019-cortex-analyst-optional.md)、[ADR-020](../adr/ADR-020-key-vault-private-mi.md)／[裏取りログ](../99_verification-log.md) V-06、V-07、V-16、V-17、V-21 |
| 根拠の確認日 | 2026-12-20（各手順の「根拠」欄の URL） |

---

## 1. 目的と前提

### 1.1 目的

| 確かめること | 関連 Q-／IC- |
|---|---|
| サインアップで選べるエディション、無償残高の額、期限 | Q-04、Q-30、IC-03 |
| `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の有無と、質問例の SQL が実行できるか | Q-32、IC-03 |
| トライアル（カード未登録）で `SNOWFLAKE.CORTEX_USER` 系ロールの付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行ができるか | Q-05、IC-03 |
| サービスユーザーの PAT の発行操作、値が発行時のみ表示されるか、ネットワークポリシーの適用確認の構文 | Q-33、IC-03 |
| ネットワークポリシーで許可外 IP からの PAT が拒否されること、拒否時のエラーの見え方 | Q-33（設計 §5.3、AC-08 の予行） |
| Resource Monitor とウェアハウスの自動サスペンド（60 秒）の設定 | R-N06、設計 §11.2、§12.8 |
| （任意）Cortex のクロスリージョン推論の既定値、カード登録の操作 | Q-17 |

### 1.2 前提

| 項目 | 内容 |
|---|---|
| 所要時間 | 合計 約 2〜2.5 時間（サインアップ 15 分、データ確認 20 分、オブジェクト作成 20 分、MCP・PAT 40 分、ネットワークポリシー 20 分、Resource Monitor・後片付け 20 分）【推測】 |
| 費用 | クレジットカードを登録しない限り 0 円。ウェアハウスの消費は無償残高から引かれる（本手順の想定は 1 クレジット未満【推測】） |
| 費用が発生し得る操作 | V-SF-16 のクレジットカード登録のみ（任意）。カード登録後は、無償残高の消化後にカードへ請求される可能性あり（admin-trial-account） |
| トライアル期限 | サインアップ日から 30 日、または無償残高の消化の早い方。**本検証のサインアップで期限が始まる**ため、構築（プロンプト2の手順実施）を 30 日以内に予定できる時期に行う |
| 操作する PC | 自宅 PC（macOS、zsh）。ブラウザーで Snowsight、ターミナルで curl |
| 操作するユーザー | サインアップ時に作る管理者ユーザー（`<snowflake-admin-user>`、ACCOUNTADMIN） |

### 1.3 秘密情報の扱い（必ず守る）

- PAT の値は、**ファイル・チャット・メモ・スクリーンショット・Git に残さない**。結果記入欄にも書かない
- PAT はターミナルのシェル変数にのみ置き、`read -s` で入力する（コマンド履歴に残さない）。終了時に変数とクリップボードを消去（V-SF-15）
- curl の `-v`（詳細表示）は使わない（`Authorization` ヘッダーが画面に出るため）
- PAT を SQL（`ALTER USER ... ADD PROGRAMMATIC ACCESS TOKEN`）で発行しない。結果がワークシートの実行結果に残るため、本検証では Snowsight の画面で発行
- 本検証の PAT は検証専用（有効期限 1 日）で、最後に失効させる。構築時の PAT は設計どおり踏み台 VM で新たに発行（設計書 §5.3）
- 結果記入欄に書いてよいもの：OK／NG、エラーメッセージ、件数・集計値、エディション名、残高の額。アカウント識別子・URL・IP アドレスは `<...>` のまま、または伏せて記入

---

## 2. 準備物

| 準備物 | 内容 |
|---|---|
| メールアドレス | トライアル登録用 |
| ブラウザー | Snowsight 用（Chrome／Edge など） |
| ターミナル | macOS のターミナル（zsh）。`curl` が使えること |
| 本手順書の SQL | Snowsight の SQL ワークシートに貼り付けて使う |
| 結果の記入先 | 本ファイルのコピー（`tmp/` など Git の追跡対象外）に記入し、判明した事実だけを §5 のまとめ表に転記 |

### 2.1 本手順で使うプレースホルダー

| プレースホルダー | 意味 | 取得手順 |
|---|---|---|
| `<orgname>`、`<account_name>` | 組織名、アカウント名 | V-SF-02 |
| `<account_url>` | `<orgname>-<account_name>.snowflakecomputing.com`（アンダースコアはハイフンに置換） | V-SF-02 |
| `<home_ip>` | 自宅 PC の送信元 IPv4 アドレス | V-SF-10 |
| `<sql_arg_name>` | `SYSTEM_EXECUTE_SQL` ツールの SQL 引数名 | V-SF-12 の `tools/list` の結果から読み取る |
| `<nat-pip>` | 構築時の NAT Gateway の PIP（本検証では未確定） | 構築時 |

### 2.2 作成するオブジェクト（設計書 §3.2、§7.4 の命名）

| オブジェクト | 名前 | 本検証後 |
|---|---|---|
| ウェアハウス | `FDYLAB_WH` | 残す（§4） |
| データベース／スキーマ | `FDYLAB_DB`／`FDYLAB_DB.AGENT` | 残す |
| ロール | `FDYLAB_READER` | 残す |
| サービスユーザー | `FDYLAB_AGENT_SVC` | 残す |
| ネットワークルール | `FDYLAB_DB.AGENT.FDYLAB_NR_NAT` | 残す（値はダミー IP） |
| ネットワークポリシー | `FDYLAB_NP_AGENT` | 残す |
| MCP サーバー | `FDYLAB_DB.AGENT.FDYLAB_MCP` | 残す |
| Resource Monitor | `FDYLAB_RM` | 残す |
| PAT（検証専用） | `FDYLAB_PRECHECK_PAT` | **失効させる** |

- ネットワークルールはスキーマに属するオブジェクト。設計書ではスキーマが未指定のため、本検証では `FDYLAB_DB.AGENT` に作成【要確認：置き場所はプロンプト2で確定】

---

## 3. 手順

### 手順の一覧

| ID | 手順 | 区分 | 関連 Q-／IC- |
|---|---|---|---|
| V-SF-01 | サインアップとエディション一覧の記録 | 必須 | Q-04、Q-30、IC-03 |
| V-SF-02 | 初回ログイン、残高・期限・アカウント識別子の確認 | 必須 | Q-04 |
| V-SF-03 | ウェアハウス `FDYLAB_WH` の作成 | 必須 | R-N06 |
| V-SF-04 | `SNOWFLAKE_SAMPLE_DATA` の有無の確認 | 必須 | Q-32、IC-03 |
| V-SF-05 | 質問例の SQL の実行 | 必須 | Q-32 |
| V-SF-06 | Resource Monitor `FDYLAB_RM` の作成と割り当て | 必須 | R-N06 |
| V-SF-07 | 自動サスペンド（60 秒）の確認 | 必須 | R-N06 |
| V-SF-08 | データベース・ロール・サービスユーザーの作成と権限付与 | 必須 | Q-05、IC-03 |
| V-SF-09 | MCP サーバー `FDYLAB_MCP` の作成 | 必須 | Q-05、IC-03 |
| V-SF-10 | ネットワークルール・ポリシーの作成とサービスユーザーへの適用 | 必須 | Q-33 |
| V-SF-11 | PAT の発行（Snowsight） | 必須 | Q-33 |
| V-SF-12 | MCP の疎通（`tools/list`） | 必須 | Q-05 |
| V-SF-13 | MCP 経由の SQL 実行と更新系の拒否 | 必須 | Q-05、AC-04 の予行 |
| V-SF-14 | ネットワークポリシーによる拒否の確認 | 必須 | Q-33、AC-08 の予行 |
| V-SF-15 | 後片付け（PAT 失効、ルールをダミー IP に、変数消去） | 必須 | — |
| V-SF-16 | （任意）Cortex のクロスリージョン推論の確認とカード登録の判断 | 任意 | Q-17 |

- 分岐：V-SF-08 または V-SF-09 が AI 機能の無効化を理由に失敗した場合は、V-SF-16 の判断欄で「カードを登録して再試行するか」「Python コネクタに切り替えるか（R-F03）」を決める。V-SF-10〜V-SF-15 は MCP が使えなくても PAT・ネットワークポリシーの確認として実施できる（V-SF-12、V-SF-13 は省略、V-SF-14 は省略）

---

### V-SF-01 サインアップとエディション一覧の記録

| 項目 | 内容 |
|---|---|
| 操作する場所 | ブラウザー：Snowflake のトライアル登録画面（`https://signup.snowflake.com/`） |
| 関連 | Q-04、Q-30、IC-03、ADR-005 |
| 根拠 | https://docs.snowflake.com/en/user-guide/admin-trial-account （2026-12-20 確認） |

操作：

1. 登録画面で氏名・メールアドレスなどを入力
2. 次の画面で **エディション**、**クラウド**、**リージョン** を選ぶ。選ぶ前に、エディションの選択肢を **すべて記録**（Business Critical が選べるかも記録。EXT-05 の判断材料）
3. クラウド：Microsoft Azure、リージョン：Japan East を選ぶ（一覧に Japan East がなければ記録して中断）
4. エディションは下表で判断して選ぶ（作成後に変更不可）
5. 届いたメールのリンクから、管理者ユーザー名とパスワードを設定

エディションの判断（Q-30）：

| 選択肢 | メリット | デメリット | 推奨度 |
|---|---|---|---|
| Standard | トライアル後の単価が最も安い（Azure Japan East 2.85 USD/クレジット）。無償残高の減りが最も遅い | Enterprise 限定機能は使えない（本学習の範囲では不要【推測：Q-30】） | ○ |
| **Enterprise** | Snowflake がトライアルで推奨。機能の制約で詰まる可能性が最も低い | 単価が Standard の約 1.5 倍（4.30 USD/クレジット）。無償残高の減りが速い | **◎（ADR-005 の既定。迷ったらこちら）** |
| Business Critical | Private Link（EXT-05）を試せる可能性 | 単価が最も高い（5.70 USD/クレジット）。トライアルでの Private Link 承認可否が未確定。現行構成では不要 | △（現行構成では選ばない） |

- トライアル期間中はどれを選んでも 0 円。差が出るのは無償残高の減り方と、トライアル後も使い続ける場合の単価のみ
- 「Enterprise Edition の一部機能は追加のクレジットを消費する」と公式に記載あり（admin-trial-account）

期待結果：

- エディションの選択肢が表示され、Azure Japan East を選べる
- 登録完了メールが届き、Snowsight にログインできる

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| 表示されたエディションの選択肢 | |
| Business Critical の有無 | あり ／ なし |
| Azure Japan East の有無 | あり ／ なし |
| 選んだエディション | |
| サインアップ日（期限の起点） | YYYY-MM-DD |
| メモ | |

---

### V-SF-02 初回ログイン、残高・期限・アカウント識別子の確認

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：左側のナビゲーションバー、アカウント選択メニュー／SQL ワークシート |
| 関連 | Q-04 |
| 根拠 | https://docs.snowflake.com/en/user-guide/admin-trial-account ／ https://docs.snowflake.com/en/user-guide/admin-account-identifier （2026-12-20 確認） |

操作：

1. Snowsight に管理者ユーザーでログイン（MFA の登録を求められたら画面の案内に従う）
2. 左側のナビゲーションバーにある **残高のタイル** を確認（ACCOUNTADMIN のみ表示）。タイルの「…」メニューから使用状況の詳細も確認できる
3. 残り日数は公式文書に表示場所の記載がない【要確認】。タイルに表示がなければ、サインアップ日＋30 日で計算
4. アカウント選択メニュー（画面左下のユーザー名・アカウント名の付近）→ アカウントを選び **View account details** → **Account identifier**、**Account/Server URL** を確認（UI 名は変わり得る。下の SQL でも取得できる）
5. SQL ワークシートを開く：左のナビゲーションで **Projects » Workspaces**（または **Worksheets**）→ 新規の SQL ワークシート【要確認：メニュー名は画面で確認】。右上のロールが `ACCOUNTADMIN` であることを確認

SQL（コピー用）：

```sql
USE ROLE ACCOUNTADMIN;
-- アカウント識別子（<orgname>-<account_name>）
SELECT CURRENT_ORGANIZATION_NAME() || '-' || CURRENT_ACCOUNT_NAME() AS account_identifier;
```

- `<account_url>` は `<orgname>-<account_name>.snowflakecomputing.com`。アカウント名にアンダースコア（`_`）があればハイフン（`-`）に置換して使う（MCP クライアントはアンダースコアで接続に失敗し得る。cortex-agents-mcp）

期待結果：

- 残高のタイルに無償残高（額）が表示される
- アカウント識別子が取得できる

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| 無償残高の額（表示単位も記入：USD／クレジット） | |
| 残り日数の表示の有無・場所 | |
| アカウント名にアンダースコアがあるか | あり ／ なし |
| メモ | （識別子・URL の実値は書かない） |

---

### V-SF-03 ウェアハウス `FDYLAB_WH` の作成

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Compute » Warehouses** でも作成可） |
| 関連 | R-N06、設計書 §7.4、§12.8 |
| 根拠 | https://docs.snowflake.com/en/sql-reference/sql/create-warehouse （2026-12-20 確認） |

SQL（コピー用）：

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

期待結果：`SHOW WAREHOUSES` の結果で size が X-Small、auto_suspend が 60、auto_resume が true

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| メモ | |

---

### V-SF-04 `SNOWFLAKE_SAMPLE_DATA` の有無の確認

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Catalog » Database Explorer** で `SNOWFLAKE_SAMPLE_DATA` を探す） |
| 関連 | Q-32、IC-03、R-F04 |
| 根拠 | https://docs.snowflake.com/en/user-guide/sample-data-using （2026-12-20 確認） |

SQL（コピー用）：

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

- 公式手順は続けて `GRANT IMPORTED PRIVILEGES ... TO ROLE PUBLIC` を実行するが、本構成では `FDYLAB_READER` にだけ付与する（V-SF-08）
- `SHOW SCHEMAS ... IN DATABASE`、`SHOW TABLES IN SCHEMA` の構文は sample-data-using に例がない（同ページは「SHOW <objects> を使う」とのみ記載）【要確認】。エラーになれば UI の Database Explorer で確認

期待結果：`SNOWFLAKE_SAMPLE_DATA` が 1 行表示され、`TPCH_SF1` に CUSTOMER、LINEITEM、NATION、ORDERS、PART、PARTSUPP、REGION、SUPPLIER の 8 テーブルがある

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| 既定で存在したか | あり ／ なし（共有から作成した） |
| テーブル数 | |
| メモ | |

---

### V-SF-05 質問例の SQL の実行

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート |
| 関連 | Q-32、要件定義書 §5.2 |
| 根拠 | https://docs.snowflake.com/en/user-guide/sample-data-using （2026-12-20 確認）。SQL は要件定義書 §5.2 の「期待される SQL の概要」にスキーマ修飾を付けたもの |

SQL（コピー用。1 文ずつ実行）：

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

- 4 本ともエラーなく結果が返る（#1 は 5 地域、#2 は 10 行、#3 は 5 区分）
- 注文日が 1992〜1998 年の範囲

結果記入欄（集計値は秘密情報ではないため記入してよい。構築後のテスト T- の期待値の参考）：

| 項目 | 判定 | 結果（上位の値・行数・実行時間） |
|---|---|---|
| #1 | OK ／ NG | |
| #2 | OK ／ NG | |
| #3 | OK ／ NG | |
| 予備 | OK ／ NG | |
| 注文日の範囲 | OK ／ NG | |

---

### V-SF-06 Resource Monitor `FDYLAB_RM` の作成と割り当て

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Admin » Cost management » Resource Monitors » + Resource Monitor**） |
| 関連 | R-N06、設計書 §11.2 |
| 根拠 | https://docs.snowflake.com/en/sql-reference/sql/create-resource-monitor ／ https://docs.snowflake.com/en/user-guide/resource-monitors （2026-12-20 確認） |

SQL（コピー用）：

```sql
USE ROLE ACCOUNTADMIN;
CREATE OR REPLACE RESOURCE MONITOR FDYLAB_RM WITH
  CREDIT_QUOTA = 5
  TRIGGERS
    ON 50 PERCENT DO NOTIFY
    ON 80 PERCENT DO NOTIFY
    ON 100 PERCENT DO SUSPEND
    ON 110 PERCENT DO SUSPEND_IMMEDIATE;
ALTER WAREHOUSE FDYLAB_WH SET RESOURCE_MONITOR = FDYLAB_RM;
SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';
SHOW WAREHOUSES LIKE 'FDYLAB_WH';
```

- 作成できるのは ACCOUNTADMIN のみ
- `FREQUENCY` と `START_TIMESTAMP` は片方だけ指定できない（両方指定するか両方省略）。本手順は両方省略【要確認：省略時のリセット周期。`SHOW RESOURCE MONITORS` の frequency 列で確認して記録】
- 通知（メール・Snowsight）は既定で無効。`NOTIFY_USERS` を指定する場合、対象ユーザーのメールアドレスが検証済みでないと文がエラーになる。本手順では指定しない
- 対象はウェアハウスのみ。Cortex などの AI 機能は監視できない（Budgets で管理。V-SF-16）

期待結果：`SHOW WAREHOUSES` の resource_monitor 列が `FDYLAB_RM`

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| frequency 列の値 | |
| メモ | |

---

### V-SF-07 自動サスペンド（60 秒）の確認

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート（UI では **Compute » Warehouses** の Status 列） |
| 関連 | R-N06、設計書 §12.8 |
| 根拠 | https://docs.snowflake.com/en/sql-reference/sql/create-warehouse （2026-12-20 確認） |

操作：V-SF-05 の SQL を 1 本実行した後、何も実行せずに 2 分待ち、下の SQL を実行

```sql
SHOW WAREHOUSES LIKE 'FDYLAB_WH';
```

- `SHOW WAREHOUSES` 自体はウェアハウスを再開しない【推測】

期待結果：state 列が `SUSPENDED`

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| メモ | |

---

### V-SF-08 データベース・ロール・サービスユーザーの作成と権限付与

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート（1 文ずつ実行し、エラーの文を記録） |
| 関連 | Q-05、IC-03、設計書 §5.3、§7.4 |
| 根拠 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp ／ https://docs.snowflake.com/en/sql-reference/sql/create-user ／ https://docs.snowflake.com/en/sql-reference/sql/grant-role ／ https://docs.snowflake.com/en/user-guide/sample-data-using （2026-12-20 確認） |

SQL（コピー用）：

```sql
USE ROLE ACCOUNTADMIN;

-- データベース・スキーマ
CREATE DATABASE IF NOT EXISTS FDYLAB_DB;
CREATE SCHEMA IF NOT EXISTS FDYLAB_DB.AGENT;

-- 照会用ロール
CREATE ROLE IF NOT EXISTS FDYLAB_READER;
GRANT IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE_SAMPLE_DATA TO ROLE FDYLAB_READER;
GRANT USAGE ON WAREHOUSE FDYLAB_WH TO ROLE FDYLAB_READER;
GRANT USAGE ON DATABASE FDYLAB_DB TO ROLE FDYLAB_READER;
GRANT USAGE ON SCHEMA FDYLAB_DB.AGENT TO ROLE FDYLAB_READER;

-- Q-05：SYSTEM_EXECUTE_SQL の呼び出しロールに必要なデータベースロール
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE FDYLAB_READER;
```

`CORTEX_USER` の付与がエラーになった場合のみ、エラー文を記録してから実行：

```sql
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_AGENT_USER TO ROLE FDYLAB_READER;
```

サービスユーザー：

```sql
CREATE USER IF NOT EXISTS FDYLAB_AGENT_SVC
  TYPE = SERVICE
  DEFAULT_ROLE = FDYLAB_READER
  DEFAULT_WAREHOUSE = FDYLAB_WH;
GRANT ROLE FDYLAB_READER TO USER FDYLAB_AGENT_SVC;

SHOW GRANTS TO ROLE FDYLAB_READER;
DESC USER FDYLAB_AGENT_SVC;
```

- MCP の文書は、`SYSTEM_EXECUTE_SQL` を呼ぶロールに `SNOWFLAKE.CORTEX_USER` または `SNOWFLAKE.CORTEX_AGENT_USER` が必要で、どちらもないと認可エラーになると記載。MCP 文書の GRANT 例は `CORTEX_AGENT_USER`
- サービスユーザーの作成例は公式文書になく、文書の `TYPE`・`DEFAULT_ROLE`・`DEFAULT_WAREHOUSE` プロパティから組み立てた文【要確認：実行結果で確認】
- サービスユーザーはパスワードを設定しない（認証は PAT のみ）

期待結果：

- すべての文が成功する
- `SHOW GRANTS TO ROLE FDYLAB_READER` に `CORTEX_USER`（または `CORTEX_AGENT_USER`）、サンプルデータ、ウェアハウス、DB・スキーマの権限が表示される
- `DESC USER` で TYPE が SERVICE

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| `CORTEX_USER` の付与 | 成功 ／ 失敗（エラー文：　） |
| `CORTEX_AGENT_USER` の付与（実行した場合） | 成功 ／ 失敗（エラー文：　） |
| サービスユーザーの作成 | 成功 ／ 失敗（エラー文：　） |
| エラーが AI 機能の無効化（カード未登録）を示すか | はい ／ いいえ ／ 不明 |
| メモ | |

---

### V-SF-09 MCP サーバー `FDYLAB_MCP` の作成

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート |
| 関連 | Q-05、IC-03、設計書 §7.5、ADR-016 |
| 根拠 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp （2026-12-20 確認） |

SQL（コピー用）：

```sql
USE ROLE ACCOUNTADMIN;
CREATE MCP SERVER IF NOT EXISTS FDYLAB_DB.AGENT.FDYLAB_MCP
  FROM SPECIFICATION $$
    tools:
      - title: "FDYLAB SQL"
        name: "fdylab_sql"
        type: "SYSTEM_EXECUTE_SQL"
        description: "Execute read-only SQL against SNOWFLAKE_SAMPLE_DATA.TPCH_SF1."
        config:
          read_only: true
          query_timeout: 45
          warehouse: "FDYLAB_WH"
  $$;

GRANT USAGE ON MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP TO ROLE FDYLAB_READER;

SHOW MCP SERVERS IN SCHEMA FDYLAB_DB.AGENT;
DESCRIBE MCP SERVER FDYLAB_DB.AGENT.FDYLAB_MCP;
```

- MCP サーバーには ALTER がない。仕様を変えるときは `CREATE OR REPLACE` で全体を再定義し、**置き換えで付与（GRANT）が消える**ため、`GRANT USAGE` を同じ手順で再実行する
- `query_timeout` の 45 秒は設計書 §7.5 の値（P- で確定）。ツール名 `fdylab_sql` も設計書の例

期待結果：

- `CREATE MCP SERVER` が成功し、`SHOW MCP SERVERS` に `FDYLAB_MCP` が表示される
- `DESCRIBE` でツール `fdylab_sql`（`SYSTEM_EXECUTE_SQL`、`read_only: true`）が確認できる

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| `CREATE MCP SERVER` | 成功 ／ 失敗（エラー文：　） |
| エラーが AI 機能の無効化（カード未登録）を示すか | はい ／ いいえ ／ 不明 |
| メモ | |

- 失敗した場合：V-SF-16 の判断欄へ。カードを登録しない判断なら、V-SF-10・V-SF-11・V-SF-15 のみ実施し、Q-05 は「トライアル（カード未登録）では不可」と記録

---

### V-SF-10 ネットワークルール・ポリシーの作成とサービスユーザーへの適用

| 項目 | 内容 |
|---|---|
| 操作する場所 | ターミナル（自宅 IP の確認）／Snowsight：SQL ワークシート（UI では **Governance & security » Network policies** の **Network Rules**・**Network Policies** タブ） |
| 関連 | Q-33、設計書 §5.3、ADR-005 |
| 根拠 | https://docs.snowflake.com/en/sql-reference/sql/create-network-rule ／ https://docs.snowflake.com/en/sql-reference/sql/alter-network-rule ／ https://docs.snowflake.com/en/sql-reference/sql/create-network-policy ／ https://docs.snowflake.com/en/user-guide/network-policies ／ https://docs.snowflake.com/en/sql-reference/sql/alter-user ／ https://docs.snowflake.com/en/sql-reference/sql/show-parameters ／ https://docs.snowflake.com/en/sql-reference/functions/login_history （2026-12-20 確認） |

**注意**：ネットワークポリシーは **サービスユーザー `FDYLAB_AGENT_SVC` にだけ** 適用する。`ALTER ACCOUNT SET NETWORK_POLICY` は実行しない（管理者ユーザーが締め出される恐れがあるため）。ユーザー単位のポリシーは、そのユーザーにのみ効く

操作 1：自宅 PC の送信元 IPv4 アドレス（`<home_ip>`）を確認。次のどちらか

- 方法 A（外部サービスを使わない）：Snowsight のログイン履歴から自分の送信元 IP を読む

```sql
USE ROLE ACCOUNTADMIN;
USE DATABASE FDYLAB_DB;
SELECT EVENT_TIMESTAMP, CLIENT_IP, REPORTED_CLIENT_TYPE, IS_SUCCESS
FROM TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(RESULT_LIMIT => 5))
ORDER BY EVENT_TIMESTAMP DESC;
```

- 方法 B：ターミナルで IPv4 を明示して確認（外部の IP 表示サービスに問い合わせる）

```bash
curl -4 -s https://checkip.amazonaws.com
```

- 方法 A の CLIENT_IP が IPv6（`:` を含む）の場合は、方法 B の IPv4 を使い、以降の curl に `-4` を付ける（IPv4 ルールは IPv6 の通信に一致しない【推測】）

操作 2：ルール・ポリシーを作成し、サービスユーザーに適用

```sql
USE ROLE ACCOUNTADMIN;
CREATE NETWORK RULE IF NOT EXISTS FDYLAB_DB.AGENT.FDYLAB_NR_NAT
  TYPE = IPV4
  MODE = INGRESS
  VALUE_LIST = ('<home_ip>/32')
  COMMENT = 'pre-check: home IP. Replace with <nat-pip> at build time';

CREATE NETWORK POLICY IF NOT EXISTS FDYLAB_NP_AGENT
  ALLOWED_NETWORK_RULE_LIST = ('FDYLAB_DB.AGENT.FDYLAB_NR_NAT');

ALTER USER FDYLAB_AGENT_SVC SET NETWORK_POLICY = FDYLAB_NP_AGENT;
```

操作 3：適用の確認（Q-33）

```sql
-- ポリシーの中身
DESC NETWORK POLICY FDYLAB_NP_AGENT;
DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;

-- ユーザーへの適用（Q-33 で確かめる構文）
SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;
```

- `SHOW PARAMETERS ... IN USER <name>` は SHOW PARAMETERS の構文上は有効だが、文書の説明は「ユーザーのセッションパラメーターの既定値を返す」であり、NETWORK_POLICY が表示されるかは記載がない【要確認：Q-33】
- 表示されない場合の代替：`DESC USER FDYLAB_AGENT_SVC;` の結果に NETWORK_POLICY の行があるか確認【要確認】。または Snowsight の **Governance & security » Network policies** の Network Policies タブの状態表示で確認
- 実質的な確認：V-SF-11 の PAT 発行が成功すれば、サービスユーザーにポリシーが適用されている（サービスユーザーはポリシーなしでは PAT を発行できない）
- `DESC NETWORK RULE` の構文は本手順で参照した文書に例がない【要確認】。エラーなら UI の Network Rules タブで確認

期待結果：

- 3 文とも成功
- `DESC NETWORK POLICY` の allowed_network_rule_list に `FDYLAB_NR_NAT`

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| 方法 A の CLIENT_IP の種別 | IPv4 ／ IPv6 |
| `SHOW PARAMETERS ... IN USER` で NETWORK_POLICY が表示されたか | はい ／ いいえ（エラー文：　） |
| `DESC USER` で NETWORK_POLICY が表示されたか | はい ／ いいえ |
| 確認に使える構文（Q-33 の結論） | |
| メモ | （IP の実値は書かない） |

---

### V-SF-11 PAT の発行（Snowsight）

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：**Governance & security » Users & roles** → ユーザー `FDYLAB_AGENT_SVC` → **Programmatic access tokens** → **Generate new token** |
| 関連 | Q-33、設計書 §5.3 |
| 根拠 | https://docs.snowflake.com/en/user-guide/programmatic-access-tokens （2026-12-20 確認） |

操作：

1. 上記の画面で **Generate new token** を選ぶ
2. ダイアログに入力
   - Name：`FDYLAB_PRECHECK_PAT`（英数字とアンダースコアのみ）
   - Comment：`pre-check only. revoke after test`
   - Expires in：`1`（日）
   - ロール：サービスユーザーはロールの指定が必須。`FDYLAB_READER` を選ぶ
3. **Generate** を選ぶ。表示された値を **コピーだけ** し、**ファイル・メモには貼らない**
4. すぐにターミナルで受け取る（zsh）

```bash
read -rs "SNOWFLAKE_PAT?PAT を貼り付けて Enter: "; echo
echo ${#SNOWFLAKE_PAT}   # 文字数だけ表示して、受け取れたことを確認
```

- bash の場合：`read -rsp "PAT を貼り付けて Enter: " SNOWFLAKE_PAT; echo`
5. ダイアログを閉じ、同じ画面で値を再表示・再コピーできないことを確認（Q-33）
6. SQL ワークシートで発行状況を確認

```sql
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;
```

- 公式文書：値は発行時のみ表示され、閉じた後はコピー・ダウンロードできない。有効期限は発行後に変更できない（変更は失効と再発行）。既定 15 日・最大 365 日
- サービスユーザーの PAT の発行・利用には、ネットワークポリシーの適用が必須
- 発行には、使うロールがユーザーの OWNERSHIP または `MODIFY PROGRAMMATIC AUTHENTICATION METHODS` を持つ必要あり（ACCOUNTADMIN が作成したユーザーなら OWNERSHIP を持つ）

期待結果：

- PAT が発行され、値はダイアログでのみ表示される
- `SHOW USER PROGRAMMATIC ACCESS TOKENS` に `FDYLAB_PRECHECK_PAT`（ロール制限 `FDYLAB_READER`、有効期限が翌日）が表示される。値は表示されない

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| ダイアログを閉じた後に値を再表示できたか | できない（期待どおり） ／ できた |
| ポリシー適用前に発行を試した場合の挙動（任意） | |
| メモ | （PAT の値は書かない） |

---

### V-SF-12 MCP の疎通（`tools/list`）

| 項目 | 内容 |
|---|---|
| 操作する場所 | ターミナル（V-SF-11 と同じウィンドウ。`SNOWFLAKE_PAT` が入っていること） |
| 関連 | Q-05、IC-03、ADR-016 |
| 根拠 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp ／ https://docs.snowflake.com/en/user-guide/programmatic-access-tokens （2026-12-20 確認） |

操作 1：URL と呼び出し用の関数を定義（`<account_url>` を置換。アンダースコアはハイフン）

```bash
MCP_URL="https://<account_url>/api/v2/databases/FDYLAB_DB/schemas/AGENT/mcp-servers/FDYLAB_MCP"

mcp_call() {
  curl -sS -X POST "$MCP_URL" \
    -H "Authorization: Bearer $SNOWFLAKE_PAT" \
    -H "X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -w '\nHTTP %{http_code}\n' \
    --data-binary @-
}
```

- IPv6 で接続してしまう環境では `curl -4 -sS ...` にする（V-SF-10）

操作 2：`tools/list`

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
JSON
```

- 公式文書の curl 例は `initialize` を送らずに `tools/list` を呼んでいる。エラーになった場合のみ、先に下の `initialize` を送ってから再試行【要確認】

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"precheck","version":"0.1"}}}
JSON
```

- `initialize` の params は MCP 仕様の形式【要確認：Snowflake 文書に例なし】

期待結果：

- HTTP 200 で、`tools` に `fdylab_sql` が含まれる
- `fdylab_sql` の `inputSchema` に SQL を渡す引数名がある → これが `<sql_arg_name>`（V-SF-13 で使う）

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| HTTP ステータス | |
| `initialize` の要否 | 不要 ／ 必要 |
| `<sql_arg_name>`（inputSchema の引数名） | |
| 応答形式（JSON ／ text/event-stream） | |
| エラー時のエラー文 | |

---

### V-SF-13 MCP 経由の SQL 実行と更新系の拒否

| 項目 | 内容 |
|---|---|
| 操作する場所 | ターミナル（V-SF-12 の続き） |
| 関連 | Q-05、AC-04 の予行、R-N12 |
| 根拠 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp （2026-12-20 確認） |

- `tools/call` で `SYSTEM_EXECUTE_SQL` に SQL を渡す引数名は公式文書に記載がない【要確認】。V-SF-12 で読み取った `<sql_arg_name>` に置換して実行

操作 1：SELECT（質問例 #3。1 行の SQL にして渡す）

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"<sql_arg_name>":"SELECT c.C_MKTSEGMENT, COUNT(DISTINCT c.C_CUSTKEY) AS customers, AVG(o.O_TOTALPRICE) AS avg_order_amount FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o ON c.C_CUSTKEY = o.O_CUSTKEY GROUP BY c.C_MKTSEGMENT ORDER BY c.C_MKTSEGMENT"}}}
JSON
```

操作 2：更新系（拒否されることの確認）

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"fdylab_sql","arguments":{"<sql_arg_name>":"CREATE TABLE FDYLAB_DB.AGENT.PRECHECK_T (c INT)"}}}
JSON
```

操作 3：Snowsight で照会の主体を確認

```sql
USE ROLE ACCOUNTADMIN;
USE DATABASE FDYLAB_DB;
SELECT EVENT_TIMESTAMP, CLIENT_IP, FIRST_AUTHENTICATION_FACTOR, IS_SUCCESS, ERROR_CODE, ERROR_MESSAGE
FROM TABLE(INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER(USER_NAME => 'FDYLAB_AGENT_SVC', RESULT_LIMIT => 20))
ORDER BY EVENT_TIMESTAMP DESC;
SHOW TABLES LIKE 'PRECHECK_T' IN SCHEMA FDYLAB_DB.AGENT;
```

- MCP（PAT）の呼び出しがログイン履歴に記録されるかは文書に記載がない【要確認】。記録されれば、構築時の IC-04（送信元 IP が NAT の PIP か）の確認方法として使える

期待結果：

- 操作 1：5 区分の結果が返り、V-SF-05 の #3 と同じ値
- 操作 2：エラー（read_only による拒否）。`PRECHECK_T` は作成されない
- 操作 3：`FDYLAB_AGENT_SVC` のログインが記録され、CLIENT_IP が `<home_ip>`【要確認】

結果記入欄：

| 項目 | 記入 |
|---|---|
| 操作 1 の判定 | OK ／ NG |
| 操作 1 の応答形式（結果がどのフィールドに入るか） | |
| 操作 2 の判定（拒否されたか） | OK ／ NG |
| 操作 2 のエラー文 | |
| 操作 3：ログイン履歴に記録されたか・FIRST_AUTHENTICATION_FACTOR の値 | |
| メモ | |

---

### V-SF-14 ネットワークポリシーによる拒否の確認

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート／ターミナル |
| 関連 | Q-33、AC-08 の予行、ADR-005 |
| 根拠 | https://docs.snowflake.com/en/sql-reference/sql/alter-network-rule ／ https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp （2026-12-20 確認） |

操作 1：ルールの許可 IP をダミー（文書用に予約された `192.0.2.1`）だけに変える

```sql
USE ROLE ACCOUNTADMIN;
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');
```

- `SET VALUE_LIST` は追加ではなく置き換え

操作 2：1〜2 分待ってから（反映時間は文書に記載なし【推測】）、ターミナルで `tools/list` を再実行

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":4,"method":"tools/list","params":{}}
JSON
```

操作 3：ログイン履歴で拒否の記録を確認（V-SF-13 操作 3 の SQL を再実行）

操作 4：許可を自宅 IP に戻して再び通ることを確認（切り分けのため）

```sql
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('<home_ip>/32');
```

```bash
mcp_call <<'JSON'
{"jsonrpc":"2.0","id":5,"method":"tools/list","params":{}}
JSON
```

期待結果：

- 操作 2：拒否される（HTTP 401／403 など）。エラー本文の形式は未確認【要確認】。公式文書は、ネットワークポリシーで遮断されると認証情報の誤りと区別しにくいエラー（OAuth のトークン要求では `invalid_client`）になり得ると記載
- 操作 4：再び HTTP 200

結果記入欄：

| 項目 | 記入 |
|---|---|
| 操作 2 の判定（拒否されたか） | OK ／ NG |
| 操作 2 の HTTP ステータスとエラー本文 | |
| 反映までの時間の目安 | |
| 操作 3：ログイン履歴の ERROR_CODE・ERROR_MESSAGE | |
| 操作 4 の判定 | OK ／ NG |

---

### V-SF-15 後片付け（PAT 失効、ルールをダミー IP に、変数消去）

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート／ターミナル |
| 関連 | 設計書 §5.3、§12.8、R-N12 |
| 根拠 | https://docs.snowflake.com/en/user-guide/programmatic-access-tokens ／ https://docs.snowflake.com/en/sql-reference/sql/alter-network-rule ／ https://docs.snowflake.com/en/sql-reference/sql/alter-user （2026-12-20 確認） |

操作 1：PAT の失効とルールの戻し

```sql
USE ROLE ACCOUNTADMIN;
ALTER USER IF EXISTS FDYLAB_AGENT_SVC REMOVE PROGRAMMATIC ACCESS TOKEN FDYLAB_PRECHECK_PAT;
SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;

-- 構築時に <nat-pip>/32 へ置き換えるまで、どこからも通さない状態にしておく
ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');
```

ポリシーの扱いの判断：

| 選択肢 | メリット | デメリット | 推奨度 |
|---|---|---|---|
| **A. ポリシーは適用したまま、ルールをダミー IP にする** | サービスユーザーがどこからも使えない状態を保てる。構築時はルールの値を `<nat-pip>/32` に変えるだけ | 構築時にルールの値の更新を忘れると `invalid_client` 等で詰まる（手順に組み込めば防げる） | **◎** |
| B. サービスユーザーからポリシーを外す（`ALTER USER FDYLAB_AGENT_SVC UNSET NETWORK_POLICY;`） | 状態が単純 | ポリシーなしでは PAT を発行できないため、構築時に再適用が必要 | ○ |

操作 2：ターミナルの後片付け

```bash
unset SNOWFLAKE_PAT MCP_URL
unset -f mcp_call
pbcopy < /dev/null   # クリップボードを空にする（macOS）
```

- ターミナルの履歴に PAT がないことを確認（`read -s` で入力したため残らない）。念のため `history | grep -i bearer` で `$SNOWFLAKE_PAT` 以外の実値がないこと
- ブラウザーのダウンロードフォルダーに PAT のファイルがないこと（ダイアログでダウンロードした場合は削除し、ゴミ箱も空にする）

期待結果：

- `SHOW USER PROGRAMMATIC ACCESS TOKENS` に `FDYLAB_PRECHECK_PAT` が表示されない
- ルールの値が `192.0.2.1/32`

結果記入欄：

| 項目 | 記入 |
|---|---|
| 判定 | OK ／ NG |
| 選んだ選択肢（A／B） | |
| メモ | |

---

### V-SF-16 （任意）Cortex のクロスリージョン推論の確認とカード登録の判断

| 項目 | 内容 |
|---|---|
| 操作する場所 | Snowsight：SQL ワークシート／**Admin » Billing**（Snowflake billing タブ） |
| 関連 | Q-17、Q-05（V-SF-08・V-SF-09 が失敗した場合の分岐）、ADR-019、R-F06 |
| 根拠 | https://docs.snowflake.com/en/user-guide/admin-trial-account ／ https://docs.snowflake.com/en/user-guide/snowflake-cortex/cross-region-inference ／ https://docs.snowflake.com/en/user-guide/resource-monitors （2026-12-20 確認） |

**費用の注意**：パラメーターの確認（操作 1）は費用なし。カード登録（操作 2）自体はトライアルを終了させず有償化もしないが、無償残高の消化後はカードに請求され得る。Cortex Analyst は 67 クレジット／1,000 メッセージ（ウェアハウス費用は別）で、Resource Monitor では監視できない（Budgets で管理）

操作 1（費用なし。実施を推奨）：クロスリージョン推論の現在値

```sql
USE ROLE ACCOUNTADMIN;
SHOW PARAMETERS LIKE 'CORTEX_ENABLED_CROSS_REGION' IN ACCOUNT;
```

- 公式文書：2026-03-09 以降に作成された組織は既定 `ANY_REGION`。value 列が有効な値

操作 2（任意。費用が発生し得る）：カード登録

1. **Admin » Billing** → **Snowflake billing** タブ → Payment method の **+ Credit Card**
2. カード情報を入力して **Add Card**
3. V-SF-08・V-SF-09 が失敗していた場合は再実行し、結果を記録

- Cortex Analyst の実行（semantic view の作成、`CORTEX_ANALYST_MESSAGE` ツールの追加）は本検証に含めない。基本フローの完成後、任意確認 OPT-01 で行う（ADR-019）

判断欄：

| 選択肢 | メリット | デメリット | 推奨度 |
|---|---|---|---|
| A. カードを登録しない | 費用が発生しない | MCP がカード未登録で不可だった場合、MCP を体験できず Python コネクタに切り替え（R-F03）。Cortex は使えない | ○（V-SF-09 が成功した場合は ◎） |
| B. V-SF-09 が失敗した場合のみ登録して再試行 | MCP の体験を維持できる（ADR-016 の第一案） | 無償残高の消化後に請求され得る。Resource Monitor（V-SF-06）で抑制 | ◎（V-SF-09 が失敗した場合） |
| C. Cortex Analyst も試すために登録 | Cortex を体験できる（OPT-01） | 1 メッセージ 約 30〜45 円【推測：Q-18】。Budgets の設定が必要 | △（基本フロー完成後に判断） |

結果記入欄：

| 項目 | 記入 |
|---|---|
| `CORTEX_ENABLED_CROSS_REGION` の値 | |
| 選んだ選択肢（A／B／C） | |
| カード登録後の V-SF-08・V-SF-09 の再実行結果（実施した場合） | |
| メモ | |

---

## 4. 後片付けの方針（トライアルとオブジェクトを残すか）

| 対象 | 選択肢 | 推奨 | 理由 |
|---|---|---|---|
| トライアルアカウント | 残す／解約 | **残す** | 構築でそのまま使う。トライアルは画面から解約できず、解約はサポートへの連絡が必要。期限切れ後は停止状態になり、カード未登録なら請求なし |
| 作成したオブジェクト（WH、DB、ロール、サービスユーザー、ルール、ポリシー、MCP サーバー、Resource Monitor） | 残す／削除 | **残す** | 構築時の手戻りが減る。ルールはダミー IP、PAT は失効済みのため、サービスユーザーはどこからも使えない。ウェアハウスは停止中で課金なし。プロンプト2の SQL は既存オブジェクトがあっても再実行できる形（`IF NOT EXISTS` 等）にする前提 |
| 検証専用 PAT | 失効 | **必ず失効**（V-SF-15） | 構築時の PAT は踏み台で新たに発行（設計書 §5.3） |
| サンプルデータ | — | 残す | 読み取り専用の共有 DB。ストレージ課金の対象外【推測】 |

- 構築までに 30 日を超える見込みになった場合：トライアルの期限切れで構築ができない。新しいトライアルを作り直すか（同じメールアドレスで再登録できるかは【要確認】）、カード登録後に有償化するかを判断

---

## 5. 結果のまとめ表

各手順の結果記入欄から、判明した事実だけを転記する。プロンプト2の作成時と、[裏取りログ](../99_verification-log.md) の更新時に参照する。

| Q-／項目 | 確かめたこと | 判明した事実（記入） | 根拠の手順 | 設計への影響（記入） |
|---|---|---|---|---|
| Q-04 | 選べるエディション、無償残高の額、期限 | | V-SF-01、V-SF-02 | |
| Q-30 | エディションの判断 | | V-SF-01 | |
| Q-32 | `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1` の有無、質問例の SQL の実行可否 | | V-SF-04、V-SF-05 | |
| Q-05 | カード未登録での `CORTEX_USER` 系ロールの付与、`CREATE MCP SERVER`、MCP 経由の SQL 実行 | | V-SF-08、V-SF-09、V-SF-12、V-SF-13 | |
| Q-33 | PAT が発行時のみ表示されるか、ネットワークポリシーの適用確認の構文 | | V-SF-10、V-SF-11 | |
| Q-17（任意） | `CORTEX_ENABLED_CROSS_REGION` の既定値、カード登録の操作 | | V-SF-16 | |
| 追加 | `SYSTEM_EXECUTE_SQL` の SQL 引数名、`initialize` の要否、応答形式 | | V-SF-12、V-SF-13 | |
| 追加 | 更新系 SQL の拒否（read_only） | | V-SF-13 | |
| 追加 | ネットワークポリシーで拒否されたときの HTTP ステータス・エラー本文、反映時間 | | V-SF-14 | |
| 追加 | MCP（PAT）の呼び出しがログイン履歴に記録されるか、CLIENT_IP（IC-04 の確認方法） | | V-SF-13、V-SF-14 | |
| 追加 | Resource Monitor の frequency の既定、自動サスペンドの動作 | | V-SF-06、V-SF-07 | |
| 追加 | 自宅 PC の送信元が IPv4／IPv6 のどちらか | | V-SF-10 | |

---

## 6. 本手順書に残る【要確認】

| 箇所 | 内容 | 確かめ方 |
|---|---|---|
| V-SF-02 | トライアルの残り日数の表示場所、SQL ワークシートのメニュー名 | 画面で確認 |
| V-SF-04 | `SHOW SCHEMAS ... IN DATABASE`、`SHOW TABLES IN SCHEMA` の構文（参照文書に例なし） | 実行結果 |
| V-SF-06 | `FREQUENCY`・`START_TIMESTAMP` を省略したときのリセット周期 | `SHOW RESOURCE MONITORS` の frequency 列 |
| V-SF-08 | `CREATE USER ... TYPE = SERVICE` の文（公式に例なし、プロパティから組み立て） | 実行結果 |
| V-SF-10 | `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER` で表示されるか、`DESC USER`・`DESC NETWORK RULE` での確認可否、ネットワークルールの置き場所（スキーマ） | 実行結果、プロンプト2で確定 |
| V-SF-12 | `initialize` の要否と params の形式 | 実行結果 |
| V-SF-13 | `SYSTEM_EXECUTE_SQL` の SQL 引数名、PAT による MCP 呼び出しのログイン履歴への記録 | `tools/list` の inputSchema、ログイン履歴 |
| V-SF-14 | ネットワークポリシーで拒否されたときの応答の形式、反映時間 | 実行結果 |
| §4 | 同じメールアドレスでのトライアル再登録の可否 | 必要になった時点で確認 |

---

## セルフチェック

| 観点 | 結果 |
|---|---|
| 依頼された確認対象（Q-04、Q-30、Q-32、Q-05、Q-33、MCP 疎通と拒否、Resource Monitor・自動サスペンド、任意の Cortex）を網羅 | 済（V-SF-01〜V-SF-16） |
| SQL・API の構文を Snowflake Docs で確認し、確認できない箇所を【要確認】と明記 | 済（§6 に集約） |
| 秘密情報の実値を記載していない（`<...>` プレースホルダー） | 済 |
| PAT を残さない手順（`read -s`、`-v` 禁止、SQL で発行しない、失効、変数・クリップボード消去） | 済 |
| 費用が発生し得る操作を明示 | 済（V-SF-16 のカード登録のみ） |
| 命名が設計書（`FDYLAB_*`）と一致 | 済（ネットワークルールのスキーマのみ本検証で仮置き） |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
