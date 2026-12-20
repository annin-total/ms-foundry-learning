"""02 ネットワーク：どこに何を置き、どこが閉域でどこがパブリックか（正本 docs/02_design.md §2.3、§4.1〜4.6、§4.8）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from drawio import Diagram  # noqa: E402

SFX = "&lt;sfx&gt;"  # html=1 のラベルで <sfx> がタグとして消えないよう二重エスケープする
NAT_PIP = "&lt;nat-pip&gt;"
OUT = HERE.parents[2] / "docs/diagrams/02_network.drawio"

d = Diagram("02_network", 1900, 1260)


def _icon_right(cid: str, key: str, label: str, x: float, y: float, parent: str, w: float = 170) -> None:
    """下からの線と重ならないよう、ラベルをアイコンの右に置く。"""
    d.icon(cid, key, "", x, y, parent=parent)
    d.text(f"{cid}__lbl", label, x + 54, y - 6, w, 60, font_size=11, parent=parent)


d.text("title", "02 ネットワーク", 30, 16, 700, 30, font_size=20, bold=True)
d.text("desc", "どこに何を置き、どこが閉域でどこがパブリックか。名前解決の手順は 04、通信の順序は 03 を参照", 30, 48, 1000, 22)
d.text("src", "正本：docs/02_design.md §2.3（F-02）、§4.1〜4.6、§4.8　／　更新日：2026-12-20", 30, 72, 1000, 22,
       font_size=11, color="#666666")

# 自宅・管理プレーン
d.container("home", "自宅", 30, 120, 180, 150, kind="external")
d.icon("pc", "pc", "自宅 PC", 96, 170, parent="home")
d.container("mgmt", "Azure 管理プレーン（パブリック）", 240, 120, 640, 150, kind="external")
d.box("arm", "Azure Resource Manager\n（Entra ID 認証・RBAC）", 270, 165, 230, 60, kind="home", parent="mgmt")
_icon_right("portal", "portal", "Azure ポータル", 620, 160, parent="mgmt", w=120)

# Azure
d.container("azure", "Azure（Japan East）", 240, 290, 1240, 940, kind="azure")
d.container("rg", "rg-fdylab-jpe", 260, 330, 1200, 880, kind="rg", icon="rg", parent="azure")
_icon_right("foundry", "foundry", f"Foundry アカウント\naif-fdylab-jpe-{SFX}\nPNA 無効・ネットワーク注入", 676, 380,
            parent="rg")
_icon_right("kv", "keyvault", f"Key Vault\nkv-fdylab-jpe-{SFX}\nPNA 無効", 916, 380, parent="rg")
d.icon("bastion", "bastion", "Bastion Developer\nbas-fdylab-jpe\n（共有基盤）", 306, 1040, parent="rg")

# VNet とサブネット
d.container("vnet", "vnet-fdylab-jpe　10.1.0.0/22", 400, 480, 700, 710, kind="vnet", icon="vnet", parent="rg")
d.container("snet_pe", "snet-pe　10.1.1.0/24", 420, 525, 660, 190,
            kind="subnet", icon="subnet", parent="vnet")
d.text("snet_pe_attr", "NSG：nsg-fdylab-pe-jpe", 745, 528, 185, 22, bold=True, parent="snet_pe")
d.icon("nsg_pe", "nsg", "", 1044, 531, size=28, parent="snet_pe")
_icon_right("pe_aif", "pe", "pep-fdylab-aif-jpe", 676, 600, parent="snet_pe", w=150)
_icon_right("pe_kv", "pe", "pep-fdylab-kv-jpe", 916, 600, parent="snet_pe", w=150)
d.text("nsg_pe_rule", "受信：VirtualNetwork から\n443 のみ許可、他は拒否", 432, 668, 185, 36, font_size=10,
       color="#555555", parent="snet_pe")

d.container("snet_agent", "snet-agent　10.1.0.0/24", 420, 745, 660, 180,
            kind="subnet", icon="subnet", parent="vnet")
d.text("snet_agent_attr", "委任：Microsoft.App/environments\nNSG なし", 850, 748, 225, 36, font_size=11,
       bold=True, parent="snet_agent")
d.icon("agent", "agent_service", "hosted agent\n（マイクロ VM・データプロキシ）", 790, 810, parent="snet_agent")

d.container("snet_jump", "snet-jumpbox　10.1.2.0/27", 420, 955, 660, 215,
            kind="subnet", icon="subnet", parent="vnet")
d.text("snet_jump_attr", "NSG：nsg-fdylab-jumpbox-jpe", 745, 958, 260, 22, bold=True, parent="snet_jump")
d.icon("nsg_jump", "nsg", "", 1044, 961, size=28, parent="snet_jump")
d.icon("vm", "vm", "vm-fdylab-jump-jpe\n（パブリック IP なし）", 664, 1040, parent="snet_jump")
d.text("nsg_jump_rule", "受信：snet-agent からは拒否\nインターネットからの受信許可なし", 840, 1110, 230, 40, font_size=10,
       color="#555555", parent="snet_jump")

# NAT・PIP・DNS
d.icon("nat", "nat", "NAT Gateway\nng-fdylab-jpe", 1150, 1052, parent="rg")
d.icon("pip", "pip", f"パブリック IP（静的）\npip-fdylab-ng-jpe\n{NAT_PIP}", 1290, 1052, parent="rg")
d.container("dns", "Private DNS ゾーン × 4（Global）", 1130, 560, 310, 200, kind="group", icon="dns_zone", parent="rg")
for i, zone in enumerate(["privatelink.cognitiveservices.azure.com", "privatelink.openai.azure.com",
                          "privatelink.services.ai.azure.com", "privatelink.vaultcore.azure.net"]):
    d.text(f"zone{i}", f"・{zone}", 1140, 595 + 26 * i, 295, 24, font_size=11, parent="dns")
d.text("dns_note", "vnet-fdylab-jpe にリンク・自動登録無効", 1140, 704, 295, 40, font_size=10, color="#555555",
       parent="dns")

# パブリック端点・注記
d.container("public", "パブリック端点（インターネット）", 1520, 820, 340, 360, kind="external")
d.icon("snowflake", "snowflake", f"Snowflake エンドポイント\nネットワークポリシーで\n{NAT_PIP} のみ許可", 1666, 870,
       parent="public")
d.icon("ingest", "appi", "Application Insights\n取り込み端点", 1666, 1052, parent="public")

d.box("inbound", "外部からの受け口：なし\n・VM・VNet にパブリック IP・受信許可規則なし\n"
      "・RDP は Bastion Developer（Microsoft 管理の共有基盤）経由のみ\n・Foundry・Key Vault は PNA 無効、PE 経由のみ",
      1520, 470, 340, 110, kind="note", font_size=11)
d.box("egress", "NAT：外向きのみ（受信なし）\nUDR なし、既定の送信アクセスは使わない", 1520, 600, 340, 50, kind="note",
      font_size=11)

# 線
d.edge("e_pc_arm", "pc", "arm", "Bicep・az CLI", kind="mgmt", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e_pc_portal", "pc", "portal", "HTTPS", kind="mgmt", exit=(1, 0.85), entry=(0.5, 1),
       points=[(225, 211), (225, 250), (644, 250)])
d.edge("e_portal_bas", "portal", "bastion", "", kind="mgmt", exit=(0, 0.5), entry=(0, 0.5),
       points=[(560, 184), (560, 280), (200, 280), (200, 1064)])
d.edge("e_bas_vm", "bastion", "vm", "RDP", kind="private", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e_vm_peaif", "vm", "pe_aif", "", kind="private", exit=(0.5, 0), entry=(0.25, 1))
d.edge("e_vm_pekv", "vm", "pe_kv", "", kind="private", exit=(1, 0.25), entry=(0.75, 1),
       points=[(1090, 1052), (1090, 738), (952, 738)])
d.edge("e_agent_peaif", "agent", "pe_aif", "", kind="private", exit=(0.25, 0), entry=(0.75, 1),
       points=[(802, 730), (712, 730)])
d.edge("e_agent_pekv", "agent", "pe_kv", "", kind="private", exit=(0.75, 0), entry=(0.25, 1),
       points=[(826, 730), (928, 730)])
d.edge("e_peaif_f", "pe_aif", "foundry", "", kind="private", exit=(0.5, 0), entry=(0.5, 1))
d.edge("e_pekv_kv", "pe_kv", "kv", "", kind="private", exit=(0.5, 0), entry=(0.5, 1))
d.edge("e_agent_nat", "agent", "nat", "外向き", kind="private", exit=(1, 0.5), entry=(0.5, 0),
       points=[(1174, 834)])
d.edge("e_vm_nat", "vm", "nat", "外向き", kind="private", exit=(1, 0.75), entry=(0, 0.5))
d.edge("e_nat_pip", "nat", "pip", "", kind="link", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e_pip_sf", "pip", "snowflake", "MCP + PAT（HTTPS）", kind="public", exit=(0.5, 0), entry=(0, 0.5),
       points=[(1314, 894)])
d.edge("e_pip_ingest", "pip", "ingest", "テレメトリ", kind="public", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e_dns_vnet", "dns", "vnet", "", kind="link", exit=(0, 0.5), entry=(1, 0.2))

d.legend(1520, 120, [
    ("private", "閉域（VNet 内・PE 経由）"),
    ("public", "パブリック経由"),
    ("mgmt", "管理操作（ARM・ポータル）"),
    ("link", "関連付け・リンク"),
])

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.save(OUT)
    print(OUT)
