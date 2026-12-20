// 参考実装・デプロイ未検証・確認日 2026-12-20
// VNet・3 サブネット・NSG 2 個・NAT Gateway・パブリック IP
// 流用元：テンプレート 11 の modules-network-secured/vnet.bicep（snet-agent の委任）。NAT・NSG・snet-jumpbox は追加
param location string
param vnetName string
param vnetAddressPrefix string
param agentSubnetPrefix string
param peSubnetPrefix string
param jumpboxSubnetPrefix string
param natGatewayName string
param natPublicIpName string
param jumpboxNsgName string
param peNsgName string

var agentSubnetName = 'snet-agent'
var peSubnetName = 'snet-pe'
var jumpboxSubnetName = 'snet-jumpbox'
var agentSubnetDelegation = 'Microsoft.App/environments'
var peSubnetPrivateEndpointNetworkPolicies = 'Enabled'
var defaultOutboundAccess = false
var natGatewaySku = 'Standard'
var natIdleTimeoutMinutes = 4
var natPublicIpSku = 'Standard'

// エージェントのサンドボックスから踏み台への横移動を防ぐ。Bastion Developer の RDP は送信元が異なるため影響しない
var jumpboxNsgRules = [
  {
    name: 'Deny-Agent-Inbound'
    properties: {
      priority: 100
      direction: 'Inbound'
      access: 'Deny'
      protocol: '*'
      sourceAddressPrefix: agentSubnetPrefix
      sourcePortRange: '*'
      destinationAddressPrefix: '*'
      destinationPortRange: '*'
    }
  }
]
var peNsgRules = [
  {
    name: 'Allow-Vnet-Https'
    properties: {
      priority: 100
      direction: 'Inbound'
      access: 'Allow'
      protocol: 'Tcp'
      sourceAddressPrefix: 'VirtualNetwork'
      sourcePortRange: '*'
      destinationAddressPrefix: 'VirtualNetwork'
      destinationPortRange: '443'
    }
  }
  {
    name: 'Deny-All-Inbound'
    properties: {
      priority: 4000
      direction: 'Inbound'
      access: 'Deny'
      protocol: '*'
      sourceAddressPrefix: '*'
      sourcePortRange: '*'
      destinationAddressPrefix: '*'
      destinationPortRange: '*'
    }
  }
]

resource jumpboxNsg 'Microsoft.Network/networkSecurityGroups@2025-05-01' = {
  name: jumpboxNsgName
  location: location
  properties: {
    securityRules: jumpboxNsgRules
  }
}

resource peNsg 'Microsoft.Network/networkSecurityGroups@2025-05-01' = {
  name: peNsgName
  location: location
  properties: {
    securityRules: peNsgRules
  }
}

resource natPublicIp 'Microsoft.Network/publicIPAddresses@2025-05-01' = {
  name: natPublicIpName
  location: location
  sku: {
    name: natPublicIpSku
  }
  properties: {
    publicIPAddressVersion: 'IPv4'
    publicIPAllocationMethod: 'Static'
  }
}

resource natGateway 'Microsoft.Network/natGateways@2025-05-01' = {
  name: natGatewayName
  location: location
  sku: {
    name: natGatewaySku
  }
  properties: {
    idleTimeoutInMinutes: natIdleTimeoutMinutes
    publicIpAddresses: [
      { id: natPublicIp.id }
    ]
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2025-05-01' = {
  name: vnetName
  location: location
  properties: {
    addressSpace: {
      addressPrefixes: [vnetAddressPrefix]
    }
    subnets: [
      {
        name: agentSubnetName
        properties: {
          addressPrefix: agentSubnetPrefix
          defaultOutboundAccess: defaultOutboundAccess
          natGateway: { id: natGateway.id }
          delegations: [
            {
              name: agentSubnetDelegation
              properties: {
                serviceName: agentSubnetDelegation
              }
            }
          ]
        }
      }
      {
        name: peSubnetName
        properties: {
          addressPrefix: peSubnetPrefix
          defaultOutboundAccess: defaultOutboundAccess
          privateEndpointNetworkPolicies: peSubnetPrivateEndpointNetworkPolicies
          networkSecurityGroup: { id: peNsg.id }
        }
      }
      {
        name: jumpboxSubnetName
        properties: {
          addressPrefix: jumpboxSubnetPrefix
          defaultOutboundAccess: defaultOutboundAccess
          natGateway: { id: natGateway.id }
          networkSecurityGroup: { id: jumpboxNsg.id }
        }
      }
    ]
  }
}

output vnetId string = vnet.id
output agentSubnetId string = '${vnet.id}/subnets/${agentSubnetName}'
output peSubnetId string = '${vnet.id}/subnets/${peSubnetName}'
output jumpboxSubnetId string = '${vnet.id}/subnets/${jumpboxSubnetName}'
output natPublicIp string = natPublicIp.properties.ipAddress
