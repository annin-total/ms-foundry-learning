# ADR-005：Snowflake のエディション・接続経路（トライアル＋パブリック＋ネットワークポリシー）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-05、D-12、R-N01、R-N06、R-N12、V-07、V-15、V-16、Q-04、Q-05、Q-06、RK-02、RK-06、EXT-05、[../02_design.md](../02_design.md) |

## 背景

- 閉域が必須なのは Foundry 本体のみ。Snowflake の閉域は任意
- トライアルで Business Critical を選べるか、Azure Private Link を承認できるかは公式に明記がない（V-07）
- サービスユーザーの PAT は、ネットワークポリシーなしでは生成・使用できない（V-06）。ブロックされると `invalid_client` となり原因が分かりにくい

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| A. Business Critical＋Azure Private Link | Snowflake 側まで閉域 | トライアルでの BC 選択・PE 承認が未確定。DNS レコードが 4〜6 個。privatelink URL で MCP が応答するか未確認。終了後の単価が最も高い | Azure：約 194／92 円。Snowflake：トライアル中 0 円、終了後 約 1,325／442 円 | △（拡張で追加） |
| **B. Standard または Enterprise のトライアル＋パブリック URL＋ネットワークポリシー（NAT の PIP のみ許可）** | トライアルで確実に作れる。Snowflake 側の作業が最小。PAT の前提（ネットワークポリシー）も同時に満たす | 通信が Azure→インターネット→Snowflake（TLS）。遮断時の `invalid_client` は原因の切り分けが難しい | Azure：0 円（NAT は ADR-012 に計上）。Snowflake：トライアル中 0 円、終了後 Std 約 663／221 円・Ent 約 1,000／333 円 | **◎** |
| C. パブリック＋ネットワークポリシーなし | 最も簡単 | サービスユーザーの PAT が使えない。認証ポリシーで緩めればセキュリティ低下 | 同上 | × |

## 決定

Standard または Enterprise のトライアルを使い（Azure Japan East）、パブリック端点＋サービスユーザー単位のネットワークポリシー（NAT の PIP のみ許可）で接続する。エディションは作成後に変更できないため、サインアップ画面で選べる範囲から選ぶ（迷えば Enterprise【推測】）。

## 理由

- 閉域を Snowflake に広げても、学習の主題である Foundry の理解は増えない
- 学習範囲（SQL 照会、PAT、ネットワークポリシー）に BC 限定機能は不要【推測】
- ネットワークポリシーをアカウント全体でなくサービスユーザー単位にすることで、自宅からの Snowsight ログイン（人のユーザー、MFA）を妨げない

## 影響

- パブリックになるもの：Snowflake の端点（サービスユーザーは NAT の PIP からのみ）。リスクは TLS、IP 制限、PAT の最小権限・短い有効期限で緩和する（R-N12）
- 外向きの固定 IP が必須のため、外向きは NAT Gateway（ADR-012）
- ウェアハウスは `AUTO_SUSPEND=60`、Resource Monitor を設定（R-N06）。トライアル終了後の単価を併記して試算する
- トライアルの確認（IC-03）：選べるエディションの一覧と `CREATE MCP SERVER` の可否。無償残高の額は二次情報のため構築初日に確認【要確認：Q-04】

## 再検討の条件

- EXT-05（Business Critical＋Azure Private Link）：Snowflake 側まで閉域にする学習をしたくなった場合。BC の有償アカウントを作り直して試す方が確実
- トライアルの期限切れや残高消化で学習が続けられない場合（RK-06）：従量課金への移行を検討

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。叩き台 D-05（トライアル・Business Critical・Azure Japan East・Azure Private Link）から変更 |
