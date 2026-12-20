"""04 名前解決：閉域リソースの名前がなぜ PE の IP になるか（正本：docs/02_design.md §4.6、§4.7）。"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from drawio import Diagram  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "docs/diagrams/04_dns.drawio"


def h(s: str) -> str:
    """html=1 のラベルで < > & を文字として表示させる。"""
    return escape(s, quote=False)


d = Diagram("04 名前解決", 1720, 1400)

# ヘッダー
d.text("title", "04 名前解決：閉域リソースの名前が PE の IP になる仕組み", 30, 16, 1000, 32, font_size=20, bold=True)
d.text("desc", "VNet 内（踏み台 VM・hosted agent）から引いた名前が、Private DNS ゾーンで PE のプライベート IP に解決される流れと、"
       "パブリック解決・自宅 PC との対比", 30, 48, 1400, 22, font_size=12)
d.text("src", "正本：docs/02_design.md §4.6、§4.7（F-04）　／　更新日：2026-12-20", 30, 70, 900, 20,
       font_size=11, color="#666666")

# Azure
d.container("azure", "Azure（Japan East）", 30, 140, 1130, 860, kind="azure")
d.container("vnet", "vnet-fdylab-jpe　10.1.0.0/22（DNS 設定：Azure 既定）", 60, 180, 660, 400,
            kind="vnet", icon="vnet", parent="azure")
d.container("clients", "クライアント", 80, 220, 400, 340, kind="group", parent="vnet")
d.container("sn_jump", "snet-jumpbox", 95, 255, 175, 285, kind="subnet", parent="clients")
d.icon("vm", "vm", "踏み台 VM\nvm-fdylab-jump-jpe", 158, 330, parent="sn_jump")
d.container("sn_agent", "snet-agent", 290, 255, 175, 285, kind="subnet", parent="clients")
d.icon("agent", "agent_service", "hosted agent\n（マイクロ VM・\nデータプロキシ）", 353, 330, parent="sn_agent")
d.container("sn_pe", "snet-pe", 500, 220, 200, 340, kind="subnet", parent="vnet")
d.icon("pe_aif", "pe", "pep-fdylab-aif-jpe\n10.1.1.x", 576, 270, parent="sn_pe")
d.icon("pe_kv", "pe", "pep-fdylab-kv-jpe\n10.1.1.y", 576, 420, parent="sn_pe")

d.icon("foundry", "foundry", h("Foundry アカウント\naif-fdylab-jpe-<sfx>\n（PNA 無効）"), 900, 270, parent="azure")
d.icon("kv", "keyvault", h("Key Vault\nkv-fdylab-jpe-<sfx>\n（PNA 無効）"), 900, 420, parent="azure")

d.box("azdns", "Azure DNS\n168.63.129.16", 180, 650, 200, 60, kind="jump", parent="azure", bold=True)

d.container("zones", "Private DNS ゾーン（4 個）", 60, 790, 1080, 190,
            kind="group", icon="dns_zone", parent="azure")
ZONES = [
    ("z_ai", "privatelink.services.ai.azure.com", "A：ACCOUNT → 10.1.1.x", 80),
    ("z_cog", "privatelink.cognitiveservices.azure.com", "対象：Foundry アカウント", 345),
    ("z_oai", "privatelink.openai.azure.com", "対象：Foundry（OpenAI 互換端点）", 610),
    ("z_kv", "privatelink.vaultcore.azure.net", "A：KEYVAULT → 10.1.1.y", 875),
]
for cid, zone, rec, zx in ZONES:
    d.box(cid, f"<b>{zone}</b>\n{rec}", zx, 840, 250, 70, kind="info", parent="zones", font_size=10)
d.text("zones_note", "4 個とも vnet-fdylab-jpe にリンク（自動登録は無効）。Foundry 用 3 個は pep-fdylab-aif-jpe、Key Vault 用 1 個は pep-fdylab-kv-jpe の DNS ゾーングループ",
       80, 925, 1040, 40, font_size=11, color="#666666", parent="zones")

# パブリック
d.container("internet", "インターネット（パブリック）", 1200, 360, 490, 640, kind="external")
d.box("pubdns", "<b>パブリック DNS</b>\nACCOUNT.services.ai.azure.com\n→ CNAME ACCOUNT.privatelink.services.ai.azure.com",
      1230, 640, 430, 80, kind="info", parent="internet", font_size=11)
d.container("sf", "Snowflake（パブリック端点）", 1230, 790, 430, 180, kind="snowflake", icon="snowflake",
            parent="internet")
d.icon("sf_ep", "snowflake", "SNOWFLAKE_ACCOUNT_URL\nパブリック IP に解決", 1421, 840, parent="sf")

d.container("home", "自宅", 1200, 150, 490, 200, kind="external")
d.icon("pc", "pc", "自宅 PC", 1296, 270, parent="home")

# 矢印（問い合わせ側 → 問い合わせ先）
d.edge("q_client", "clients", "azdns", "", kind="private", exit=(0.5, 1), entry=(0.5, 0))
d.edge("q_pub", "azdns", "pubdns", "CNAME の解決／通常のパブリック解決", kind="public", exit=(1, 0.5), entry=(0, 0.5))
d.edge("q_ai", "azdns", "z_ai", "", kind="private", exit=(0.65, 1), entry=(0.92, 0))
d.edge("q_kv", "azdns", "z_kv", "", kind="private", exit=(0.9, 1), entry=(0.5, 0), points=[(360, 760), (1000, 760)])
d.edge("pl_aif", "pe_aif", "foundry", "Private Link", kind="private", exit=(1, 0.5), entry=(0, 0.5))
d.edge("pl_kv", "pe_kv", "kv", "Private Link", kind="private", exit=(1, 0.5), entry=(0, 0.5))
d.edge("vnet_link", "zones", "vnet", "VNet リンク", kind="link", exit=(0.963, 0), entry=(1, 0.95),
       points=[(1100, 560)])
d.edge("home_dns", "pc", "pubdns", "同じ名前を問い合わせ", kind="public", exit=(1, 0.5), entry=(0.75, 0),
       points=[(1552, 294)])
d.edge("home_conn", "pc", "foundry", "× 接続拒否（PNA 無効）", kind="public", exit=(0, 0.5), entry=(1, 0.5))

# 番号
for cid, n, x, y in [("b1", 1, 282, 610), ("b4", 4, 308, 610), ("b6", 6, 334, 610),
                     ("b2", 2, 560, 650), ("b7", 7, 586, 650),
                     ("b3", 3, 280, 740), ("b5", 5, 600, 734)]:
    d.badge(cid, n, x, y)

# 凡例
d.legend(30, 1030, [("private", "閉域（VNet 内・Azure 内部）"), ("public", "パブリック経由"),
                    ("link", "VNet リンク（関連付け）")])
d.text("legend_n", "橙の丸数字：問い合わせの順序（応答の矢印は描かない）\n"
       "大文字（ACCOUNT、KEYVAULT、SNOWFLAKE_ACCOUNT_URL）はプレースホルダー",
       30, 1140, 420, 40, font_size=11)

# 手順の説明
STEPS = [
    ("1", "クライアント → Azure DNS：ACCOUNT.services.ai.azure.com を問い合わせ"),
    ("2", "Azure DNS → パブリック DNS：CNAME ACCOUNT.privatelink.services.ai.azure.com を得る"),
    ("3", "Azure DNS → VNet にリンクした privatelink.services.ai.azure.com：A レコード 10.1.1.x（PE のプライベート IP）をクライアントへ返す"),
    ("4", "クライアント → Azure DNS：KEYVAULT.vault.azure.net を問い合わせ"),
    ("5", "Azure DNS → privatelink.vaultcore.azure.net：A レコード 10.1.1.y をクライアントへ返す"),
    ("6", "クライアント → Azure DNS：SNOWFLAKE_ACCOUNT_URL を問い合わせ"),
    ("7", "Azure DNS → パブリック DNS：通常のパブリック解決。Snowflake のパブリック IP を返す（接続は NAT 経由）"),
]
SX, SY, ROW_H = 480, 1030, 28
d.text("steps_title", "手順", SX, SY - 4, 200, 24, font_size=14, bold=True)
for i, (n, desc) in enumerate(STEPS):
    y = SY + 24 + ROW_H * i
    d.badge(f"sb{i}", n, SX, y + 3)
    d.text(f"sd{i}", desc, SX + 30, y, 820, ROW_H, font_size=11)

# 対比表
CX, CY = 480, SY + 24 + ROW_H * len(STEPS) + 20
COLS = [("名前", 260), ("VNet 内（踏み台・hosted agent）から", 470), ("自宅 PC から", 470)]
ROWS = [
    ("ACCOUNT.services.ai.azure.com", "10.1.1.x（PE）に解決し、閉域で接続", "パブリック側の解決結果。PNA 無効のため接続は拒否"),
    ("KEYVAULT.vault.azure.net", "10.1.1.y（PE）に解決し、閉域で接続", "パブリック側の解決結果。PNA 無効のため接続は拒否"),
    ("SNOWFLAKE_ACCOUNT_URL", "パブリック IP に解決し、NAT の固定 PIP 経由で接続",
     "パブリック IP に解決（Snowsight へは人のユーザーで直接接続）"),
]
x = CX
for ci, (name, w) in enumerate(COLS):
    d.box(f"ch{ci}", name, x, CY, w, ROW_H, kind="info", font_size=11, bold=True)
    for ri, row in enumerate(ROWS):
        d.box(f"cd{ri}_{ci}", row[ci], x, CY + ROW_H * (ri + 1), w, ROW_H, kind="info", font_size=11)
    x += w

d.save(OUT)
print(OUT)
