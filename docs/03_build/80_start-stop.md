# 構築手順書 80：作業の開始・終了とコスト確認

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 学習期間中の日々の運用：作業開始（`vm-start`、Bastion での接続）、作業終了（`vm-stop`＝割り当て解除）、学習日のチェックリスト、コストの確認（学習期間あたりの実費と試算の比較、Private DNS ゾーンの課金、Snowflake の消費） |
| 手順 ID | B-80-01〜B-80-04 |
| 関門 | IC-10（B-80-04） |
| 参照元 | [要件定義書](../01_requirements.md)（R-N03、R-N04、R-N06、§8、IC-10、AC-13）、[設計書](../02_design.md) §11、§12.1、§12.3、[ADR-009](../adr/ADR-009-lifecycle-persist-during-study.md) |
| 参照先 | [70_test.md](70_test.md)（T-13）、[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) |
| 使うファイル | [scripts/vm-start.ps1](../../scripts/vm-start.ps1)・[scripts/vm-stop.ps1](../../scripts/vm-stop.ps1)（Bash 版 [vm-start.sh](../../scripts/vm-start.sh)・[vm-stop.sh](../../scripts/vm-stop.sh)） |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-VM-NNN}`、`{P-OPS-NNN}`、`{P-COST-NNN}`、`{P-SF-NNN}`、`{P-OUT-010}`） |
| 画面表記の確認日 | 2026-12-20。Azure ポータル・Snowsight の画面・メニュー名は変わりやすい。画面が本書と違う場合は CLI（本書の「CLI」欄）を正とする |

## 2. 前提と凡例

| 項目 | 前提 |
|---|---|
| 層 | 学習期間中は全リソースを常設し、踏み台 VM だけを作業外に割り当て解除（D-09）。hosted agent はアイドルタイムアウト（`{P-APP-009}`、15 分）で、ウェアハウスは 60 秒（`{P-SF-009}`）で自動停止するため操作不要 |
| 操作する場所 | `vm-start`／`vm-stop` とコスト確認はローカル PC（ARM）。接続は Azure ポータルの Bastion |
| スクリプトの引数 | `-ParamFile`（既定 `{P-GEN-008}`）、`-Yes`（確認の省略）。Bash 版は `--param-file`、`--yes`。接尾辞（`FDYLAB_SUFFIX`）は不要 |
| VM 名の解決 | デプロイ `{P-GEN-007}` の出力（`resourceGroupName`、`vmName`）を優先し、なければパラメータの命名規則（`rg-<prefix>-<regionAbbr>`、`vm-<prefix>-jump-<regionAbbr>`）から導出 |

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-80-01 | 作業開始（`vm-start`、Bastion で接続） | ローカル PC、Azure ポータル | B-10-08 | 5 分（目安。【推測：Q-25】） | — | 【課金開始】踏み台 VM の計算 |
| B-80-02 | 作業終了（`vm-stop`、割り当て解除） | 踏み台 VM（Bastion 経由）、ローカル PC | B-80-01 | 5 分 | — | 【課金停止】踏み台 VM の計算 |
| B-80-03 | 学習日のチェックリスト | ローカル PC、踏み台 VM、Snowsight | B-10-08 | 毎日 5 分 | — | — |
| B-80-04 | コストの確認 | Azure ポータル（ローカル PC）、Snowsight | B-10-06（学習 2 日目 `{P-OPS-010}`） | 15 分 | IC-10 | — |

---

## B-80-01 作業開始（`vm-start`、Bastion で接続）

| 項目 | 内容 |
|---|---|
| 目的 | 割り当て解除した踏み台 VM を起動し、Bastion で接続する |
| 前提となる手順 | B-10-08（初回の準備が済んでいる） |
| 所要時間の目安 | 起動から Bastion 接続まで 5 分（【推測：Q-25】。実測を記録） |
| 操作する場所 | ローカル PC（起動）、Azure ポータル（接続） |
| 関連 | R-N03、D-07、D-09、`{P-VM-001}`、`{P-OUT-010}` |
| 課金 | 【課金開始】踏み台 VM（B2s）の計算課金 |

### ポータルでの操作

1. Azure ポータル > 仮想マシン > `{P-VM-001}` > 「開始」
2. 状態が「実行中」になったら「接続」> Bastion > ユーザー名 `{P-VM-007}`、パスワード `{P-VM-008}` > 「接続」

### CLI で同じ操作をする場合（スクリプト）

```bash
./scripts/vm-start.sh            # macOS・Linux
```

```powershell
./scripts/vm-start.ps1           # Windows（PowerShell 7.4 以上）
```

| 順 | スクリプトの処理 | 学習者の入力 |
|---|---|---|
| 1 | ツールの確認、VM の RG・名前の解決 | — |
| 2 | 現在の電源状態を表示 | — |
| 3 | 確認 | 「踏み台 VM `vm-fdylab-jump-jpe` を起動するか」に `y` |
| 4 | `az vm start`（完了まで待機。起動済みでもそのまま成功） | — |
| 5 | 起動後の電源状態を表示（「接続はポータルの Bastion から」） | — |

- 接続は B-10-08 の「ポータルでの操作（接続）」と同じ

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| 電源状態 | `VM running` |
| 接続 | Bastion で踏み台のデスクトップが表示される |
| 時間 | 「開始」から接続までの時間を控え、[裏取りログ](../99_verification-log.md) に記録（Q-25） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `az vm start` が `AllocationFailed` | Japan East で B2s の容量不足 | 時間をおいて再実行 |
| 起動直後に Bastion 接続が失敗 | OS の起動処理中 | 1〜2 分待って再接続 |
| 「デプロイ記録がない」状態で VM 名が違う | `{P-GEN-007}` の出力がない（再デプロイ失敗など）かつパラメータを変更した | `-ParamFile` で構築時のファイルを指定 |

---

## B-80-02 作業終了（`vm-stop`、割り当て解除）

| 項目 | 内容 |
|---|---|
| 目的 | 作業外の踏み台 VM の計算課金を止める。OS のシャットダウンだけでは「停止済み」で課金が続くため、割り当て解除する |
| 前提となる手順 | B-80-01 |
| 所要時間の目安 | 5 分 |
| 操作する場所 | 踏み台 VM（Bastion 経由。後片付け）→ ローカル PC（割り当て解除） |
| 関連 | R-N03、R-N04、AC-13、T-13、`{P-VM-001}`、`{P-VM-009}`（自動シャットダウンは使わない） |
| 課金 | 【課金停止】踏み台 VM の計算課金。OS ディスク（E4）・NAT・PE・DNS などの常設リソースは課金が続く |

### 踏み台での後片付け

1. 秘密の値をシェル変数に取得した場合は消去（`Remove-Variable pat -ErrorAction SilentlyContinue` など。[20_snowflake.md](20_snowflake.md) の B-20-06）
2. 踏み台のクリップボードを消去：`Set-Clipboard -Value $null`
3. Bastion のタブを閉じる（接続を切る）
4. ローカル PC のクリップボードも消去（Bastion のクリップボード共有で伝わり得るため）：macOS `pbcopy < /dev/null`、Windows `cmd /c "echo off | clip"`

### ポータルでの操作

1. Azure ポータル > 仮想マシン > `{P-VM-001}` > 「停止」
2. 状態が「停止済み (割り当て解除)」になったことを確認

### CLI で同じ操作をする場合（スクリプト）

```bash
./scripts/vm-stop.sh             # macOS・Linux
```

```powershell
./scripts/vm-stop.ps1            # Windows
```

| 順 | スクリプトの処理 | 学習者の入力 |
|---|---|---|
| 1 | ツールの確認、VM の RG・名前の解決、現在の電源状態を表示 | — |
| 2 | 確認 | 「踏み台 VM `vm-fdylab-jump-jpe` を割り当て解除するか」に `y` |
| 3 | `az vm deallocate`（完了まで待機） | — |
| 4 | 電源状態が `VM deallocated` であることを検査。違えば非 0 で終了 | — |

### 期待される結果と確認方法

```bash
az vm get-instance-view -g rg-fdylab-jpe -n vm-fdylab-jump-jpe \
  --query "instanceView.statuses[?starts_with(code, 'PowerState/')].code" -o tsv     # PowerState/deallocated
