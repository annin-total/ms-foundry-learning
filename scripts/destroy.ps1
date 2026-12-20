# 参考実装・デプロイ未検証・確認日 2026-12-20
#Requires -Version 7.4
# 全削除（設計書 §12.4）：タグ検証 → モデル → プロジェクト → アカウント → パージ → SAL 解放待ち → Key Vault 削除・パージ
#   → Log Analytics 完全削除 → RG 削除 → 残存確認
# 存在しないものはスキップするため、途中で失敗しても再実行できる。予算（サブスクリプションスコープ）は残す
# 使い方: ./scripts/destroy.ps1 [-ParamFile <path>] [-Yes]
[CmdletBinding()]
param(
    [string]$ParamFile = '',
    [switch]$Yes
)
. (Join-Path $PSScriptRoot 'lib/common.ps1')

$SalWaitMaxMin = 30
$SalRetryIntervalSec = 60
$AgentSubnetDelegation = 'Microsoft.App/environments'
$SalErrorPattern = 'InUseSubnetCannotBeDeleted|ServiceAssociationLink|legionservicelink'
$RgTagKey = 'managedBy'

function Get-Line([string[]]$Lines) { return @($Lines | Where-Object { $_ }) }

# ソフトデリート済みのうち、この RG・リージョンのもの（-like・-eq は大文字小文字を区別しない）
function Select-InRg($Items, [string]$Rg, [string]$Location, [scriptblock]$Id, [scriptblock]$Loc) {
    return @($Items | Where-Object {
            ($null -ne $_) -and ((& $Id $_) -like "*/resourceGroups/$Rg/*") -and (((& $Loc $_) -replace ' ', '') -eq $Location)
        } | ForEach-Object { $_.name })
}

function Get-DeletedFoundryAccount([string]$Rg, [string]$Location) {
    $items = az cognitiveservices account list-deleted -o json | ConvertFrom-Json
    return Select-InRg -Items $items -Rg $Rg -Location $Location -Id { param($x) $x.id } -Loc { param($x) $x.location }
}

function Get-DeletedKeyVault([string]$Rg, [string]$Location) {
    $items = az keyvault list-deleted --resource-type vault -o json | ConvertFrom-Json
    return Select-InRg -Items $items -Rg $Rg -Location $Location `
        -Id { param($x) $x.properties.vaultId } -Loc { param($x) $x.properties.location }
}

# RG の所有タグを検証し、削除対象を表示する（タグ不一致の RG は消さない）
function Show-TargetRg([string]$Rg, [string]$Expected) {
    $tag = [string](az group show -n $Rg --query "tags.$RgTagKey" -o tsv)
    if ($tag -cne $Expected) {
        throw "RG $Rg のタグ $RgTagKey が '$Expected' でない（現在: '$tag'）。このスクリプトで作った RG ではないため中止"
    }
    Write-StepLog "削除対象（RG $Rg 内のリソース）:"
    az resource list -g $Rg --query '[].{name:name,type:type}' -o table | ForEach-Object { [Console]::Error.WriteLine($_) }
}

# ソフトデリートで同名の再作成が詰まらないよう、ワークスペースは完全削除する
function Invoke-LogAnalyticsDeletion([string]$Rg) {
    foreach ($ws in Get-Line (az monitor log-analytics workspace list -g $Rg --query '[].name' -o tsv)) {
        Write-StepLog "Log Analytics ワークスペースを完全削除: $ws"
        az monitor log-analytics workspace delete -g $Rg -n $ws --force --yes
    }
}

function Invoke-FoundryAccountDeletion([string]$Rg) {
    foreach ($account in Get-Line (az cognitiveservices account list -g $Rg --query '[].name' -o tsv)) {
        foreach ($dep in Get-Line (az cognitiveservices account deployment list -g $Rg -n $account --query '[].name' -o tsv)) {
            Write-StepLog "モデルデプロイ削除: $dep"
            az cognitiveservices account deployment delete -g $Rg -n $account --deployment-name $dep
        }
        foreach ($proj in Get-Line (az cognitiveservices account project list -g $Rg -n $account --query '[].name' -o tsv)) {
            $projName = ($proj -split '/')[-1]
            Write-StepLog "プロジェクト削除: $projName"
            az cognitiveservices account project delete -g $Rg -n $account --project-name $projName
        }
        Write-StepLog "Foundry アカウント削除: $account"
        az cognitiveservices account delete -g $Rg -n $account
    }
}

# 今回削除した分と、以前の実行で削除済み・未パージの分をまとめてパージする
function Invoke-FoundryAccountPurge([string]$Rg, [string]$Location) {
    foreach ($account in Get-DeletedFoundryAccount $Rg $Location) {
        Write-StepLog "Foundry アカウントのパージ: $account"
        az cognitiveservices account purge -g $Rg -n $account -l $Location
    }
}

# 委任サブネットの SAL が解放されるまでサブネット削除をリトライする
function Wait-SalRelease([string]$Rg) {
    $deadline = (Get-Date).AddMinutes($SalWaitMaxMin)
    foreach ($vnet in Get-Line (az network vnet list -g $Rg --query '[].name' -o tsv)) {
        $query = "[?delegations[?serviceName=='$AgentSubnetDelegation']].name"
        foreach ($subnet in Get-Line (az network vnet subnet list -g $Rg --vnet-name $vnet --query $query -o tsv)) {
            while ($true) {
                $PSNativeCommandUseErrorActionPreference = $false
                $err = (az network vnet subnet delete -g $Rg --vnet-name $vnet -n $subnet --only-show-errors 2>&1) -join "`n"
                $ok = $LASTEXITCODE -eq 0
                $PSNativeCommandUseErrorActionPreference = $true
                if ($ok) { break }
                if ($err -notmatch $SalErrorPattern) { throw "サブネット削除に失敗（SAL 以外の原因）: $err" }
                if ((Get-Date) -ge $deadline) { throw "SAL が $SalWaitMaxMin 分で解放されない。時間をおいて再実行する" }
                Write-StepLog "SAL の解放待ち（$subnet）。$SalRetryIntervalSec 秒後に再試行"
                Start-Sleep -Seconds $SalRetryIntervalSec
            }
            Write-StepLog "委任サブネットを削除: $subnet"
        }
    }
}

