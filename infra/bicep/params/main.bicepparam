// 参考実装・デプロイ未検証・確認日 2026-12-20
// 既定値はパラメータシート（docs/04_parameters/parameter-sheet.md）の param: の値
using '../main.bicep'

param prefix = 'fdylab'
param location = 'japaneast'
param regionAbbr = 'jpe'

// 構築ごとの値のため環境変数 FDYLAB_SUFFIX から読む（英小文字・数字 1〜10 文字。再作成時は変える）
param suffix = readEnvironmentVariable('FDYLAB_SUFFIX', '')

// アドレス。「172 or 192」系のアドレスエラー時（IC-02）は 4 行とも予備値に差し替える
param vnetAddressPrefix = '10.1.0.0/22' // 予備：'172.16.0.0/22'
param agentSubnetPrefix = '10.1.0.0/24' // 予備：'172.16.0.0/24'
param peSubnetPrefix = '10.1.1.0/24' // 予備：'172.16.1.0/24'
param jumpboxSubnetPrefix = '10.1.2.0/27' // 予備：'172.16.2.0/27'

param logRetentionDays = 30
param logDailyQuotaGb = '0.2'

param modelName = 'gpt-5.4-mini'
param modelFormat = 'OpenAI'
param modelVersion = '2026-03-17'
param modelSkuName = 'GlobalStandard'
param modelCapacity = 30

param keyVaultSoftDeleteRetentionDays = 7

param vmSize = 'Standard_B2s'
param vmImageSku = '2022-datacenter-smalldisk-g2'
param vmAdminUsername = 'fdylabadmin'

// budgetStartDate は省略（main.bicep の既定値＝当月 1 日）
param budgetAmounts = [
  5000
  10000
]

// rtparam:（秘密・個人の値）は空のまま。deploy スクリプトが実行時に別の JSON パラメータで上書きする
// （本ファイルだけで直接デプロイすると、パスワードの最小長などで検証エラーになる）
param vmAdminPassword = ''
param learnerObjectId = ''
param budgetContactEmails = []
