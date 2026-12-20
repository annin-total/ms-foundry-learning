# 参考実装・デプロイ未検証・確認日 2026-12-20
#Requires -Version 7.4
# 踏み台 VM の起動と電源状態の確認（起動済みでもそのまま成功する）
# 使い方: ./scripts/vm-start.ps1 [-ParamFile <path>] [-Yes]
[CmdletBinding()]
param(
    [string]$ParamFile = '',
    [switch]$Yes
)
. (Join-Path $PSScriptRoot 'lib/common.ps1')

if (-not $ParamFile) { $ParamFile = $script:DefaultParamFile }
Assert-ParamFile $ParamFile
Assert-Tool
$vm = Resolve-Vm $ParamFile
Write-StepLog "現在の状態: $(Get-VmPowerState $vm)"
Confirm-Step "踏み台 VM $($vm.Name) を起動するか" $Yes
az vm start -g $vm.ResourceGroup -n $vm.Name -o none
Write-StepLog "起動後の状態: $(Get-VmPowerState $vm)（接続はポータルの Bastion から）"
