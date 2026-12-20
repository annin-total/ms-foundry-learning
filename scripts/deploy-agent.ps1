# 参考実装・デプロイ未検証・確認日 2026-12-20
#Requires -Version 7.4
# hosted agent（app/workflow）を踏み台 VM から azd でデプロイし、実行 ID に Key Vault Secrets User を付与する
# 流れ：前提確認 → 確認 → 用語集のコピー → azd の環境値 → azd deploy → 実行 ID の取得 → ロール付与（冪等）→ 反映待ち（diag）
# 事前に $env:SNOWFLAKE_ACCOUNT_URL='<orgname>-<account_name>.snowflakecomputing.com' を設定（初回のみ必須。azd 環境に保存）
# 使い方: ./scripts/deploy-agent.ps1 [-Mode diag|sql|cortex_analyst] [-Build remote|bundled] [-ParamFile <path>] [-Yes]
[CmdletBinding()]
param(
    [ValidateSet('diag', 'sql', 'cortex_analyst')][string]$Mode = 'sql',
    [ValidateSet('remote', 'bundled')][string]$Build = 'remote',
    [string]$ParamFile = '',
    [switch]$Yes
)
. (Join-Path -Path $PSScriptRoot -ChildPath 'lib/common.ps1')

$AZD_ENV_NAME = 'fdylab'
$AGENT_SERVICE = 'agent-fdylab-sql'
$KV_SECRETS_USER_ROLE = '4633458b-17de-408a-b874-0445c86b69e6'
$RBAC_WAIT_MAX_SEC = 600
$RBAC_WAIT_INTERVAL_SEC = 30
$FOUNDRY_RESOURCE = 'https://ai.azure.com'
$DIAG_OK_MARKER = 'status: pat=ok'
$PAT_SECRET_NAME = 'snowflake-pat'
$FAILURE_PREVIEW_CHARS = 300
$AppDir = Join-Path -Path $script:RepoRoot -ChildPath 'app/workflow'
$GLOSSARY_SRC = Join-Path -Path $script:RepoRoot -ChildPath 'data/glossary'
$GLOSSARY_DST = Join-Path -Path $AppDir -ChildPath 'glossary'

function Assert-AgentTool([string]$Build) {
    Assert-Tool
    foreach ($cmd in @('azd') + $(if ($Build -eq 'bundled') { @('python') } else { @() })) {
        if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$cmd が見つからない（構築手順書 B-10-08）" }
    }
    azd auth login --check-status *> $null
    if (-not ((azd ext list) -match 'azure\.ai\.agents')) {
        throw 'azd 拡張 azure.ai.agents が未導入（azd ext install microsoft.foundry）'
    }
}

# パラメータファイル（location）とデプロイ出力から、デプロイに必要な値を集める
function Get-AgentInput([string]$ParamFile, [string]$TempDir) {
    $values = (Get-ParamValue $ParamFile $TempDir).Values
    $result = [pscustomobject]@{
        Location        = $values.location.value
        # モデルデプロイ名はモデル名と同値（foundry.bicep）
        ModelDeployment = $values.modelName.value
        SubscriptionId  = (az account show --query id -o tsv)
        ProjectEndpoint = Get-DeploymentOutput 'projectEndpoint'
        KeyVaultName    = Get-DeploymentOutput 'keyVaultName'
        KeyVaultUri     = Get-DeploymentOutput 'keyVaultUri'
        KeyVaultId      = Get-DeploymentOutput 'keyVaultId'
    }
    foreach ($name in 'Location', 'ModelDeployment', 'ProjectEndpoint', 'KeyVaultName', 'KeyVaultUri', 'KeyVaultId') {
        if (-not $result.$name) { throw "パラメータまたはデプロイ $($script:DeploymentName) の出力が不足：$name（scripts/deploy を先に実行）" }
    }
    return $result
}

function Copy-Glossary {
    Write-StepLog '用語集をコピー：data/glossary → app/workflow/glossary'
    $sources = Get-ChildItem -Path $GLOSSARY_SRC -Filter '*.md'
    if (-not $sources) { throw "用語集がない：$GLOSSARY_SRC" }
    if (Test-Path -LiteralPath $GLOSSARY_DST) { Remove-Item -LiteralPath $GLOSSARY_DST -Recurse -Force }
    New-Item -ItemType Directory -Path $GLOSSARY_DST | Out-Null
    $sources | Copy-Item -Destination $GLOSSARY_DST
}

