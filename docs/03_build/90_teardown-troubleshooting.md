# 構築手順書 90：全削除・再作成とトラブルシューティング

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 学習終了時の全削除（hosted agent の削除、`destroy` による Azure の全削除とパージ・SAL 解放待ち、Snowflake の後片付け）、接尾辞を変えた再作成の確認、トラブルシューティング（症状 → 原因 → 対処） |
| 手順 ID | B-90-01〜B-90-04 |
| 関門 | IC-11（B-90-02。AC-10・T-10 と共用） |
| 参照元 | [要件定義書](../01_requirements.md)（R-N03、R-N04、R-N07、IC-11、AC-10、AC-11）、[設計書](../02_design.md) §12.2、§12.4〜§12.8、[ADR-009](../adr/ADR-009-lifecycle-persist-during-study.md) |
| 参照先 | [70_test.md](70_test.md)（T-10、T-11、T-15）、[10_azure-base.md](10_azure-base.md)（再作成） |
| 使うファイル | [scripts/destroy.ps1](../../scripts/destroy.ps1)（Bash 版 [destroy.sh](../../scripts/destroy.sh)）、[scripts/deploy.ps1](../../scripts/deploy.ps1)（Bash 版 [deploy.sh](../../scripts/deploy.sh)）、[snowflake/sql/90_teardown.sql](../../snowflake/sql/90_teardown.sql) |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-GEN-NNN}`、`{P-OPS-012}`、`{P-OPS-013}`、`{P-SF-NNN}`、`{P-APP-001}`、`{P-TOOL-014}`） |
| 画面表記の確認日 | 2026-12-20。Azure ポータル・Foundry ポータル・Snowsight の画面・メニュー名は変わりやすい。画面が本書と違う場合は CLI（本書の「CLI」欄）を正とする |

## 2. 前提と凡例

| 項目 | 前提 |
|---|---|
| 削除の単位 | Azure は RG `{P-GEN-006}`（タグ `managedBy`＝`{P-GEN-001}` のものだけ）ごと削除し、Foundry アカウントと Key Vault をパージする。予算（サブスクリプションスコープ、`{P-COST-001}`・`{P-COST-002}`）は課金がないため残す |
| 操作する場所 | hosted agent の削除は踏み台 VM（データプレーンのオブジェクトで、PNA 無効のため VNet 内から）。`destroy` はローカル PC（ARM）。Snowflake は Snowsight（自宅 PC） |
| 元に戻せない操作 | パージ後は Foundry アカウント・Key Vault を復元できない。会話・トレース・ログも破棄される（[設計書 §12.7](../02_design.md)）。残したい記録（IC-・T- の結果）は事前に [裏取りログ](../99_verification-log.md) へ |
| スクリプトの引数 | `-ParamFile`（既定 `{P-GEN-008}`）、`-Yes`（確認の省略。全削除では使わないことを推奨）。Bash 版は `--param-file`、`--yes`。接尾辞は不要（RG 内のリソースを列挙して削除） |

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-90-01 | 全削除の準備（記録の確認、hosted agent の削除、秘密情報スキャン） | 踏み台 VM（Bastion 経由）、ローカル PC | 70 の T- の完了 | 15 分 | — | 【課金停止】hosted agent |
| B-90-02 | Azure の全削除（`destroy`） | ローカル PC | B-90-01 | 30〜60 分（SAL 解放待ちを含む。【推測：Q-11】） | IC-11 | 【課金停止】Azure の全リソース |
| B-90-03 | Snowflake の後片付け（`90_teardown.sql` 第 1 部） | Snowsight（自宅 PC） | B-90-02 | 10 分 | — | — |
| B-90-04 | 接尾辞を変えた再作成の確認と再作成の流れ | ローカル PC | B-90-02 | 10 分（確認のみ） | — | —（確認のみ。再作成時は B-10-06 で課金開始） |

---

## B-90-01 全削除の準備（記録の確認、hosted agent の削除、秘密情報スキャン）

| 項目 | 内容 |
|---|---|
| 目的 | 削除で失われる情報を記録し、VNet 内からしか削除できない hosted agent を先に削除する |
| 前提となる手順 | [70_test.md](70_test.md) の T- のうち全削除前に行うもの（T-10・T-11 以外）が完了 |
| 所要時間の目安 | 15 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由）、ローカル PC |
| 関連 | [設計書 §12.4](../02_design.md) 順 1、AC-15、T-15、`{P-APP-001}`、`{P-TOOL-014}`、`{P-COST-003}` |
| 課金 | 【課金停止】hosted agent のセッション |

### 操作

| # | 操作 | 場所 | 方法 |
|---|---|---|---|
| 1 | IC-・T- の結果、所要時間、コストの記録が [裏取りログ](../99_verification-log.md) にある | ローカル PC | 目視。KQL の結果など残したいものは値を伏せて記録 |
| 2 | hosted agent を削除 | 踏み台 VM | 下の CLI（`app/workflow` で実行） |
| 3 | 踏み台の後片付け：シェル変数・クリップボードの消去、`azd auth logout`、`az logout` | 踏み台 VM | [B-80-02](80_start-stop.md) の後片付けと同じ。ローカル PC のクリップボードも消去 |
| 4 | 最後にコミットする変更の秘密情報スキャン（`{P-TOOL-014}`） | ローカル PC | [T-15](70_test.md) の手順 |

### ポータルでの操作（hosted agent の削除。踏み台のブラウザー）

1. 踏み台の Edge で Foundry ポータル（https://ai.azure.com ）> プロジェクト `{P-AIF-013}` > エージェント（画面の名称・位置は【要確認：Q-59】。CLI を正とする）
2. `{P-APP-001}` を選び、削除（アクティブなセッションがある場合はセッションごと削除する確認に同意）

### CLI で同じ操作をする場合（踏み台、PowerShell 7）

```powershell
cd <repo-dir>/app/workflow
azd env select fdylab                                     # {P-APP-010}
azd ai agent delete agent-fdylab-sql --force --no-prompt  # {P-APP-001}。セッションも削除
azd ai agent show                                         # 見つからない旨のエラーになること
```

- `--force` は未失効のセッションがあると返る 409 を避け、セッションごと削除する（取り消し不可）
- `azd down` は使わない（既存プロジェクトに接続した azd 環境では何も削除しない）
- Foundry アカウントを削除すればエージェントも消えるが、`destroy` は実行前に本手順の完了を確認する（データプレーンの後始末を明示するため）

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| hosted agent | Foundry ポータルのエージェント一覧に `{P-APP-001}` がない。`azd ai agent show` がエラー |
| 記録 | 裏取りログに必要な記録がある |
| スキャン | 秘密情報の検出なし（T-15） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 409（セッションあり） | `--force` を付けていない | `--force` を付けて再実行 |
| `azd ai agent delete` がエラー（azd 環境なし） | `app/workflow` 以外で実行、環境未選択 | `app/workflow` で `azd env select fdylab` の後に再実行。またはポータルで削除 |
| 踏み台が停止中 | 割り当て解除済み | [B-80-01](80_start-stop.md) で起動してから削除し、その後は停止せずに B-90-02 へ（VM も削除される） |

---

## B-90-02 Azure の全削除（`destroy`）（IC-11）

| 項目 | 内容 |
|---|---|
| 目的 | 設計書 §12.4 の順序で Azure の全リソースを削除し、Foundry アカウントと Key Vault をパージして、課金リソースが残らないことを確認する |
| 前提となる手順 | B-90-01 |
| 所要時間の目安 | 30〜60 分（SAL 解放待ち最大 `{P-OPS-012}` を含む。【推測：Q-11】） |
| 操作する場所 | ローカル PC |
| 関連 | IC-11、AC-10、T-10、R-N03、R-N04、Q-11、`{P-GEN-006}`、`{P-AIF-001}`、`{P-KV-001}`、`{P-KV-006}`、`{P-KV-007}`、`{P-OPS-012}`、`{P-OPS-013}` |
| 課金 | 【課金停止】NAT Gateway・PIP、PE、Private DNS ゾーン、踏み台 VM・ディスク、Key Vault、Log Analytics・App Insights、モデルデプロイ（予算は残すが課金なし） |

### ポータルでの操作

- ポータルからの削除は推奨しない（パージ・SAL 解放待ちの順序を手作業で守る必要がある）。進行状況の確認のみ：Azure ポータル > リソースグループ > `{P-GEN-006}`、Azure ポータル > Foundry > 削除済みリソースの管理、キー コンテナー > 削除されたコンテナーの管理（画面の名称・位置は【要確認：Q-59】。CLI を正とする）

### CLI での操作（スクリプト）

```bash
./scripts/destroy.sh             # macOS・Linux
```

```powershell
./scripts/destroy.ps1            # Windows（PowerShell 7.4 以上）
```

確認プロンプト（いずれも `y` 以外で中止）：

| 順 | プロンプト | 答える前に確かめること |
|---|---|---|
| 1 | このサブスクリプションで続行するか | 表示されたサブスクリプション名・ID が学習用 |
| — | （プロンプトなし）RG のタグ `managedBy` が `{P-GEN-001}` であることを検証し、RG 内の削除対象を一覧表示。タグが一致しなければその場で中止 | 一覧に学習用以外のリソースがない |
| 2 | RG `rg-fdylab-jpe` の全リソースを削除し、Foundry アカウントと Key Vault をパージする。元に戻せない。続行するか | 削除対象の RG 名 |
| 3 | hosted agent を踏み台で削除済みか | B-90-01 の #2 が完了 |

### スクリプトの処理と設計書 §12.4 の対応

| 設計書 §12.4 の順 | 操作 | `destroy` の実際の処理 |
|---|---|---|
| 1 | hosted agent の削除 | 踏み台で実施（B-90-01）。スクリプトは確認プロンプト 3 で完了を確かめるだけ |
| 2 | モデルデプロイの削除 | RG 内の各 Foundry アカウントのデプロイを `az cognitiveservices account deployment delete` |
| 3 | プロジェクトの削除 | `az cognitiveservices account project delete` |
| 4 | Foundry アカウントの削除 | `az cognitiveservices account delete`（ソフトデリート） |
| 5 | Foundry アカウントのパージ | `list-deleted` のうち RG `{P-GEN-006}` に属するもの（今回の削除分と、以前の実行で未パージの分）を `az cognitiveservices account purge -l {P-OPS-013}` |
| 6 | SAL の解放待ち | 委任 `Microsoft.App/environments` のサブネット（snet-agent）を `az network vnet subnet delete` で削除。SAL 由来のエラー（`InUseSubnetCannotBeDeleted`、`ServiceAssociationLink`、`legionservicelink`）のときだけ 60 秒ごとに再試行し（最大 30 分。`{P-OPS-012}`）、それ以外のエラーは即座に非 0 で終了。削除できた時点で SAL 解放とみなす。30 分で解放されなければ非 0 で終了 |
| 7 | Key Vault の削除・パージ | `az keyvault delete` → `list-deleted` のうち RG に属するものを `az keyvault purge -l {P-OPS-013}`（消去保護は無効で作成済み `{P-KV-007}`） |
| — | Log Analytics の完全削除 | `az monitor log-analytics workspace delete --force --yes`（ワークスペースのソフトデリートで同名の再作成が詰まらないように、RG 削除の前に完全削除） |
| 8〜12 | 踏み台 VM・Bastion、PE・DNS ゾーン、NAT・PIP、VNet、RG の削除 | `az group delete -n rg-fdylab-jpe --yes`（RG 内の残り全部を一括削除。依存関係の順序は ARM が解決し 1 回で完了する見込み【推測：Q-58】。委任サブネットは手順 6 で削除済みのため VNet の削除を妨げない） |
| — | 残存確認（AC-10） | RG の存在、未パージの Foundry アカウント・Key Vault を確認。残っていれば一覧を表示して非 0 で終了 |
| 13 | Snowflake の後片付け | スクリプトの対象外。最後に「Snowsight で `snowflake/sql/90_teardown.sql` を実行する」と表示 → B-90-03 |

- RG がすでにない場合は、パージ漏れ（Foundry アカウント・Key Vault）の確認とパージだけを行う
- 存在しないものはスキップするため、途中で失敗しても同じコマンドで再実行できる（冪等）
- 最後に「全削除が完了。予算（サブスクリプションスコープ）は残している」と表示

### 期待される結果と確認方法（AC-10。T-10 と同じ）

```bash
az group exists -n rg-fdylab-jpe                                                     # false
az resource list --query "[?contains(name, 'fdylab')].{name:name, type:type}" -o table   # 何も表示されない
az cognitiveservices account list-deleted --query "[?contains(name, 'fdylab')].name" -o tsv   # 空
az keyvault list-deleted --query "[?contains(name, 'fdylab')].name" -o tsv                    # 空
az consumption budget list --query "[?starts_with(name, 'budget-fdylab')].name" -o tsv        # 2 件（残してよい）
```

### 関門（IC-11）

| 項目 | 内容 |
|---|---|
| 確認内容 | 全削除（パージ・SAL 解放）が手順どおりに完了し、課金リソースが残らない |
| 解消する Q- | Q-11（同名の再作成・サブネット削除の可否は B-90-04 で補完） |
| 合否の判定 | 合格：`destroy` が終了コード 0 で「全削除が完了」、上の確認コマンドがすべて期待どおり。不合格：SAL 解放待ちのタイムアウト、パージ失敗、残存あり |
| 不成立時の分岐 | `destroy` が SAL 待ちの上限 30 分（`{P-OPS-012}`）で打ち切った → 時間をおいて `destroy` を再実行（冪等）。SAL 以外の原因でサブネット削除が止まった → 表示されたエラーを確認して対処後に再実行。パージ失敗 → 権限（Owner）を確認し再実行。残存リソース → 表示された一覧を確認し、ロック（`CanNotDelete`）があれば外して再実行 |
| 記録 | [裏取りログ](../99_verification-log.md) に合否、SAL 解放待ちを含む所要時間、エラー内容を追記し、Q-11 を更新（T-10 の記録と共用） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| サブネット削除が `InUseSubnetCannotBeDeleted` で繰り返す | SAL（`legionservicelink`）が未解放 | スクリプトが最大 30 分（`{P-OPS-012}`）再試行。打ち切られたら時間をおいて再実行 |
| 「サブネット削除に失敗（SAL 以外の原因）」で停止 | 権限、ロック、他リソースの参照など | 表示されたエラーを確認して対処し、再実行 |
| 「タグ managedBy が … でない」で中止 | 別の手段で作った同名の RG、タグを手で変えた | 対象の RG を確認。学習用の RG であればタグを `{P-GEN-001}` に直して再実行（別用途の RG は消さない） |
| Foundry アカウントの削除が capability host を理由に失敗・長時間待ちになる | プラットフォーム管理の capability host の削除待ち【要確認：Q-52】 | 数分〜十数分おいて `destroy` を再実行。続く場合はエラー内容を記録し、`az cognitiveservices account show` の状態を確認 |
| モデルデプロイ・アカウントの削除が 409 | hosted agent のセッションが残っている、別操作が実行中 | B-90-01 で `--force` 付きの削除を確認し、数分後に再実行 |
| パージが `AuthorizationFailed` | パージ権限（`deletedAccounts/delete`）がない | サブスクリプションの Owner で実行 |
| `az group delete` が失敗 | ロック、処理中のリソース | ロックを外す（本構成では作らない）。数分後に再実行 |
| RG の削除後に Key Vault 名で再作成できない | パージ漏れ | `az keyvault list-deleted` を確認し `destroy` を再実行（パージだけ行う） |

---

## B-90-03 Snowflake の後片付け（`90_teardown.sql` 第 1 部）

| 項目 | 内容 |
|---|---|
| 目的 | PAT を失効し、サービスユーザーを無効化し、ネットワークルールをダミー IP に戻して、サービスユーザーをどこからも使えない状態にする。オブジェクトは残し、再学習時の作成の手間を減らす |
| 前提となる手順 | B-90-02（NAT の PIP の解放と同時期） |
| 所要時間の目安 | 10 分 |
| 操作する場所 | Snowsight（自宅 PC）。管理者 `{P-SF-004}`（ACCOUNTADMIN）。PAT で認証したセッションでは実行しない |
| 関連 | [設計書 §12.4](../02_design.md) 順 13、§12.8、`{P-SF-022}`、`{P-SF-024}`、`{P-SF-029}` |

### Snowsight での操作

1. Snowsight > プロジェクト > ワークシート > 新規 SQL ワークシートに `snowflake/sql/90_teardown.sql` の内容を貼り付け
2. 第 1 部を **1 文ずつ Run**（⌘+Enter、Windows は Ctrl+Enter）し、直後の確認文で反映を確かめる（Run All は最後の文の結果しか表示しない。[20_snowflake.md](20_snowflake.md) §2.3）

| # | 文 | 期待される確認結果 |
|---|---|---|
| 1 | `ALTER USER IF EXISTS FDYLAB_AGENT_SVC REMOVE PROGRAMMATIC ACCESS TOKEN FDYLAB_AGENT_PAT;`（`{P-SF-029}`） | `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` が 0 行 |
| 2 | `ALTER USER IF EXISTS FDYLAB_AGENT_SVC SET DISABLED = TRUE;` | `SHOW USERS LIKE 'FDYLAB_AGENT_SVC';` の disabled が true |
| 3 | `ALTER NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT SET VALUE_LIST = ('192.0.2.1/32');`（`{P-SF-024}`） | `DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT;` の value_list が `192.0.2.1/32` |

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| PAT | 0 行（失効済み） |
| サービスユーザー | disabled が true |
| ネットワークルール | value_list が `{P-SF-024}` |

- 第 2 部（オブジェクトの削除）は継続して使わない場合のみ、コメントを外して実行。実行すると再構築時に `01`〜`04` の再実行が必要
- トライアルアカウントは残す。画面からは解約できず、解約はサポートへの連絡が必要。期限（`{P-SF-005}`）を過ぎると停止状態になり、カード未登録なら請求はない（[事前検証 §4](../05_pre-verification/snowflake-trial-check.md)）
- 再学習時の再開には、サービスユーザーの再有効化（`02_service_user.sql`）、ネットワークルールの値の置換（`04_network_policy.sql`、新しい NAT の PIP）、PAT の再発行と Key Vault への投入の 3 つが必要（B-90-04 の再作成の流れ）
- ローカル PC・踏み台のクリップボードに PAT が残っていないことを最終確認

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 確認文の結果が変わらない | 別の文だけを Run した | 対象の文にカーソルを置いて Run |
| `REMOVE PROGRAMMATIC ACCESS TOKEN` がエラー | PAT 名の誤り、既に失効 | `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` で名前を確認 |

---

## B-90-04 接尾辞を変えた再作成の確認と再作成の流れ

| 項目 | 内容 |
|---|---|
| 目的 | 接尾辞を変えたパラメータで what-if が成功し、名前の衝突なく再作成できることを確認する（AC-11）。再学習時の流れを示す |
| 前提となる手順 | B-90-02（学習期間中に確認だけ行ってもよい。what-if はリソースを変更しない） |
| 所要時間の目安 | 10 分（確認のみ） |
| 操作する場所 | ローカル PC |
| 関連 | AC-11、T-11、R-N03、Q-11、`{P-GEN-004}`、[設計書 §12.6](../02_design.md) |

### CLI での操作（`deploy` の what-if で止める）

```bash
export FDYLAB_SUFFIX='<new-sfx>'      # 前回と異なる値（{P-GEN-004}）
./scripts/deploy.sh
```

```powershell
$env:FDYLAB_SUFFIX = '<new-sfx>'
./scripts/deploy.ps1
```

| 順 | プロンプト・入力 | 本手順での答え方 |
|---|---|---|
| 1 | このサブスクリプションで続行するか | `y` |
| 2 | 踏み台 VM の管理者パスワード（2 回） | what-if の前に求められる。形式（12〜123 文字、4 種のうち 3 種）を満たすダミー値でよい（デプロイしないため保存不要） |
| 3 | 予算の通知先メールアドレス | 形式を満たすダミー値（例：`<dummy>@example.com`）でよい |
| 4 | what-if の結果 | `aif-fdylab-jpe-<new-sfx>`、`kv-fdylab-jpe-<new-sfx>` ほかが Create として表示され、エラーがない |
| 5 | 上記の変更でデプロイするか | `N`（「中止した」と表示され非 0 で終了。これが期待どおり） |

- 何も作成されない（プロバイダーの登録確認だけは実行される）
- 判定と記録は [T-11](70_test.md)（接尾辞の値は書かない）

### 再作成の流れ（再学習時）

| 順 | 手順 | 前回との違い |
|---|---|---|
| 1 | [B-10-05](10_azure-base.md)：新しい接尾辞を `FDYLAB_SUFFIX` に設定 | パージ済みなら同じ接尾辞でも可。迷ったら変える |
| 2 | [B-10-06](10_azure-base.md)〜[B-10-08](10_azure-base.md)：一括作成、確認、踏み台の準備 | NAT の PIP は新しい値になる。踏み台は新規 VM のため、ツールの導入とリポジトリの取得をやり直す |
| 3 | [B-20-01](20_snowflake.md)〜[B-20-04](20_snowflake.md)：トライアルとオブジェクトの確認 | `02_service_user.sql` の `DISABLED = FALSE` でサービスユーザーを再有効化（B-90-03 で無効化したため） |
| 4 | [B-20-05](20_snowflake.md)：ネットワークルールを新しい NAT の PIP に置換 | ダミー IP から新しい値へ |
| 5 | [B-20-06](20_snowflake.md)：PAT の発行、新しい Key Vault への投入 | Key Vault は新規 |
| 6 | [30_foundry.md](30_foundry.md)、[50_workflow.md](50_workflow.md)：確認とエージェントのデプロイ | エージェントは新規作成のため実行 ID が変わり、Key Vault Secrets User を再付与（`deploy-agent` が実施。Q-41） |
| 7 | [70_test.md](70_test.md)：結合テスト | — |

- Snowflake トライアルの期限（`{P-SF-005}`）を過ぎた場合は、新しいトライアルの作成（[B-20-01](20_snowflake.md) の分岐）から

---

## 4. トラブルシューティング

構築・学習・削除の各段階で起きやすい事象。各手順の「よくある失敗と対処」と併せて使う。

### 4.1 Azure（作成・ネットワーク・名前解決・権限）

| 症状 | 原因 | 対処 | 関連 |
|---|---|---|---|
| `deploy` が「172 or 192」系・予約範囲のアドレスエラーで失敗 | エージェント用サブネットのアドレス制約 | 全削除 → `main.bicepparam` の 4 行を予備アドレス（172.16.x）に差し替え → 接尾辞を変えて再作成 | IC-02、[B-10-05](10_azure-base.md) |
| `deploy` で `FlagMustBeSetForRestore`・名前の重複 | 同名の Foundry アカウント・Key Vault がソフトデリート状態 | 接尾辞を変える。またはパージ（`destroy` の再実行で RG に属する分をパージ） | [設計書 §12.5](../02_design.md) |
| 再 `deploy` で予算の更新エラー（開始日の変更が拒否される） | 予算の開始日の既定が実行月の 1 日（`{P-COST-004}`）のため、初回と別の月に再実行すると値が変わる【推測：Q-50】 | `az consumption budget delete --budget-name <budget-name>` で既存の予算 2 件を削除してから再実行 | [B-10-06](10_azure-base.md) |
| Foundry アカウントの作成で `a365LoggingEnabled` が拒否される | API `2026-03-15-preview` のプロパティの提供状況【要確認：Q-51】 | `modules/foundry.bicep` から当該プロパティを外して再実行し、Agent 365 テレメトリの無効化が未達であることを裏取りログに記録 | [B-10-06](10_azure-base.md) |
| `destroy` でアカウントの削除が capability host を理由に失敗する | プラットフォーム管理の capability host の削除待ち【要確認：Q-52】 | 時間をおいて `destroy` を再実行。エラー内容を記録 | B-90-02 |
| 再作成で Log Analytics ワークスペース名が使えない | 以前の削除がソフトデリートで残っている（`destroy` は `--force` で完全削除するが、手動で RG を消した場合など） | 名前は 14 日間予約される。Azure ポータル > Log Analytics ワークスペース > ごみ箱を開く で確認し、`az monitor log-analytics workspace recover -g <rg> -n <workspace>` で戻してから `az monitor log-analytics workspace delete -g <rg> -n <workspace> --force --yes` で完全削除（RG が必要なため、RG ごと消した場合は先に `az group create -n <rg> -l japaneast` で RG を作り直すか 14 日待つ） | B-90-02 |
| `deploy` で `DelegatedSubnetInUse`、削除で `InUseSubnetCannotBeDeleted` | 前回の委任サブネットの SAL が未解放 | 時間をおいて `destroy` を再実行し、委任サブネットの削除を完了させてから再作成 | IC-11 |
| モデルデプロイで `InsufficientQuota` | クォータ不足 | `modelCapacity` を 10 に下げる、または代替モデル（`{P-AIF-021}`） | IC-09、[B-30-04](30_foundry.md) |
| ローカル PC から Foundry・Key Vault のデータプレーンが 403（`Public access is disabled` 等） | PNA 無効（設計どおり） | 踏み台から操作する。ARM（作成・削除・ロール付与）はローカル PC から可 | R-N13、AC-05 |
| 踏み台で `<account>.services.ai.azure.com`・`<kv>.vault.azure.net` がパブリック IP に解決 | Private DNS ゾーンの VNet リンク・A レコードの不足 | `az network private-dns link vnet list`、`az network private-dns record-set a list` で確認し、`deploy` を再実行（冪等） | [B-30-02](30_foundry.md) |
| 踏み台から Key Vault のシークレット操作が 403（`Forbidden`） | 学習者の Key Vault Secrets Officer の反映待ち | 5〜10 分待って再実行。`az role assignment list --scope <kv-id>` で確認 | [B-20-06](20_snowflake.md) |
| hosted agent が PAT を取得できない（Key Vault の 403） | 実行 ID への Key Vault Secrets User の未付与・反映待ち、または付与先の誤り（プロジェクトの MI に付与した） | `azd ai agent show -o json` の `instance_identity.principal_id` に付与されているか確認し、反映を待つ（最大 `{P-RBAC-007}` 秒） | IC-07、[B-50-04](50_workflow.md) |
| 再デプロイ後に hosted agent が Key Vault に届かなくなった | エージェントを削除・再作成し実行 ID が変わった | `deploy-agent` を再実行（ロールの付与は冪等） | Q-41 |
| `remote_build` のデプロイが失敗・10 分超 `creating` のまま | 依存の取得失敗など | `deploy-agent` を `-Build bundled`（Bash は `--build bundled`）で再実行 | IC-05、[B-50-03](50_workflow.md) |
| プレイグラウンドで hosted agent と対話できない | ポータルの対応状況 | Responses API（`azd ai agent invoke`）で呼ぶ。それも不可なら EXT-01 を検討 | IC-06、[B-50-03](50_workflow.md) |
| Bastion の接続が突然切れる | Bastion Developer は 1 セッションのみ | 使うタブを 1 つにして再接続 | [B-10-08](10_azure-base.md) |
| 踏み台 VM の起動が `AllocationFailed` | 容量不足 | 時間をおいて `vm-start` を再実行 | [B-80-01](80_start-stop.md) |

### 4.2 Snowflake（事前検証 §6 の事象を含む）

| 症状 | 原因 | 対処 | 関連 |
|---|---|---|---|
| MCP 呼び出しが HTTP 401、`390303 Invalid OAuth access token` | PAT の値が壊れている（貼り付け時の切り詰め・欠落。PAT は 128 文字超） | Key Vault の値を「長さ > 128 かつ `.` が 2 個」で確認（値は表示しない）。壊れていれば失効して再発行 | [B-20-06](20_snowflake.md) |
| HTTP 401、`394400 Programmatic access token is invalid.` | PAT の失効・期限切れ（ネットワークポリシーによる遮断でも同じコードになるかは【要確認：Q-34】） | `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` の status・expires_at を確認。期限切れなら再発行。期限内なら下の遮断を疑う | Q-34 |
| 遮断の疑い（期限内の PAT で 401） | ネットワークルールの値が NAT の PIP でない、送信元が NAT でない | `DESC NETWORK RULE FDYLAB_DB.AGENT.FDYLAB_NR_NAT` の value_list と、`INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER` の CLIENT_IP を確認（PAT の認証失敗は履歴に残らない場合がある【推測：Q-35】） | IC-04、AC-08 |
| `ALTER NETWORK RULE` などを実行したのに値が変わらない | Snowsight の Run は 1 文のみ実行 | 対象の文にカーソルを置いて Run し、`DESC`／`SHOW` で確認 | [20_snowflake.md](20_snowflake.md) §2.3 |
| Run All の後に確認したい結果が見えない | Run All は最後の文の結果だけを表示 | 1 文ずつ Run。`09_checks.sql` は `RESULT_SCAN` で 1 表にまとめてある | — |
| PAT の発行画面でエラー | サービスユーザーにネットワークポリシーが未適用 | `SHOW PARAMETERS LIKE 'NETWORK_POLICY' IN USER FDYLAB_AGENT_SVC;` で `level=USER` を確認 | [B-20-05](20_snowflake.md) |
| MCP の呼び出しが認可エラー | `FDYLAB_READER` に `CORTEX_USER`・MCP サーバーの USAGE がない（`CREATE OR REPLACE MCP SERVER` で GRANT が消えた） | `SHOW GRANTS TO ROLE FDYLAB_READER;` を確認し、`03_mcp_server.sql` を再実行 | [B-20-04](20_snowflake.md) |
| MCP クライアントが接続に失敗（URL は正しく見える） | アカウント URL にアンダースコアが含まれる | アンダースコアをハイフンに置換 | `{P-SF-003}` |
| `CREATE TABLE` が 400109、`ALTER SESSION` が `!399517!` | ロール権限不足、`read_only` による拒否【推測：Q-39】 | 期待どおり（AC-04 の判定材料） | [T-04](70_test.md) |
| サービスユーザーでログインできない（再学習時） | B-90-03 で無効化したまま | `02_service_user.sql`（`DISABLED = FALSE`）を実行 | B-90-04 |
| トライアルが期限切れ | 期限（`{P-SF-005}`）を過ぎた | 新しいトライアル（同じメールでの再登録可否は【要確認：Q-37】）またはカード登録 | IC-03、[B-20-01](20_snowflake.md) |

### 4.3 秘密情報の扱い

| 症状 | 原因 | 対処 |
|---|---|---|
| PAT がローカル PC のクリップボードに残っている | Bastion のクリップボード共有で踏み台のコピーが伝わった | ローカル PC のクリップボードを消去（macOS `pbcopy < /dev/null`、Windows `cmd /c "echo off | clip"`）。踏み台側も `Set-Clipboard -Value $null` |
| PAT をファイル・チャット・リポジトリに書いてしまった | 操作ミス | 直ちに Snowsight で PAT を失効（`05_pat.sql` の REMOVE）し、再発行して Key Vault を更新。コミット済みなら履歴からの除去も必要 |
| `.local/logs/` の記録をコミットしそうになった | — | `.gitignore` の対象。`git status --ignored` で追跡されていないことを確認 |

---

## 5. 拡張との関係

- 拡張（EXT-）の削除手順は作らない。拡張で追加するリソース（Standard 構成の BYO リソースなど）の削除順は [設計書 §14](../02_design.md) の各拡張で扱う

## セルフチェック（完了条件チェックリストのうち本書の分）

| # | 完了条件 | 結果 |
|---|---|---|
| 1 | 全手順に手順 ID・目的・前提・目安・操作する場所・確認方法がある | 済：B-90-01〜B-90-04 |
| 2 | `destroy` の処理順を設計書 §12.4 と対応づけ、スクリプトの実際の挙動どおりに記載 | 済：§B-90-02 の対応表（`destroy.sh`／`destroy.ps1` と照合） |
| 3 | IC-11 が関門として組み込まれ、分岐と記録先がある | 済：B-90-02（AC-10・T-10 と共用） |
| 4 | パージ確認（AC-10）、Snowflake の後片付け、接尾辞を変えた再作成（AC-11） | 済：B-90-02、B-90-03、B-90-04 |
| 5 | トラブルシューティング（症状 → 原因 → 対処） | 済：§4（Azure、Snowflake、秘密情報） |
| 6 | 拡張の手順を作っていない | 済：§5 で設計書 §14 へのリンクのみ |
| 7 | 秘密情報の実値なし | 済 |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
