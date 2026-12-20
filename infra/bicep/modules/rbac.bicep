// 参考実装・デプロイ未検証・確認日 2026-12-20
// 学習者のロール割り当て（Foundry Project Manager をプロジェクト、Key Vault Secrets Officer を Key Vault に）
// hosted agent の実行 ID へのロールはデプロイ後に deploy-agent が付与する（ここでは作らない）
param learnerObjectId string
param aiAccountName string
param projectName string
param keyVaultName string

var roleIdFoundryProjectManager = 'eadc314b-1a2d-4efa-be10-5d325db5065e'
var roleIdKeyVaultSecretsOfficer = 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'

resource account 'Microsoft.CognitiveServices/accounts@2025-04-01-preview' existing = {
  name: aiAccountName
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-04-01-preview' existing = {
  parent: account
  name: projectName
}

resource keyVault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: keyVaultName
}

resource learnerProjectManager 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: project
  name: guid(project.id, learnerObjectId, roleIdFoundryProjectManager)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleIdFoundryProjectManager)
    principalId: learnerObjectId
    principalType: 'User'
  }
}

resource learnerSecretsOfficer 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: keyVault
  name: guid(keyVault.id, learnerObjectId, roleIdKeyVaultSecretsOfficer)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleIdKeyVaultSecretsOfficer)
    principalId: learnerObjectId
    principalType: 'User'
  }
}
