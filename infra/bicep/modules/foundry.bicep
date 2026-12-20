// 参考実装・デプロイ未検証・確認日 2026-12-20
// Foundry アカウント（PNA 無効・ネットワーク注入・Agent 365 テレメトリ無効）、PE、プロジェクト、モデル、App Insights 接続、診断設定
// 流用元：テンプレート 11 の modules-network-secured/ai-account-identity.bicep（アカウント・モデル）、
//         private-endpoint-and-dns.bicep（PE・ゾーングループ）、application-insights.bicep（接続）、main.bicep（プロジェクト）
param location string
param aiAccountName string
param projectName string
param agentSubnetId string
param peSubnetId string
param aiAccountPeName string
param privateDnsZoneIds string[]
param appInsightsName string
param logAnalyticsId string
param diagnosticSettingName string
param modelName string
param modelFormat string
param modelVersion string
param modelSkuName string
param modelCapacity int

var aiAccountKind = 'AIServices'
var aiAccountSku = 'S0'
var aiAccountIdentityType = 'SystemAssigned'
var aiAccountPublicNetworkAccess = 'Disabled'
var aiAccountNetworkAcls = {
  defaultAction: 'Deny'
  virtualNetworkRules: []
  ipRules: []
  bypass: 'AzureServices'
}
var aiAccountNetworkInjections = [
  {
    scenario: 'agent'
    subnetArmId: agentSubnetId
    useMicrosoftManagedNetwork: false
  }
]
var a365LoggingEnabled = false
var allowProjectManagement = true
var disableLocalAuth = false
var modelDeploymentName = modelName
var appInsightsConnectionName = '${aiAccountName}-appinsights'
var appInsightsConnectionAuthType = 'ApiKey'
var aiAccountDiagCategories = ['Audit', 'RequestResponse']

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

resource account 'Microsoft.CognitiveServices/accounts@2026-03-15-preview' = {
  name: aiAccountName
  location: location
  kind: aiAccountKind
  sku: {
    name: aiAccountSku
  }
  identity: {
    type: aiAccountIdentityType
  }
  properties: {
    allowProjectManagement: allowProjectManagement
    customSubDomainName: aiAccountName
    networkAcls: aiAccountNetworkAcls
    publicNetworkAccess: aiAccountPublicNetworkAccess
    networkInjections: aiAccountNetworkInjections
    // Bicep の型定義（0.50 時点）に未収載だが、API 2026-03-15-preview の公式例にあるプロパティ
    #disable-next-line BCP037
    a365LoggingEnabled: a365LoggingEnabled
    disableLocalAuth: disableLocalAuth
  }
}

resource modelDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-04-01-preview' = {
  parent: account
  name: modelDeploymentName
  sku: {
    name: modelSkuName
    capacity: modelCapacity
  }
  properties: {
    model: {
      name: modelName
      format: modelFormat
      version: modelVersion
    }
  }
}

// テンプレート 11 と同じく、モデルデプロイの完了後に PE を作る（アカウントへの同時更新を避ける）
resource privateEndpoint 'Microsoft.Network/privateEndpoints@2025-05-01' = {
  name: aiAccountPeName
  location: location
  properties: {
    subnet: { id: peSubnetId }
    privateLinkServiceConnections: [
      {
        name: aiAccountPeName
        properties: {
          privateLinkServiceId: account.id
          groupIds: ['account']
        }
      }
    ]
  }
  dependsOn: [
    modelDeployment
  ]
}

resource dnsZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2025-05-01' = {
  parent: privateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      for zoneId in privateDnsZoneIds: {
        name: replace(last(split(zoneId, '/')), '.', '-')
        properties: { privateDnsZoneId: zoneId }
      }
    ]
  }
}

// テンプレート 11 と同じく、PE（ゾーングループ）の完了後にプロジェクトを作る
resource project 'Microsoft.CognitiveServices/accounts/projects@2025-04-01-preview' = {
  parent: account
  name: projectName
  location: location
  identity: {
    type: aiAccountIdentityType
  }
  properties: {}
  dependsOn: [
    dnsZoneGroup
  ]
}

// 接続があるとプラットフォームが hosted agent に APPLICATIONINSIGHTS_CONNECTION_STRING を注入する
resource appInsightsConnection 'Microsoft.CognitiveServices/accounts/connections@2025-04-01-preview' = {
  parent: account
  name: appInsightsConnectionName
  properties: {
    category: 'AppInsights'
    target: appInsights.id
    authType: appInsightsConnectionAuthType
    isSharedToAll: true
    credentials: {
      key: appInsights.properties.ConnectionString
    }
    metadata: {
      ApiType: 'Azure'
      ResourceId: appInsights.id
    }
  }
  dependsOn: [
    project
  ]
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: account
  name: diagnosticSettingName
  properties: {
    workspaceId: logAnalyticsId
    logs: [for category in aiAccountDiagCategories: { category: category, enabled: true }]
  }
}

output aiAccountName string = account.name
output projectName string = project.name
output projectResourceId string = project.id
output projectEndpoint string = 'https://${aiAccountName}.services.ai.azure.com/api/projects/${projectName}'
