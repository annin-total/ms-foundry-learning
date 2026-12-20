"""08 ライフサイクル：作成・全削除の順序と実行場所（docs/02_design.md §12、F-07）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))

from drawio import Diagram  # noqa: E402

OUT = HERE.parents[2] / "docs/diagrams/08_lifecycle.drawio"

W, H = 1780, 1330
LANE_X, LANE_W, HEAD_W = 40, 1700, 150
LANE_H = 120
COL_X0, COL_STEP, BOX_W, BOX_H = 205, 138, 124, 80

# レーン：(キー, 見出し, アイコン, 箱の種類)
LANES = [
    ("sf", "自宅 PC\nSnowsight", "snowflake", "sf"),
    ("arm", "自宅 PC\nARM（az CLI・Bicep）\ndeploy／destroy", "pc", "home"),
    ("jump", "踏み台 VM\n（Bastion Developer 経由）", "vm", "jump"),
]

d = Diagram("08 ライフサイクル", W, H)

d.text("title", "08 ライフサイクル（作成・全削除の順序と実行場所）", 40, 20, 900, 30, font_size=20, bold=True)
d.text("desc", "学習開始時に一括作成し、学習終了時にパージを含めて一括全削除する。各手順を実行場所のレーンに置き、"
       "番号は正本の順番", 40, 52, 1200, 22)
d.text("src", "正本：docs/02_design.md §12（F-07）　／　更新日：2026-12-20", 40, 76, 600, 20, font_size=11, color="#666666")


def _section(sid: str, label: str, y: float) -> dict[str, float]:
    """作成・全削除の区画とレーンを描き、レーンごとの箱の y 座標を返す。"""
    d.container(sid, label, LANE_X - 10, y, LANE_W + 20, 40 + LANE_H * len(LANES), kind="external")
    ys: dict[str, float] = {}
    for i, (key, head, icon, _) in enumerate(LANES):
        ly = y + 32 + LANE_H * i
        lid = f"{sid}_{key}"
        d.container(lid, "", LANE_X, ly, LANE_W, LANE_H, kind="group", parent=sid)
        d.icon(f"{lid}_icon", icon, head, LANE_X + 51, ly + 12, 40, parent=lid, font_size=11)
        ys[key] = ly + (LANE_H - BOX_H) / 2
    return ys


def _step(cid: str, num: int, label: str, lane: str, col: int, ys: dict[str, float], parent: str) -> None:
    """手順の箱と番号の丸印。"""
    kind = next(k for key, _, _, k in LANES if key == lane)
    x = COL_X0 + COL_STEP * col
    d.box(cid, label, x, ys[lane], BOX_W, BOX_H, kind=kind, parent=parent, font_size=10)
    d.badge(f"{cid}_n", num, x - 9, ys[lane] - 9, parent=parent)


# 作成（学習開始時）
cy = _section("create", "作成（学習開始時。一括作成の目標 60 分以内【推測：Q-01】）", 115)
CREATE = [
    ("c0", 0, "既存トライアル・\nオブジェクトの確認\n未作成なら\nsnowflake/sql で作成", "sf", 0),
    ("c1", 1, "リソース\nプロバイダー登録\nRG 作成", "arm", 0),
    ("c2", 2, "VNet・サブネット・\nNSG\nNAT Gateway・PIP", "arm", 1),
    ("c3", 3, "Private DNS ゾーン\n×4・VNet リンク\nLog Analytics・\nApp Insights", "arm", 2),
    ("c4", 4, "Foundry アカウント\nPNA 無効・\nネットワーク注入\n（作成時に設定）", "arm", 3),
    ("c5", 5, "Foundry PE・\nプロジェクト\nモデルデプロイ・\n監視接続", "arm", 4),
    ("c6", 6, "Key Vault・PE\n踏み台 VM・Bastion\n学習者の RBAC・\n予算", "arm", 5),
    ("c7", 7, "ネットワークルールの\n値を NAT の PIP に\nALTER・ポリシー\n適用確認", "sf", 6),
    ("c8", 8, "Snowsight で\nPAT 発行\n同じ踏み台から\nKey Vault に投入", "jump", 7),
    ("c9", 9, "hosted agent を\nデプロイ\n（deploy-agent）", "jump", 8),
    ("c10", 10, "実行 ID に\nKey Vault Secrets\nUser を付与\n反映待ち 5〜10 分\n（踏み台からも可）", "arm", 9),
    ("c11", 11, "プレイグラウンド\nで確認", "jump", 10),
]
for cid, num, label, lane, col in CREATE:
    _step(cid, num, label, lane, col, cy, "create")
for a, b in [("c1", "c2"), ("c2", "c3"), ("c3", "c4"), ("c4", "c5"), ("c5", "c6"), ("c6", "c7"), ("c7", "c8"),
             ("c8", "c9"), ("c9", "c10"), ("c10", "c11")]:
    d.edge(f"e_{a}_{b}", a, b)
d.edge("e_c0_c7", "c0", "c7", "Azure と並行可")

# 全削除（学習終了時）
dy = _section("destroy", "全削除（学習終了時。destroy は各段の完了を確認してから次へ進む）", 555)
DESTROY = [
    ("d0", 0, "hosted agent 削除\n（azd ai agent\ndelete）", "jump", 0),
    ("d1", 1, "RG の managedBy\nタグ検証・\n対象一覧の表示", "arm", 1),
    ("d2", 2, "モデル → \nプロジェクト →\nFoundry アカウント\nの削除", "arm", 2),
    ("d3", 3, "Foundry\nアカウントの\nパージ", "arm", 3),
    ("d4", 4, "SAL 解放待ち\n最大 30 分\n（SAL 由来の\nエラーのみ再試行）", "arm", 4),
    ("d5", 5, "Key Vault\n削除・パージ", "arm", 5),
    ("d6", 6, "Log Analytics を\n--force で\n完全削除", "arm", 6),
    ("d7", 7, "RG 一括削除\n（VM・Bastion・PE・\nDNS・NAT・VNet）", "arm", 7),
    ("d8", 8, "残存確認\n予算は残す", "arm", 8),
    ("d9", 9, "PAT 失効・ルールを\nダミー IP に戻す\nサービスユーザー無効化\n（90_teardown.sql）", "sf", 9),
]
for cid, num, label, lane, col in DESTROY:
    _step(cid, num, label, lane, col, dy, "destroy")
for i in range(9):
    d.edge(f"e_d{i}_d{i + 1}", f"d{i}", f"d{i + 1}")

# 日々の運用
d.container("daily", "日々の運用（学習期間中）", 30, 1010, 560, 200, kind="external")
d.icon("daily_pc", "pc", "自宅 PC\n（ARM・ポータル）", 75, 1045, 40, parent="daily", font_size=10)
d.box("daily_start", "<b>作業開始</b>\n踏み台 VM を起動 → Bastion で接続", 170, 1045, 190, 60, kind="home", parent="daily",
      font_size=10)
d.box("daily_end", "<b>作業終了</b>\n踏み台 VM を割り当て解除\n（停止のみでは課金継続）", 380, 1045, 190, 60, kind="home",
      parent="daily", font_size=10)
d.edge("e_daily", "daily_start", "daily_end")
d.box("daily_auto", "操作不要：hosted agent はアイドルタイムアウトで自動終了、ウェアハウスは 60 秒で自動サスペンド",
      60, 1135, 510, 50, kind="info", parent="daily", font_size=10)

# 注意点
d.box("caution", "<b>全削除・再作成の注意（§12.4〜12.6）</b>\n"
      "・Foundry アカウントは削除後 48 時間ソフトデリート。期間中は同名で再作成不可 → 必ずパージ\n"
      "・モデルはアカウント削除前に削除（クォータがパージまで解放されないため）。プロジェクトはソフトデリート非対応\n"
      "・SAL 未解放だとサブネット削除が InUseSubnetCannotBeDeleted、再作成が DelegatedSubnetInUse【要確認：Q-11】\n"
      "・Key Vault は消去保護を無効で作成し、全削除時にパージ\n"
      "・Log Analytics は RG 削除ではソフトデリートされ、同名の再作成が衝突するため --force で削除\n"
      "・グローバル一意名（Foundry アカウント、Key Vault）は接尾辞 &lt;sfx&gt; を変えれば再作成可（パージ漏れの保険）\n"
      "・Snowflake のオブジェクトは残す。再開時は 02_service_user.sql で再有効化し、ルール値の置換と PAT の再発行",
      610, 1010, 820, 200, kind="note", font_size=11)

d.legend(1450, 1010, [("flow", "実行順序・依存")])
d.badge("legend_badge", "n", 1460, 1072)
d.text("legend_badge_t", "正本の手順番号", 1490, 1072, 150, 22, font_size=11)
d.text("legend_lane", "箱の色＝実行場所\n灰：自宅 PC（ARM）\n水色：自宅 PC（Snowsight）\n青：踏み台 VM", 1460, 1100, 250, 70,
       font_size=11)

d.save(OUT)
print(OUT)
