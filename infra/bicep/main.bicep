// 参考実装・デプロイ未検証・確認日 2026-12-20
// 閉域 Microsoft Foundry 体験学習環境の一括作成（サブスクリプションスコープ。RG・予算も作成）
// 基点：microsoft-foundry/foundry-samples の infrastructure/infrastructure-setup-bicep/11-private-network-basic-vnet
//       （MIT、commit 17cd7b5b39412c4afb6f5805fd6ecd7f6ee12629）。改変点は NOTICE.md
targetScope = 'subscription'

// ---- param:（params/main.bicepparam で指定）----
@description('名前のプレフィックス（P-GEN-001）')
@maxLength(6)
param prefix string

@description('デプロイ先リージョン（P-GEN-002）')
param location string

@description('リージョン略称（P-GEN-003）')
param regionAbbr string

@description('グローバル一意名の接尾辞。英小文字・数字 1〜10 文字（P-GEN-004）。空値の検出は deploy スクリプトが行う')
@maxLength(10)
param suffix string

@description('VNet アドレス空間（P-NET-002）')
param vnetAddressPrefix string

@description('snet-agent のアドレス（P-NET-005）')
param agentSubnetPrefix string

@description('snet-pe のアドレス（P-NET-009）')
param peSubnetPrefix string

@description('snet-jumpbox のアドレス（P-NET-013）')
param jumpboxSubnetPrefix string

@description('Log Analytics の保持日数（P-MON-003）')
param logRetentionDays int

@description('Log Analytics の日次上限 GB（P-MON-004）')
param logDailyQuotaGb string

@description('モデル名（P-AIF-016）')
param modelName string

@description('モデル形式（P-AIF-017）')
param modelFormat string

@description('モデルの版（P-AIF-018）')
param modelVersion string

@description('デプロイ種別（P-AIF-019）')
param modelSkuName string

@description('容量（千 TPM。P-AIF-020）')
param modelCapacity int

@description('Key Vault のソフトデリート保持日数（P-KV-006）')
@minValue(7)
@maxValue(90)
param keyVaultSoftDeleteRetentionDays int

@description('踏み台 VM のサイズ（P-VM-003）')
param vmSize string

@description('踏み台 VM のイメージ SKU（P-VM-004）')
param vmImageSku string

@description('踏み台 VM のローカル管理者ユーザー名（P-VM-007）')
param vmAdminUsername string

@description('予算の金額（円／月。P-COST-001、P-COST-002）')
param budgetAmounts int[]

@description('予算の開始日（当月 1 日。P-COST-004）')
param budgetStartDate string = '${utcNow('yyyy-MM')}-01'

// ---- rtparam:（deploy スクリプトが実行時に渡す。ファイルに書かない）----
@description('踏み台 VM のローカル管理者パスワード（P-VM-008）。長さ・複雑性の検証は deploy スクリプトが行う')
@secure()
@maxLength(123)
param vmAdminPassword string

@description('学習者の Entra objectId（P-RBAC-001）')
param learnerObjectId string

@description('予算の通知先メールアドレス（P-COST-006）')
param budgetContactEmails string[]

// ---- var:（名前は prefix・regionAbbr・suffix から導出）----
var resourceGroupName = 'rg-${prefix}-${regionAbbr}'
var resourceGroupTags = {
  managedBy: prefix
}
var vnetName = 'vnet-${prefix}-${regionAbbr}'
var natGatewayName = 'ng-${prefix}-${regionAbbr}'
var natPublicIpName = 'pip-${prefix}-ng-${regionAbbr}'
var jumpboxNsgName = 'nsg-${prefix}-jumpbox-${regionAbbr}'
var peNsgName = 'nsg-${prefix}-pe-${regionAbbr}'
var logAnalyticsName = 'log-${prefix}-${regionAbbr}'
var appInsightsName = 'appi-${prefix}-${regionAbbr}'
var diagnosticSettingName = 'diag-${prefix}-${regionAbbr}'
var aiAccountName = 'aif-${prefix}-${regionAbbr}-${suffix}'
var aiAccountPeName = 'pep-${prefix}-aif-${regionAbbr}'
var projectName = 'proj-${prefix}-${regionAbbr}'
var keyVaultName = 'kv-${prefix}-${regionAbbr}-${suffix}'
var keyVaultPeName = 'pep-${prefix}-kv-${regionAbbr}'
var vmName = 'vm-${prefix}-jump-${regionAbbr}'
var vmComputerName = 'vm${prefix}jump'
var vmOsDiskName = 'osdisk-${prefix}-jump-${regionAbbr}'
var vmNicName = 'nic-${prefix}-jump-${regionAbbr}'
var bastionName = 'bas-${prefix}-${regionAbbr}'

