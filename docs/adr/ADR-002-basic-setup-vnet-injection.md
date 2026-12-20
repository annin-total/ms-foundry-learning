# ADR-002：Agent Service のセットアップ（Basic 構成＋BYO VNet 注入）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-02、D-14、R-N01、R-F04、V-02、V-04、V-10、V-14、V-19、Q-01、Q-02、EXT-01、[../02_design.md](../02_design.md) |

## 背景

- 必須要件は Foundry 本体の閉域（パブリックアクセス無効＋PE＋Private DNS＋エージェントの VNet 注入）のみ
- ネットワーク注入と capability host はアカウント作成時にのみ設定でき、後付け・変更ができない（V-02）
- Agent Service には Basic 構成（データは Microsoft 管理）と Standard 構成（Cosmos DB・Storage・AI Search を自前で用意）がある。VNet 注入は Basic 構成でも使える（V-14）

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| A. Standard 構成＋VNet 注入（テンプレート 15／19） | 会話・ファイル・ベクトルを自分の閉域リソースに置ける。capability host と BYO 接続まで学べる。ポータルから作成可 | Cosmos・Storage・AI Search と各 PE・DNS ゾーン・RBAC が増え、失敗箇所（RU 不足、ロール不足、DNS リンク漏れ）も増える。capability host の作成に 30〜35 分。AI Search だけを省略できない | 約 2,134／461 円 | △（拡張で追加） |
| **B. Basic 構成＋BYO VNet 注入（テンプレート 11）** | 必須要件をそのまま満たす最小構成。追加リソースなし。Foundry 本体の閉域・VNet 注入・hosted agent に集中できる | 会話データは Microsoft 管理（60 日保持）。ポータルの作成フローは使えず Bicep／azd が必須。capability host の作成時間は【要確認：Q-01】 | 追加 0 円 | **◎** |
| C. Microsoft 管理 VNet（テンプレート 18） | 自前のサブネット設計が不要 | Standard 前提、post-deploy スクリプトが必須、承認制の外向きはマネージド Firewall 課金（単価【要確認：Q-26】）、自アカウント向け PE ルールの漏れで 403 | 【要確認：Q-26】 | ×（自前 VNet を学べない） |
| D. 注入なし（テンプレート 10、PE のみ） | 最も簡単 | 必須要件（VNet 注入）を満たさない。後から注入を追加できずアカウント再作成 | 0 円 | ×（要件逸脱） |

## 決定

Basic 構成＋BYO VNet 注入を採用する。Cosmos DB・Storage・AI Search は作らない。エージェントのデータは Microsoft 管理とする。

## 理由

- 必須要件に Standard 構成は不要で、B は同じ閉域・VNet 注入を体験できる（V-14）
- 追加リソースの削減により、構築・削除の失敗箇所と待ち時間が減る
- 学習の主題は Foundry 本体で、周辺 PaaS の閉域化の比重を下げられる
- 費用の差は 3 日で約 2,134 円。判断の主軸は難易度

## 影響

- R-N01 の閉域対象は Foundry と Key Vault（ADR-020）。Cosmos・Storage・AI Search は対象外
- IaC の基点はテンプレート 11（ADR-014）
- 個別には確認済みだが、Basic＋VNet 注入＋hosted agent の 3 者を同時に満たす明記はない【要確認：Q-02】。構築初日（IC-06）に最小エージェントで確認する
- 不成立時の分岐：EXT-01（Standard 構成）へ切り替え、アカウントを再作成する

## 再検討の条件

- EXT-01（Standard 構成：Cosmos DB・Storage・AI Search を BYO。拡張候補のうち優先度・高）：会話・ファイル・ベクトルを自前の閉域リソースに置く学習をしたくなった場合。アカウント再作成が前提で、単発学習の作り直しで対応する
- Q-02 が不成立だった場合

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。叩き台 D-02（Standard 構成＋Cosmos・Storage・AI Search を自前で用意）から変更 |
| 2026-12-20 | 1.1 レビュー指摘対応：【要確認】に Q- 番号を付与 |