function Invoke-KeyVaultDeletion([string]$Rg) {
    foreach ($kv in Get-Line (az keyvault list -g $Rg --query '[].name' -o tsv)) {
        Write-StepLog "Key Vault 削除: $kv"
        az keyvault delete -n $kv -o none
    }
}

function Invoke-KeyVaultPurge([string]$Rg, [string]$Location) {
    foreach ($kv in Get-DeletedKeyVault $Rg $Location) {
        Write-StepLog "Key Vault のパージ: $kv"
        az keyvault purge -n $kv -l $Location
    }
}

# 残存があれば一覧を表示して異常終了する
function Assert-NoLeftover([string]$Rg, [string]$Location) {
    $left = $false
    if ((az group exists -n $Rg) -eq 'true') {
        Write-StepLog "RG が残っている: $Rg"
        az resource list -g $Rg --query '[].{name:name,type:type}' -o table
        $left = $true
    }
    $accounts = Get-DeletedFoundryAccount $Rg $Location
    if ($accounts) { Write-StepLog "未パージの Foundry アカウント: $($accounts -join ', ')"; $left = $true }
    $vaults = Get-DeletedKeyVault $Rg $Location
    if ($vaults) { Write-StepLog "未パージの Key Vault: $($vaults -join ', ')"; $left = $true }
    if ($left) { throw '残存がある。内容を確認して再実行する' }
}

function Invoke-Main([string]$ParamFile, [bool]$Yes) {
    if (-not $ParamFile) { $ParamFile = $script:DefaultParamFile }
    Assert-ParamFile $ParamFile
    Assert-Tool
    $tmp = Initialize-TempDir
    try {
        Confirm-Subscription $Yes
        $values = (Get-ParamValue $ParamFile $tmp).Values
        $rg = Resolve-RgName $values
        $location = $values.location.value

        $rgExists = (az group exists -n $rg) -eq 'true'
        if ($rgExists) { Show-TargetRg $rg $values.prefix.value }
        Confirm-Step "RG $rg の全リソースを削除し、Foundry アカウントと Key Vault をパージする。元に戻せない。続行するか" $Yes
        Confirm-Step 'hosted agent を踏み台で削除済みか（azd ai agent delete。データプレーンのオブジェクトで、PNA 無効のため VNet 内から削除する）' $Yes

        if ($rgExists) {
            Invoke-FoundryAccountDeletion $rg
            Invoke-FoundryAccountPurge $rg $location
            Wait-SalRelease $rg
            Invoke-KeyVaultDeletion $rg
            Invoke-KeyVaultPurge $rg $location
            Invoke-LogAnalyticsDeletion $rg
            Write-StepLog "RG 削除: $rg（VM・Bastion・PE・DNS・NAT・VNet ほか）"
            az group delete -n $rg --yes
        }
        else {
            Write-StepLog "RG $rg はない。パージ漏れだけ確認する"
            Invoke-FoundryAccountPurge $rg $location
            Invoke-KeyVaultPurge $rg $location
        }

        Assert-NoLeftover $rg $location
        Write-StepLog '全削除が完了。予算（サブスクリプションスコープ）は残している'
        Write-StepLog 'Snowflake の後片付け：Snowsight で snowflake/sql/90_teardown.sql を実行する（PAT 失効・ルールをダミー IP に戻す）'
    }
    finally {
        Remove-Item -Recurse -Force -LiteralPath $tmp
    }
}

Invoke-Main -ParamFile $ParamFile -Yes $Yes.IsPresent
