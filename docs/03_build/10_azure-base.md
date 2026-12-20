# 構築手順書 10：Azure 基盤（事前準備と一括作成）

## 1. 文書情報

| 項目 | 内容 |
|---|---|
| 対象 | 事前準備（ツール、サインイン、リソースプロバイダー、公式の再確認、クォータ、パラメータ）と、`deploy` による Azure リソースの一括作成（RG、VNet・3 サブネット・NSG、NAT Gateway・PIP、Private DNS ゾーン 4 個、Log Analytics・Application Insights、Foundry 一式、Key Vault＋PE、Bastion Developer、踏み台 VM、予算アラート、学習者の RBAC）、作成結果の確認、踏み台への初回接続と作業環境の準備 |
| 手順 ID | B-10-01〜B-10-08 |
| 関門 | IC-01（B-10-03）、IC-02・IC-08（B-10-06）。IC-09 の事前確認（B-10-04） |
| 参照元 | [要件定義書](../01_requirements.md)（R-N01〜R-N04、R-N06、R-N07、R-N12、R-N13、§9.3 IC-、AC-09）、[設計書](../02_design.md) §3.1、§4、§5.1〜§5.2、§5.5、§11.1、§12.1〜§12.2、[ADR-007](../adr/ADR-007-bastion-developer-windows-jumpbox.md)、[ADR-008](../adr/ADR-008-iac-bicep-cli.md)、[ADR-013](../adr/ADR-013-single-vnet-address-plan.md)、[ADR-014](../adr/ADR-014-iac-base-template-11.md) |
| 参照先 | [20_snowflake.md](20_snowflake.md)（B-20-05、B-20-06）、[30_foundry.md](30_foundry.md)（B-30-01〜B-30-05）、[50_workflow.md](50_workflow.md)（B-50-01 以降）、[70_test.md](70_test.md)（T-09、T-12）、[80_start-stop.md](80_start-stop.md)、[90_teardown-troubleshooting.md](90_teardown-troubleshooting.md) |
| 使うファイル | [scripts/deploy.ps1](../../scripts/deploy.ps1)（Bash 版 [scripts/deploy.sh](../../scripts/deploy.sh)）、[scripts/lib/](../../scripts/lib/)、[infra/bicep/main.bicep](../../infra/bicep/main.bicep)、[infra/bicep/params/main.bicepparam](../../infra/bicep/params/main.bicepparam)、[infra/bicep/NOTICE.md](../../infra/bicep/NOTICE.md) |
| 値の正本 | [パラメータシート](../04_parameters/parameter-sheet.md)（`{P-GEN-NNN}`、`{P-NET-NNN}`、`{P-DNS-NNN}`、`{P-MON-NNN}`、`{P-KV-NNN}`、`{P-VM-NNN}`、`{P-RBAC-NNN}`、`{P-COST-NNN}`、`{P-TOOL-NNN}`、`{P-OUT-NNN}`） |
| 画面表記の確認日 | 2026-12-20。Azure ポータルの画面・メニュー名は変わりやすい。画面が本書と違う場合は CLI（本書の「CLI」欄）を正とする |

## 2. 前提と凡例

| 項目 | 前提 |
|---|---|
| 作成手段 | Basic 構成＋VNet 注入の Foundry はポータルの作成フローで作れない（BYO リソースを要求）ため、全リソースを `main.bicep`（`targetScope='subscription'`）で作成。ポータルは **確認手段** としてのみ使う |
| 操作する場所 | B-10-01〜B-10-07 はローカル PC（管理プレーン＝ARM のみ）。B-10-08 は踏み台 VM（Bastion 経由）。Foundry・Key Vault のデータプレーンはローカル PC から操作しない（R-N13） |
| コマンドの表記 | ローカル PC が macOS・Linux の場合は Bash、Windows の場合は PowerShell 7.4 以上（`{P-TOOL-006}`）。`az` のコマンドは両方で同じ（行継続は Bash が `\`、PowerShell が `` ` ``）。スクリプトは `.sh`／`.ps1` の同名のものを使う |
| スクリプト共通の引数 | `-ParamFile`（既定 `{P-GEN-008}`）、`-Yes`（確認プロンプトの省略。既定は省略しない `{P-GEN-009}`）。Bash 版は `--param-file`、`--yes`。リポジトリ直下以外から実行してもリポジトリの位置は自動で解決 |
| 変数 | 以下のコマンドは `RG=rg-fdylab-jpe`（`{P-GEN-006}`）を前提。PowerShell は `$RG = 'rg-fdylab-jpe'` |
| 秘密情報 | VM の管理者パスワード（`{P-VM-008}`）と予算の通知先メール（`{P-COST-006}`）は `deploy` の実行時に対話入力し、ファイル・リポジトリ・コマンド履歴に残さない。パスワードは学習者のパスワードマネージャーに保存（[設計書 §5.5](../02_design.md)） |
| 記録 | IC- の結果は [裏取りログ](../99_verification-log.md) に追記（確認日、合否、対応する Q- の結論）。サブスクリプション ID・IP・アカウント名などの実値は書かない |

## 3. 手順一覧

| 手順 ID | 手順 | 操作する場所 | 前提 | 目安 | 関門 | 課金 |
|---|---|---|---|---|---|---|
| B-10-01 | ツールの導入 | ローカル PC | なし | 30 分 | — | — |
| B-10-02 | サインイン、ロール、リソースプロバイダーの確認 | ローカル PC | B-10-01 | 10 分 | — | — |
| B-10-03 | 構築前の公式文書の再確認 | ローカル PC（ブラウザー） | なし | 15 分 | IC-01 | — |
| B-10-04 | クォータ・イメージの事前確認 | ローカル PC | B-10-02 | 10 分 | IC-09・IC-08 の事前確認 | — |
| B-10-05 | パラメータの準備（接尾辞・予備アドレス） | ローカル PC | B-10-02 | 5 分 | — | — |
| B-10-06 | 一括作成（`deploy`） | ローカル PC | B-10-03〜B-10-05 | 60 分以内（目標 `{P-OPS-011}`。【推測：Q-01】） | IC-02、IC-08 | 【課金開始】Azure の常設リソースと踏み台 VM |
| B-10-07 | 作成結果の確認（ネットワーク・管理系） | ローカル PC（az）、Azure ポータル | B-10-06 | 15 分 | — | — |
| B-10-08 | 踏み台への初回接続と作業環境の準備 | Azure ポータル（ローカル PC）、踏み台 VM（Bastion 経由） | B-10-07 | 45 分 | — | — |

