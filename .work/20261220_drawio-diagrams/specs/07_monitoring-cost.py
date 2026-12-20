"""07 監視・コスト管理（正本：docs/02_design.md §10、§11）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from drawio import ICONS, Diagram  # noqa: E402

OUT = HERE.parents[2] / "docs/diagrams/07_monitoring-cost.drawio"
ICONS["diag"] = "Azure_Public_Service_Icons/monitor/00008-icon-service-Diagnostics-Settings.svg"
ICONS["email"] = "microsoft-icon-vault_icons-png-256px/Office 365 Email.png"
ICONS["warehouse"] = "microsoft-icon-vault_icons-png-256px/Data Warehouse.png"


def h(s: str) -> str:
    """プレースホルダーの山括弧を HTML ラベルで消えないようにする。"""
    return s.replace("<", "&lt;").replace(">", "&gt;")


d = Diagram("07_monitoring-cost", 1720, 1060)

# ヘッダー
d.text("title", "07 監視・コスト管理", 40, 16, 600, 30, font_size=20, bold=True)
d.text("desc", "何がどこに記録され（テレメトリ・診断設定）、費用をどこで見張るか（予算アラート・Resource Monitor）",
       40, 46, 1000, 22, font_size=12)
d.text("src", "正本：docs/02_design.md §10、§11　／　更新日：2026-12-20", 40, 68, 800, 20, font_size=11, color="#666666")
d.legend(1170, 8, [("trace", "テレメトリ・診断ログ"), ("public", "パブリック経由"), ("flow", "監視・通知・停止")])
d.text("lg_q", "【要確認】は未検証", 1440, 30, 200, 22, font_size=11, color="#A4262C")

# ===== パブリック端点 =====
d.container("pub", "パブリック端点（インターネット）", 260, 100, 420, 96, kind="external")
d.box("ingest", "App Insights の取り込み端点\n（Azure 側のパブリック端点。\nVNet からは外向きのみ）", 294, 128, 200, 58, kind="home", font_size=11, parent="pub")

# ===== Azure サブスクリプション =====
d.container("sub", "Azure サブスクリプション", 40, 220, 1060, 800, kind="azure", icon="subscription")
d.container("rg", "rg-fdylab-jpe", 60, 260, 1020, 486, kind="rg", icon="rg")

# テレメトリの流れ（上段）
d.text("tl_h", "テレメトリ（OpenTelemetry）", 80, 296, 260, 20, font_size=12, bold=True, parent="rg")
d.icon("agent", "agent_service", "hosted agent\nagent-fdylab-sql", 110, 340, 48, parent="rg")
d.icon("nat", "nat", "NAT Gateway\nng-fdylab-jpe\n（固定 PIP）", 370, 340, 48, parent="rg")
d.icon("appi", "appi", "", 890, 340, 48, parent="rg")
d.text("appi_l", "Application Insights\nappi-fdylab-jpe\n（ワークスペースベース）", 944, 334, 134, 60, font_size=11, parent="rg")
d.icon("law", "law", "", 890, 550, 48, parent="rg")
d.text("law_l", "Log Analytics\nlog-fdylab-jpe", 944, 554, 134, 40, font_size=11, parent="rg")

d.edge("t1", "agent", "nat", label="HTTPS", kind="trace")
d.edge("t2", "nat", "ingest", kind="public", exit=(0.5, 0), entry=(0.5, 1))
d.text("t2_l", "HTTPS", 400, 300, 60, 20, font_size=11, color="#D83B01", parent="rg")
d.edge("t3", "ingest", "appi", kind="trace", exit=(1, 0.5), entry=(0.5, 0), points=[(914, 157)])
d.edge("t4", "appi", "law", label="格納", kind="trace")

d.box("span", "スパン：要求スパン、E1〜E3 の子スパン\n"
      "（fdylab.e1.glossary／fdylab.e2a.sqlgen／\n fdylab.e2b.mcp／fdylab.e3.summarize）、\n"
      "モデル・MCP・Key Vault の依存関係スパン\n"
      "属性：質問 ID、ステップ名、所要時間、結果行数、\nSQL のハッシュ、エラー種別\n"
      "<b>記録しない</b>：PAT・ヘッダー・SQL 本文",
      80, 450, 330, 140, kind="info", font_size=10, parent="rg")
d.box("law_info", "格納テーブル：AppRequests・AppDependencies・\nAppExceptions・AppTraces\n"
      "（独自スパンの格納先は【要確認：Q-44】）\n保持 30 日／無料枠 5 GB/月以内を目安\n日次上限 既定 0.2 GB/日（パラメータ）",
      560, 656, 360, 76, kind="info", font_size=10, parent="rg")

# 診断設定
d.icon("dg_icon", "diag", "", 470, 464, 24, parent="rg")
d.text("dg_h", "診断設定 → log-fdylab-jpe", 500, 462, 260, 28, font_size=12, bold=True, parent="rg")
d.icon("aif", "foundry", "", 470, 550, 48, parent="rg")
d.text("aif_l", h("Foundry アカウント\naif-fdylab-jpe-<sfx>"), 524, 554, 140, 40, font_size=11, parent="rg")
d.icon("kv", "keyvault", h("Key Vault\nkv-fdylab-jpe-<sfx>"), 690, 550, 48, parent="rg")
d.edge("dg1", "aif", "law", label="監査・要求ログ", kind="trace", exit=(0.5, 1), entry=(0.5, 1),
       points=[(494, 640), (914, 640)])
d.edge("dg2", "kv", "law", label="監査ログ", kind="trace", exit=(1, 0.5), entry=(0, 0.5))
d.edge("dg3", "nat", "law", label="メトリック（任意）", kind="trace", exit=(1, 0.75), entry=(0, 0.2),
       points=[(440, 376), (440, 520), (860, 520), (860, 559.6)])
d.text("dg_vm", "踏み台 VM：診断設定なし（不採用）", 80, 600, 300, 20, font_size=10, color="#666666", parent="rg")

# 予算アラート（サブスクリプションスコープ）
d.text("bd_h", "予算アラート（サブスクリプションスコープ。main.bicep で作成）", 80, 760, 600, 20, font_size=12, bold=True, parent="sub")
d.text("bd1_l", "budget-fdylab-5000\n5,000 円／月", 90, 804, 160, 40, font_size=11, align="right", parent="sub")
d.icon("bd1", "budget", "", 260, 800, 48, parent="sub")
d.text("bd2_l", "budget-fdylab-10000\n10,000 円／月", 90, 874, 160, 40, font_size=11, align="right", parent="sub")
d.icon("bd2", "budget", "", 260, 870, 48, parent="sub")
d.icon("mail", "email", h("メール通知\n<notify-email>"), 560, 835, 48, parent="sub")
d.edge("m1", "bd1", "mail", kind="flow", exit=(1, 0.5), entry=(0, 0.3))
d.edge("m2", "bd2", "mail", kind="flow", exit=(1, 0.5), entry=(0, 0.7))
d.text("bd_cond", "通知条件（2 段とも）：実績 80%・100%、予測 100%", 630, 844, 420, 30, font_size=11, parent="sub")
d.box("bd_note", "通知のみで自動停止しない。異常時は全削除（§12.4）で止める",
      80, 960, 700, 30, kind="note", font_size=11, parent="sub")

# ===== Snowflake =====
d.container("sf", "Snowflake（Enterprise トライアル）", 1130, 220, 560, 610, kind="snowflake", icon="snowflake")
d.box("rm", "Resource Monitor\nFDYLAB_RM", 1170, 300, 200, 56, kind="sf", font_size=12, bold=True, parent="sf")
d.icon("wh", "warehouse", "ウェアハウス FDYLAB_WH\nX-Small（1 クレジット/時）", 1530, 304, 48, parent="sf")
d.edge("rm_wh", "rm", "wh", label="監視・Suspend", kind="flow")
d.box("rm_info", "クレジット上限：既定 5（パラメータ）\n"
      "50%・80%：Notify\n100%：Suspend\n110%：Suspend Immediate",
      1170, 390, 240, 90, kind="info", font_size=11, parent="sf")
d.box("wh_info", "AUTO_SUSPEND=60（60 秒で自動停止）\nAUTO_RESUME=TRUE\n秒課金、再開時は最低 1 分",
      1430, 390, 240, 90, kind="info", font_size=11, parent="sf")

d.box("budgets", "アカウントの Budgets\nCortex Analyst を使う場合のみ（任意）\n（Resource Monitor はウェアハウスのみが対象）",
      1170, 520, 500, 60, kind="note", font_size=11, parent="sf")
d.box("trial", "トライアル：無償残高 400 USD から消費\n期限 2027-01-19。残高と期限は Snowsight で確認",
      1170, 610, 500, 50, kind="info", font_size=11, parent="sf")
d.box("sf_check", "<b>Snowflake 側の確認（Snowsight）</b>\n"
      "・送信元 IP：INFORMATION_SCHEMA.LOGIN_HISTORY_BY_USER の CLIENT_IP\n"
      "・ネットワークポリシー：SHOW PARAMETERS／DESC NETWORK RULE\n"
      "・実行 SQL：QUERY_HISTORY\n"
      "・クレジット：Resource Monitor、ウェアハウスの使用量",
      1170, 690, 500, 110, kind="info", font_size=11, parent="sf")

d.save(OUT)
print(OUT)