```

| 項目 | 期待 |
|---|---|
| スクリプト | 終了コード 0、「停止後の状態: VM deallocated」 |
| 電源状態 | `PowerState/deallocated`（AC-13、[T-13](70_test.md)） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| ポータルの状態が「停止済み」（割り当て解除なし） | OS からシャットダウンした | `vm-stop` を実行し直す（割り当て解除まで課金が続く） |
| スクリプトが「割り当て解除になっていない」で終了 | 処理の遅延 | 数分後に `vm-stop` を再実行 |
| 停止を忘れた | — | 翌朝でも気づいた時点で実行。1 晩（約 15 h）で約 150 円（[要件定義書 §8.5](../01_requirements.md)） |

---

## B-80-03 学習日のチェックリスト

| 項目 | 内容 |
|---|---|
| 目的 | 学習日の開始・作業中・終了時に確認することを漏れなく行う |
| 前提となる手順 | B-10-08 |
| 所要時間の目安 | 毎日 5 分 |
| 操作する場所 | ローカル PC、踏み台 VM（Bastion 経由）、Snowsight |
| 関連 | R-N03、R-N04、R-N06、R-N07、RK-06、`{P-SF-005}`、`{P-SF-031}`、`{P-APP-009}` |

### チェックリスト

| 時点 | # | 確認すること | 方法 |
|---|---|---|---|
| 開始 | 1 | Snowflake トライアルの期限（`{P-SF-005}`）と残高（`{P-SF-006}`）が学習日を含む | Snowsight（[B-20-01](20_snowflake.md)）。期限を過ぎる予定なら [90](90_teardown-troubleshooting.md) の全削除を先に計画 |
| 開始 | 2 | PAT の有効期限（発行から `{P-SF-031}` 日）が残っている | Snowsight で `SHOW USER PROGRAMMATIC ACCESS TOKENS FOR USER FDYLAB_AGENT_SVC;` の `expires_at`。切れていれば [B-20-06](20_snowflake.md) で再発行・再投入 |
| 開始 | 3 | 踏み台を起動して接続 | B-80-01 |
| 開始 | 4 | 踏み台の `az`・`azd` のサインインが有効 | `az account show`、`azd auth login --check-status`。切れていれば再サインイン |
| 作業中 | 5 | PAT をファイル・チャット・リポジトリに書かない。変数に取得したら使用後に消去 | [20_snowflake.md](20_snowflake.md) の B-20-06 の扱い |
| 作業中 | 6 | 予算アラートのメールが来ていない | メールを確認。来た場合は B-80-04 で原因を確認 |
| 作業中 | 7 | IC-・T- の結果をその日のうちに記録 | [裏取りログ](../99_verification-log.md) |
| 終了 | 8 | 踏み台のシェル変数・クリップボード、ローカル PC のクリップボードを消去 | B-80-02 の「踏み台での後片付け」 |
| 終了 | 9 | 踏み台を割り当て解除 | B-80-02（`vm-stop`） |
| 終了 | 10 | hosted agent・ウェアハウスは操作不要（自動停止） | 気になる場合は Foundry ポータルのセッション状態、Snowsight のウェアハウス状態（Suspended） |
| 終了 | 11 | コミットする変更に秘密情報がない | `git status`、`git diff`。最終日は [T-15](70_test.md) のスキャン |
| 2 日目 | 12 | コストの確認 | B-80-04（IC-10） |
| 最終日 | 13 | 全削除 | [90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) |

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| 開始時 | #1〜#4 がすべて満たされ、踏み台で作業を始められる |
| 終了時 | #8〜#11 を実施し、`vm-stop` が終了コード 0（`VM deallocated`） |
| 記録 | その日の IC-・T- の結果が裏取りログにある |

- CLI は各行の「方法」欄のとおり（専用のコマンドはない）

---

## B-80-04 コストの確認（IC-10）

| 項目 | 内容 |
|---|---|
| 目的 | 学習期間の実費を試算と比較し、Private DNS ゾーンの課金が日割りかを確認する |
| 前提となる手順 | B-10-06。学習 2 日目（`{P-OPS-010}`）以降。最終の比較は全削除の 1〜2 日後（課金データの反映待ち） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | Azure ポータル（ローカル PC）、Snowsight（自宅 PC） |
| 関連 | IC-10、Q-09、Q-18、AC-13、T-13、R-N04、R-N06、`{P-OPS-001}`〜`{P-OPS-010}`、`{P-COST-001}`、`{P-COST-002}`、`{P-COST-007}`、`{P-SF-006}`、`{P-SF-026}`〜`{P-SF-028}`、[要件定義書 §8](../01_requirements.md) |

### ポータルでの操作（Azure）

1. Azure ポータル > コスト管理 > コスト分析。スコープをリソースグループ `{P-GEN-006}` にする（全削除後はサブスクリプションにして、フィルター「リソース グループ名」＝`{P-GEN-006}`）
2. ビュー「日次コスト」、期間「今月」（または学習期間）、グループ化「メーター」
3. 表に切り替え、メーターごとの金額を下表の試算と比較
4. ビュー「リソース別のコスト」で、リソースごとの金額を確認
5. コスト管理 > 予算：`{P-COST-001}`、`{P-COST-002}` の現在の支出（通貨 `{P-COST-007}`）

### CLI で同じ操作をする場合（参考。ポータルを正とする）

```bash
SUB=$(az account show --query id -o tsv)
az rest --method post \
  --url "https://management.azure.com/subscriptions/${SUB}/resourceGroups/rg-fdylab-jpe/providers/Microsoft.CostManagement/query?api-version=2023-03-01" \
  --body '{"type":"ActualCost","timeframe":"MonthToDate","dataset":{"granularity":"Daily","aggregation":{"totalCost":{"name":"Cost","function":"Sum"}},"grouping":[{"type":"Dimension","name":"MeterSubCategory"}]}}' \
  --query "properties.rows" -o json

