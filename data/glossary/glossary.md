<!-- 参考実装・デプロイ未検証・確認日 2026-12-20 -->
# 業務用語集（TPC-H サンプル）

- 対象データ：`SNOWFLAKE_SAMPLE_DATA.TPCH_SF1`（列定義・結合キーは `tables.md`）
- 書式：1 用語 1 見出し。項目は「用語」「定義」「対応テーブル／列」「計算式」「例」。「用語」の括弧内の別名も質問との照合に使う
- SQL ではテーブルを `SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.<テーブル名>` の完全修飾名で書く

## 売上高

- 用語：売上高（別名：売上、収益、revenue）
- 定義：割引後の明細金額の合計。税は含めない
- 対応テーブル／列：`LINEITEM.L_EXTENDEDPRICE`、`LINEITEM.L_DISCOUNT`
- 計算式：`SUM(L_EXTENDEDPRICE * (1 - L_DISCOUNT))`
- 例：地域別の売上高は `LINEITEM`→`ORDERS`→`CUSTOMER`→`NATION`→`REGION` で結合し `R_NAME` で集計。年は「注文年」の定義で判定

## 地域

- 用語：地域（別名：リージョン、region）
- 定義：国をまとめた 5 区分（AFRICA、AMERICA、ASIA、EUROPE、MIDDLE EAST）。顧客の地域は顧客の国から求める
- 対応テーブル／列：`REGION.R_NAME`、`NATION.N_REGIONKEY`、`CUSTOMER.C_NATIONKEY`
- 計算式：`CUSTOMER.C_NATIONKEY = NATION.N_NATIONKEY` かつ `NATION.N_REGIONKEY = REGION.R_REGIONKEY`
- 例：サプライヤーの地域は `SUPPLIER.S_NATIONKEY` から同様に求める。回答では地域名を英語のまま示し、必要に応じて和訳を併記（ASIA＝アジア、EUROPE＝ヨーロッパ、AMERICA＝アメリカ、AFRICA＝アフリカ、MIDDLE EAST＝中東）

## 国

- 用語：国（別名：国別、nation）
- 定義：顧客・サプライヤーの所在国（25 か国）
- 対応テーブル／列：`NATION.N_NAME`、`CUSTOMER.C_NATIONKEY`、`SUPPLIER.S_NATIONKEY`
- 計算式：`CUSTOMER.C_NATIONKEY = NATION.N_NATIONKEY`
- 例：国名は英語の大文字（例：JAPAN、GERMANY）

## 注文年

- 用語：注文年（別名：年度、年別、注文日）
- 定義：売上高・注文件数・注文額の「年」は注文日で判定する。データ範囲は 1992-01-01〜1998-08-02
- 対応テーブル／列：`ORDERS.O_ORDERDATE`
- 計算式：`YEAR(O_ORDERDATE) = <年>`
- 例：「1995 年の売上高」は `WHERE YEAR(o.O_ORDERDATE) = 1995`。返品率の年は「出荷年」で判定する（返品率の項）

## 出荷年

- 用語：出荷年（別名：出荷日）
- 定義：返品率・出荷モード別の集計の「年」は明細の出荷日で判定する
- 対応テーブル／列：`LINEITEM.L_SHIPDATE`
- 計算式：`YEAR(L_SHIPDATE) = <年>`
- 例：「1994 年の返品率」は `WHERE YEAR(L_SHIPDATE) = 1994`

## 確定済み注文

- 用語：確定済み注文（別名：注文ステータス、確定注文）
- 定義：全明細の処理が終わった注文。注文ステータスは F（確定）、O（未完了）、P（一部完了）の 3 値
- 対応テーブル／列：`ORDERS.O_ORDERSTATUS`
- 計算式：`O_ORDERSTATUS = 'F'`
- 例：納期遅れの集計は確定済み注文に限る

## 納期遅れ

- 用語：納期遅れ（別名：遅延、遅れ、納期遅延）
- 定義：明細の受領日が約束日より後の明細。確定済み注文（`O_ORDERSTATUS = 'F'`）に限って数える。出荷日（`L_SHIPDATE`）とは比較しない
- 対応テーブル／列：`LINEITEM.L_RECEIPTDATE`、`LINEITEM.L_COMMITDATE`、`ORDERS.O_ORDERSTATUS`
- 計算式：`L_RECEIPTDATE > L_COMMITDATE`（件数は `COUNT(*)`）
- 例：納期遅れの多いサプライヤーは `LINEITEM`→`ORDERS`（`L_ORDERKEY = O_ORDERKEY`）と `LINEITEM`→`SUPPLIER`（`L_SUPPKEY = S_SUPPKEY`）で結合し `S_NAME` で集計