// destroy は削除前にこのタグを検証し、一致しない RG は消さない
resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: resourceGroupTags
}

module network 'modules/network.bicep' = {
  scope: rg
  params: {
    location: location
    vnetName: vnetName
    vnetAddressPrefix: vnetAddressPrefix
    agentSubnetPrefix: agentSubnetPrefix
    peSubnetPrefix: peSubnetPrefix
    jumpboxSubnetPrefix: jumpboxSubnetPrefix
    natGatewayName: natGatewayName
    natPublicIpName: natPublicIpName
    jumpboxNsgName: jumpboxNsgName
    peNsgName: peNsgName
  }
}

module dns 'modules/dns.bicep' = {
  scope: rg
  params: {
    vnetId: network.outputs.vnetId
    vnetName: vnetName
  }
}

module monitoring 'modules/monitoring.bicep' = {
  scope: rg
  params: {
    location: location
    logAnalyticsName: logAnalyticsName
    appInsightsName: appInsightsName
    logRetentionDays: logRetentionDays
    logDailyQuotaGb: logDailyQuotaGb
  }
}

module foundry 'modules/foundry.bicep' = {
  scope: rg
  params: {
    location: location
    aiAccountName: aiAccountName
    projectName: projectName
    agentSubnetId: network.outputs.agentSubnetId
    peSubnetId: network.outputs.peSubnetId
    aiAccountPeName: aiAccountPeName
    privateDnsZoneIds: dns.outputs.foundryZoneIds
    appInsightsName: monitoring.outputs.appInsightsName
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    diagnosticSettingName: diagnosticSettingName
    modelName: modelName
    modelFormat: modelFormat
    modelVersion: modelVersion
    modelSkuName: modelSkuName
    modelCapacity: modelCapacity
  }
}

module keyVault 'modules/keyvault.bicep' = {
  scope: rg
  params: {
    location: location
    keyVaultName: keyVaultName
    keyVaultSoftDeleteRetentionDays: keyVaultSoftDeleteRetentionDays
    peSubnetId: network.outputs.peSubnetId
    keyVaultPeName: keyVaultPeName
    privateDnsZoneId: dns.outputs.keyVaultZoneId
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    diagnosticSettingName: diagnosticSettingName
  }
}

module jumpbox 'modules/jumpbox.bicep' = {
  scope: rg
  params: {
    location: location
    vnetId: network.outputs.vnetId
    jumpboxSubnetId: network.outputs.jumpboxSubnetId
    vmName: vmName
    vmComputerName: vmComputerName
    vmOsDiskName: vmOsDiskName
    vmNicName: vmNicName
    vmSize: vmSize
    vmImageSku: vmImageSku
    vmAdminUsername: vmAdminUsername
    vmAdminPassword: vmAdminPassword
    bastionName: bastionName
  }
}

module rbac 'modules/rbac.bicep' = {
  scope: rg
  params: {
    learnerObjectId: learnerObjectId
    aiAccountName: foundry.outputs.aiAccountName
    projectName: foundry.outputs.projectName
    keyVaultName: keyVault.outputs.keyVaultName
  }
}

module budget 'modules/budget.bicep' = {
  params: {
    prefix: prefix
    budgetAmounts: budgetAmounts
    budgetStartDate: budgetStartDate
    budgetContactEmails: budgetContactEmails
  }
}

// ---- output:（スクリプトが az deployment sub show で取得）----
output natPublicIp string = network.outputs.natPublicIp
output resourceGroupName string = rg.name
output aiAccountName string = foundry.outputs.aiAccountName
output projectName string = foundry.outputs.projectName
output projectEndpoint string = foundry.outputs.projectEndpoint
output projectResourceId string = foundry.outputs.projectResourceId
output keyVaultName string = keyVault.outputs.keyVaultName
output keyVaultUri string = keyVault.outputs.keyVaultUri
output keyVaultId string = keyVault.outputs.keyVaultId
output vmName string = jumpbox.outputs.vmName
