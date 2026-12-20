<!-- 参考実装・デプロイ未検証・確認日 2026-12-20 -->
# データ定義（SNOWFLAKE_SAMPLE_DATA.TPCH_SF1）

- データ：TPC-H ベンチマークの配布サンプル（スケール係数 1）。Snowflake の共有データベース `SNOWFLAKE_SAMPLE_DATA` に既定で存在
- 完全修飾名：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.<テーブル名>`。読み取り専用
- データ範囲：`ORDERS.O_ORDERDATE` は 1992-01-01〜1998-08-02
- 列名・行数は TPC-H 仕様（行数はスケール係数 1 の値）。根拠：https://www.tpc.org/tpch/ （TPC-H 仕様書 §1.4）、https://docs.snowflake.com/en/user-guide/sample-data-tpch （確認日 2026-12-20）

## テーブル一覧

| テーブル | 内容 | 行数（SF1） | 主キー |
|---|---|---|---|
| REGION | 地域 | 5 | R_REGIONKEY |
| NATION | 国 | 25 | N_NATIONKEY |
| SUPPLIER | サプライヤー | 10,000 | S_SUPPKEY |
| CUSTOMER | 顧客 | 150,000 | C_CUSTKEY |
| PART | 部品 | 200,000 | P_PARTKEY |
| PARTSUPP | 部品とサプライヤーの組み合わせ（在庫・原価） | 800,000 | PS_PARTKEY, PS_SUPPKEY |
| ORDERS | 注文 | 1,500,000 | O_ORDERKEY |
| LINEITEM | 注文明細 | 約 6,000,000 | L_ORDERKEY, L_LINENUMBER |

## 結合キー

| 結合 | 条件 |
|---|---|
| LINEITEM → ORDERS | `L_ORDERKEY = O_ORDERKEY` |
| ORDERS → CUSTOMER | `O_CUSTKEY = C_CUSTKEY` |
| CUSTOMER → NATION | `C_NATIONKEY = N_NATIONKEY` |
| SUPPLIER → NATION | `S_NATIONKEY = N_NATIONKEY` |
| NATION → REGION | `N_REGIONKEY = R_REGIONKEY` |
| LINEITEM → SUPPLIER | `L_SUPPKEY = S_SUPPKEY` |
| LINEITEM → PART | `L_PARTKEY = P_PARTKEY` |
| LINEITEM → PARTSUPP | `L_PARTKEY = PS_PARTKEY AND L_SUPPKEY = PS_SUPPKEY` |
| PARTSUPP → PART／SUPPLIER | `PS_PARTKEY = P_PARTKEY`、`PS_SUPPKEY = S_SUPPKEY` |

## REGION（地域）

| 列 | 型 | 内容 |
|---|---|---|
| R_REGIONKEY | NUMBER | 地域キー |
| R_NAME | VARCHAR | 地域名（AFRICA、AMERICA、ASIA、EUROPE、MIDDLE EAST） |
| R_COMMENT | VARCHAR | コメント |

## NATION（国）

| 列 | 型 | 内容 |
|---|---|---|
| N_NATIONKEY | NUMBER | 国キー |
| N_NAME | VARCHAR | 国名（英語大文字） |
| N_REGIONKEY | NUMBER | 地域キー（→ REGION） |
| N_COMMENT | VARCHAR | コメント |

## SUPPLIER（サプライヤー）

| 列 | 型 | 内容 |
|---|---|---|
| S_SUPPKEY | NUMBER | サプライヤーキー |
| S_NAME | VARCHAR | サプライヤー名（`Supplier#000000001` 形式） |
| S_ADDRESS | VARCHAR | 住所 |
| S_NATIONKEY | NUMBER | 国キー（→ NATION） |
| S_PHONE | VARCHAR | 電話番号 |
| S_ACCTBAL | NUMBER | 口座残高 |
| S_COMMENT | VARCHAR | コメント |

## CUSTOMER（顧客）

