# ADR-010：名前解決（Private DNS ゾーン 4 個）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-10、D-13、D-20、R-N01、V-03、V-18、Q-09、EXT-01、EXT-05、[../02_design.md](../02_design.md) |

## 背景

- PE 経由で Foundry・Key Vault に到達するには、`<account>.services.ai.azure.com` 等がプライベート IP に解決される必要がある
- エージェントの名前解決は、委任サブネットの VNet の DNS 設定に従う（V-03）
- オンプレミスがなく、VNet は 1 つ（ADR-013）

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| **A. Azure Private DNS ゾーン 4 個を VNet にリンク** | Azure 標準の方式。VNet 内の全クライアント（踏み台・エージェント）が解決できる。追加の仕組み不要 | ゾーン数に比例して月額課金（79.5475 円/ゾーン/月）。リンク漏れで構築失敗 | 約 318／318 円（月額満額で計上。日割りなら 3 日 約 32 円・1 日 約 11 円【要確認：Q-09】） | **◎** |
| B. DNS Private Resolver | オンプレ・VPN クライアントからも解決できる | 受信エンドポイントの単価が高い（約 28,637 円/月相当【要確認：Q-26】）。オンプレミスがなく不要 | 高額 | × |
| C. hosts ファイルに手書き | 追加費用なし | エージェント側の解決に使えない【推測：Q-31】。IP 変更のたびに手作業 | 0 円 | × |

## 決定

次の 4 ゾーンを作成し、単一 VNet にリンクする。DNS Private Resolver は使わない。

| ゾーン | 対象 |
|---|---|
| `privatelink.cognitiveservices.azure.com` | Foundry アカウント |
| `privatelink.openai.azure.com` | Foundry アカウント（モデル） |
| `privatelink.services.ai.azure.com` | Foundry アカウント（エージェント・プロジェクト） |
| `privatelink.vaultcore.azure.net` | Key Vault |

## 理由

- Azure 内のクライアントだけで完結し、A が最小の構成
- テンプレート 11 が Foundry 用の 3 ゾーンを作成し、Key Vault の 1 ゾーンを追加するだけで済む

## 影響

- PE の DNS ゾーングループで各ゾーンに A レコードを自動登録
- 踏み台で `nslookup <account>.services.ai.azure.com` がプライベート IP を返すことを確認（AC-05）
- 自宅 PC からは解決されず（または拒否され）、データプレーンに届かない

## 再検討の条件

- EXT-01（Standard 構成）：Cosmos DB・Storage・AI Search の PE 用ゾーンを追加（月額 79.5475 円/ゾーン）
- EXT-05（Snowflake Private Link）：`privatelink.snowflakecomputing.com` を追加
- 自宅 PC から閉域内に直接つなぐ場合（P2S VPN など）：DNS Private Resolver を再検討

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。叩き台 D-10（Private DNS ゾーンを全 VNet にリンク）から、ゾーンを 4 個に、リンク先を単一 VNet に変更 |
| 2026-12-20 | 1.1 レビュー指摘対応：【要確認】【推測】に Q- 番号を付与 |