## サプライヤー

- 用語：サプライヤー（別名：仕入先、供給者、supplier）
- 定義：部品を供給する業者。明細ごとに 1 社
- 対応テーブル／列：`SUPPLIER.S_SUPPKEY`、`SUPPLIER.S_NAME`、`LINEITEM.L_SUPPKEY`
- 計算式：`LINEITEM.L_SUPPKEY = SUPPLIER.S_SUPPKEY`
- 例：サプライヤー名は `Supplier#000000001` の形式

## 市場セグメント

- 用語：市場セグメント（別名：セグメント、業種、market segment）
- 定義：顧客の業種区分。5 区分で、回答では和訳を併記する：AUTOMOBILE＝自動車、BUILDING＝建設、FURNITURE＝家具、HOUSEHOLD＝家庭用品、MACHINERY＝機械
- 対応テーブル／列：`CUSTOMER.C_MKTSEGMENT`
- 計算式：`GROUP BY C_MKTSEGMENT`
- 例：市場セグメント別の顧客数と平均注文額は `CUSTOMER` に `ORDERS` を `LEFT JOIN`（`C_CUSTKEY = O_CUSTKEY`）

## 顧客数

- 用語：顧客数（別名：顧客の数、customers）
- 定義：重複を除いた顧客の数
- 対応テーブル／列：`CUSTOMER.C_CUSTKEY`
- 計算式：`COUNT(DISTINCT C_CUSTKEY)`
- 例：注文と結合した後も `DISTINCT` を付けて数える

## 注文額

- 用語：注文額（別名：注文金額、平均注文額、order amount）
- 定義：1 注文の合計金額（税・割引の調整済み）。平均注文額は注文額の平均
- 対応テーブル／列：`ORDERS.O_TOTALPRICE`
- 計算式：平均注文額は `AVG(O_TOTALPRICE)`
- 例：売上高（明細の割引後金額の合計）とは別の指標。混同しない

## 返品

- 用語：返品（別名：返品明細、return）
- 定義：返品フラグが R の明細。返品フラグは R（返品）、A（受領済み）、N（なし）の 3 値。TPC-H 仕様により、R・A は受領日が 1995-06-17 以前の明細にだけ付き、それより後の明細はすべて N
- 対応テーブル／列：`LINEITEM.L_RETURNFLAG`
- 計算式：`L_RETURNFLAG = 'R'`
- 例：返品の件数は `COUNT_IF(L_RETURNFLAG = 'R')`

## 返品率

- 用語：返品率（別名：返品の割合、return rate）
- 定義：返品明細の数を明細の総数で割った割合。年は出荷年（`L_SHIPDATE`）で判定。返品フラグ R は受領日 1995-06-17 以前の明細にしか付かないため、意味のある年は 1992〜1994 年（1995 年は途中まで、1996 年以降は 0）
- 対応テーブル／列：`LINEITEM.L_RETURNFLAG`、`LINEITEM.L_SHIPDATE`
- 計算式：`COUNT_IF(L_RETURNFLAG = 'R') / COUNT(*)`
- 例：1993〜1994 年の出荷モード別は `WHERE YEAR(L_SHIPDATE) BETWEEN 1993 AND 1994 GROUP BY L_SHIPMODE`

## 出荷モード

- 用語：出荷モード（別名：出荷方法、輸送手段、ship mode）
- 定義：明細の輸送手段。7 区分：AIR、REG AIR、RAIL、SHIP、TRUCK、MAIL、FOB
- 対応テーブル／列：`LINEITEM.L_SHIPMODE`
- 計算式：`GROUP BY L_SHIPMODE`
- 例：回答では区分名を英語のまま示す

## 注文優先度

- 用語：注文優先度（別名：優先度、priority）
- 定義：注文の優先度。5 区分：1-URGENT、2-HIGH、3-MEDIUM、4-NOT SPECIFIED、5-LOW
- 対応テーブル／列：`ORDERS.O_ORDERPRIORITY`
- 計算式：`GROUP BY O_ORDERPRIORITY`
- 例：優先度の高い注文は `O_ORDERPRIORITY IN ('1-URGENT', '2-HIGH')`

## 数量

- 用語：数量（別名：販売数量、quantity）
- 定義：明細の数量の合計
- 対応テーブル／列：`LINEITEM.L_QUANTITY`
- 計算式：`SUM(L_QUANTITY)`
- 例：部品別の数量は `LINEITEM`→`PART`（`L_PARTKEY = P_PARTKEY`）で結合
