// 参考実装・デプロイ未検証・確認日 2026-12-20
// サブスクリプションスコープの予算アラート（通知のみ。RG を削除しても残る）
// テンプレート 11 にはないため追加。形式は Learn の quick-create-budget-bicep に準拠
targetScope = 'subscription'

param prefix string
param budgetAmounts int[]
param budgetStartDate string
param budgetContactEmails string[]

var budgetNames = [for amount in budgetAmounts: 'budget-${prefix}-${amount}']
var budgetTimeGrain = 'Monthly'
var budgetNotifications = {
  actual80: { thresholdType: 'Actual', threshold: 80 }
  actual100: { thresholdType: 'Actual', threshold: 100 }
  forecasted100: { thresholdType: 'Forecasted', threshold: 100 }
}

resource budgets 'Microsoft.Consumption/budgets@2023-11-01' = [
  for (amount, i) in budgetAmounts: {
    name: budgetNames[i]
    properties: {
      category: 'Cost'
      amount: amount
      timeGrain: budgetTimeGrain
      timePeriod: {
        startDate: budgetStartDate
      }
      notifications: toObject(
        items(budgetNotifications),
        item => item.key,
        item => {
          enabled: true
          operator: 'GreaterThan'
          threshold: item.value.threshold
          thresholdType: item.value.thresholdType
          contactEmails: budgetContactEmails
        }
      )
    }
  }
]
