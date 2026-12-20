# 参考実装・デプロイ未検証・確認日 2026-12-20
# deploy／destroy／vm-start／vm-stop の共通処理（ドットソースで使う）。PowerShell 7.4 以上
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# az（ネイティブコマンド）の非 0 終了も例外にする
$PSNativeCommandUseErrorActionPreference = $true

$script:RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$script:DefaultParamFile = Join-Path $script:RepoRoot 'infra/bicep/params/main.bicepparam'
$script:DeploymentName = 'deploy-fdylab-jpe'

function Write-StepLog([string]$Message) {
    [Console]::Error.WriteLine("[$(Get-Date -Format 'HH:mm:ss')] $Message")
}

# 確認プロンプト。-Yes 指定時は省略。y 以外は中止
function Confirm-Step([string]$Message, [bool]$Yes) {
    if ($Yes) { Write-StepLog "確認を省略（-Yes）: $Message"; return }
    $answer = Read-Host "$Message [y/N]"
    if ($answer -notin @('y', 'Y')) { throw '中止した' }
}

function Assert-Tool {
    if (-not (Get-Command az -ErrorAction SilentlyContinue)) { throw 'az が見つからない' }
    az bicep version *> $null
}

function Assert-ParamFile([string]$ParamFile) {
    if (-not (Test-Path -LiteralPath $ParamFile -PathType Leaf)) { throw "パラメータファイルがない: $ParamFile" }
}

# スクリプト管理の一時ディレクトリ。呼び出し側の finally で Remove-Item する
function Initialize-TempDir {
    $dir = Join-Path ([IO.Path]::GetTempPath()) "fdylab-$([guid]::NewGuid().ToString('N'))"
    New-Item -ItemType Directory -Path $dir | Out-Null
    Protect-Path $dir
    return $dir
}

# 現ユーザーだけが読み書きできる権限にする（Windows は継承を切って ACL を現ユーザーのみに。配下のファイルにも継承）
function Protect-Path([string]$Path) {
    if ($IsWindows) {
        $user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
        $grant = if (Test-Path -LiteralPath $Path -PathType Container) { "${user}:(OI)(CI)F" } else { "${user}:F" }
        icacls $Path /inheritance:r /grant:r $grant | Out-Null
    }
    elseif (Test-Path -LiteralPath $Path -PathType Container) {
        [IO.File]::SetUnixFileMode($Path, [IO.UnixFileMode]'UserRead, UserWrite, UserExecute')
    }
    else {
        [IO.File]::SetUnixFileMode($Path, [IO.UnixFileMode]'UserRead, UserWrite')
    }
}

# ログイン中のサブスクリプションを表示して確認する
function Confirm-Subscription([bool]$Yes) {
    $account = az account show -o json | ConvertFrom-Json
    Write-StepLog "サブスクリプション: $($account.name)（$($account.id)）"
    Confirm-Step 'このサブスクリプションで続行するか' $Yes
}

# bicepparam を JSON に変換し、パスと値（parameters）を返す
function Get-ParamValue([string]$ParamFile, [string]$TempDir) {
    $path = Join-Path $TempDir 'params.json'
    az bicep build-params --file $ParamFile --outfile $path --only-show-errors
    return @{ Path = $path; Values = (Get-Content -Raw -LiteralPath $path | ConvertFrom-Json).parameters }
}

# デプロイ出力の値。デプロイ記録がなければ空文字
function Get-DeploymentOutput([string]$Name) {
    $PSNativeCommandUseErrorActionPreference = $false
    $value = az deployment sub show -n $script:DeploymentName --query "properties.outputs.$Name.value" -o tsv 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $value) { return '' }
    return [string]$value
}

# RG 名：デプロイ出力を優先し、なければ main.bicep と同じ規則で導出（デプロイ途中失敗時も削除できるように）
function Resolve-RgName($Values) {
    $rg = Get-DeploymentOutput 'resourceGroupName'
    if (-not $rg) { $rg = "rg-$($Values.prefix.value)-$($Values.regionAbbr.value)" }
    return $rg
}

# 踏み台 VM の RG・VM 名。デプロイ出力を優先し、なければ main.bicep と同じ規則で導出
function Resolve-Vm([string]$ParamFile) {
    $rg = Get-DeploymentOutput 'resourceGroupName'
    $vm = Get-DeploymentOutput 'vmName'
    if (-not $rg -or -not $vm) {
        $tmp = Initialize-TempDir
        try {
            $values = (Get-ParamValue $ParamFile $tmp).Values
            $rg = Resolve-RgName $values
            $vm = "vm-$($values.prefix.value)-jump-$($values.regionAbbr.value)"
        }
        finally { Remove-Item -Recurse -Force -LiteralPath $tmp }
    }
    return @{ ResourceGroup = $rg; Name = $vm }
}

function Get-VmPowerState($Vm) {
    return [string](az vm get-instance-view -g $Vm.ResourceGroup -n $Vm.Name `
            --query "instanceView.statuses[?starts_with(code, 'PowerState/')].displayStatus | [0]" -o tsv)
}
