"""06 ワークフロー：hosted agent 内の MAF ワークフロー（docs/02_design.md §8、F-05）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))

import drawio  # noqa: E402
from drawio import Diagram  # noqa: E402

OUT = HERE.parents[2] / "docs/diagrams/06_workflow.drawio"

# 任意ステップ（Cortex Analyst）用の線種・箱。共有ヘルパーは編集せず、この図だけで追加する
drawio.EDGE_STYLES["optional"] = "strokeColor=#333333;strokeWidth=1.5;dashed=1;dashPattern=2 3;"
drawio.BOX_STYLES["optional"] = "rounded=1;arcSize=12;strokeColor=#5C9BD5;fillColor=#FFFFFF;dashed=1;dashPattern=2 3;"

d = Diagram("06 ワークフロー", 1560, 1100)

# ヘッダー
d.text("title", "06 ワークフロー（hosted agent 内の MAF ワークフロー）", 40, 20, 900, 30, font_size=20, bold=True)
d.text("desc", "1 回の質問を E1 用語集参照 → E2a SQL 生成 → SQL 検証 → E2b MCP 照会 → E3 要約 の順に処理し、"
       "失敗時は再試行またはエラー応答に分岐する", 40, 52, 1000, 22)
d.text("src", "正本：docs/02_design.md §8（F-05）　／　更新日：2026-12-20", 40, 76, 600, 20, font_size=11, color="#666666")

# hosted agent の枠
d.container("agent", "hosted agent（MAF ワークフロー、Python）　全体の上限 240 秒（WORKFLOW_TIMEOUT_SEC）",
            40, 120, 1010, 900, kind="foundry", icon="agent_service")

FX, FW = 600, 250  # 主経路の列
RX, RW = 300, 220  # 再試行・エラーの列

d.box("start", "開始：質問テキスト\n（プレイグラウンドの自由文）", FX, 165, FW, 50, kind="terminal", parent="agent")
d.box("e1", "<b>E1 用語集参照</b>\n同梱 Markdown から関連定義を抽出\n文字列一致（モデル不使用）", FX, 255, FW, 74, parent="agent")
d.box("e2a", "<b>E2a SQL 生成</b>\n入力：質問・E1 の定義・tables.md\n出力：SQL 1 文（JSON）　30 秒", FX, 375, FW, 74,
      parent="agent")
d.box("verify", "SQL 検証\nSELECT のみ・単文・\n行数上限", FX, 490, FW, 110, kind="decision", parent="agent")
d.box("e2b", "<b>E2b MCP 照会</b>\nSYSTEM_EXECUTE_SQL\n50 秒（query_timeout 45＋通信 5）", FX, 645, FW, 80, parent="agent")
d.box("e3", "<b>E3 要約</b>\n回答本文と参照元　30 秒\n失敗時は 1 回再試行 → 結果表を返す", FX, 790, FW, 80, parent="agent")
d.box("done", "出力：Markdown の回答\n（本文・結果表・参照元）", FX, 930, FW, 54, kind="terminal", parent="agent")

d.box("retry", "SQL エラー\n再生成は 1 回まで", RX, 495, RW, 100, kind="decision", parent="agent")
d.box("err", "<b>エラー応答</b>\n原因と次の操作を提示\n（詳細はトレースに記録）", RX, 715, RW, 70, kind="error", parent="agent")

d.box("cortex", "<b>E2' Cortex Analyst</b>\n（任意。R-F06）\n同じ MCP サーバーの\nCORTEX_ANALYST_MESSAGE", 60, 490, 200, 100,
      kind="optional", parent="agent", font_size=11)

d.icon("md", "markdown", "用語集・データ定義\nglossary.md／tables.md\n（パッケージに同梱）", 925, 262, 44, parent="agent")
d.box("note_retry", "<b>E2b の再実行は合計 1 回</b>\n・SQL エラー：再生成後に再実行\n・接続失敗・タイムアウト：再実行\n"
      "・401：PAT を再取得して再実行\n・再実行後も 401、または 403：\n　即時エラー応答",
      865, 890, 180, 115, kind="note", parent="agent", font_size=10)

# 外部依存
d.container("fdy", "Foundry", 1310, 345, 200, 145, kind="foundry")
d.icon("model", "models", "モデルデプロイ\ngpt-5.4-mini", 1386, 388, 48, parent="fdy")
d.icon("kv", "keyvault", "Key Vault\nkv-fdylab-jpe-&lt;sfx&gt;\nsnowflake-pat", 1136, 540, 48)
d.container("sf", "Snowflake", 1090, 650, 280, 165, kind="snowflake")
d.icon("mcp", "snowflake", "管理 MCP サーバー FDYLAB_MCP\nSYSTEM_EXECUTE_SQL（read_only）\n（任意）CORTEX_ANALYST_MESSAGE",
       1206, 681, 48, parent="sf")

# 主経路
d.edge("s_e1", "start", "e1")
d.edge("e1_e2a", "e1", "e2a")
d.edge("e2a_v", "e2a", "verify")
d.edge("v_e2b", "verify", "e2b", "合格")
d.edge("e2b_e3", "e2b", "e3", "成功")
d.edge("e3_done", "e3", "done")

# 再試行・エラー
d.edge("v_retry", "verify", "retry", "不合格", exit=(0, 0.5), entry=(1, 0.5))
d.edge("e2b_retry", "e2b", "retry", "SQL エラー", exit=(0, 0.3), entry=(0.75, 0.75))
d.edge("retry_e2a", "retry", "e2a", "再試行可", exit=(0.5, 0), entry=(0, 0.5))
d.edge("retry_err", "retry", "err", "上限到達", exit=(0.5, 1), entry=(0.5, 0))
d.edge("e2b_err", "e2b", "err", "認証・接続", exit=(0, 0.85), entry=(1, 0.5))
d.edge("err_done", "err", "done", exit=(0.5, 1), entry=(0, 0.5))

# 任意：Cortex Analyst
d.edge("e1_cx", "e1", "cortex", "WORKFLOW_MODE=cortex_analyst", kind="optional", exit=(0, 0.5), entry=(0.5, 0))
d.edge("cx_e3", "cortex", "e3", kind="optional", exit=(0.5, 1), entry=(0, 0.25))

# 外部依存への呼び出し
d.edge("e1_md", "e1", "md", "参照", exit=(1, 0.5))
d.edge("e2a_model", "e2a", "model", kind="private", exit=(1, 0.5), entry=(0, 0.5))
d.edge("e2b_kv", "e2b", "kv", kind="private", exit=(1, 0.25), entry=(0, 0.5), points=[(1070, 665), (1070, 564)])
d.edge("e2b_mcp", "e2b", "mcp", kind="public", exit=(1, 0.75), entry=(0, 0.5))
d.edge("e3_model", "e3", "model", "要約", kind="private", exit=(1, 0.75), entry=(1, 0.5),
       points=[(1530, 850), (1530, 412)])
d.text("lbl_model", "SQL 生成（構造化出力）", 1080, 388, 200, 18, font_size=11)
d.text("lbl_kv", "PAT 取得（実行 ID）10 秒\n初回取得し以降はメモリに保持\n401 時に再取得", 865, 604, 180, 54, font_size=11)
d.text("lbl_mcp", "MCP tools/call＋PAT", 865, 709, 175, 18, font_size=11)

# 時間予算
d.box("budget", "<b>時間予算（再試行を使い切った最悪の場合）</b>\n"
      "PAT 取得 10 秒 × 2 ＝ 20 秒\nE2a SQL 生成 30 秒 × 2 ＝ 60 秒\nE2b MCP 照会 50 秒 × 2 ＝ 100 秒\n"
      "E3 要約 30 秒 × 2 ＝ 60 秒\n<b>合計 240 秒</b>（proxy_timeout 約 300 秒に 60 秒の余裕。超過時はエラー応答）",
      1090, 880, 420, 120, kind="info", font_size=11)

d.legend(1090, 130, [
    ("flow", "処理の流れ・同梱ファイルの参照"),
    ("optional", "任意（Cortex Analyst）"),
    ("private", "閉域（VNet 内・PE 経由）"),
    ("public", "パブリック（NAT 経由）"),
])
d.text("legend_box", "◇＝分岐　赤枠＝エラー応答", 1100, 262, 240, 18, font_size=11)

d.save(OUT)
print(OUT)