---

## B-10-01 ツールの導入

| 項目 | 内容 |
|---|---|
| 目的 | ローカル PC で一括作成・全削除・踏み台の起動停止を実行できる状態にする |
| 前提となる手順 | なし |
| 所要時間の目安 | 30 分 |
| 操作する場所 | ローカル PC |
| 関連 | D-08、`{P-TOOL-001}`〜`{P-TOOL-006}` |

### 必要なツール

| ツール | 版 | ローカル PC での用途 | ParamID |
|---|---|---|---|
| Azure CLI | 2.76 以上 | ARM の操作全般（スクリプトが使用） | `{P-TOOL-001}` |
| Bicep CLI | 最新（`az bicep install`／`az bicep upgrade`） | `main.bicep` のビルド、`bicepparam` の変換 | `{P-TOOL-002}` |
| PowerShell | 7.4 以上 | Windows で `.ps1` を実行（macOS・Linux で Bash 版を使う場合は不要） | `{P-TOOL-006}` |
| jq | 最新 | Bash 版スクリプトの JSON 処理（`.ps1` では不要） | — |
| Git | 最新 | リポジトリの取得 | — |
| azd（Azure Developer CLI）＋拡張 | azd 1.37.0 以上、拡張は `{P-TOOL-004}`、`{P-TOOL-005}` | ローカル PC では使わない（エージェントのデプロイは踏み台から。B-10-08 で踏み台に導入）。ローカル PC への導入は任意 | `{P-TOOL-003}` |

### CLI での導入

macOS（Homebrew）：

```bash
brew update && brew install azure-cli jq git
az bicep install          # 既に導入済みなら az bicep upgrade
```

Windows（winget が使える場合。PowerShell）：

```powershell
winget install --exact --id Microsoft.AzureCLI
winget install --exact --id Microsoft.PowerShell
winget install --exact --id Git.Git
az bicep install
```

- Linux は Azure CLI の公式手順（https://learn.microsoft.com/cli/azure/install-azure-cli ）に従い、`jq`・`git` はディストリビューションのパッケージで導入
- Windows では `.ps1` を使うため jq は不要（Bash 版を使う場合のみ導入）

### 期待される結果と確認方法

```bash
az version --query '"azure-cli"' -o tsv     # 2.76 以上
az bicep version
jq --version                                # Bash 版を使う場合
git --version
pwsh -v                                     # Windows で .ps1 を使う場合。7.4 以上
```

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `az` が見つからない | 導入後にターミナルを開き直していない | ターミナルを閉じて開き直す |
| `az bicep version` が失敗 | Bicep CLI が未導入 | `az bicep install` |
| `.ps1` が「スクリプトの実行が無効」で止まる | 実行ポリシー | 当該ウィンドウだけ `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `.ps1` が構文エラー | Windows PowerShell 5.1 で実行した | `pwsh`（PowerShell 7.4 以上）で実行 |

---

## B-10-02 サインイン、ロール、リソースプロバイダーの確認

| 項目 | 内容 |
|---|---|
| 目的 | 正しいサブスクリプションに Owner でサインインし、必要なリソースプロバイダーを登録する |
| 前提となる手順 | B-10-01 |
| 所要時間の目安 | 10 分（未登録のプロバイダーがある場合は登録待ちで数分追加） |
| 操作する場所 | ローカル PC |
| 関連 | D-01、R-N12、`{P-GEN-005}`、`{P-GEN-010}`、`{P-RBAC-004}`、[設計書 §5.2](../02_design.md) |

### ポータルでの操作（確認）

1. Azure ポータル > サブスクリプション > `<subscription-name>` > アクセス制御 (IAM) > ロールの割り当て：自分が「所有者（Owner）」
2. 同じサブスクリプション > 設定 > リソース プロバイダー：`{P-GEN-010}` の各名前空間が「Registered」

### CLI で同じ操作をする場合

```bash
az login
az account set --subscription "<subscription-id>"      # {P-GEN-005}
az account show --query "{name:name, id:id, user:user.name}" -o table

# 自分のロール（Owner が含まれること）
az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --scope "/subscriptions/$(az account show --query id -o tsv)" --query "[].roleDefinitionName" -o tsv

# リソースプロバイダー（{P-GEN-010}）
for ns in Microsoft.CognitiveServices Microsoft.KeyVault Microsoft.Network Microsoft.App \
  Microsoft.ContainerService Microsoft.MachineLearningServices Microsoft.Compute \
  Microsoft.OperationalInsights Microsoft.Insights Microsoft.Consumption; do
  printf '%s %s\n' "$ns" "$(az provider show -n "$ns" --query registrationState -o tsv)"
