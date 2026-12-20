# 参考実装・デプロイ未検証・確認日 2026-12-20
#Requires -Version 7.4
# 踏み台 VM の割り当て解除と電源状態の確認（OS の停止だけでは課金が続くため deallocate する）
# 使い方: ./scripts/vm-stop.ps1 [-ParamFile <path>] [-Yes]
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
Confirm-Step "踏み台 VM $($vm.Name) を割り当て解除するか" $Yes
az vm deallocate -g $vm.ResourceGroup -n $vm.Name -o none
$state = Get-VmPowerState $vm
Write-StepLog "停止後の状態: $state"
if ($state -ne 'VM deallocated') { throw "割り当て解除になっていない（$state）" }
