# ADR-012：外向き通信（NAT Gateway＋固定パブリック IP）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-12、D-05、D-13、R-N02、V-08、V-12、V-15、Q-06、Q-13、RK-03、EXT-03、[../02_design.md](../02_design.md) |

## 背景

- エージェント用サブネットは、Entra ID 等のインターネット宛て通信が必須で、外向きゼロは不可（V-15）
- 2026-03-31 以降の API で作る新規 VNet は既定の送信アクセスが無効。プライベートサブネットでは NAT Gateway か UDR→Firewall の明示的な出口がないとプロビジョニングが失敗する
- Snowflake をパブリック＋ネットワークポリシーで使う（ADR-005）ため、固定の送信元 IP が必要

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| 外向きなし | — | 不可（Entra ID 宛てが必須） | — | ×（技術的に不可） |
| A. Azure Firewall Basic＋UDR（`0.0.0.0/0`） | 宛先を FQDN（HTTPS）・IP で絞れ、ログで見える | Firewall 用サブネット 2 個（各 /26）＋PIP 2 本が必須。許可リスト漏れで構築失敗。停止は PowerShell のみで再作成で IP が変動し UDR 更新が必要 | 約 4,650／526 円（常設） | △（外向き制御を学ぶ場合） |
| **B. NAT Gateway＋固定 PIP（snet-agent・snet-jumpbox に関連付け）** | 関連付けるだけで簡単。固定の送信元 IP を Snowflake のネットワークポリシーに使える。既定の送信アクセス廃止の影響を受けない | 宛先の制御はできない（NSG で補助）。委任サブネット上のエージェントが NAT の IP から出るかは実機確認【要確認：Q-06、Q-13】 | 約 580／71 円 | **◎** |
| C. 既定の送信アクセス | 0 円・設定不要 | 送信元 IP が変動し Snowflake の IP 制限に使えない。新規 VNet の既定では無効で将来廃止の方向 | 0 円 | △（Snowflake を Private Link にする場合のみ） |

## 決定

`snet-agent` と `snet-jumpbox` に NAT Gateway（Standard）＋固定の Standard パブリック IP を関連付ける。UDR と Azure Firewall は使わない。

## 理由

- 固定 IP が得られ、ADR-005 のネットワークポリシーと整合する
- Firewall の約 1/8 の費用で、必要な出口を確保できる
- NSG と併用すれば、受信は PE と Bastion に限定したまま外向きだけを開ける

## 影響

- 外向きの宛先：Entra ID（`login.microsoftonline.com` 等）、`mcr.microsoft.com`、Application Insights、Snowflake（HTTPS 443）
- Snowflake のネットワークルールには NAT の PIP を登録。PIP は学習期間中は変更しない（全削除・再作成すると IP が変わるため、ネットワークルールの値を `ALTER NETWORK RULE ... SET VALUE_LIST` で更新する）
- 外向き通信の宛先の制御はなく、インターネットへの TLS 通信は許容する（リスクとして設計書の脅威表に記載）
- 構築初日に `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` の `CLIENT_IP` が NAT の PIP と一致することを確認する（IC-04、AC-07）

## 再検討の条件

- EXT-03（Azure Firewall Basic＋UDR）：外向きを FQDN で絞る学習をしたい場合。単一 VNet に `AzureFirewallSubnet`・`AzureFirewallManagementSubnet`（各 /26）を追加（アドレスの空きを確保済み）。Firewall を日次削除すると IP が変わるため PIP を常設にするか、ネットワークポリシーの更新を手順化する
- Q-06 が不成立（出口が NAT 以外）の場合：出口 IP を調査して一時許可し、構成を再確認

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。叩き台（Foundry から Snowflake への通信は、ハブの Azure Firewall 経由・UDR で制御）から変更 |
| 2026-12-20 | 1.2 送信元 IP の確認先とルール更新方法を事前検証に合わせて更新 |
