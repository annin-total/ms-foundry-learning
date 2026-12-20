# 構成図（draw.io）の作成計画

- 作成日：2026-12-20
- 対象：今回構築する現行構成のみ（拡張 EXT- は対象外。`docs/02_design.md` F-09 の Mermaid のまま）
- 成果物：`docs/diagrams/NN_<観点>.drawio`（1 図 1 ファイル、アイコンは base64 で埋め込み、非圧縮 XML）
- 一時ファイル：本フォルダー（`lib/` ヘルパー、`specs/` 図の定義、`png/` 検証用の書き出し）
- 正本：`docs/02_design.md`、`docs/adr/`。図は正本の内容を観点別に描き直したもので、食い違う場合は docs を正とする

## 1. 調査結果の要約

| 論点 | 結論 | 根拠（確認日 2026-12-20） |
|---|---|---|
| 図の分け方 | 1 図に詰め込まず、Context → 構成 → 個別シナリオと段階的に分ける（Layer, don't overload）。種類として Context、Container、Network connectivity、Data-flow、Sequence、Identity & access flow など | https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams |
| C4 model | 基本は Context と Container。補助として Dynamic（番号付きの流れ）、Deployment | https://c4model.com/diagrams |
| 記法 | 矢印は呼び出し側 → 依存先の一方向。線に具体的なラベル（プロトコル）。凡例必須。タイトル・説明・更新日を入れる。色だけで区別しない | 同上、https://c4model.com/diagrams/notation |
| PE の描き方 | PE はサブネット内に、PE 経由でアクセスする PaaS（Foundry、Key Vault）は VNet の外に描く | WAF design-diagrams（正確性の例） |
| アイコンの利用条件 | 構成図・文書での利用可。切り抜き・反転・回転・変形は不可。アイコンの近くに製品名を書く | https://learn.microsoft.com/en-us/azure/architecture/icons/ |
| 画像の埋め込み | style に `image=data:image/svg+xml,<base64>`（`;base64` を付けない。付けると描画されない）。PNG は `data:image/png,<base64>` | draw.io の style リファレンス、jgraph/drawio の mxGraph.js、CLI 32.8.8 での実機確認 |
| 書き出し | `drawio -x -f png` で埋め込み画像・日本語（Hiragino Sans）とも描画されることを確認 | 実機確認 |

## 2. 図の一覧（責務ごと）

| No | ファイル | 観点（答える問い） | 含める | 含めない（他の図の責務） | 正本 |
|---|---|---|---|---|---|
| 01 | `01_context.drawio` | 全体像：誰が何を使い、どの境界にどの構成要素があるか | 学習者、自宅 PC、踏み台、Azure（Foundry アカウント・プロジェクト・hosted agent・モデル・用語集・Key Vault・監視）、Snowflake（MCP サーバー・ウェアハウス・サンプルデータ）、主な依存関係 | IP アドレス、サブネット、DNS、RBAC の詳細 | §2.1、§2.2（F-01）、§3 |
| 02 | `02_network.drawio` | ネットワーク：どこに何を置き、どこが閉域でどこがパブリックか | RG、VNet とサブネット 3 個（アドレス・委任・NSG）、PE 2 個、Foundry／Key Vault（VNet 外）、NAT＋PIP、Bastion Developer、Private DNS ゾーン 4 個とリンク、受け口なしの明示、パブリック端点（Snowflake、App Insights 取り込み、ARM） | 処理の順序、DNS の解決手順 | §2.3（F-02）、§4.1〜4.6、§4.8 |
| 03 | `03_request-flow.drawio` | 通信フロー：1 回の質問が、どの経路を、どの順で通るか（番号付き） | 学習者 → Bastion → 踏み台のブラウザー → PE → プレイグラウンド → hosted agent → Key Vault（PAT）→ モデル → NAT → Snowflake MCP → 回答。閉域／パブリックの線種 | NSG、DNS、RBAC の詳細 | §2.4（F-03）、§4.4 |
| 04 | `04_dns.drawio` | 名前解決：閉域リソースの名前がなぜ PE の IP になるか | 踏み台・hosted agent → Azure DNS（168.63.129.16）→ パブリック DNS の CNAME → VNet にリンクした Private DNS ゾーンの A レコード。Snowflake はパブリック解決。自宅 PC ではパブリック解決で接続拒否 | 通信の順序全体 | §4.6、§4.7（F-04） |
| 05 | `05_identity-access.drawio` | ID・アクセス・秘密情報：誰がどの権限で何にアクセスし、PAT がどこを流れるか | Entra ID の主体（学習者、hosted agent の実行 ID）、Azure RBAC 4 件とスコープ、Snowflake のサービスユーザー・ロール・ネットワークポリシー・PAT、Key Vault の `snowflake-pat`、PAT の発行 → 投入 → 取得 → 利用の流れ | ネットワーク配置の詳細 | §5（F-06）、§13 |
| 06 | `06_workflow.drawio` | ワークフロー：hosted agent の中で何がどの順に処理されるか | E1 用語集参照 → E2a SQL 生成 → SQL 検証 → E2b MCP 照会 → E3 要約、再試行・エラー分岐、各ステップのタイムアウト、外部依存（モデル、Key Vault、MCP、同梱 Markdown）、任意の Cortex Analyst（点線） | ネットワーク | §8（F-05） |
| 07 | `07_monitoring-cost.drawio` | 監視・コスト：何がどこに記録され、費用をどこで見張るか | hosted agent の OpenTelemetry → NAT → App Insights → Log Analytics（格納テーブル）、診断設定（Foundry、Key Vault、NAT）、予算アラート 2 段、Snowflake の Resource Monitor・ウェアハウスの自動サスペンド | 通信の詳細 | §10、§11 |
| 08 | `08_lifecycle.drawio` | ライフサイクル：何を、どこから、どの順で作成・削除するか | 作成 0〜11 と全削除 0〜9 を、実行場所（自宅 PC の ARM／Snowsight、踏み台 VM）のレーンに配置。日々の起動・停止、ソフトデリート・パージ・SAL 解放待ちの注意 | 構成要素の詳細 | §12（F-07） |

