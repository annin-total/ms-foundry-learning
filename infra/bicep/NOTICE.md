# NOTICE：infra/bicep の出典とライセンス

参考実装・デプロイ未検証・確認日 2026-12-20

## 1. 出典

| 項目 | 内容 |
|---|---|
| リポジトリ | `microsoft-foundry/foundry-samples` |
| パス | `infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet` |
| URL | https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet |
| 取り込み時点のコミット | `17cd7b5b39412c4afb6f5805fd6ecd7f6ee12629`（2026-11-18） |
| ライセンス | MIT（§4 に全文） |
| 関連 | [ADR-014](../../docs/adr/ADR-014-iac-base-template-11.md)、[設計書 §6.7](../../docs/02_design.md) |

- MIT は「著作権表示と許諾表示を、ソフトウェアの全部または重要な部分の複製に含めること」を条件とするため、改変版である本ディレクトリに全文を残す

## 2. 改変点（設計書 §6.7 の番号と対応）

| # | 改変 | 反映先 |
|---|---|---|
| 1 | ACR（`container-registry.bicep`）を取り込まない（`enableContainerRegistry=false` 相当） | — |
| 2 | NAT Gateway＋静的 PIP を追加し、snet-agent・snet-jumpbox に関連付け | `modules/network.bicep` |
| 3 | snet-jumpbox、Bastion Developer、踏み台 VM を追加 | `modules/network.bicep`、`modules/jumpbox.bicep` |
| 4 | Key Vault（PNA 無効）＋PE＋`privatelink.vaultcore.azure.net` を追加 | `modules/keyvault.bicep`、`modules/dns.bicep` |
| 5 | `application-insights.bicep` を流用し取り込みをパブリックに。AMPLS（`monitor-private-link-scope.bicep`）と Monitor 用 PE・DNS ゾーンは取り込まない。App Insights 接続は `modules/foundry.bicep` へ移設 | `modules/monitoring.bicep`、`modules/foundry.bicep` |
| 6 | アドレスを 10.1.0.0/22 系に変更（予備 172.16.0.0/22 は `params/main.bicepparam` のコメント） | `params/main.bicepparam` |
| 7 | 名前を命名規約（`fdylab`・`jpe`）に合わせ、接尾辞 `suffix` をパラメータ化（`uniqueString` 由来の接尾辞は使わない） | `main.bicep` |
| 8 | VNet・サブネットの API を `2025-05-01` に更新し、NAT の関連付けと `defaultOutboundAccess=false` を明示 | `modules/network.bicep` |
| 9 | アカウントの API を `2026-03-15-preview` にして `a365LoggingEnabled=false` を設定 | `modules/foundry.bicep` |
| 10 | `targetScope='subscription'` とし、RG・予算も作成 | `main.bicep`、`modules/budget.bicep` |
| 11 | 既存 VNet・既存 DNS ゾーン・ACR の分岐とモジュール（`existing-vnet.bicep`、`subnet.bicep`、`network-agent-vnet.bicep`）を削除 | — |

- 本書以外の追加：学習者のロール割り当て（`modules/rbac.bicep`）、Foundry アカウント・Key Vault の診断設定、PE サブネットの NSG、踏み台サブネットの NSG（snet-agent からの受信を拒否）、RG の所有タグ（`managedBy`。destroy が削除前に検証）
- 取り込まないもの：`main.json`／`azuredeploy.json`（ARM 変換版）、`add-project-capability-host.bicep`（Basic 構成では作らない）

## 3. 流用元の対応

| 本ディレクトリ | テンプレート 11 の流用元 |
|---|---|
| `modules/network.bicep` | `modules-network-secured/vnet.bicep`（snet-agent の委任） |
| `modules/dns.bicep` | `modules-network-secured/private-endpoint-and-dns.bicep`（ゾーン・VNet リンク） |
| `modules/monitoring.bicep` | `modules-network-secured/application-insights.bicep` |
| `modules/foundry.bicep` | `modules-network-secured/ai-account-identity.bicep`、`private-endpoint-and-dns.bicep`、`application-insights.bicep`（接続）、`main.bicep`（プロジェクト） |
| `modules/keyvault.bicep` | `modules-network-secured/private-endpoint-and-dns.bicep`（PE・ゾーングループの形） |
| `main.bicep` | `main.bicep`（モジュールの呼び出し順） |

## 4. ライセンス全文（取り込み時点のコミットの `LICENSE`）

```text
MIT License

Copyright (c) 2025 Microsoft Corporation

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
