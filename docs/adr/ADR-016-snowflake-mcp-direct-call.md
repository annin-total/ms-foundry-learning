# ADR-016：Snowflake の呼び出し方式（管理 MCP サーバーを MAF から直接呼ぶ）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-16、D-05、D-11、D-20、R-F02、R-F03、R-N12、V-06、V-12、V-16、V-21、V-23、Q-23、Q-38、RK-02、EXT-06、[../02_design.md](../02_design.md) |

## 背景

- ワークフローの ② は Snowflake を照会する。Foundry・MAF の学習が主題で、Snowflake は従
- Snowflake 管理 MCP サーバーは GA。`SYSTEM_EXECUTE_SQL`（`read_only`）は Cortex 不要で SQL を実行できる（V-06）
- OSS 版 MCP サーバー（Snowflake-Labs/mcp）はアーカイブ済み
- hosted agent 自身の外向き通信は委任サブネットから直接出る（V-12）

## 選択肢

| 選択肢 | メリット | デメリット | 費用 | 推奨度 |
|---|---|---|---|---|
| **A. MAF の `MCPStreamableHTTPTool` から管理 MCP サーバーを直接呼ぶ（`SYSTEM_EXECUTE_SQL`、`read_only`）** | 経路が単純（委任サブネット→NAT）。MCP を体験できる。Cortex 不要 | Snowflake 側でロール・PAT・ポリシーの準備が必要 | 追加 0 円 | **◎** |
| B. Foundry の MCP ツール経由（プロジェクト接続） | Foundry のツール接続・承認の仕組みを学べる | Basic＋VNet 注入でデータプロキシ経由の MCP が動くか未確認。M365 公開時は承認カードの操作が必要 | 追加 0 円 | △（A の後の追加学習） |
| C. Python コネクタ（`snowflake-connector-python`） | コード量が最小で試行錯誤しやすい | MCP の体験なし | 追加 0 円 | ○（A が使えない場合の代替） |
| D. SQL API（REST） | MCP・サーバー側オブジェクト不要 | JWT 生成・非同期結果取得を自作。PAT 対応の記載が薄い【要確認：Q-28】 | 追加 0 円 | △ |
| E. 自作 MCP サーバー（Container Apps） | MCP サーバー側を学べる | Container Apps 環境・サブネット・デプロイが増える。主題から外れる | Container Apps 課金 | × |

## 決定

MAF の `MCPStreamableHTTPTool` から Snowflake 管理 MCP サーバー（`FDYLAB_DB.AGENT.FDYLAB_MCP`、`SYSTEM_EXECUTE_SQL`、`read_only: true`）を直接呼ぶ。認証はサービスユーザー（`TYPE=SERVICE`）＋PAT。Foundry の MCP ツール・接続は使わない。管理 MCP サーバーが使えない場合は Python コネクタに切り替える。

## 理由

- 経路が最も単純で、NAT の固定 IP＋ネットワークポリシー（ADR-005、ADR-012）と整合する
- 公式サンプル（MAF の MCP クライアント＋ヘッダー認証）がある
- SELECT のみを許す Snowflake ロール（`FDYLAB_READER`）と `read_only` の二重で安全性を確保できる

## 影響

- PAT は Key Vault に格納し、hosted agent が MI で取得する（ADR-020）。ヘッダーは `Authorization: Bearer <token>` と `X-Snowflake-Authorization-Token-Type: PROGRAMMATIC_ACCESS_TOKEN`（事前検証で成功した組み合わせ。後者の要否は Q-38。実値は記載しない）
- E2 は、生成した SQL をコードから決定的に実行する（モデルの tool calling に依存しない。Function 非対応表示への対処。Q-23）。SELECT のみ・行数上限・SQL の検証を行う
- `tools/call` は 15 分、応答は 250 KB で切り詰められる
- トライアル（カード未登録）で `CREATE MCP SERVER` と MCP 経由の SQL 実行が可能なことを事前検証で確認済み（V-23）。構築時（IC-03）は踏み台からの PAT 付き `tools/list` が 200 であることを確認し、障害時は Python コネクタ（R-F03）
- MCP ツールの SQL 引数名は `sql`。MAF では `MCPStreamableHTTPTool(static_headers=...)` と `call_tool(<ツール名>, sql=...)` で LLM を介さず呼ぶ
- AC-04：更新系 SQL（例：`CREATE TABLE`）が拒否されること

## 再検討の条件

- EXT-06（Foundry の MCP ツール経由）：データプロキシ経由・承認の仕組みを学びたくなった場合。Basic＋注入での動作は未確認
- EXT-05（Snowflake Private Link）：privatelink URL での MCP 応答を確認する
- 管理 MCP サーバーの仕様変更（認証方式、ツール種別）があった場合

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。新規判断。叩き台 R-F03 の代替（OSS 版 MCP サーバーを Container Apps で稼働）から、Python コネクタに変更 |
| 2026-12-20 | 1.1 レビュー指摘対応：背景の表記を整理、【要確認】に Q- 番号を付与 |
| 2026-12-20 | 1.2 事前検証の反映：トライアルでの MCP 可否を確認済みに、認証ヘッダーを 2 本併用に、IC-03 の内容を更新 |
