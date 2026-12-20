# ユーザー決定事項（2026-12-20 確定。執筆の正）

比較表 `comparison.md` の各論点に対するユーザーの決定。全て comparison.md の推奨（◎）と一致。

| 論点 | 採用 | 将来候補（拡張ポイントに記載） |
|---|---|---|
| L1 Foundry セットアップ | B. Basic 構成＋BYO VNet 注入（公式テンプレート 11、ACR 無効化） | A. Standard 構成（Cosmos／Storage／AI Search の BYO）。**将来候補の中で優先度・高** |
| L2 用語集・データ定義 | B. Markdown をコードに同梱し、ワークフロー ① で読み込む | - |
| L3 外向き通信 | B. NAT Gateway＋固定 PIP | A. Azure Firewall Basic＋UDR |
| L4 ネットワーク | B. 単一 VNet（snet-agent／snet-pe／snet-jumpbox） | A. ハブ＆スポーク |
| L5 管理経路 | A-1. Bastion Developer＋踏み台 VM（Windows、同一 VNet） | - |
| L6 Snowflake 接続 | B. Standard または Enterprise のトライアル＋パブリック＋ネットワークポリシー（NAT の IP のみ） | A. Business Critical＋Azure Private Link |
| L7 Snowflake 呼び出し | A. MAF から Snowflake 管理 MCP サーバー（SYSTEM_EXECUTE_SQL、read_only）を直接呼ぶ。代替は Python コネクタ | Cortex Analyst は「任意の追加ステップ」（下記） |
| L8 画面 | C. 踏み台ブラウザーで Foundry ポータルのプレイグラウンド | A. M365 Copilot Chat（Teams も同手順） |
| L9 デプロイ | A. ソースコードデプロイ（ACR なし） | - |
| L10 層 | A. 学習期間中は全部常設、終了時に全削除（踏み台 VM のみ作業外停止） | - |
| L11 監視 | A. App Insights＋Log Analytics（取り込みはパブリック）＋予算アラート | - |
| L12 PAT 保管 | A. Key Vault（PNA 無効＋PE）＋MI（ユーザー未回答のため推奨を仮定） | - |

## 追加の決定

- Cortex：任意の追加ステップ。基本フロー（SQL 実行）が動いた後、同じ MCP サーバーに Cortex Analyst ツールを追加する任意要件。費用・難易度の増加分を明記し、受け入れ基準には含めない（Japan East はクロスリージョン推論が必要、トライアルはカード登録まで AI 機能無効）
- CLAUDE.md：執筆後に §2〜§6 を決定内容に合わせて更新し差分を提示。プロンプト2 は書き換えず、食い違いを引き継ぎ事項として報告
- 学習スタイル：単発（数日）。費用は「1 回の学習期間あたり」（基準 3 日・作業 1 日 5h・常設 72h、および 1 日のみ）で試算。目標 5,000〜10,000 円は月額目標として維持し、学習期間あたりの試算と比較
- 為替：Azure は Retail Prices API の JPY、USD は 1 USD＝155 円
- 要確認事項はユーザー了承済み（構築初日に確認）
