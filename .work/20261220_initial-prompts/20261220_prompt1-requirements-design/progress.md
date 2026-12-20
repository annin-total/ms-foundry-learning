# 進捗管理：プロンプト1（要件定義書・設計書）

- ブランチ：`docs/prompt1-requirements-design`
- 開始日：2026-12-20
- 指示書：`tmp/prompt-1-requirements-design.md`／前提：`CLAUDE.md`

## ユーザー合意済みの前提

| 項目 | 決定 |
|---|---|
| ブランチ | 新規ブランチで作業。コミットは適宜可 |
| M365 ライセンス | 未保有・新規契約前提で試算に含める |
| Snowflake コスト | トライアル中と終了後（従量）を併記 |
| 為替 | 1 USD = 155 円（パラメータ化）。Azure は Retail Prices API の JPY 価格を直接使用 |

## ワークフロー

| # | ステップ | 担当 | 状態 | 成果物 |
|---|---|---|---|---|
| 1 | 裏取り調査（V-01〜V-13、5 並列） | サブエージェント A〜E | 完了 | research/*.md |
| 2 | 調査結果の統合・叩き台との差分整理 | 監督＋統合担当（opus） | 完了 | research/summary.md |
| 3 | 目次案・ID 一覧・変更案の提示 → **ユーザー確認** | 監督 | 完了（差し戻し→比較表→決定） | outline.md |
| 4 | 執筆：verification-log・ADR | サブエージェント W1 | 完了 | docs/99, docs/adr |
| 5 | 執筆：要件定義書 | サブエージェント W2 | 完了 | docs/01 |
| 6 | 執筆：設計書 | サブエージェント W3 | 完了 | docs/02 |
| 7 | README・相互参照 | 監督 | 完了（相互参照は W1〜W3 完了後に再確認） | docs/00 |
| 8 | 客観レビュー（整合性・Mermaid・秘密情報） | サブエージェント（独立） | 完了 | review.md |
| 9 | 修正・セルフチェック・完了報告 | 修正担当＋監督 | 完了 | - |

## 調査の担当割り当て

| 担当 | 項目 | モデル |
|---|---|---|
| A | V-01, V-02, V-03, V-12（Foundry hosted agent・閉域構成） | opus |
| B | V-04, V-10, V-11（Cosmos DB・AI Search・モデル） | sonnet |
| C | V-05（M365 公開） | opus |
| D | V-06, V-07（Snowflake MCP・Private Link・トライアル） | opus |
| E | V-08, V-09, V-13（Firewall・Bastion・価格） | sonnet |

## ログ

- 2026-12-20：前提確認完了、ブランチ作成、調査開始
- 2026-12-20：調査 B 完了（V-04/V-10/V-11）
- 2026-12-20：調査 C 完了（V-05）。論点：日次再作成でエージェント ID が変わり再公開が必要になる可能性 → 層構成の見直し候補
- 2026-12-20：調査 A 完了（V-01/02/03/12）。論点：Foundry 常設化の ADR、ACR 不要（ソースコードデプロイ）、テンプレート 19 採用、UDR 0.0.0.0/0→FW
- 2026-12-20：調査 D 完了（V-06/07）。論点：OSS 版 MCP はアーカイブ済み→R-F03 代替案の再設計、トライアルでの BC/Private Link は【要確認】、Microsoft 管理 egress 記述を A と突き合わせ
- 2026-12-20：調査 E 完了（V-08/09/13）。全調査完了 → Step 2（統合）へ
- 2026-12-20：統合完了（summary.md, outline.md）。A/D の egress 矛盾は Agent 365 テレメトリ限定と判明し解消。ユーザー確認待ち（論点 4 件）
- 2026-12-20：ユーザーから差し戻し。叩き台との比較を詳しくした表（選択肢ごとの利点・欠点、必須か任意か、コスト、セキュリティ、難易度、推奨度）を要求
  - 必須は「Foundry 本体の閉域」のみ。外向き制御・Snowflake PL・管理操作の閉域・NW 構成は任意で、比較して判断
  - 学習は単発（数日）。学習期間だけ最低限を常設し、高額なものは日次で削除。終了後は全削除。拡張学習は不定期に再作成
  - フロントは Copilot にこだわらない（Teams／自作 Web も可）。主題は Foundry
  - AI Search は RAG に使わない。Agent Service で必須かを確認し、不要なら不採用。ステップ①は比較表で判断
  - 方針：追加調査（F：Foundry 必須要件・外向き・管理経路、G：フロント・Snowflake 版）→ 比較表（comparison.md）→ 再確認
- 2026-12-20：追加調査 G 完了（フロント・Snowflake）。プレイグラウンド（踏み台ブラウザー）で M365 不要、Business Basic ¥1,049/月【要確認】、Snowflake Std 2.85/Ent 4.30/BC 5.70 USD
- 2026-12-20：追加調査 F 完了。Basic 構成＋VNet 注入（テンプレート 11）が公式にあり、Cosmos／Storage／AI Search は不要。外向きは NAT GW でも可 → 比較表の作成へ
- 2026-12-20：comparison.md 作成完了（L0〜L12）。監督が確認し、Basic＋注入＋hosted agent の組み合わせを【要確認】#11 として追記。ユーザー確認待ち
- 2026-12-20：ユーザー決定受領（decisions.md）。Step 3 執筆へ
- 2026-12-20：outline-v2.md 完成（R-F6/R-N13/D-20/AC-15/Q-25/IC-11/EXT-10）。執筆 3 並列へ（W1 log+ADR sonnet、W2 要件 opus、W3 設計 opus）
- 2026-12-20：docs/00_README.md 作成（監督）
- 2026-12-20：W2 完了（01_requirements.md 578 行）。整合事項 3 件（AC 対応、Snowflake ロール、U- 番号）を W3 に連絡
- 2026-12-20：W1 完了（99_verification-log.md、V- 22 件、ADR 20 件）
- 2026-12-20：W3 完了（02_design.md 1,172 行、Mermaid 9 枚 mmdc 変換 OK）。相対リンク切れ 0。初稿コミット → 独立レビューへ
- 2026-12-20：独立レビュー完了（28 件：高 3／中 11／低 14）。README の IC- 定義文書を監督が修正。修正担当（opus）起動。CLAUDE.md を確定内容に更新（監督）
- 2026-12-20：修正完了（28 件対応、Q-26〜32 新設、Mermaid 10 図 SVG 化 OK）。監督が最終検査（リンク・秘密情報・経緯表現・ID 範囲）し Q-33 を追加。コミット
- 2026-12-20：PR #1 作成（main 向け）。後続ブランチ docs/prompt2-prep 作成。プロンプト2 修正案（tmp）と Snowflake 事前検証手順（docs/05_pre-verification）に着手。ユーザー決定：40/60 は欠番、main.bicep 1 本化、スクリプト名変更
- 2026-12-20：プロンプト2 改訂完了（tmp、prompt-2-changes.md）。スクリプト：deploy/destroy/vm-start/vm-stop/deploy-agent
- 2026-12-20：検証手順書（V-SF-01〜16）作成、README/CLAUDE.md 追記、PR #2（base: prompt1 ブランチ）作成