function Initialize-BundledPackage([string]$Build) {
    $packages = Join-Path -Path $AppDir -ChildPath 'packages'
    if (Test-Path -LiteralPath $packages) { Remove-Item -LiteralPath $packages -Recurse -Force }
    if ($Build -ne 'bundled') { return }
    Write-StepLog '依存パッケージを packages/ に同梱（Linux 用 wheel）'
    python -m pip install -r (Join-Path -Path $AppDir -ChildPath 'requirements.txt') --target $packages `
        --platform manylinux2014_x86_64 --python-version 3.13 --implementation cp --only-binary=:all:
}

# azd 環境を選択（なければ作成）し、azure.yaml が参照する環境値を設定する
function Initialize-AzdEnvironment($AgentInput, [string]$Mode, [string]$Build) {
    Write-StepLog "azd 環境 $AZD_ENV_NAME を設定"
    $PSNativeCommandUseErrorActionPreference = $false
    azd env select $AZD_ENV_NAME *> $null
    $selected = $LASTEXITCODE -eq 0
    $accountUrl = $env:SNOWFLAKE_ACCOUNT_URL
    if ($selected -and -not $accountUrl) {
        $accountUrl = azd env get-value SNOWFLAKE_ACCOUNT_URL 2>$null
        if ($LASTEXITCODE -ne 0) { $accountUrl = $null }
    }
    $PSNativeCommandUseErrorActionPreference = $true
    if (-not $selected) {
        azd env new $AZD_ENV_NAME --subscription $AgentInput.SubscriptionId --location $AgentInput.Location --no-prompt
    }
    if (-not $accountUrl) {
        throw "SNOWFLAKE_ACCOUNT_URL が未設定（`$env:SNOWFLAKE_ACCOUNT_URL='<orgname>-<account_name>.snowflakecomputing.com' を設定して再実行）"
    }
    $values = [ordered]@{
        AZURE_SUBSCRIPTION_ID          = $AgentInput.SubscriptionId
        AZURE_LOCATION                 = $AgentInput.Location
        AZURE_AI_PROJECT_ENDPOINT      = $AgentInput.ProjectEndpoint
        AZURE_AI_MODEL_DEPLOYMENT_NAME = $AgentInput.ModelDeployment
        KEY_VAULT_URI                  = $AgentInput.KeyVaultUri
        SNOWFLAKE_ACCOUNT_URL          = $accountUrl
        WORKFLOW_MODE                  = $Mode
        DEPENDENCY_RESOLUTION          = $(if ($Build -eq 'bundled') { 'bundled' } else { 'remote_build' })
    }
    foreach ($key in $values.Keys) { azd env set $key $values[$key] }
}

# 実行 ID（Entra Agent ID）。azd で取れなければ REST で取得
function Get-AgentPrincipalId([string]$ProjectEndpoint) {
    $PSNativeCommandUseErrorActionPreference = $false
    $json = azd ai agent show -o json 2>$null
    $principal = $null
    if ($LASTEXITCODE -eq 0 -and $json) {
        try { $principal = ($json | ConvertFrom-Json).instance_identity.principal_id }
        catch { Write-StepLog 'azd ai agent show の出力を解析できないため REST で取得' }
    }
    $PSNativeCommandUseErrorActionPreference = $true
    if (-not $principal) {
        $principal = az rest --method get --resource $FOUNDRY_RESOURCE `
            --url "$ProjectEndpoint/agents/$AGENT_SERVICE`?api-version=v1" `
            --query instance_identity.principal_id -o tsv
    }
    if (-not $principal) { throw '実行 ID（instance_identity.principal_id）を取得できない' }
    return [string]$principal
}

