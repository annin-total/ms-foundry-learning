// 参考実装・デプロイ未検証・確認日 2026-12-20
// Key Vault（PNA 無効・RBAC 認可・消去保護なし）、PE、診断設定
// 流用元：テンプレート 11 の modules-network-secured/private-endpoint-and-dns.bicep（PE・ゾーングループの形）。Key Vault 本体は追加
param location string
param keyVaultName string
param keyVaultSoftDeleteRetentionDays int
param peSubnetId string
param keyVaultPeName string
param privateDnsZoneId string
param logAnalyticsId string
param diagnosticSettingName string

var keyVaultSku = 'standard'
var keyVaultEnableRbac = true
var keyVaultPublicNetworkAccess = 'Disabled'
var keyVaultNetworkAcls = {
  defaultAction: 'Deny'
  bypass: 'None'
}
var keyVaultDiagCategories = ['AuditEvent']

// enablePurgeProtection は一度有効にすると戻せず、パージ不可で名前が塞がるため指定しない
resource keyVault 'Microsoft.KeyVault/vaults@2024-11-01' = {
  name: keyVaultName
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: {
      family: 'A'
      name: keyVaultSku
    }
    enableRbacAuthorization: keyVaultEnableRbac
    softDeleteRetentionInDays: keyVaultSoftDeleteRetentionDays
    publicNetworkAccess: keyVaultPublicNetworkAccess
    networkAcls: keyVaultNetworkAcls
  }
}

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2025-05-01' = {
  name: keyVaultPeName
  location: location
  properties: {
    subnet: { id: peSubnetId }
    privateLinkServiceConnections: [
      {
        name: keyVaultPeName
        properties: {
          privateLinkServiceId: keyVault.id
          groupIds: ['vault']
        }
      }
    ]
  }
}

resource dnsZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2025-05-01' = {
  parent: privateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: replace(last(split(privateDnsZoneId, '/')), '.', '-')
        properties: { privateDnsZoneId: privateDnsZoneId }
      }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: keyVault
  name: diagnosticSettingName
  properties: {
    workspaceId: logAnalyticsId
    logs: [for category in keyVaultDiagCategories: { category: category, enabled: true }]
  }
}

output keyVaultName string = keyVault.name
output keyVaultUri string = keyVault.properties.vaultUri
output keyVaultId string = keyVault.id