done
```

- 未登録のものは `az provider register -n <namespace> --wait` で登録。`deploy`（B-10-06）も実行のたびに未登録分だけ登録するため（冪等）、ここでは状態の確認だけでもよい
- PowerShell の場合はループを `foreach ($ns in @('Microsoft.CognitiveServices', ...)) { "$ns $(az provider show -n $ns --query registrationState -o tsv)" }` に置き換え

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| サブスクリプション | 学習用の個人サブスクリプション（`{P-GEN-005}`） |
| ロール | Owner（`{P-RBAC-004}`。パージ・委任サブネット・予算・ロール割り当ての作成に必要） |
| プロバイダー | `{P-GEN-010}` がすべて Registered |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| 別のサブスクリプションが既定になっている | 複数のサブスクリプションに権限がある | `az account set --subscription "<subscription-id>"`。`deploy` も実行前にサブスクリプション名を表示して確認を求める |
| ロールが Contributor のみ | Owner でない | ロール割り当て（学習者 RBAC）の作成に `Microsoft.Authorization/roleAssignments/write` が必要。所有者に Owner の付与を依頼 |
| 登録が `Registering` のまま | 登録処理中 | 数分待って再確認 |

---

## B-10-03 構築前の公式文書の再確認（IC-01）

| 項目 | 内容 |
|---|---|
| 目的 | Basic 構成＋BYO VNet 注入で hosted agent が動く旨の公式の明記を、構築前に再確認する |
| 前提となる手順 | なし（B-10-01 と並行可） |
| 所要時間の目安 | 15 分 |
| 操作する場所 | ローカル PC（ブラウザー） |
| 関連 | IC-01、Q-02、D-02、D-03、D-14、V-01、V-02、V-14 |

### 操作

| # | 確認する文書 | 確認内容 |
|---|---|---|
| 1 | テンプレート 11 の README（https://github.com/microsoft-foundry/foundry-samples/tree/main/infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet ） | Basic 構成＋VNet 注入の構成、hosted agent への言及、取り込み時点のコミット（[NOTICE.md](../../infra/bicep/NOTICE.md)）以降の変更の有無 |
| 2 | 仮想ネットワークの構成手順（https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks ） | hosted agent がネットワーク注入（Basic 構成を含む）でサポートされるか、サブネットの要件の変更 |
| 3 | hosted agent の概要（https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents ） | Japan East の提供、プライベートネットワークの対応、制限事項 |
| 4 | ネットワークの選択肢（https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options ） | Basic＋BYO VNet 注入の位置づけ |

- CLI の操作はなし（GitHub のコミット履歴は `git log` ではなくブラウザーで確認）

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| 結論 | 表の 1〜4 の確認結果（記載あり／なし／非対応）と URL・確認日が裏取りログに記録されている |
| 構築への影響 | 取り込み後のテンプレート 11 の変更点の有無が判明している |

### 関門（IC-01）

| 項目 | 内容 |
|---|---|
| 確認内容 | Basic 構成＋BYO VNet 注入＋hosted agent の組み合わせが公式に明記されているか |
| 解消する Q- | Q-02（公式の明記の有無。実機での成否は IC-06） |
| 合否の判定 | 合格：表の 1〜4 のいずれかに、Basic 構成（Microsoft 管理ストレージ）のネットワーク注入で hosted agent が使える旨の記載がある。不合格：記載がない、または非対応の記載がある |
| 不成立時の分岐 | 記載がない → そのまま構築を進め、IC-06（[B-50-03](50_workflow.md)）で実機確認。非対応と明記 → 構築を止め、Standard 構成（[設計書 §14 EXT-01](../02_design.md)）を検討 |
| 記録 | [裏取りログ](../99_verification-log.md) の V-01・V-14 に確認日・URL・結論を追記し、Q-02 の状態を更新 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| テンプレート 11 にコミット `17cd7b5` 以降の変更がある | 公式の更新 | 変更点（API 版、必須パラメータ、サブネット要件）を確認し、取り込みが必要なら構築前に `infra/bicep/` と [NOTICE.md](../../infra/bicep/NOTICE.md) を更新 |

---

## B-10-04 クォータ・イメージの事前確認

| 項目 | 内容 |
|---|---|
| 目的 | モデル（`{P-AIF-016}`）の容量と、踏み台 VM のサイズ・イメージがサブスクリプションで使えることを、作成前に確認する |
| 前提となる手順 | B-10-02 |
| 所要時間の目安 | 10 分 |
| 操作する場所 | ローカル PC |
| 関連 | IC-09・IC-08 の事前確認、Q-14、Q-10、`{P-AIF-016}`〜`{P-AIF-021}`、`{P-VM-003}`、`{P-VM-004}`、[ADR-017](../adr/ADR-017-model-selection.md) |

### ポータルでの操作（確認）

1. Foundry ポータル（https://ai.azure.com ）> 管理センター > クォータ（Quota）：リージョン Japan East、デプロイ種別 Global Standard の `{P-AIF-016}` の残り容量。ローカル PC からはパブリックの管理画面として閲覧可（リソースのデータプレーンには触れない）。画面の名称・位置は【要確認：Q-59】のため CLI を正とする
2. Azure ポータル > サブスクリプション > `<subscription-name>` > 設定 > 使用量 + クォータ：Japan East の「Standard BS Family vCPUs」の残り

### CLI で同じ操作をする場合

```bash
# モデル：Japan East の gpt-5.4-mini の一覧（版 {P-AIF-018}、SKU {P-AIF-019} があること）
az cognitiveservices model list -l japaneast \
  --query "[?model.name=='gpt-5.4-mini'].{version:model.version, skus:join(',', model.skus[].name)}" -o table

# クォータ：Global Standard の使用量と上限（上限 − 使用量 ≥ {P-AIF-020}）
az cognitiveservices usage list -l japaneast \
  --query "[?contains(name.value, 'gpt-5.4-mini')].{name:name.value, current:currentValue, limit:limit}" -o table

# 踏み台：イメージ（{P-VM-004} の SKU があること）
az vm image list-skus -l japaneast -p MicrosoftWindowsServer -f WindowsServer \
  --query "[?contains(name, 'smalldisk')].name" -o tsv