# スコープは PAT のシークレット単位（B-20-06 で投入済みが前提）
function Grant-KeyVaultRole([string]$PrincipalId, [string]$KeyVaultId) {
    $scope = "$KeyVaultId/secrets/$PAT_SECRET_NAME"
    $query = "[?principalId=='$PrincipalId' && ends_with(roleDefinitionId, '$KV_SECRETS_USER_ROLE')] | length(@)"
    $existing = az role assignment list --scope $scope --query $query -o tsv
    if ($existing -ne '0') { Write-StepLog "Key Vault Secrets User（$PAT_SECRET_NAME）は付与済み（skip）"; return }
    Write-StepLog "実行 ID に Key Vault Secrets User を付与（スコープ：シークレット $PAT_SECRET_NAME）"
    az role assignment create --assignee-object-id $PrincipalId --assignee-principal-type ServicePrincipal `
        --role $KV_SECRETS_USER_ROLE --scope $scope --only-show-errors -o none
}

# diag を呼び出し、Key Vault から PAT を取得できるまで待つ（ロールの反映待ち）
function Wait-AgentDiag {
    $line = azd env get-values | Where-Object { $_ -match '^AGENT_.*_RESPONSES_ENDPOINT=' } | Select-Object -First 1
    if (-not $line) { throw 'azd 環境に Responses のエンドポイントがない（azd ai agent show で確認）' }
    $endpoint = ($line -split '=', 2)[1].Trim('"')
    Write-StepLog "ロールの反映待ち（最大 $RBAC_WAIT_MAX_SEC 秒、$RBAC_WAIT_INTERVAL_SEC 秒間隔で diag を呼び出し）"
    $PSNativeCommandUseErrorActionPreference = $false
    $last = ''
    for ($elapsed = 0; $elapsed -lt $RBAC_WAIT_MAX_SEC; $elapsed += $RBAC_WAIT_INTERVAL_SEC) {
        $response = (az rest --method post --resource $FOUNDRY_RESOURCE --url $endpoint --body '{"input": "diag"}' -o json 2>&1) -join "`n"
        if ($LASTEXITCODE -eq 0 -and $response.Contains($DIAG_OK_MARKER)) {
            Write-StepLog 'diag：Key Vault から PAT を取得できた。応答の CLIENT_IP を NAT の PIP と照合（B-50-04）'
            Write-Output $response
            return
        }
        # diag の応答と az のエラーには PAT が含まれない
        $last = "exit=$LASTEXITCODE " + $response.Substring(0, [Math]::Min($FAILURE_PREVIEW_CHARS, $response.Length))
        Start-Sleep -Seconds $RBAC_WAIT_INTERVAL_SEC
    }
    Write-StepLog "最後の応答（先頭 $FAILURE_PREVIEW_CHARS 文字）: $last"
    throw "$RBAC_WAIT_MAX_SEC 秒以内に PAT を取得できない（構築手順書のトラブルシューティング：RBAC・PE・DNS）"
}

function Invoke-Main([string]$Mode, [string]$Build, [string]$ParamFile, [bool]$Yes) {
    if (-not $ParamFile) { $ParamFile = $script:DefaultParamFile }
    Assert-ParamFile $ParamFile
    Assert-AgentTool $Build
    $tmp = Initialize-TempDir
    try {
        Confirm-Subscription $Yes
        $agentInput = Get-AgentInput $ParamFile $tmp
        Write-StepLog "モード：$Mode、ビルド：$Build、エージェント：$AGENT_SERVICE、Key Vault：$($agentInput.KeyVaultName)"
        Confirm-Step 'hosted agent をデプロイするか' $Yes
        Copy-Glossary
        Initialize-BundledPackage $Build
        Push-Location -LiteralPath $AppDir
        try {
            Initialize-AzdEnvironment -AgentInput $agentInput -Mode $Mode -Build $Build
            Write-StepLog "azd deploy $AGENT_SERVICE"
            azd deploy $AGENT_SERVICE --no-prompt
            $AGENT_PRINCIPAL_ID = Get-AgentPrincipalId $agentInput.ProjectEndpoint
            Grant-KeyVaultRole $AGENT_PRINCIPAL_ID $agentInput.KeyVaultId
            if ($Mode -eq 'diag') { Wait-AgentDiag }
            else { Write-StepLog '完了。初回付与の直後は反映に 5〜10 分かかる。プレイグラウンドで確認（B-50-06）' }
        }
        finally { Pop-Location }
    }
    finally {
        Remove-Item -Recurse -Force -LiteralPath $tmp
    }
}

Invoke-Main -Mode $Mode -Build $Build -ParamFile $ParamFile -Yes $Yes.IsPresent