| 列 | 型 | 内容 |
|---|---|---|
| C_CUSTKEY | NUMBER | 顧客キー |
| C_NAME | VARCHAR | 顧客名（`Customer#000000001` 形式） |
| C_ADDRESS | VARCHAR | 住所 |
| C_NATIONKEY | NUMBER | 国キー（→ NATION） |
| C_PHONE | VARCHAR | 電話番号 |
| C_ACCTBAL | NUMBER | 口座残高 |
| C_MKTSEGMENT | VARCHAR | 市場セグメント（AUTOMOBILE、BUILDING、FURNITURE、HOUSEHOLD、MACHINERY） |
| C_COMMENT | VARCHAR | コメント |

## PART（部品）

| 列 | 型 | 内容 |
|---|---|---|
| P_PARTKEY | NUMBER | 部品キー |
| P_NAME | VARCHAR | 部品名 |
| P_MFGR | VARCHAR | 製造者 |
| P_BRAND | VARCHAR | ブランド |
| P_TYPE | VARCHAR | 種類 |
| P_SIZE | NUMBER | サイズ |
| P_CONTAINER | VARCHAR | 容器 |
| P_RETAILPRICE | NUMBER | 小売価格 |
| P_COMMENT | VARCHAR | コメント |

## PARTSUPP（部品とサプライヤー）

| 列 | 型 | 内容 |
|---|---|---|
| PS_PARTKEY | NUMBER | 部品キー（→ PART） |
| PS_SUPPKEY | NUMBER | サプライヤーキー（→ SUPPLIER） |
| PS_AVAILQTY | NUMBER | 在庫数量 |
| PS_SUPPLYCOST | NUMBER | 供給原価 |
| PS_COMMENT | VARCHAR | コメント |

## ORDERS（注文）

| 列 | 型 | 内容 |
|---|---|---|
| O_ORDERKEY | NUMBER | 注文キー |
| O_CUSTKEY | NUMBER | 顧客キー（→ CUSTOMER） |
| O_ORDERSTATUS | VARCHAR | 注文ステータス（F＝確定、O＝未完了、P＝一部完了） |
| O_TOTALPRICE | NUMBER | 注文額 |
| O_ORDERDATE | DATE | 注文日（1992-01-01〜1998-08-02） |
| O_ORDERPRIORITY | VARCHAR | 注文優先度（1-URGENT〜5-LOW） |
| O_CLERK | VARCHAR | 担当者 |
| O_SHIPPRIORITY | NUMBER | 出荷優先度 |
| O_COMMENT | VARCHAR | コメント |

## LINEITEM（注文明細）

| 列 | 型 | 内容 |
|---|---|---|
| L_ORDERKEY | NUMBER | 注文キー（→ ORDERS） |
| L_PARTKEY | NUMBER | 部品キー（→ PART） |
| L_SUPPKEY | NUMBER | サプライヤーキー（→ SUPPLIER） |
| L_LINENUMBER | NUMBER | 明細番号 |
| L_QUANTITY | NUMBER | 数量 |
| L_EXTENDEDPRICE | NUMBER | 明細金額（割引前） |
| L_DISCOUNT | NUMBER | 割引率（0〜0.10） |
| L_TAX | NUMBER | 税率 |
| L_RETURNFLAG | VARCHAR | 返品フラグ（R＝返品、A＝受領済み、N＝なし）。TPC-H 仕様により R・A は受領日 1995-06-17 以前の明細のみ、それより後は N |
| L_LINESTATUS | VARCHAR | 明細ステータス（O、F） |
| L_SHIPDATE | DATE | 出荷日 |
| L_COMMITDATE | DATE | 約束日（納期） |
| L_RECEIPTDATE | DATE | 受領日 |
| L_SHIPINSTRUCT | VARCHAR | 出荷指示 |
| L_SHIPMODE | VARCHAR | 出荷モード（AIR、REG AIR、RAIL、SHIP、TRUCK、MAIL、FOB） |
| L_COMMENT | VARCHAR | コメント |