# 踏み台：B シリーズの vCPU クォータ（B2s は 2 vCPU）
az vm list-usage -l japaneast --query "[?name.value=='standardBSFamily'].{current:currentValue, limit:limit}" -o table
```

### 期待される結果と確認方法

| 項目 | 期待 | ParamID |
|---|---|---|
| モデル | `gpt-5.4-mini`、版 `2026-03-17`、SKU に `GlobalStandard` | `{P-AIF-016}`、`{P-AIF-018}`、`{P-AIF-019}` |
| クォータ | `OpenAI.GlobalStandard.gpt-5.4-mini` の上限 − 使用量 ≥ 30（千 TPM） | `{P-AIF-020}` |
| イメージ | 一覧に `2022-datacenter-smalldisk-g2` がある | `{P-VM-004}` |
| vCPU | 上限 − 使用量 ≥ 2 | `{P-VM-003}` |

- 結果は IC-09（[B-30-04](30_foundry.md)）・IC-08（B-10-06）の判定材料として控える

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| クォータの行がない、上限が 0 | 新規サブスクリプションで未割り当て | `{P-AIF-020}` を 10 に下げる、または代替モデル `{P-AIF-021}` を `main.bicepparam` の `modelName`・`modelVersion` に設定（IC-09 の分岐。[ADR-017](../adr/ADR-017-model-selection.md)）。クォータ増加の申請も可 |
| `az cognitiveservices model list` が失敗 | Azure CLI が古い | `az upgrade`。またはポータルで確認 |
| smalldisk の SKU がない | イメージの提供変更 | `--query "[].name"` で全 SKU を確認し、Desktop Experience の smalldisk SKU（例：`2025-datacenter-azure-edition-smalldisk`）を `vmImageSku` に設定。Core（GUI なし）はブラウザーが使えないため不可。Azure Edition の SKU は Trusted Launch・Gen2 前提の場合があり、現在の VM 定義（セキュリティの種類の指定なし）でそのまま作成できるかは【要確認：Q-10】 |

---

## B-10-05 パラメータの準備（接尾辞・予備アドレス）

| 項目 | 内容 |
|---|---|
| 目的 | 構築ごとの値（接尾辞 `<sfx>`）を決め、パラメータファイルの既定値を確認する |
| 前提となる手順 | B-10-02 |
| 所要時間の目安 | 5 分 |
| 操作する場所 | ローカル PC |
| 関連 | R-N03、`{P-GEN-001}`〜`{P-GEN-004}`、`{P-GEN-008}`、`{P-NET-002}`〜`{P-NET-014}`、[設計書 §12.6](../02_design.md) |

### 操作

1. 接尾辞 `{P-GEN-004}` を決める：英小文字・数字 1〜10 文字（Key Vault 名 `kv-fdylab-jpe-<sfx>` が 24 文字以内になる上限）。前回の構築と別の値にする（パージ漏れ時の衝突回避）
2. 決めた値が削除済み（未パージ）の名前と重ならないことを確認（下の CLI）
3. 環境変数 `FDYLAB_SUFFIX` に設定（`main.bicepparam` が `readEnvironmentVariable('FDYLAB_SUFFIX', '')` で読む。ファイルには書かない）

```bash
export FDYLAB_SUFFIX='<sfx>'                       # Bash
```

```powershell
$env:FDYLAB_SUFFIX = '<sfx>'                       # PowerShell
```

4. `{P-GEN-008}`（`infra/bicep/params/main.bicepparam`）の既定値を確認：アドレス（`{P-NET-002}`、`{P-NET-005}`、`{P-NET-009}`、`{P-NET-013}`）、モデル（`{P-AIF-016}`〜`{P-AIF-020}`）、VM（`{P-VM-003}`、`{P-VM-004}`、`{P-VM-007}`）、ログ（`{P-MON-003}`、`{P-MON-004}`）、Key Vault の保持日数（`{P-KV-006}`）、予算（`{P-COST-001}`、`{P-COST-002}`）
5. 予備アドレス：IC-02 で「172 or 192」系のアドレスエラーが出た場合のみ、ファイル内の 4 行（`vnetAddressPrefix`、`agentSubnetPrefix`、`peSubnetPrefix`、`jumpboxSubnetPrefix`）を行末コメントの予備値（`{P-NET-003}`、`{P-NET-006}`、`{P-NET-010}`、`{P-NET-014}`）に差し替える。4 行は必ずそろえて変える

### CLI での確認

```bash
# 削除済み（未パージ）の Foundry アカウント・Key Vault に同じ接尾辞がないこと
az cognitiveservices account list-deleted --query "[].name" -o tsv | grep -- "-${FDYLAB_SUFFIX}$" || echo "衝突なし"
az keyvault list-deleted --resource-type vault --query "[].name" -o tsv | grep -- "-${FDYLAB_SUFFIX}$" || echo "衝突なし"
```

- 接尾辞がパラメータに反映されたことは、B-10-06 の `deploy` が what-if の前に表示する「接尾辞: ...」で確認

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| `FDYLAB_SUFFIX` | 英小文字・数字 1〜10 文字。`deploy` は `^[a-z0-9]{1,10}$` を満たさないと停止 |
| 削除済みの名前 | 同じ接尾辞の削除済みリソースがない |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `deploy` が「環境変数 FDYLAB_SUFFIX に英小文字・数字 1〜10 文字を設定する」で停止 | 未設定、別のターミナルで設定した、大文字・記号を含む | 同じターミナルで設定し直す |
| 新しいターミナルで値が消えた | 環境変数はシェルごと | 作業のたびに設定（`vm-start`・`vm-stop`・`destroy` は接尾辞を使わないため未設定でもよい） |

---

## B-10-06 一括作成（`deploy`）

| 項目 | 内容 |
|---|---|
| 目的 | `main.bicep` で Azure の全リソースを一括作成し、所要時間を記録する（AC-09） |
| 前提となる手順 | B-10-03、B-10-04、B-10-05 |
| 所要時間の目安 | 60 分以内（目標 `{P-OPS-011}`。Foundry アカウントのプラットフォーム側の作成待ちを含む【推測：Q-01】） |
| 操作する場所 | ローカル PC |
| 関連 | IC-02、IC-08、AC-09、T-09、R-N03、D-08、D-14、`{P-GEN-007}`、`{P-VM-008}`、`{P-COST-006}`、`{P-RBAC-001}`、[設計書 §12.2](../02_design.md) 手順 1〜6 |
| 課金 | 【課金開始】NAT Gateway・PIP、PE × 2、Private DNS ゾーン × 4、Key Vault、Log Analytics、踏み台 VM（作成直後は起動状態）とディスク。料金は [要件定義書 §8.2](../01_requirements.md) |

### ポータルでの操作

- ポータルでは作成しない（Basic 構成＋VNet 注入はポータルの作成フローで作れない）。進行状況の確認のみ：Azure ポータル > サブスクリプション > `<subscription-name>` > 設定 > デプロイ > `{P-GEN-007}`

### CLI での操作（スクリプト）

```bash
# macOS・Linux（リポジトリ直下）
export FDYLAB_SUFFIX='<sfx>'
./scripts/deploy.sh                       # 既定のパラメータファイル {P-GEN-008}
```

```powershell
# Windows（PowerShell 7.4 以上、リポジトリ直下）
$env:FDYLAB_SUFFIX = '<sfx>'
./scripts/deploy.ps1
```

スクリプトの処理と入力（[scripts/deploy.sh](../../scripts/deploy.sh)、[scripts/deploy.ps1](../../scripts/deploy.ps1)）：

| 順 | 処理 | 学習者の入力 |
|---|---|---|
| 1 | ツールの確認（`az`、Bicep CLI。Bash 版は `jq` も） | — |
| 2 | サブスクリプション名と ID を表示 | 「このサブスクリプションで続行するか」に `y` |
| 3 | リソースプロバイダーの登録確認（未登録分だけ登録して待機。`{P-GEN-010}`） | — |
| 4 | `bicepparam` を JSON に変換（`az bicep build-params`）し、接尾辞の形式を検査 | — |
| 5 | 踏み台 VM の管理者パスワードを 2 回入力（画面に表示しない）。12〜123 文字、小文字・大文字・数字・記号のうち 3 種、ユーザー名 `{P-VM-007}` を含まない | パスワード（`{P-VM-008}`。パスワードマネージャーで生成・保存） |
| 6 | 予算の通知先メールを入力 | メールアドレス（`{P-COST-006}`） |
| 7 | 学習者の objectId を `az ad signed-in-user show` で取得（`{P-RBAC-001}`） | — |
| 8 | 秘密の値を現ユーザーだけが読める一時 JSON（macOS・Linux は権限 600、Windows は継承を切った現ユーザーのみの ACL）に書き、`az deployment sub what-if` を実行 | 変更内容（Create の一覧）を確認 |
| 9 | 確認 | 「上記の変更でデプロイするか」に `y`（`N` で中止、非 0 で終了） |
| 10 | `az deployment sub create -n {P-GEN-007}`（完了まで待機）。終了後に一時 JSON を削除 | — |
| 11 | 出力（`natPublicIp`、`resourceGroupName`、`aiAccountName`、`projectName`、`projectEndpoint`、`keyVaultName`、`keyVaultUri`、`vmName`）と所要時間を表示し、`.local/logs/deploy-<YYYYMMDD-HHMMSS>.log` に記録 | — |

- 記録ファイル `.local/logs/` は `.gitignore` の対象（NAT の PIP などの識別子を含むため、文書・チャットに貼らない）
- スクリプトを使わずに実行する場合も、パスワードをコマンドライン引数・パラメータファイルに書かない。スクリプトは `bicepparam` を JSON に変換したものと、秘密の一時 JSON の 2 つを `--parameters @<file>` で渡している

### 期待される結果と確認方法

```bash
az deployment sub show -n deploy-fdylab-jpe \
  --query "{state:properties.provisioningState, duration:properties.duration, ts:properties.timestamp}" -o table
