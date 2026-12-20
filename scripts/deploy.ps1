# 参考実装・デプロイ未検証・確認日 2026-12-20
#Requires -Version 7.4
# 一括作成：前提確認 → 秘密の対話入力 → what-if → 確認 → az deployment sub create → 出力と所要時間の記録
# 使い方: $env:FDYLAB_SUFFIX='<sfx>'; ./scripts/deploy.ps1 [-ParamFile <path>] [-Yes]
[CmdletBinding()]
param(
    [string]$ParamFile = '',
    [switch]$Yes
)
. (Join-Path $PSScriptRoot 'lib/common.ps1')

$TemplateFile = Join-Path $script:RepoRoot 'infra/bicep/main.bicep'
$LogDir = Join-Path $script:RepoRoot '.local/logs'
$RequiredProviders = @(
    'Microsoft.CognitiveServices', 'Microsoft.KeyVault', 'Microsoft.Network', 'Microsoft.App',
    'Microsoft.ContainerService', 'Microsoft.MachineLearningServices', 'Microsoft.Compute',
    'Microsoft.OperationalInsights', 'Microsoft.Insights', 'Microsoft.Consumption'
)
$SuffixPattern = '^[a-z0-9]{1,10}$'
$EmailPattern = '^[^@\s"\\]+@[^@\s"\\]+\.[^@\s"\\]+$'

# 未登録のプロバイダーだけ登録して完了を待つ（冪等）
function Invoke-ProviderRegistration {
    foreach ($ns in $RequiredProviders) {
        $state = az provider show -n $ns --query registrationState -o tsv
        if ($state -ne 'Registered') {
            Write-StepLog "プロバイダー登録: $ns（$state）"
            az provider register -n $ns --wait --only-show-errors
        }
    }
    Write-StepLog 'プロバイダー登録を確認した'
}

# Azure VM の要件：12〜123 文字、小文字・大文字・数字・記号のうち 3 種、ユーザー名を含まない
function Test-VmPassword([SecureString]$Password, [string]$AdminName) {
    $plain = ConvertFrom-SecureString -SecureString $Password -AsPlainText
    if ($plain.Length -lt 12 -or $plain.Length -gt 123) { return $false }
    if ($plain -match '\p{Cc}') { return $false }
    $kinds = @('[a-z]', '[A-Z]', '[0-9]', '[^a-zA-Z0-9]') | Where-Object { $plain -cmatch $_ }
    if (@($kinds).Count -lt 3) { return $false }
    return -not $plain.ToLowerInvariant().Contains($AdminName.ToLowerInvariant())
}

function Read-VmPassword([string]$AdminName) {
    while ($true) {
        $pw1 = Read-Host '踏み台 VM の管理者パスワード' -AsSecureString
        $pw2 = Read-Host 'もう一度' -AsSecureString
        $same = (ConvertFrom-SecureString -SecureString $pw1 -AsPlainText) -ceq (ConvertFrom-SecureString -SecureString $pw2 -AsPlainText)
        if (-not $same) { Write-StepLog '一致しない。再入力'; continue }
        if (Test-VmPassword $pw1 $AdminName) { return $pw1 }
        Write-StepLog '12〜123 文字・4 種のうち 3 種・ユーザー名を含まない、を満たさない。再入力'
    }
}

function Read-BudgetEmail {
    while ($true) {
        $email = Read-Host '予算の通知先メールアドレス'
        if ($email -match $EmailPattern) { return $email }
        Write-StepLog '形式が正しくない。再入力'
    }
}

# 秘密を現ユーザーのみ読み書きできる一時 JSON に書く（コマンドライン引数に残さない）
function Write-SecretParam([string]$Path, [SecureString]$Password, [string]$ObjectId, [string]$Email) {
    New-Item -ItemType File -Path $Path | Out-Null
    Protect-Path $Path
    @{
        '$schema'      = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
        contentVersion = '1.0.0.0'
        parameters     = @{
            vmAdminPassword     = @{ value = (ConvertFrom-SecureString -SecureString $Password -AsPlainText) }
            learnerObjectId     = @{ value = $ObjectId }
            budgetContactEmails = @{ value = @($Email) }
        }
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Path -NoNewline
}

function Invoke-Main([string]$ParamFile, [bool]$Yes) {
    if (-not $ParamFile) { $ParamFile = $script:DefaultParamFile }
    Assert-ParamFile $ParamFile
    Assert-Tool
    $scriptStart = Get-Date
    $tmp = Initialize-TempDir
    try {
        Confirm-Subscription $Yes
        Invoke-ProviderRegistration
        $params = Get-ParamValue $ParamFile $tmp
        $location = $params.Values.location.value
        $suffix = $params.Values.suffix.value
        if ($suffix -cnotmatch $SuffixPattern) {
            throw "環境変数 FDYLAB_SUFFIX に英小文字・数字 1〜10 文字を設定する（現在: '$suffix'）"
        }
        Write-StepLog "接尾辞: $suffix、リージョン: $location"

        $secretsJson = Join-Path $tmp 'secrets.json'
        $password = Read-VmPassword $params.Values.vmAdminUsername.value
        $email = Read-BudgetEmail
        $objectId = az ad signed-in-user show --query id -o tsv
        Write-SecretParam -Path $secretsJson -Password $password -ObjectId $objectId -Email $email

        $deployArgs = @('-n', $script:DeploymentName, '-l', $location, '--template-file', $TemplateFile,
            '--parameters', "@$($params.Path)", '--parameters', "@$secretsJson", '--only-show-errors')
        Write-StepLog 'what-if を実行'
        az deployment sub what-if @deployArgs
        Confirm-Step '上記の変更でデプロイするか' $Yes

        $startedAt = Get-Date
        Write-StepLog "デプロイ開始（$($script:DeploymentName)）"
        az deployment sub create @deployArgs -o none
        Remove-Item -Force -LiteralPath $secretsJson
        $endedAt = Get-Date

        $raw = az deployment sub show -n $script:DeploymentName --query 'properties.outputs' -o json | ConvertFrom-Json
        $keys = 'natPublicIp', 'resourceGroupName', 'aiAccountName', 'projectName', 'projectEndpoint', 'keyVaultName', 'keyVaultUri', 'vmName'
        $outputs = [ordered]@{}
        foreach ($k in $keys) { $outputs[$k] = $raw.$k.value }
        $outputsJson = $outputs | ConvertTo-Json
        $elapsed = [int]($endedAt - $startedAt).TotalSeconds
        New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
        $logFile = Join-Path $LogDir "deploy-$(Get-Date -Format 'yyyyMMdd-HHmmss').log"
        @(
            "deployment: $($script:DeploymentName)"
            "started_at: $($startedAt.ToString('o'))"
            "ended_at: $($endedAt.ToString('o'))"
            "elapsed_sec: $elapsed"
            "script_elapsed_sec: $([int]((Get-Date) - $scriptStart).TotalSeconds)"
            'outputs:'
            $outputsJson
        ) | Set-Content -LiteralPath $logFile
        Write-Output $outputsJson
        Write-StepLog "完了。デプロイ所要 $([int][math]::Floor($elapsed / 60)) 分 $($elapsed % 60) 秒。記録: $logFile"
        Write-StepLog '次の手順：NAT の PIP（natPublicIp）を Snowflake のネットワークルールに設定する'
    }
    finally {
        Remove-Item -Recurse -Force -LiteralPath $tmp
    }
}

Invoke-Main -ParamFile $ParamFile -Yes $Yes.IsPresent
