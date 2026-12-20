# ADR-018：監視（Application Insights＋Log Analytics、取り込みはパブリック）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-18、R-N05、R-N06、R-N11、V-13、Q-18、[../02_design.md](../02_design.md) |

## 背景

- ワークフローの 3 ステップがどの順で実行され、どこで失敗したかをトレースで確認したい（AC-02）
- 外向きは NAT Gateway（ADR-012）のため、追加設定なしで Application Insights の取り込み先に届く
- Application Insights（ワークスペースベース）は Log Analytics の取り込み・保持の単価に従う。5 GB/月まで無料（V-13）

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| **A. Application Insights＋Log Analytics（取り込みはパブリック経由）＋予算アラート** | hosted agent の動作・エラーを追える。予算アラートは無料。追加設定が不要 | 取り込み先がパブリック（外向きのみ） | 0 円（5 GB/月以内【推測：Q-18】） | **◎** |
| B. Azure Monitor Private Link Scope（AMPLS）で閉域化 | 監視も閉域 | PE＋DNS ゾーン約 5 個で設計が複雑。Foundry 固有の学習ではない | 約 512 円【推測：Q-18。ゾーン数】 | × |
| C. 監視なし（予算アラートのみ） | 最小 | 失敗原因を追いにくい | 0 円 | △ |

## 決定

Application Insights（ワークスペースベース）＋Log Analytics を使い、取り込みはパブリック経由（外向きのみ）とする。AMPLS は使わない。Cost Management の予算アラート（5,000 円・10,000 円）と Snowflake の Resource Monitor を併せて設定する。

## 理由

- 学習ゴール（トレースを KQL で引く）に必要十分で、費用は 0 円
- 取り込みの閉域化は Foundry 本体の閉域とは別の学習で、複雑さに見合わない

## 影響

- パブリックになるもの：Application Insights の取り込み端点（外向きのみ、受信なし）
- 機密値（PAT、SQL の結果の機微な値）をログに出さない（R-N12）
- 保持 30 日、取り込みは無料枠（5 GB/月）以内を目安（R-N11）
- 診断設定：Foundry、Key Vault（NAT Gateway は任意）
- Snowflake 側は `INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER`・`QUERY_HISTORY` で確認
- App Insights はテンプレート 11 のアカウント接続（`category: AppInsights`）を流用し、取り込みはパブリックのまま（AMPLS・Monitor 用 PE・DNS ゾーンは取り込まない）

## 再検討の条件

- 取り込み量が無料枠を超えた場合：サンプリング・保持期間を見直す
- 監視も閉域にする学習をしたくなった場合：AMPLS の追加を検討（PE＋DNS ゾーンが増える）
- EXT-03（Firewall）を採る場合：Application Insights の取り込み先の許可ルールを追加

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。新規判断（叩き台 R-N05・R-N06 を維持し、取り込み経路をパブリックと明記） |
| 2026-12-20 | 1.1 レビュー指摘対応：【推測】に Q- 番号を付与 |
| 2026-12-20 | 1.2 確認ビューと App Insights 接続の方針を更新 |
