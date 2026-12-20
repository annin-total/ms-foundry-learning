"""01 全体像：誰が何を使い、どの境界にどの構成要素があるか（正本 docs/02_design.md §2.1、§2.2、§3）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from drawio import Diagram  # noqa: E402

SFX = "&lt;sfx&gt;"  # html=1 のラベルで <sfx> がタグとして消えないよう二重エスケープする
OUT = HERE.parents[2] / "docs/diagrams/01_context.drawio"

d = Diagram("01_context", 1640, 1060)

d.text("title", "01 全体像（コンテキスト）", 30, 16, 700, 30, font_size=20, bold=True)
d.text("desc", "誰が何を使い、どの境界にどの構成要素があるか。ネットワークの詳細は 02、通信の順序は 03 を参照", 30, 48, 900, 22)
d.text("src", "正本：docs/02_design.md §2.1、§2.2（F-01）、§3　／　更新日：2026-12-20", 30, 72, 900, 22,
       font_size=11, color="#666666")

# 自宅
d.container("home", "自宅（外部）", 30, 300, 180, 250, kind="external")
d.icon("learner", "user", "学習者", 96, 345, parent="home")
d.icon("pc", "pc", "自宅 PC", 96, 450, parent="home")

# Azure
d.container("azure", "Azure（Japan East）", 250, 120, 1000, 840, kind="azure")
d.icon("bastion", "bastion", "Bastion Developer\nbas-fdylab-jpe", 290, 450, parent="azure")
d.icon("vm", "vm", "踏み台 VM\nvm-fdylab-jump-jpe\n（Windows・ブラウザー）", 430, 450, parent="azure")

d.container("foundry", f"Foundry アカウント　aif-fdylab-jpe-{SFX}（PNA 無効）", 560, 170, 670, 530,
            kind="foundry", icon="foundry", parent="azure")
d.container("project", "Foundry プロジェクト　proj-fdylab-jpe", 580, 220, 630, 300,
            kind="group", icon="foundry_project", parent="foundry")
d.icon("playground", "portal", "プレイグラウンド", 610, 326, parent="project")
d.box("agent", "", 740, 300, 260, 100, kind="step", parent="project")
d.icon("agent_icon", "agent_service", "", 752, 326, parent="agent")
d.text("agent_txt", "hosted agent\nagent-fdylab-sql\nMAF ワークフロー\nE1 用語集 → E2 照会 → E3 要約",
       808, 305, 188, 90, font_size=11, parent="agent")
d.icon("glossary", "markdown", "同梱の用語集・\nデータ定義（Markdown）", 1090, 410, parent="project")

d.icon("model", "models", "モデルデプロイ\ngpt-5.4-mini\n（Global Standard）", 766, 580, parent="foundry")
d.box("caphost", "capability host\n（プラットフォーム管理）", 1070, 590, 150, 44, kind="info", font_size=11,
      parent="foundry")

d.icon("kv", "keyvault", f"Key Vault\nkv-fdylab-jpe-{SFX}（PNA 無効）\nシークレット snowflake-pat", 903, 770, parent="azure")

d.container("mon", "監視", 1040, 730, 190, 225, kind="group", parent="azure")
d.icon("appi", "appi", "Application Insights\nappi-fdylab-jpe", 1066, 780, parent="mon")
d.icon("law", "law", "Log Analytics\nlog-fdylab-jpe", 1160, 860, size=40, parent="mon")

# Snowflake
d.container("sf", "Snowflake（Enterprise トライアル）", 1290, 170, 320, 500, kind="snowflake", icon="snowflake")
d.icon("mcp", "snowflake", "管理 MCP サーバー\nFDYLAB_DB.AGENT.FDYLAB_MCP\nSYSTEM_EXECUTE_SQL（read_only）", 1426, 306,
       parent="sf")
d.box("wh", "ウェアハウス\nFDYLAB_WH", 1380, 440, 140, 44, kind="sf", parent="sf")
d.icon("sample", "snowflake_db", "サンプルデータ\nSNOWFLAKE_SAMPLE_DATA.TPCH_SF1", 1426, 540, parent="sf")

# 線
d.edge("e_learner", "learner", "pc", "操作", kind="flow", exit=(0, 0.5), entry=(0, 0.5), points=[(70, 369), (70, 474)])
d.edge("e_pc_bas", "pc", "bastion", "HTTPS\n（ポータル）", kind="public")
d.edge("e_bas_vm", "bastion", "vm", "RDP", kind="private")
d.edge("e_vm_pg", "vm", "playground", "HTTPS\n（PE 経由）", kind="private", points=[(540, 474), (540, 350)])
d.edge("e_pg_agent", "playground", "agent", "呼び出し", kind="flow")
d.edge("e_agent_gl", "agent", "glossary", "読み込み", kind="flow", exit=(1, 0.8), entry=(0.5, 0))
d.edge("e_agent_model", "agent", "model", "推論（PE 経由）", kind="private", exit=(0.19, 1), entry=(0.5, 0))
d.edge("e_agent_kv", "agent", "kv", "実行 ID でシークレット取得\n（PE 経由）", kind="private", exit=(0.72, 1), entry=(0.5, 0))
d.edge("e_agent_mcp", "agent", "mcp", "MCP over HTTPS + PAT\n（NAT 経由）", kind="public", exit=(1, 0.3), entry=(0, 0.5))
d.edge("e_agent_appi", "agent", "appi", "トレース", kind="trace", exit=(1, 0.95), entry=(0.5, 0),
       points=[(1020, 395), (1020, 705), (1090, 705)])
d.edge("e_appi_law", "appi", "law", "格納", kind="trace", exit=(1, 0.5), entry=(0.5, 0))
d.edge("e_mcp_wh", "mcp", "wh", "SQL 実行", kind="flow", exit=(1, 0.5), entry=(1, 0.5), points=[(1580, 330), (1580, 462)])
d.edge("e_wh_sample", "wh", "sample", "照会", kind="flow")

d.legend(1290, 700, [
    ("private", "閉域（VNet 内・PE 経由）"),
    ("public", "パブリック経由"),
    ("trace", "テレメトリ"),
    ("flow", "論理的な呼び出し"),
])

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.save(OUT)
    print(OUT)
