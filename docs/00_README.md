# 文書一覧と読む順番

閉域 Microsoft Foundry 体験学習環境の文書群の入口。

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 版 | 1.2 |
| 作成日 | 2026-12-20 |
| 対象 | 個人学習用の閉域 Microsoft Foundry 環境（Basic 構成＋VNet 注入、hosted agent、Snowflake MCP） |
| 前提 | リポジトリ直下の `CLAUDE.md`（共通前提） |

## 2. 文書一覧

| No | ファイル | 内容 | 主な ID | 状態 |
|---|---|---|---|---|
| 00 | [00_README.md](00_README.md) | 本書。文書一覧、読む順番、ID 体系 | - | 初版 |
| 01 | [01_requirements.md](01_requirements.md) | 要件定義書：学習ゴール、スコープ、要件、コスト見積もり、リスク、受け入れ基準 | LG-、UC-、R-F、R-N、AC-、OPT-、Q-、IC-、RK-、EXT- | 初版 |
| 02 | [02_design.md](02_design.md) | 設計書：アーキテクチャ、ネットワーク、ID、Foundry、データ、ワークフロー、監視、コスト、ライフサイクル、セキュリティ、拡張ポイント、トレーサビリティ | D-、F-（図）。EXT- の詳細 | 初版 |
| ADR | [adr/](adr/) | 設計判断の記録（1 判断 1 ファイル、ADR-001〜ADR-020） | D-01〜D-20 | 初版 |
| 99 | [99_verification-log.md](99_verification-log.md) | 裏取りログ：仕様が変わりやすい項目の調査結果、根拠 URL、確認日 | V- | 初版 |
| 03 | [03_build/](03_build/00_overview.md) | 構築手順書：全体の流れ（00）、Azure 基盤（10）、Snowflake（20）、Foundry（30）、ワークフロー（50）、結合テスト（70）、起動・停止（80）、全削除とトラブルシューティング（90）。40・60 は欠番 | B-、T- | 初版 |
| 04 | [04_parameters/parameter-sheet.md](04_parameters/parameter-sheet.md) | パラメータシート（全パラメータの唯一の正。CSV 版あり） | P- | 初版 |
| 05 | [05_pre-verification/snowflake-trial-check.md](05_pre-verification/snowflake-trial-check.md) | Snowflake トライアルの事前検証手順書と 2026-12-20 の実施結果（一括作成 SQL・MCP 接続補助スクリプトを同じフォルダーに配置） | V-SF- | 初版 |

## 3. 読む順番

| 順 | 目的 | 読むもの |
|---|---|---|
| 1 | 全体像と前提を掴む | `CLAUDE.md` → 本書 |
| 2 | 何を学び、何を満たせば完了かを知る | [01_requirements.md](01_requirements.md) の 2・3・10 節 |
| 3 | 構成と通信経路を理解する | [02_design.md](02_design.md) の 2〜4 節（Mermaid 図） |
| 4 | 判断の理由を確認する | [02_design.md](02_design.md) の 15 節 → 各 [ADR](adr/) |
| 5 | 根拠と未確定事項を確認する | [99_verification-log.md](99_verification-log.md)、[01_requirements.md](01_requirements.md) の 9 節（Q- 一覧） |
| 6 | Snowflake の事前検証の結果を確かめる | [05_pre-verification/snowflake-trial-check.md](05_pre-verification/snowflake-trial-check.md)（再作成時は手順として使う） |
| 7 | 構築に入る | [03_build/00_overview.md](03_build/00_overview.md) から順に。値は [04_parameters/parameter-sheet.md](04_parameters/parameter-sheet.md)。構築初日に IC- を確認 |

## 4. ID 体系