```

| 項目 | 期待 |
|---|---|
| スクリプト | 終了コード 0、「完了。デプロイ所要 N 分 M 秒」と記録ファイルのパス |
| デプロイ | `provisioningState` が `Succeeded` |
| 記録 | `.local/logs/deploy-*.log` に `elapsed_sec`（デプロイ本体）と `script_elapsed_sec`（入力待ちを含む全体）がある（AC-09、[T-09](70_test.md)） |

### 関門（IC-02）

| 項目 | 内容 |
|---|---|
| 確認内容 | テンプレート 11 改変版（NAT 付き、ACR なし、API `2026-03-15-preview` のアカウント）の作成成功と所要時間、アドレスエラーの有無、委任サブネット＋NAT でのプロビジョニング |
| 解消する Q- | Q-01（成否・所要時間）、Q-12（「172 or 192」エラー、snet-agent の NSG なしでの成否、Bastion Developer の RDP に明示規則が不要か。最後の点は B-10-08 で確定）、Q-13（`defaultOutboundAccess=false`＋NAT での成否）。あわせて Q-42（API 版の互換）、Q-29・Q-43 は B-10-07 で記録 |
| 合否の判定 | 合格：`Succeeded`、所要時間 60 分以内（超えても成功なら合格とし、時間を記録）。不合格：アドレス・サブネット・API 版のエラーで失敗 |
| 不成立時の分岐 | アドレス範囲のエラー（「172 or 192」系、予約範囲との重複）→ 全削除（[B-90-02](90_teardown-troubleshooting.md)）→ B-10-05 の予備アドレス（172.16.x）に差し替え、接尾辞を変えて再実行。一時的なエラー・タイムアウト → 同じ値で `deploy` を再実行（冪等）。API 版のエラー（Q-42）→ エラー内容を記録し、`modules/foundry.bicep` のアカウントの API 版を見直す |
| 記録 | [裏取りログ](../99_verification-log.md) の V-02・V-03・V-25 に確認日・合否・所要時間（`elapsed_sec`）・エラー内容を追記し、Q-01・Q-12・Q-13・Q-42 の状態を更新 |

### 関門（IC-08）

| 項目 | 内容 |
|---|---|
| 確認内容 | Windows smalldisk イメージ（`{P-VM-004}`）で、OS ディスク 32 GiB（E4、`{P-VM-005}`）の踏み台 VM が作成できる |
| 解消する Q- | Q-10 |
| 合否の判定 | 合格：VM の作成が成功し、ディスクが 32 GiB。不合格：イメージ不在・ディスクサイズのエラー |
| 不成立時の分岐 | 別の Desktop Experience の smalldisk SKU（B-10-04 で確認）を `vmImageSku` に設定して `deploy` を再実行。smalldisk が使えない場合は通常イメージ（OS ディスク 127 GiB 以上）となり、`modules/jumpbox.bicep` の `vmOsDiskSizeGb` の変更（パラメータ化されていない）と、ディスク単価（E10 相当）の確認が必要 |
| 記録 | [裏取りログ](../99_verification-log.md) の V-09 に追記し、Q-10 の状態を更新 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| what-if・作成が `InvalidTemplate`、パスワードの最小長エラー | `main.bicepparam` だけで直接デプロイした（秘密の値が空） | `deploy` スクリプトから実行 |
| `SubnetDelegation`・`DelegatedSubnetInUse` | 前回の委任サブネットの SAL が未解放 | 全削除を完了させる（[B-90-02](90_teardown-troubleshooting.md)）。時間をおいて再実行 |
| `FlagMustBeSetForRestore`、名前の重複 | 同名の Foundry アカウント・Key Vault がソフトデリート状態 | 接尾辞を変える（B-10-05）か、パージしてから再実行 |
| モデルデプロイで `InsufficientQuota` | クォータ不足（IC-09） | `modelCapacity` を下げる、または代替モデル（[B-30-04](30_foundry.md)） |
| ロール割り当てで `PrincipalNotFound` | Entra ID への反映遅延 | 数分待って `deploy` を再実行（冪等） |
| 予算の作成・更新エラー | 通知先の形式。または初回と別の月に `deploy` を再実行し、開始日（既定は実行月の 1 日 `{P-COST-004}`）が変わった【推測：Q-50】 | メールの形式を確認。月をまたいだ再実行で開始日の変更が拒否された場合は、既存の予算 `{P-COST-001}`・`{P-COST-002}` を削除（`az consumption budget delete --budget-name <budget-name>`）してから再実行 |
| Foundry アカウントの作成で `a365LoggingEnabled` が拒否される（不明なプロパティ等） | API `2026-03-15-preview` の提供状況・プロパティの変更【要確認：Q-51】 | `modules/foundry.bicep` から `a365LoggingEnabled` を外して再実行し、結果を記録（Agent 365 テレメトリの無効化は未達として裏取りログに記載） |
| 途中で失敗し出力が表示されない | デプロイの失敗 | `az deployment sub show -n deploy-fdylab-jpe` と、サブスクリプション > デプロイの各操作のエラーを確認。修正後に再実行 |

---

## B-10-07 作成結果の確認（ネットワーク・管理系）

| 項目 | 内容 |
|---|---|
| 目的 | ネットワーク・名前解決・監視・Key Vault・踏み台・RBAC・予算が設計どおりに作成されたことを確認し、NAT の PIP を確定する |
| 前提となる手順 | B-10-06 |
| 所要時間の目安 | 15 分 |
| 操作する場所 | ローカル PC（az）、Azure ポータル |
| 関連 | R-N01、R-N02、R-N06、R-N12、`{P-NET-001}`〜`{P-NET-029}`、`{P-DNS-001}`〜`{P-DNS-006}`、`{P-KV-001}`〜`{P-KV-007}`、`{P-VM-001}`〜`{P-VM-011}`、`{P-RBAC-002}`、`{P-RBAC-003}`、`{P-COST-001}`〜`{P-COST-005}`、`{P-OUT-001}`〜`{P-OUT-010}`。Foundry 部分は [30_foundry.md](30_foundry.md) |

### ポータルでの操作

1. Azure ポータル > リソースグループ > `{P-GEN-006}` > 概要：§3.1（設計書）のリソースが並ぶ
2. `{P-NET-001}` > 設定 > サブネット：3 サブネットのアドレス、`snet-agent` の委任 `{P-NET-007}`、NAT Gateway の関連付け（`snet-agent`・`snet-jumpbox`）、NSG（`snet-pe`・`snet-jumpbox`）
3. `{P-NET-022}` > 設定 > 送信 IP：`{P-NET-026}` が関連付け済み。IP アドレスを控える（`{P-OUT-001}`。B-20-05 で使用。文書・チャットに貼らない）
4. プライベート DNS ゾーン（`{P-DNS-001}`〜`{P-DNS-004}`）> 設定 > 仮想ネットワーク リンク：`{P-DNS-005}` が `{P-NET-001}` にリンク、自動登録は無効
5. `{P-KV-001}` > 設定 > ネットワーク：パブリック アクセスが無効、プライベート エンドポイント接続 `{P-NET-029}` が承認済み。設定 > プロパティ：消去保護が無効、保持期間 `{P-KV-006}`
6. `{P-VM-001}` > 概要：サイズ `{P-VM-003}`、パブリック IP なし。ディスク：OS ディスク 32 GiB
7. コスト管理 > 予算（スコープ：サブスクリプション）：`{P-COST-001}`、`{P-COST-002}`

### CLI で同じ操作をする場合

```bash
RG=rg-fdylab-jpe
az deployment sub show -n deploy-fdylab-jpe --query "properties.outputs" -o json   # {P-OUT-001}〜{P-OUT-010}
az resource list -g "$RG" --query "[].{name:name, type:type}" -o table

