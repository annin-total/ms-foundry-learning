// 参考実装・デプロイ未検証・確認日 2026-12-20
// Private DNS ゾーン 4 個（Foundry 3、Key Vault 1）と VNet リンク
// 流用元：テンプレート 11 の modules-network-secured/private-endpoint-and-dns.bicep（ゾーンとリンク）。既存ゾーンの分岐は削除
param vnetId string
param vnetName string

var foundryZoneNames = [
  'privatelink.cognitiveservices.azure.com'
  'privatelink.openai.azure.com'
  'privatelink.services.ai.azure.com'
]
var keyVaultZoneName = 'privatelink.vaultcore.azure.net'
var privateDnsZoneNames = concat(foundryZoneNames, [keyVaultZoneName])
var dnsVnetLinkName = 'link-${vnetName}'
var dnsRegistrationEnabled = false

resource zones 'Microsoft.Network/privateDnsZones@2024-06-01' = [
  for zoneName in privateDnsZoneNames: {
    name: zoneName
    location: 'global'
  }
]

resource links 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [
  for (zoneName, i) in privateDnsZoneNames: {
    parent: zones[i]
    name: dnsVnetLinkName
    location: 'global'
    properties: {
      virtualNetwork: { id: vnetId }
      registrationEnabled: dnsRegistrationEnabled
    }
  }
]

output foundryZoneIds string[] = [for i in range(0, length(foundryZoneNames)): zones[i].id]
output keyVaultZoneId string = zones[length(foundryZoneNames)].id