| 接頭辞 | 意味 | 定義する文書 |
|---|---|---|
| LG- | 学習ゴール | 01_requirements.md |
| R-F／R-N | 機能要件／非機能要件 | 01_requirements.md |
| AC- | 受け入れ基準（テストケース T- の元） | 01_requirements.md |
| OPT- | 任意確認（受け入れ基準に含めない） | 01_requirements.md |
| Q- | 【要確認】【推測】事項 | 01_requirements.md |
| RK- | リスク | 01_requirements.md |
| D- | 設計判断（ADR と 1 対 1） | 02_design.md、adr/ |
| IC- | 構築初日の確認項目 | 01_requirements.md（9.3 節） |
| EXT- | 将来の拡張ポイント | 01_requirements.md（3.3 節）。設計上の詳細は 02_design.md（14 節） |
| V- | 裏取り項目 | 99_verification-log.md |
| V-SF- | Snowflake 事前検証の手順 | 05_pre-verification/snowflake-trial-check.md |
| F- | 図（F-R1 は要件定義書、F-01〜F-09 は設計書） | 01_requirements.md、02_design.md |
| B-／P-／T- | 構築手順／パラメータ／テスト | 03_build/（B-、T-。T- は 70_test.md）、04_parameters/parameter-sheet.md（P-） |

参照の流れ：R- → D-／ADR- → B- → P- → T-

## 5. ADR 一覧

| ID | ファイル |
|---|---|
| D-01 | [ADR-001-tenant-and-subscription.md](adr/ADR-001-tenant-and-subscription.md) |
| D-02 | [ADR-002-basic-setup-vnet-injection.md](adr/ADR-002-basic-setup-vnet-injection.md) |
| D-03 | [ADR-003-hosted-agent-maf.md](adr/ADR-003-hosted-agent-maf.md) |
| D-04 | [ADR-004-source-code-deploy-without-acr.md](adr/ADR-004-source-code-deploy-without-acr.md) |
| D-05 | [ADR-005-snowflake-trial-public-network-policy.md](adr/ADR-005-snowflake-trial-public-network-policy.md) |
| D-06 | [ADR-006-playground-as-frontend.md](adr/ADR-006-playground-as-frontend.md) |
| D-07 | [ADR-007-bastion-developer-windows-jumpbox.md](adr/ADR-007-bastion-developer-windows-jumpbox.md) |
| D-08 | [ADR-008-iac-bicep-cli.md](adr/ADR-008-iac-bicep-cli.md) |
| D-09 | [ADR-009-lifecycle-persist-during-study.md](adr/ADR-009-lifecycle-persist-during-study.md) |
| D-10 | [ADR-010-private-dns-zones.md](adr/ADR-010-private-dns-zones.md) |
| D-11 | [ADR-011-workflow-python-maf.md](adr/ADR-011-workflow-python-maf.md) |
| D-12 | [ADR-012-egress-nat-gateway.md](adr/ADR-012-egress-nat-gateway.md) |
| D-13 | [ADR-013-single-vnet-address-plan.md](adr/ADR-013-single-vnet-address-plan.md) |
| D-14 | [ADR-014-iac-base-template-11.md](adr/ADR-014-iac-base-template-11.md) |
| D-15 | [ADR-015-glossary-bundled-markdown.md](adr/ADR-015-glossary-bundled-markdown.md) |
| D-16 | [ADR-016-snowflake-mcp-direct-call.md](adr/ADR-016-snowflake-mcp-direct-call.md) |
| D-17 | [ADR-017-model-selection.md](adr/ADR-017-model-selection.md) |
| D-18 | [ADR-018-monitoring-app-insights.md](adr/ADR-018-monitoring-app-insights.md) |
| D-19 | [ADR-019-cortex-analyst-optional.md](adr/ADR-019-cortex-analyst-optional.md) |
| D-20 | [ADR-020-key-vault-private-mi.md](adr/ADR-020-key-vault-private-mi.md) |

## 6. 記述ルール（要約）

- 一次情報を優先し、根拠 URL と確認日を [99_verification-log.md](99_verification-log.md) に集約
- 裏取りできない事項は【要確認】、推測は【推測】と明記
- 秘密情報（キー、パスワード、トークン、テナント ID 等）の実値は書かず `<...>` で表記
- 文体は日本語・体言止め・表中心。変更の経緯は各文書末尾の改訂履歴に集約

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
| 1.1 | 2026-12-20 | レビュー指摘対応：IC-・EXT- の定義文書、主な ID（UC-・OPT-・EXT-・F-）を修正 |
| 1.2 | 2026-12-20 | Snowflake 事前検証手順書（05）を追加 |
| 1.3 | 2026-12-20 | 構築手順書（03）とパラメータシート（04）を追加 |
