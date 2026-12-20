// 参考実装・デプロイ未検証・確認日 2026-12-20
// Log Analytics とワークスペースベースの Application Insights（取り込みはパブリック。AMPLS は使わない）
// 流用元：テンプレート 11 の modules-network-secured/application-insights.bicep（接続は foundry.bicep へ移設）
param location string
param logAnalyticsName string
param appInsightsName string
param logRetentionDays int
param logDailyQuotaGb string

var logAnalyticsSku = 'PerGB2018'
var appInsightsKind = 'web'
var appInsightsPublicIngestion = 'Enabled'

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  properties: {
    sku: {
      name: logAnalyticsSku
    }
    retentionInDays: logRetentionDays
    workspaceCapping: {
      dailyQuotaGb: json(logDailyQuotaGb)
    }
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: appInsightsKind
  properties: {
    Application_Type: appInsightsKind
    WorkspaceResourceId: logAnalytics.id
    publicNetworkAccessForIngestion: appInsightsPublicIngestion
    publicNetworkAccessForQuery: 'Enabled'
  }
}

output logAnalyticsId string = logAnalytics.id
output appInsightsName string = appInsights.name