az network vnet subnet list -g "$RG" --vnet-name vnet-fdylab-jpe --query "[].{name:name, prefix:addressPrefix, \
deleg:delegations[0].serviceName, nat:natGateway.id!=null, nsg:networkSecurityGroup.id!=null, \
pePolicy:privateEndpointNetworkPolicies, defaultOutbound:defaultOutboundAccess}" -o table

az network public-ip show -g "$RG" -n pip-fdylab-ng-jpe --query "{ip:ipAddress, sku:sku.name, alloc:publicIPAllocationMethod}" -o table
az network nsg rule list -g "$RG" --nsg-name nsg-fdylab-pe-jpe --query "[].{name:name, prio:priority, access:access, port:destinationPortRange}" -o table
az network nsg rule list -g "$RG" --nsg-name nsg-fdylab-jumpbox-jpe --query "[].{name:name, prio:priority, access:access, src:sourceAddressPrefix}" -o table
az group show -n "$RG" --query tags -o json                                         # managedBy（destroy が削除前に検証）
az network private-dns zone list -g "$RG" --query "[].name" -o tsv
az network private-dns link vnet list -g "$RG" -z privatelink.vaultcore.azure.net \
  --query "[].{name:name, reg:registrationEnabled, state:virtualNetworkLinkState}" -o table

KV=$(az deployment sub show -n deploy-fdylab-jpe --query properties.outputs.keyVaultName.value -o tsv)
az keyvault show -n "$KV" --query "{pna:properties.publicNetworkAccess, rbac:properties.enableRbacAuthorization, \
purgeProtection:properties.enablePurgeProtection, retention:properties.softDeleteRetentionInDays}" -o json

az vm show -g "$RG" -n vm-fdylab-jump-jpe --query "{size:hardwareProfile.vmSize, image:storageProfile.imageReference.sku, \
diskGb:storageProfile.osDisk.diskSizeGb, diskType:storageProfile.osDisk.managedDisk.storageAccountType}" -o json
az vm list-ip-addresses -g "$RG" -n vm-fdylab-jump-jpe --query "[].virtualMachine.network.publicIpAddresses" -o json   # []
az resource show -g "$RG" -n bas-fdylab-jpe --resource-type Microsoft.Network/bastionHosts --query "sku.name" -o tsv

