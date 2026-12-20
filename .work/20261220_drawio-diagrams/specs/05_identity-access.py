"""05 ID・アクセス・秘密情報（正本：docs/02_design.md §5、§13）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from drawio import ICONS, Diagram  # noqa: E402

OUT = HERE.parents[2] / "docs/diagrams/05_identity-access.drawio"
ICONS["keys"] = "Azure_Public_Service_Icons/menu/00787-icon-service-Keys.svg"
ICONS["mfa"] = "Azure_Public_Service_Icons/identity/03256-icon-service-Multi-Factor-Authentication.svg"


def h(s: str) -> str:
    """プレースホルダーの山括弧を HTML ラベルで消えないようにする。"""
    return s.replace("<", "&lt;").replace(">", "&gt;")


d = Diagram("05_identity-access", 1760, 1270)

# ヘッダー
d.text("title", "05 ID・アクセス・秘密情報", 40, 16, 700, 30, font_size=20, bold=True)
d.text("desc", "誰がどのロール（スコープ）で何にアクセスするか（A）と、Snowflake PAT の発行から利用までの流れ（B）",
       40, 46, 1000, 22, font_size=12)
d.text("src", "正本：docs/02_design.md §5（F-06）、§13　／　更新日：2026-12-20", 40, 68, 800, 20, font_size=11, color="#666666")
d.legend(1200, 8, [("flow", "ロールの割り当て・処理の流れ"), ("private", "閉域（VNet 内・PE 経由）"), ("public", "パブリック経由（NAT の PIP から）")])
d.box("lg_role", "ロール", 1470, 40, 70, 24, kind="role", font_size=11)
d.box("lg_secret", "秘密情報", 1470, 72, 70, 24, kind="secret", font_size=11)
d.text("lg_q", "【要確認】【推測】は未検証", 1550, 40, 200, 56, font_size=11, color="#A4262C")

# ===== A. 主体 → ロール（スコープ）→ 対象 =====
d.text("secA", "A. 主体 → ロール（スコープ）→ 対象", 40, 118, 600, 24, font_size=14, bold=True)

# --- Azure RBAC ---
d.container("az", "Azure RBAC（Entra ID）", 40, 148, 950, 560, kind="azure", icon="entra")
d.text("az_h1", "主体", 60, 182, 160, 20, font_size=11, bold=True, color="#666666", parent="az")
d.text("az_h2", "ロール（スコープ）", 300, 182, 220, 20, font_size=11, bold=True, color="#666666", parent="az")
d.text("az_h3", "対象", 620, 182, 200, 20, font_size=11, bold=True, color="#666666", parent="az")

d.icon("learner", "user", "学習者\nEntra ユーザー", 110, 300, 48, parent="az")
d.icon("agentid", "entra", "hosted agent の実行 ID\nEntra Agent ID\n（agent-fdylab-sql）", 110, 500, 48, parent="az")

roles = [
    ("r_owner", "Owner\nスコープ：サブスクリプション", 215),
    ("r_fpm", "Foundry Project Manager\nスコープ：プロジェクト", 300),
    ("r_kvo", "Key Vault Secrets Officer\nスコープ：Key Vault", 385),
    ("r_kvu", "Key Vault Secrets User\nスコープ：シークレット単位", 500),
]
for rid, label, y in roles:
    d.box(rid, label, 300, y, 230, 50, kind="role", font_size=11, parent="az")

targets = [
    ("t_sub", "subscription", "Azure サブスクリプション\n作成・削除・パージ・予算", 218),
    ("t_proj", "foundry_project", "Foundry プロジェクト proj-fdylab-jpe\nプレイグラウンド・エージェントのデプロイ", 303),
    ("t_kv", "keyvault", h("Key Vault kv-fdylab-jpe-<sfx>\n踏み台から PAT を投入"), 388),
    ("t_sec", "keys", "シークレット snowflake-pat\nPAT の読み取り", 503),
]
for tid, key, label, y in targets:
    d.icon(tid, key, "", 620, y, 44, parent="az")
    d.text(f"{tid}_l", label, 672, y - 2, 300, 48, font_size=11, parent="az")

for i, (rid, _, _) in enumerate(roles):
    d.edge(f"e_rt{i}", rid, targets[i][0])
for rid in ("r_owner", "r_fpm", "r_kvo"):
    d.edge(f"e_l_{rid}", "learner", rid, entry=(0, 0.5))
d.edge("e_a_kvu", "agentid", "r_kvu")

d.box("az_q43", "【要確認：Q-43】プロジェクト作成時に自動付与される Foundry User との重複回避", 300, 446, 330, 34,
      kind="note", font_size=10, parent="az")
d.box("az_note", "・Secrets User は<b>エージェントのデプロイ後</b>に実行 ID を取得して az CLI で付与（他は Bicep で作成）。"
      "反映に 5〜10 分。PE 経由で到達できるかは【要確認：Q-08】\n"
      "・エージェントを削除・再作成すると実行 ID が変わり再付与が必要【推測：Q-41】\n"
      "・モデル呼び出し：ロール不要（プロジェクト端点経由の Responses API）\n"
      "・Foundry アカウント・プロジェクトのシステム割り当て MI：追加のロール付与なし\n"
      "・App Insights へのテレメトリ：接続文字列をプラットフォームが注入（RBAC なし）",
      60, 612, 910, 88, kind="info", font_size=11, parent="az")

# --- Snowflake RBAC ---
d.container("sf", "Snowflake RBAC", 1020, 148, 700, 560, kind="snowflake", icon="snowflake")
d.text("sf_h1", "主体", 1040, 182, 160, 20, font_size=11, bold=True, color="#666666", parent="sf")
d.text("sf_h2", "ロール・ポリシー", 1250, 182, 200, 20, font_size=11, bold=True, color="#666666", parent="sf")
d.text("sf_h3", "対象", 1490, 182, 200, 20, font_size=11, bold=True, color="#666666", parent="sf")

d.box("sf_admin", h("人のユーザー\n<snowflake-admin-user>\nSnowsight＋MFA"), 1040, 215, 170, 60, kind="sf", font_size=11, parent="sf")
d.box("sf_acc", "ACCOUNTADMIN", 1250, 225, 190, 40, kind="role", font_size=11, parent="sf")
d.box("sf_acc_t", "初期設定（自宅 PC）\nPAT の発行（踏み台）", 1490, 220, 210, 50, kind="info", font_size=11, parent="sf")
d.text("sf_admin_n", "ネットワークポリシーは適用しない（ロックアウト防止）", 1040, 280, 400, 20, font_size=10, color="#666666", parent="sf")

d.box("sf_svc", "サービスユーザー\nFDYLAB_AGENT_SVC\nTYPE=SERVICE\nパスワードなし", 1040, 384, 170, 78, kind="sf", font_size=11, parent="sf")
d.box("sf_reader", "FDYLAB_READER\n（既定ロール）", 1250, 330, 190, 44, kind="role", font_size=11, parent="sf")
d.box("sf_data", "TPCH_SF1 参照\nFDYLAB_WH 使用\nFDYLAB_DB・AGENT 使用\nFDYLAB_MCP 使用\nSNOWFLAKE.CORTEX_USER",
      1490, 314, 210, 76, kind="info", font_size=10, parent="sf")
d.box("sf_np", "ネットワークポリシー\nFDYLAB_NP_AGENT\n（ユーザー単位で適用）", 1250, 420, 190, 56, kind="step", font_size=11, parent="sf")
d.box("sf_nr", h("ネットワークルール\nFDYLAB_NR_NAT\nIPV4・INGRESS\n<nat-pip>/32 のみ許可"), 1490, 412, 210, 72, kind="info", font_size=10, parent="sf")
d.text("sf_svc_n", "hosted agent の実行 ID が\nこの主体として PAT で認証\n（B の ⑥）", 1040, 470, 190, 50, font_size=10, color="#666666", parent="sf")
d.box("sf_pat", "PAT（値は Key Vault のみ）\nROLE_RESTRICTION=FDYLAB_READER\n有効期限 既定 7 日", 1250, 506, 230, 56, kind="secret", font_size=10, parent="sf")

d.edge("e_sf1", "sf_admin", "sf_acc")
d.edge("e_sf2", "sf_acc", "sf_acc_t")
d.edge("e_sf3", "sf_svc", "sf_reader", exit=(1, 0.25), entry=(0, 0.5))
d.edge("e_sf4", "sf_reader", "sf_data")
d.edge("e_sf5", "sf_svc", "sf_np", exit=(1, 0.6))
d.edge("e_sf6", "sf_np", "sf_nr")
d.edge("e_sf7", "sf_svc", "sf_pat", exit=(1, 0.85), entry=(0, 0.5), label="認証手段")


# ===== B. PAT の流れ =====
d.text("secB", "B. Snowflake PAT の流れ（発行 → 投入 → 取得 → 利用）", 40, 728, 700, 24, font_size=14, bold=True)

d.container("jump", "踏み台 VM vm-fdylab-jump-jpe（学習者が操作）", 40, 762, 400, 130, kind="external", icon="vm")
d.box("jump_edge", "Edge\n（Snowsight）", 270, 800, 150, 56, kind="jump", font_size=11, parent="jump")
d.box("jump_ps", "PowerShell\nRead-Host -AsSecureString", 60, 800, 190, 56, kind="jump", font_size=11, parent="jump")

d.icon("kv", "keyvault", h("Key Vault\nkv-fdylab-jpe-<sfx>"), 540, 900, 48)
d.box("kv_sec", "snowflake-pat", 504, 866, 120, 26, kind="secret", font_size=11)
d.icon("agent", "agent_service", "hosted agent\nagent-fdylab-sql\n（実行 ID で認証）", 720, 974, 48)

d.container("sfB", "Snowflake（パブリック端点）", 1020, 762, 700, 350, kind="snowflake", icon="snowflake")
d.box("sfB_ui", "Snowsight（管理者ユーザー＋MFA）\nFDYLAB_AGENT_SVC の PAT を発行", 1060, 800, 300, 56, kind="sf", font_size=11, parent="sfB")
d.box("sfB_auth", h("認証\nPAT の検証\nネットワークポリシー FDYLAB_NP_AGENT の照合\n許可：送信元＝<nat-pip>/32 のみ"),
      1060, 956, 300, 84, kind="sf", font_size=11, parent="sfB")
d.box("sfB_mcp", "管理 MCP サーバー\nFDYLAB_MCP\nSYSTEM_EXECUTE_SQL（read_only）", 1480, 960, 220, 76, kind="sf", font_size=11, parent="sfB")
d.box("sfB_err", "【要確認：Q-34】遮断時のステータス・エラーコード\n切り分け：LOGIN_HISTORY_BY_USER の CLIENT_IP",
      1060, 1050, 340, 44, kind="note", font_size=10, parent="sfB")

d.edge("eB12", "jump_edge", "sfB_ui", label="HTTPS", kind="public", exit=(1, 0.5), entry=(0, 0.5))
d.edge("eB3", "jump_ps", "kv", label="REST API PUT\nsecrets/snowflake-pat", kind="private", exit=(0.5, 1), entry=(0, 0.5))
d.edge("eB5", "agent", "kv", label="シークレット取得", kind="private", exit=(0.5, 0), entry=(1, 0.5))
d.edge("eB6", "agent", "sfB_auth", label=h("MCP（HTTPS）\nAuthorization: Bearer <pat>"), kind="public", exit=(1, 0.5), entry=(0, 0.5))
d.edge("eB7", "sfB_auth", "sfB_mcp", label="許可時")

d.badge("b12", "①②", 700, 800)
d.badge("b3", "③", 165, 896)
d.badge("b4", "④", 270, 864, parent="jump")
d.text("b4_t", "変数・クリップボードを消去", 296, 864, 140, 22, font_size=10, parent="jump")
d.badge("b5", "⑤", 756, 940)
d.badge("b6", "⑥", 790, 966)
d.badge("b7", "⑦", 1410, 966)

d.box("steps", "① ネットワークルール・ポリシーが FDYLAB_AGENT_SVC に適用済みか確認（自宅 PC または踏み台。ポリシーなしでは PAT を発行・使用できない）\n"
      "② 踏み台の Edge で Snowsight に管理者（MFA）でログインし PAT を発行。値は発行ダイアログでのみ表示\n"
      "③ 同じ踏み台の PowerShell で受け取り、Key Vault の REST API で snowflake-pat に登録（値を引数・ファイルに出さない）\n"
      "④ 変数とクリップボードを消去し、セッションを終了（自宅 PC・リポジトリ・ファイルに PAT が残らない）\n"
      "⑤ hosted agent がコードから実行 ID で Key Vault の snowflake-pat を取得\n"
      "⑥ MCP の毎リクエストで Bearer に PAT を付与（X-Snowflake-Authorization-Token-Type も送信。要否は【要確認：Q-38】）\n"
      "⑦ 送信元が NAT の PIP であれば許可され、FDYLAB_READER の範囲で SQL を実行",
      40, 1130, 1680, 124, kind="info", font_size=11)

d.save(OUT)
print(OUT)
