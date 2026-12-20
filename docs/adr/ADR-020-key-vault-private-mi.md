# ADR-020：秘密情報の保管（Key Vault＋PE＋マネージド ID）

| 項目 | 内容 |
|---|---|
| ステータス | 承認済み |
| 日付 | 2026-12-20 |
| 関連 ID | D-20、D-10、D-16、R-N01、R-N07、R-N12、V-12、V-24、V-25、Q-08、IC-07、[../02_design.md](../02_design.md) |

## 背景

- 保管する秘密情報は Snowflake の PAT（サービスユーザー用）
- Foundry の egress `secretRef`（ヘッダー注入）は、Key Vault のパブリック端点が必須で PE に非対応（V-12）
- PNA 無効の Key Vault には、自宅 PC から az CLI でシークレットを投入できない（データプレーン）

## 選択肢

| 選択肢 | メリット | デメリット | 費用（3 日／1 日） | 推奨度 |
|---|---|---|---|---|
| **A. Key Vault（PNA 無効＋PE）＋ hosted agent の MI でコードから取得** | 秘密情報も閉域。Foundry の PE と同じパターンで MI と RBAC を学べる | PE・DNS ゾーン・RBAC が 1 組増える。`secretRef` は使えない。投入は踏み台から | 約 199／97 円（PE 1.5909×72 h、DNS 79.5475、操作 約 5） | **◎** |
| B. Key Vault（パブリック端点）＋RBAC | PE・DNS 不要。`secretRef` も使える | 保管先がインターネットから到達可能（Entra 認証は必須） | 約 5 円 | ○ |
| C. エージェント定義の環境変数に直接設定 | 最も簡単 | 定義を読める人に PAT が見える | 0 円 | ×（セキュリティ低下） |

## 決定

Key Vault（PNA 無効＋PE）に PAT を格納し、hosted agent のコードがマネージド ID（MI）で取得する。PAT の発行（Snowsight）から Key Vault への投入までを踏み台 VM で完結させ、PAT を自宅 PC・ファイル・リポジトリに置かない。

## 理由

- 学習ゴール（MI と閉域 Key Vault による秘密情報の取得）に直結し、追加費用も約 200 円と小さい
- PAT をコード・エージェント定義・ログ・自宅 PC に置かない（R-N07、R-N12）

## 影響

- Key Vault は RBAC 方式。hosted agent の実行 ID への `Key Vault Secrets User` は、実行 ID がデプロイで生成されるため**エージェントのデプロイ後**に az CLI で付与し、反映を待って確認する（設計書 §5.2、§12.2）。実行 ID はエージェント固有の Entra Agent ID（作成時に生成され新バージョンでも同一。`azd ai agent show -o json` の `instance_identity.principal_id`）。付与は `--assignee-object-id`＋`--assignee-principal-type ServicePrincipal`、反映に 5〜10 分見込む
- Key Vault が PNA 無効でも ARM（Bicep）からシークレットは作成できるが、秘密値を IaC・デプロイ履歴に載せないため、VM 管理者パスワードはパスワードマネージャーに保存し、PAT は踏み台から投入する（V-25）
- 学習者に Key Vault Secrets Officer を Key Vault スコープで付与
- 全削除時：消去保護を無効で作成しておき、削除後にパージする（ソフトデリートの保持期間はパラメータ）。パージできない場合は次回は別名にする（ADR-009）
- 構築初日（IC-07）：hosted agent から Key Vault（PE）に MI で到達できること【要確認：Q-08】

## 再検討の条件

- IC-07 が不成立（RBAC・DNS のリンクの問題が解消できない）の場合：B（パブリック端点＋RBAC）に切り替え、ADR を改訂
- 秘密情報が増える場合：命名と有効期限の運用ルールを追加
- Snowflake の認証を Entra ID 連携（External OAuth）に変える場合：PAT を廃止

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-20 | 初版。新規判断。叩き台 D-02（Key Vault を自前で用意）・R-N07（シークレットは Key Vault）を維持し、保管方式と取得方式を決定 |
| 2026-12-20 | 1.1 レビュー指摘対応：RBAC をデプロイ後に付与、PAT の発行・投入を踏み台で完結、パージの記述を修正 |
| 2026-12-20 | 1.2 実行 ID（Entra Agent ID）と ARM でのシークレット作成可否を調査結果で確定 |
