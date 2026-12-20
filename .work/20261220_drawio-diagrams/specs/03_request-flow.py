"""03 通信フロー：1 回の質問が、どの経路を、どの順で通るか（正本：docs/02_design.md §2.4、§4.4）。"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from drawio import Diagram  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "docs/diagrams/03_request-flow.drawio"


def h(s: str) -> str:
    """html=1 のラベルで < > & を文字として表示させる。"""
    return escape(s, quote=False)


d = Diagram("03 通信フロー", 1720, 1420)

# ヘッダー
d.text("title", "03 通信フロー：質問から回答まで", 30, 16, 900, 32, font_size=20, bold=True)
d.text("desc", "踏み台のブラウザーから送った 1 回の質問が、どの経路を、どの順で通って回答になるか（番号＝処理の順序）",
       30, 48, 1200, 22, font_size=12)
d.text("src", "正本：docs/02_design.md §2.4（F-03）、§4.4　／　更新日：2026-12-20", 30, 70, 900, 20,
       font_size=11, color="#666666")

# 自宅
d.container("home", "自宅", 30, 140, 200, 260, kind="external")
d.icon("learner", "user", "学習者", 106, 180, parent="home")
d.icon("pc", "pc", "自宅 PC", 106, 290, parent="home")
d.icon("portal", "portal", "Azure ポータル", 270, 180)

# Azure
d.container("azure", "Azure（Japan East）", 370, 140, 1040, 830, kind="azure")
d.icon("bastion", "bastion", "Bastion Developer\n（共有基盤）", 480, 180, parent="azure")

d.container("vnet", "vnet-fdylab-jpe　10.1.0.0/22", 400, 300, 640, 640, kind="vnet", icon="vnet", parent="azure")
d.container("sn_jump", "snet-jumpbox　10.1.2.0/27", 420, 330, 260, 170, kind="subnet", parent="vnet")
d.icon("vm", "vm", "vm-fdylab-jump-jpe\n（Edge でプレイグラウンド）", 510, 380, parent="sn_jump")
d.container("sn_pe", "snet-pe　10.1.1.0/24", 720, 330, 300, 250, kind="subnet", parent="vnet")
d.icon("pe_aif", "pe", "pep-fdylab-aif-jpe", 836, 370, parent="sn_pe")
d.icon("pe_kv", "pe", "pep-fdylab-kv-jpe", 836, 480, parent="sn_pe")
d.container("sn_agent", "snet-agent　10.1.0.0/24", 420, 660, 400, 250, kind="subnet", parent="vnet")
d.text("sn_agent_dlg", "委任：Microsoft.App/environments", 430, 880, 380, 22, font_size=10, color="#666666", parent="sn_agent")
d.icon("agent", "agent_service", "hosted agent\nagent-fdylab-sql\n（MAF ワークフロー）", 660, 700, parent="sn_agent")
d.box("agent_note", "エージェント内の処理\n・E1：同梱の用語集から定義を抽出\n・SQL を検証（SELECT のみ、単文、行数上限）\n"
      "・末尾に参照元（用語、テーブル、SQL）を付与", 430, 700, 180, 170, kind="note", parent="sn_agent", font_size=10)
d.icon("nat", "nat", "ng-fdylab-jpe", 1150, 790, parent="azure")
d.icon("pip", "pip", "pip-fdylab-ng-jpe（固定）", 1156, 866, size=36, parent="azure")

d.container("foundry", "Foundry アカウント（PNA 無効）<br>" + h("aif-fdylab-jpe-<sfx>"), 1080, 300, 300, 170,
            kind="foundry", icon="foundry", parent="azure")
d.icon("project", "foundry_project", "proj-fdylab-jpe\n（プレイグラウンド）", 1130, 360, parent="foundry")
d.icon("model", "models", "gpt-5.4-mini\n（Global Standard）", 1280, 360, parent="foundry")
d.icon("kv", "keyvault", h("Key Vault\nkv-fdylab-jpe-<sfx>（PNA 無効）\nsnowflake-pat"), 1130, 480, parent="azure")

# Snowflake
d.container("sf", "Snowflake（パブリック端点）", 1440, 720, 260, 220, kind="snowflake", icon="snowflake")
d.icon("mcp", "snowflake", "MCP サーバー FDYLAB_MCP\nSYSTEM_EXECUTE_SQL（read_only）", 1546, 790, parent="sf")
d.text("sf_np", "ネットワークポリシー：\nNAT の固定 PIP のみ許可（サービスユーザー）", 1450, 880, 240, 40, font_size=10,
       align="center", parent="sf")

# 矢印（呼び出し側 → 依存先）
d.edge("e1a", "pc", "portal", "HTTPS", kind="public", exit=(1, 0.5), entry=(0, 0.5), points=[(245, 314), (245, 204)])
d.edge("e1b", "portal", "bastion", "", kind="public", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e2", "bastion", "vm", "", kind="private", exit=(0, 0.85), entry=(0, 0.5), points=[(385, 221), (385, 404)])
d.text("lbl_rdp", "RDP", 390, 262, 32, 16, font_size=11)
d.edge("e3", "vm", "pe_aif", "HTTPS", kind="private", exit=(1, 0.3), entry=(0, 0.5))
d.edge("e_pl_aif", "pe_aif", "foundry", "Private Link", kind="private", exit=(1, 0.5), entry=(0, 0.553))
d.edge("e_pl_kv", "pe_kv", "kv", "Private Link", kind="private", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e4", "foundry", "agent", "Responses プロトコル", kind="flow", exit=(1, 0.5), entry=(1, 0.3),
       points=[(1395, 385), (1395, 714)])
d.edge("e5", "agent", "pe_kv", "HTTPS", kind="private", exit=(0.75, 0), entry=(0, 0.5),
       points=[(696, 630), (790, 630), (790, 504)])
d.edge("e6", "agent", "pe_aif", "HTTPS", kind="private", exit=(0.25, 0), entry=(0, 0.8),
       points=[(672, 605), (760, 605), (760, 408)])
d.edge("e7a", "agent", "nat", "外向き", kind="private", exit=(1, 0.8), entry=(0, 0.5), points=[(770, 738), (770, 814)])
d.edge("e7b", "nat", "mcp", "HTTPS（MCP + PAT）", kind="public", exit=(1, 0.5), entry=(0, 0.5))

# 番号
for cid, n, x, y in [("b1", 1, 236, 250), ("b2", 2, 392, 232), ("b3", 3, 610, 366), ("b4", 4, 1400, 540),
                     ("b5", 5, 724, 634), ("b6", 6, 690, 578), ("b8", 8, 716, 578), ("b7", 7, 1240, 788),
                     ("b9", 9, 440, 368)]:
    d.badge(cid, n, x, y)

# 凡例
d.legend(1440, 150, [("private", "閉域（VNet 内・PE 経由）"), ("public", "パブリック経由"),
                     ("flow", "論理的な呼び出し（経路は省略）")])
d.text("legend_n1", "橙の丸数字：処理の順序\n応答の矢印は描かない（⑨は応答）", 1440, 260, 260, 40, font_size=11)

# 番号ごとの説明表
TABLE_Y = 1000
COLS = [("No", 50), ("区間", 420), ("経路", 230), ("内容", 960)]
ROWS = [
    ("1", "学習者（自宅 PC）→ Azure ポータル → Bastion Developer", "パブリック（HTTPS）",
     "Azure ポータルから Bastion Developer で RDP 接続を開始"),
    ("2", "Bastion Developer → 踏み台 VM", "閉域（RDP）", "踏み台 VM とのセッションを確立（VM にパブリック IP なし）"),
    ("3", "踏み台のブラウザー → pep-fdylab-aif-jpe → Foundry（プロジェクト）", "閉域（HTTPS）",
     "プレイグラウンドで質問を送信"),
    ("4", "Foundry → hosted agent", "論理的な呼び出し", "Responses プロトコルで呼び出し。E1：同梱の用語集を読み込み、関連する定義を抽出"),
    ("5", "hosted agent → pep-fdylab-kv-jpe → Key Vault", "閉域（HTTPS）",
     "実行 ID（Entra Agent ID）で snowflake-pat を取得（初回のみ。以降はメモリに保持）"),
    ("6", "hosted agent → pep-fdylab-aif-jpe → gpt-5.4-mini", "閉域（HTTPS）",
     "E2：質問と用語定義から SQL を生成。生成した SQL を検証（SELECT のみ、単文、行数上限）"),
    ("7", "hosted agent → NAT Gateway（固定 PIP）→ Snowflake MCP サーバー", "パブリック（NAT 経由）",
     "tools/call SYSTEM_EXECUTE_SQL（Bearer PAT）で照会。ネットワークポリシーが NAT の PIP のみ許可"),
    ("8", "hosted agent → pep-fdylab-aif-jpe → gpt-5.4-mini", "閉域（HTTPS）",
     "E3：照会結果と用語定義から要約を生成し、末尾に参照元（用語、テーブル、SQL）を付与"),
    ("9", "hosted agent → Foundry → 踏み台のブラウザー", "（応答）", "回答をプレイグラウンドに表示"),
]
ROW_H = 28
d.text("tbl_title", "番号ごとの説明", 30, TABLE_Y - 34, 400, 26, font_size=14, bold=True)
x = 30
for ci, (name, w) in enumerate(COLS):
    d.box(f"th{ci}", name, x, TABLE_Y, w, ROW_H, kind="info", font_size=11, bold=True)
    for ri, row in enumerate(ROWS):
        y = TABLE_Y + ROW_H * (ri + 1)
        if ci == 0:
            d.box(f"td{ri}_{ci}", "", x, y, w, ROW_H, kind="info")
            d.badge(f"tb{ri}", row[0], x + (w - 22) / 2, y + 3)
        else:
            d.box(f"td{ri}_{ci}", row[ci], x, y, w, ROW_H, kind="info", font_size=11)
    x += w

d.save(OUT)
print(OUT)
