# ADR-014：IaC の基点（公式テンプレート 11 の改変）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-14、D-02、D-04、R-N03、V-02、V-14、V-25、Q-01、Q-12、Q-13、Q-27、Q-42、EXT-01、[../02_design.md](../02_design.md) |

## 背景

- 公式の `foundry-samples` リポジトリに閉域用の Bicep テンプレートが複数ある（V-02、V-14、V-19）
- 現行構成は Basic 構成＋VNet 注入（ADR-002）。テンプレート 11 の `enableContainerRegistry` は既定 true（Premium ACR）で、ソースコードデプロイでは不要（ADR-004）

## 選択肢

| 選択肢 | メリット | デメリット | 費用 | 推奨度 |
|---|---|---|---|---|
| A. 0 から自作 | 構成を完全に理解できる | 失敗箇所（委任、DNS リンク、capability host）を自分で解く必要がある。学習の主題から外れる | 0 円 | × |
| B. テンプレート 10（`10-private-network-basic`） | 最も簡単 | VNet 注入なしで必須要件を満たさない | 0 円 | ×（要件逸脱） |
| **C. テンプレート 11（`11-private-network-basic-vnet`）を改変** | Basic＋VNet 注入の公式テンプレート。BYO リソースなし | `enableContainerRegistry` 既定 true、NAT・Key Vault・踏み台は含まれない（監視は AMPLS 込みで含まれる）。作成所要時間は【要確認：Q-01】 | 追加 0 円 | **◎** |
| D. テンプレート 15（Standard）／19（Standard＋VNet 内ツール） | Standard 構成の公式手順（EXT-01 の基点） | Cosmos・Storage・AI Search が必要で現行より複雑。ACR を Premium で作成 | 約 2,134／461 円（ADR-002） | △（拡張） |
| E. テンプレート 18（Microsoft 管理 VNet） | 自前のサブネット設計が不要 | Standard 前提・post-deploy 必須・マネージド Firewall 課金 | 【要確認：Q-26】 | × |

## 決定

テンプレート 11 を基点に改変する。参照元 URL とライセンスを記録し、改変点を明示する。

| 改変点 | 内容 |
|---|---|
| ACR | `enableContainerRegistry=false` |
| 外向き | NAT Gateway＋固定 PIP を追加（`snet-agent`・`snet-jumpbox` に関連付け） |
| 秘密情報 | Key Vault（PNA 無効）＋PE＋DNS ゾーン 1 個を追加 |
| 管理用 | `snet-jumpbox`、Windows 踏み台、Bastion Developer を追加 |
| 監視 | テンプレートの `application-insights.bicep`（Log Analytics＋App Insights＋アカウント接続）を流用し、取り込みはパブリック。AMPLS・Monitor 用 PE・DNS ゾーンは取り込まない（D-18） |
| Agent 365 | アカウントの API を `2026-03-15-preview` にして `a365LoggingEnabled=false` を設定 |
| スコープ | `targetScope='subscription'`（RG・予算も作成）。what-if は `az deployment sub what-if` |
| 簡素化 | 既存 VNet・既存 DNS ゾーン・ACR の分岐とモジュールを削除 |
| 命名 | `fdylab`・`jpe` の命名規約、接尾辞 `<sfx>` のパラメータ化 |

参照元：`https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet`（リポジトリ `microsoft-foundry/foundry-samples`、ライセンス MIT、取り込み時点の最新コミット `17cd7b5b39412c4afb6f5805fd6ecd7f6ee12629`＝2026-11-18、確認日 2026-12-20）。MIT の著作権表示は `infra/bicep/NOTICE.md` に残す。

## 理由

- 公式テンプレートの改変が、構築の失敗リスクと学習コストの両方を最小にする
- テンプレート 11 は VNet・サブネットを API `2024-05-01` で作成し、既定の送信アクセスありで動く作り。NAT を明示することで新しい API への移行にも耐える

## 影響

- テンプレート 11 の更新（main ブランチ）で挙動が変わりうるため、取り込み時点のコミットを記録する
- テンプレート 11 の VNet は API `2024-05-01`。2026-03-31 以降の API では新規 VNet のサブネットが既定でプライベートになるため、NAT の関連付けと `defaultOutboundAccess=false` を明示する。委任サブネット＋NAT でのプロビジョニング成否は構築時に確認【要確認：Q-13】
- 構築初日（IC-01、IC-02）：Basic＋注入＋hosted agent の組み合わせの再確認と、改変版の作成成功・所要時間の記録

## 再検討の条件

- EXT-01（Standard 構成）：テンプレート 15／19 を基点に切り替える（アカウント再作成が前提）
- テンプレート 11 が非推奨・廃止された場合

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。新規判断（叩き台の V-02 は 19 を参照）。基点を 11 に決定 |
| 2026-12-20 | 1.1 レビュー指摘対応：【要確認】に Q- 番号を付与 |
| 2026-12-20 | 1.2 Q-27 の解消（参照元・ライセンス・コミット）と、AMPLS 不採用・API 版・サブスクリプションスコープなど改変点を追記 |
