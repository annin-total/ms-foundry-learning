# ADR-007：管理用アクセス（Bastion Developer＋Windows 踏み台 VM）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-07、D-13、R-N13、R-F01、V-09、V-18、Q-10、Q-21、EXT-04、[../02_design.md](../02_design.md) |

## 背景

- PNA 無効後は、エージェントのデプロイ・プレイグラウンド・Key Vault へのシークレット投入などのデータプレーン操作を VNet 内から行う必要がある（V-18）
- リソースの作成・削除（Bicep、`az deployment`）は ARM（管理プレーン）経由で、自宅 PC から行える
- Bastion Developer は同一 VNet 内の VM のみ接続可（V-09）

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| **A-1. Bastion Developer＋踏み台 VM（Windows B2s、同一 VNet）** | Bastion は無料でサブネット不要。ブラウザーでポータルとプレイグラウンドを使える（公式手順あり） | 1 VM・1 セッション。Windows の既定 OS ディスクは 127 GB（smalldisk イメージで 32 GB に収まるか【要確認：Q-10】） | 約 201／84 円（9.9275 円/h×16.5 h＋E4 ディスク按分） | **◎** |
| A-2. Bastion Developer＋踏み台 VM（Linux B2s） | 少し安い | SSH のみ。ブラウザーが使えずプレイグラウンドが使えない | 約 181／73 円 | ○（プレイグラウンドを使わない場合） |
| B. P2S VPN（Basic SKU） | 自宅 PC で開発できる | 作成 45 分以上。証明書が必要。Private DNS を P2S から解決できず DNS Private Resolver（月 約 28,637 円相当【要確認：Q-26】）か hosts 手書きが必要 | 約 494／60 円＋DNS 対策 | △ |
| C. Foundry の PNA を「選択した IP」にする | 0 円・即時 | PNA 無効にならず必須要件を満たさない。VNet 注入との併用可否は不明 | 0 円 | ×（要件逸脱） |

## 決定

Bastion Developer＋Windows の踏み台 VM（B2s、`snet-jumpbox`）を、Foundry と同じ単一 VNet に置く。踏み台 VM は作業外に割り当て解除し、時間課金を止める。

## 理由

- Bastion Developer は無料で、公式が閉域 Foundry の確認手順として挙げている構成
- プレイグラウンド（ADR-006）にブラウザーが要るため Windows が必要
- 単一 VNet（ADR-013）なら、踏み台を追加サブネットなしで同一 VNet に置ける

## 影響

- 踏み台はパブリック IP を持たず、NSG にインターネットからの受信を許可する規則を作らない（既定規則のまま。接続は Bastion Developer 経由の RDP のみ。明示規則の要否は【要確認：Q-12】）
- 外向きは NAT Gateway（ADR-012）。踏み台サブネットに UDR は付けない
- VM 管理者パスワードはデプロイ時のセキュアパラメータで渡し、保存先はパスワードマネージャー（設計書 §5.5。Key Vault には保存しない）
- Key Vault へのシークレット投入、Snowflake の PAT 発行（Snowsight）、hosted agent のデプロイ、プレイグラウンドの操作は踏み台から行う（PAT を自宅 PC に出さない）

## 再検討の条件

- EXT-04（ハブ＆スポーク）：Developer SKU はピアリング先 VM に接続できないため、踏み台を hub に置くか、Basic 以上の Bastion を使う
- EXT-03（Firewall＋UDR）：踏み台サブネットに UDR を付けた場合の Developer SKU の接続を確認する

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。叩き台 D-07（Bastion Developer SKU＋ハブに置いた踏み台 VM）から、踏み台の置き場所を単一 VNet の `snet-jumpbox` に、OS を Windows に変更 |
| 2026-12-20 | 1.1 レビュー指摘対応：踏み台の NSG の記述を設計書（既定規則）に統一、PAT 発行を踏み台の操作に追加、【要確認】に Q- 番号を付与 |
| 2026-12-20 | 1.2 Q-21 の解消を反映 |