az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv)" --all \
  --query "[?contains(scope, 'fdylab')].{role:roleDefinitionName, scope:scope}" -o table
az consumption budget list --query "[?starts_with(name, 'budget-fdylab')].{name:name, amount:amount, grain:timeGrain}" -o table
az monitor log-analytics workspace show -g "$RG" -n log-fdylab-jpe --query "{retention:retentionInDays, cap:workspaceCapping.dailyQuotaGb}" -o json
```

- PowerShell では `RG=...` を `$RG = '...'`、`$(...)` はそのまま、行継続 `\` を `` ` `` に置き換える

### 期待される結果と確認方法

| 対象 | 期待 | ParamID |
|---|---|---|
| サブネット | snet-agent `10.1.0.0/24`・委任 `Microsoft.App/environments`・NAT あり・NSG なし／snet-pe `10.1.1.0/24`・NSG あり・pePolicy `Enabled`／snet-jumpbox `10.1.2.0/27`・NAT あり・NSG あり。3 つとも defaultOutbound `false` | `{P-NET-005}`、`{P-NET-007}`、`{P-NET-009}`、`{P-NET-011}`、`{P-NET-013}`、`{P-NET-015}`、`{P-NET-021}`、`{P-NET-025}` |
| NAT の PIP | Standard、Static。値を控える（B-20-05） | `{P-NET-027}`、`{P-OUT-001}` |
| NSG | PE 用は `Allow-Vnet-Https`（100、443）と `Deny-All-Inbound`（4000）。踏み台用は `Deny-Agent-Inbound`（100、受信、送信元 snet-agent `{P-NET-005}`、全ポート拒否。エージェントのサンドボックスから踏み台への横移動を防ぐ）のみ | `{P-NET-017}`、`{P-NET-019}`、`{P-NET-020}` |
| RG のタグ | `managedBy` が `{P-GEN-001}`（`destroy` はこのタグが一致する RG だけを削除する） | `{P-GEN-006}` |
| DNS | 4 ゾーンが VNet にリンク、自動登録 `false` | `{P-DNS-001}`〜`{P-DNS-006}` |
| Key Vault | pna `Disabled`、rbac `true`、purgeProtection `null`（無効）、retention 7 | `{P-KV-003}`〜`{P-KV-007}` |
| 踏み台 | `Standard_B2s`、`2022-datacenter-smalldisk-g2`、32 GiB、`StandardSSD_LRS`、パブリック IP なし。Bastion は `Developer` | `{P-VM-003}`〜`{P-VM-006}`、`{P-VM-011}` |
| RBAC | プロジェクトに Foundry Project Manager、Key Vault に Key Vault Secrets Officer | `{P-RBAC-002}`、`{P-RBAC-003}` |
| 予算 | 2 件、Monthly | `{P-COST-001}`〜`{P-COST-003}` |
| ログ | 保持 30 日、日次上限 0.2 GB | `{P-MON-003}`、`{P-MON-004}` |

- 記録：PE サブネットのポリシー値（Q-29）と、学習者に Foundry User が自動付与されているか（Q-43。ロール一覧に表示されるか）を [裏取りログ](../99_verification-log.md) に追記

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| `az keyvault show` は成功するがシークレット操作が 403 | 正常（PNA 無効のためデータプレーンはローカル PC から不可） | シークレットの操作は踏み台から（B-20-06） |
| 予算が一覧に出ない | 反映遅延、`Microsoft.Consumption` 未登録 | 数分後に再確認。B-10-02 の登録を確認 |
| 出力が空 | 同名のデプロイ `{P-GEN-007}` が失敗で上書きされた | 修正して `deploy` を再実行（冪等）。`vm-start`・`destroy` は出力がなくても命名規則で名前を導出する |

---

## B-10-08 踏み台への初回接続と作業環境の準備

| 項目 | 内容 |
|---|---|
| 目的 | Bastion Developer で踏み台 VM に接続し、閉域リソースのデータプレーンを操作するツール（az、Bicep CLI、azd と拡張、PowerShell 7、Python、Git。踏み台では `.ps1` を使うため jq は不要）とリポジトリを用意する |
| 前提となる手順 | B-10-07 |
| 所要時間の目安 | 45 分（インストーラーのダウンロードを含む） |
| 操作する場所 | Azure ポータル（ローカル PC のブラウザー）→ 踏み台 VM（Bastion 経由） |
| 関連 | R-N13、D-07、Q-12（Bastion の RDP 規則）、`{P-VM-001}`、`{P-VM-007}`、`{P-VM-008}`、`{P-VM-010}`、`{P-VM-011}`、`{P-TOOL-001}`、`{P-TOOL-003}`〜`{P-TOOL-007}` |

### ポータルでの操作（接続）

1. Azure ポータル > 仮想マシン > `{P-VM-001}`：状態が「実行中」（停止中なら [B-80-01](80_start-stop.md) の `vm-start`）
2. 上部の「接続」> Bastion
3. 認証の種類：VM パスワード。ユーザー名 `{P-VM-007}`、パスワード `{P-VM-008}`（パスワードマネージャーから）
4. 「新しいブラウザー タブで開く」を選択したまま「接続」
5. Windows のデスクトップが表示される（初回はサーバーマネージャーが自動起動するため閉じる）

- Bastion Developer は同一 VNet の VM 1 台・1 セッションのみ（ピアリング不可）。別のタブで新しく接続すると既存のセッションは切断される
- Bastion はブラウザーのクリップボード共有でローカル PC と踏み台の間でテキストをコピー・貼り付けできる。PAT などの秘密を踏み台でコピーした場合はローカル PC にも伝わり得るため、両方のクリップボードを消去する（[20_snowflake.md](20_snowflake.md) の B-20-06）

### 踏み台での操作（ツールの導入）

踏み台の「Windows PowerShell」を管理者として実行し、次を順に実行する。Windows Server 2022 では winget が既定で入っていない場合があるため、公式のインストーラーを使う。