az consumption budget list --query "[?starts_with(name, 'budget-fdylab')].{name:name, amount:amount, spent:currentSpend.amount}" -o table
```

- Cost Management の query API の版・グループ化の次元名は【要確認：Q-57】（失敗する場合はポータルで確認）
- コスト データの反映は数時間〜1 日程度遅れる【推測：Q-57】。当日分は翌日に確認

### 比較の観点（3 日の学習の場合。1 日のみの場合は [要件定義書 §8.2](../01_requirements.md) の 1 日の列）

| 区分 | リソース | 試算（3 日、円） | 実費の確認方法 |
|---|---|---|---|
| 常設 | NAT Gateway＋PIP＋データ | 約 580 | メーター NAT Gateway・Public IP |
| 常設 | PE × 2 | 約 230 | メーター Private Link |
| 常設 | Private DNS ゾーン × 4 | 約 318（月額満額で計上） | メーター Private Zone（IC-10 で判定） |
| 常設 | 踏み台ディスク（E4） | 約 38 | メーター E4 LRS Disk |
| 常設 | Key Vault、Log Analytics・App Insights | 約 5、0 | メーター Operations、Data Ingestion |
| 作業時間連動 | 踏み台 VM（B2s） | 約 164 | メーター B2s。作業外の時間帯に課金がないこと（AC-13） |
| 作業時間連動 | hosted agent | 約 323 | メーター Foundry Agents の vCPU・Memory |
| 作業時間連動 | gpt-5.4-mini | 約 251 | メーター gpt-5.4-mini の入力・出力トークン |
| 合計 | Azure | 約 1,907（`{P-OPS-009}`） | 合計 |

- 試算の前提：学習日数 `{P-OPS-001}`（1 日のみは `{P-OPS-002}`）、作業時間 `{P-OPS-003}`、起動停止の余裕 `{P-OPS-004}`、モデル呼び出し `{P-OPS-006}`・`{P-OPS-007}`。実際の日数・時間が違う場合は [要件定義書 §8.2](../01_requirements.md) の N 日の概算式で補正して比較
- 試算から大きく外れた行（2 倍超など）は原因（停止忘れ、セッションの長時間化、呼び出し回数）を記録

### Snowflake の消費（Snowsight）

```sql
-- Resource Monitor の使用量（{P-SF-026}〜{P-SF-028}）
SHOW RESOURCE MONITORS LIKE 'FDYLAB_RM';
-- ウェアハウスのクレジット消費（ACCOUNT_USAGE は反映に遅延がある）
SELECT TO_DATE(start_time) AS day, SUM(credits_used) AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE warehouse_name = 'FDYLAB_WH' AND start_time >= DATEADD(day, -7, CURRENT_TIMESTAMP())
GROUP BY 1 ORDER BY 1;
```

- トライアル中は無償残高（`{P-SF-006}`）から消費。残高の表示は [B-20-01](20_snowflake.md) の画面
- 参考：トライアル終了後の換算は Enterprise 4.30 USD／クレジット × `{P-OPS-005}` 円（試算 3 日で約 1,000 円。`{P-OPS-008}`）

### 関門（IC-10）

| 項目 | 内容 |
|---|---|
| 確認内容 | Private DNS ゾーン（`{P-DNS-001}`〜`{P-DNS-004}`）の課金が日割りか、月額満額か |
| 解消する Q- | Q-09 |
| 合否の判定 | グループ化「メーター」の Private Zone の日次コストを見る。日ごとに約 79.5475 ÷ 月の日数 × 4 ゾーン（約 10 円／日）が計上 → 日割り。作成日にまとまった額（約 318 円）が計上 → 月額満額 |
| 不成立時の分岐 | どちらの場合も運用は変えない（影響は最大約 300 円） |
| 記録 | [裏取りログ](../99_verification-log.md) の V-13 に判定と日次の金額を追記し、Q-09 を解消。実費と試算の差は Q-18 の実績として記録（T-13） |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| コスト分析が 0 円・空 | 反映待ち、スコープの誤り | 翌日に再確認。スコープを RG またはサブスクリプションに |
| 全削除後に RG を選べない | RG が削除済み | スコープをサブスクリプションにし、リソース グループ名でフィルター |
| 予算メールが届かない | 通知先の誤り、閾値に未到達 | B-10-07 で予算の通知先を確認（ポータルの予算の編集画面） |
| VM のメーターが作業外の時間帯にも出る | 割り当て解除の忘れ | B-80-02 を徹底 |

---

## 4. 拡張との関係

- 拡張（EXT-）の運用は扱わない。拡張時の追加費用は [要件定義書 §8.4](../01_requirements.md)、構成は [設計書 §14](../02_design.md)

## セルフチェック（完了条件チェックリストのうち本書の分）

| # | 完了条件 | 結果 |
|---|---|---|
| 1 | 全手順に手順 ID・目的・前提・目安・操作する場所・確認方法がある | 済：B-80-01〜B-80-04 |
| 2 | スクリプトの引数・確認プロンプト・処理順が実物と一致 | 済：`vm-start.*`、`vm-stop.*`、`lib/common.*` と照合 |
| 3 | IC-10 が関門として組み込まれ、分岐と記録先がある | 済：B-80-04 |
| 4 | 学習日のチェックリスト、コストの確認手順（実費と試算の比較、Snowflake の消費） | 済：B-80-03、B-80-04 |
| 5 | 【課金開始】【課金停止】の表記 | 済：B-80-01、B-80-02 |
| 6 | 秘密情報の実値なし | 済 |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
