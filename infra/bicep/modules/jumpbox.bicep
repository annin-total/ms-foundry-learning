// 参考実装・デプロイ未検証・確認日 2026-12-20
// 踏み台 VM（Windows、パブリック IP なし）と Bastion Developer（専用サブネット・PIP 不要）
// テンプレート 11 にはないため追加（改変点 #3）
param location string
param vnetId string
param jumpboxSubnetId string
param vmName string
param vmComputerName string
param vmOsDiskName string
param vmNicName string
param vmSize string
param vmImageSku string
param vmAdminUsername string
@secure()
param vmAdminPassword string
param bastionName string

var vmImageReference = {
  publisher: 'MicrosoftWindowsServer'
  offer: 'WindowsServer'
  sku: vmImageSku
  version: 'latest'
}
var vmOsDiskSizeGb = 32
var vmOsDiskType = 'StandardSSD_LRS'
var bastionSku = 'Developer'

resource nic 'Microsoft.Network/networkInterfaces@2025-05-01' = {
  name: vmNicName
  location: location
  properties: {
    ipConfigurations: [
      {
        name: 'ipconfig1'
        properties: {
          subnet: { id: jumpboxSubnetId }
          privateIPAllocationMethod: 'Dynamic'
        }
      }
    ]
  }
}

resource vm 'Microsoft.Compute/virtualMachines@2024-11-01' = {
  name: vmName
  location: location
  properties: {
    hardwareProfile: {
      vmSize: vmSize
    }
    // computerName を省略するとリソース名（15 文字超）が使われ作成に失敗する
    osProfile: {
      computerName: vmComputerName
      adminUsername: vmAdminUsername
      adminPassword: vmAdminPassword
    }
    storageProfile: {
      imageReference: vmImageReference
      osDisk: {
        name: vmOsDiskName
        createOption: 'FromImage'
        diskSizeGB: vmOsDiskSizeGb
        deleteOption: 'Delete'
        managedDisk: {
          storageAccountType: vmOsDiskType
        }
      }
    }
    networkProfile: {
      networkInterfaces: [
        {
          id: nic.id
          properties: {
            deleteOption: 'Delete'
          }
        }
      ]
    }
  }
}

resource bastion 'Microsoft.Network/bastionHosts@2025-05-01' = {
  name: bastionName
  location: location
  sku: {
    name: bastionSku
  }
  properties: {
    virtualNetwork: { id: vnetId }
  }
}

output vmName string = vm.name