```powershell
# Azure CLI（公式の MSI。https://learn.microsoft.com/cli/azure/install-azure-cli-windows ）
$ProgressPreference = 'SilentlyContinue'
Invoke-WebRequest -Uri https://aka.ms/installazurecliwindowsx64 -OutFile .\AzureCLI.msi
Start-Process msiexec.exe -Wait -ArgumentList '/I', 'AzureCLI.msi', '/quiet'
Remove-Item .\AzureCLI.msi

# azd（公式のインストールスクリプト。https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd ）
powershell -ex AllSigned -c "Invoke-RestMethod 'https://aka.ms/install-azd.ps1' | Invoke-Expression"
```

| ツール | 入手先 | 導入時の注意 |
|---|---|---|
| PowerShell 7.4 以上（`{P-TOOL-006}`） | 公式の MSI（https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows ） | 以降の操作は「PowerShell 7」（`pwsh`）で行う。`deploy-agent.ps1` は 7.4 以上が必要 |
| Python 3.13（`{P-TOOL-007}`） | python.org の Windows インストーラー（3.13 系の最新） | 「Add python.exe to PATH」を選択 |
| Git | Git for Windows（https://git-scm.com/ ） | 既定値で導入 |

インストール後、PowerShell 7 を **新しく** 開き（PATH の反映）、次を実行する。

```powershell
az version --query '"azure-cli"' -o tsv      # {P-TOOL-001}
az bicep install                             # deploy-agent が踏み台で az bicep build-params を使う
az bicep version                             # {P-TOOL-002}
azd version                                  # {P-TOOL-003}：1.37.0 以上
pwsh -v                                      # 7.4 以上
python --version                             # 3.13.x
git --version

# サインイン（踏み台の Edge が開く）
az login
az account set --subscription "<subscription-id>"
azd auth login

# azd の拡張（メタパッケージ microsoft.foundry で azure.ai.agents と azure.ai.projects を導入）
azd ext install microsoft.foundry
azd ext list --installed                     # azure.ai.agents {P-TOOL-004}、azure.ai.projects {P-TOOL-005} 以上

# リポジトリの取得（作業フォルダーは任意。例：ドキュメント配下）
git clone <repo-url>
cd <repo-dir>
git status
```

- `<repo-url>` は学習者のリポジトリ（非公開の場合は Git Credential Manager のブラウザー認証でサインイン）
- 踏み台の外向き通信は NAT 経由。確認として `curl.exe -4 -s https://checkip.amazonaws.com` の結果が `{P-OUT-001}` と一致すること（値は書き留めない）
- Foundry アカウント・Key Vault の名前解決（プライベート IP になること）は [B-30-02](30_foundry.md) で確認

### 期待される結果と確認方法

| 項目 | 期待 |
|---|---|
| 接続 | Bastion 経由で RDP 接続でき、踏み台 NSG に許可の明示規則がなく（`Deny-Agent-Inbound` のみ）ても接続できる（Q-12 の一部を解消。[裏取りログ](../99_verification-log.md) の V-09 に追記） |
| ツール | az 2.76 以上、Bicep CLI、azd 1.37.0 以上、拡張 `azure.ai.agents`・`azure.ai.projects` が所定の版以上、PowerShell 7.4 以上、Python 3.13、Git |
| サインイン | `az account show` と `azd auth login --check-status` が成功 |
| リポジトリ | 踏み台にクローン済み、`git status` が clean |
| 外向き | 踏み台の送信元 IP が NAT の PIP と一致 |

### よくある失敗と対処

| 症状 | 原因 | 対処 |
|---|---|---|
| ポータルに Bastion の接続画面が出ない、接続に失敗 | VM が停止中、Bastion の作成未完了 | VM の状態を確認（[B-80-01](80_start-stop.md)）。`bas-fdylab-jpe` の状態が成功であること |
| 接続中に突然切断 | 別のタブ・別の VM で Bastion Developer に接続した（1 セッションのみ） | 使うタブを 1 つにして再接続 |
| Mac から Ctrl+Alt+Del が送れない | キーの割り当て | Bastion の画面では fn+control+option+delete（Windows のローカル PC からは Ctrl+Alt+End） |
| インストール後に `az`・`azd` が見つからない | PATH の未反映 | PowerShell を開き直す。サインアウト・サインインでも可 |
| `azd ext install` が失敗 | azd が古い、拡張のソース未設定 | `azd version` を確認し 1.37.0 以上に更新（同じインストールスクリプトを再実行）。拡張は個別に `azd ext install azure.ai.agents`・`azd ext install azure.ai.projects` も可 |
| `az login` のブラウザーが開かない | 既定ブラウザーの初回設定 | `az login --use-device-code` |
| `git clone` で認証エラー | 非公開リポジトリ | Git Credential Manager のブラウザー認証を完了させる。トークンをファイルに保存しない |

---

## 4. 拡張との関係

- 本書は現行構成のみ。Standard 構成（EXT-01）、Azure Firewall（EXT-03）、ハブ＆スポーク（EXT-04）などの手順は作らない（[設計書 §14](../02_design.md)）

## セルフチェック（完了条件チェックリストのうち本書の分）

| # | 完了条件 | 結果 |
|---|---|---|
| 1 | 全手順に手順 ID・目的・前提・目安・操作する場所・確認方法がある | 済：B-10-01〜B-10-08 |
| 2 | 値はパラメータ ID で参照し、IaC・スクリプトと一致 | 済：`deploy.sh`／`deploy.ps1`／`lib/common.*`／`main.bicep`／`main.bicepparam` の実物と照合（引数、確認プロンプト、処理順、記録先 `.local/logs/`、デプロイ名、出力名） |
| 3 | IC-01・IC-02・IC-08 が関門として組み込まれ、不成立時の分岐と記録先がある | 済：B-10-03、B-10-06。IC-09 の事前確認は B-10-04 |
| 4 | 両 OS（ローカル PC が Windows／macOS・Linux）のコマンドを併記 | 済：スクリプトは `.ps1`／`.sh` を併記、`az` は共通で差分を注記 |
| 5 | 【課金開始】の表記 | 済：B-10-06 |
| 6 | 秘密情報の実値なし | 済：`<subscription-id>`、`<sfx>`、`<repo-url>` 等のプレースホルダーのみ |
| 7 | 画面表記の確認日と「CLI を正とする」旨 | 済：§1 |

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