- 01 を入口とし、02〜08 は 01 の一部を拡大した図とする
- 04 は 02 に含められる規模だが、閉域 Foundry で最もつまずきやすい論点のため独立させる

## 3. 共通の記法

| 項目 | ルール |
|---|---|
| ヘッダー | 左上にタイトル（`NN 観点名`）、1 行の説明、`正本：docs/02_design.md §x`、`更新日：2026-12-20` |
| 線種 | 実線・青＝閉域（VNet・PE 経由）、破線・橙＝パブリック経由、長破線・灰＝管理操作（ARM、ポータル）、点線・紫＝テレメトリ、細破線・灰＝関連付け・リンク（NAT と PIP、DNS ゾーンと VNet）、実線・黒＝論理的な呼び出し・処理の流れ。使った線種だけを凡例に載せる |
| 矢印 | 呼び出し側 → 依存先の一方向。応答の矢印は描かない。ラベルは具体的に（`HTTPS`、`MCP + PAT`、`RDP` など） |
| 枠 | Azure リージョン＝青の実線、RG＝灰の破線、VNet＝青の実線＋淡青、サブネット＝青の破線、Foundry アカウント＝紫、Snowflake＝水色、外部＝灰 |
| 配置 | PE はサブネット内、Foundry・Key Vault は VNet の外。アイコンの下に製品名とリソース名 |
| アイコン | `~/Documents/assets/icons` の Azure 公式 SVG を優先し、ないもの（Snowflake、Entra ID）は microsoft-icon-vault の PNG、言語は techicons。回転・変形しない |
| 名前 | リソース名は CAF 準拠の実名（`vnet-fdylab-jpe`）。グローバル一意の接尾辞は `<sfx>`、秘密値は書かない |
| 番号 | 順序がある図（03、04、05 の PAT の流れ、08）は橙の丸数字 |
| 文字 | 日本語、`fontFamily=Hiragino Sans`、本文 11〜12pt |

## 4. 作り方

| 段階 | 内容 | 担当 |
|---|---|---|
| 1 | 共通ヘルパー `lib/drawio.py`（枠・アイコン・箱・矢印・番号・凡例、base64 埋め込み、入れ子の座標変換）と書き出し `render.sh` | メイン（作成済み、試作で描画を確認済み） |
| 2 | 図ごとの定義 `specs/NN_<観点>.py` を書き、`docs/diagrams/` に生成 | サブエージェント 4 体（01＋02、03＋04、05＋07、06＋08） |
| 3 | 各担当が PNG に書き出して目視し、重なり・はみ出し・線の交差を直す | 同上 |
| 4 | 全図を、正本と照合する観点と見た目の観点で独立にレビュー | レビュー用のサブエージェント 1 体 |
| 5 | 指摘の修正と最終の視覚検証 | メイン |

## 5. 視覚検証のチェック項目

| 観点 | 合格条件 |
|---|---|
| 描画 | 全アイコンが表示される（ラベルだけになっていない）。日本語が化けない |
| レイアウト | 要素・ラベルの重なりがない。枠からのはみ出しがない。線が要素を貫通しない。交差は最小限 |
| 正確性 | 名前・アドレス・ロール・順序が正本（02_design）と一致。PE と PaaS の配置が §3 のルールどおり |
| 記法 | ヘッダーと凡例がある。線種が凡例と一致。矢印が一方向 |
| 責務 | §2 の「含めない」を描いていない |
| ファイル | draw.io で開ける XML（`xmllint` で整形式）、外部 URL への参照がない |
