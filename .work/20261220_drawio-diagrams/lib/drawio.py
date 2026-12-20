"""draw.io（mxfile）を組み立てる共通ヘルパー。アイコンは base64 で埋め込む。"""
from __future__ import annotations

import base64
from html import escape
from pathlib import Path

ICON_ROOT = Path.home() / "Documents/assets/icons"
_AZ = "Azure_Public_Service_Icons"
_MV = "microsoft-icon-vault_icons-png-256px"

ICONS: dict[str, str] = {
    "foundry": f"{_AZ}/ai + machine learning/035746832-icon-service-AI-Foundry.svg",
    "foundry_project": f"{_AZ}/ai + machine learning/036509415-icon-service-Foundry-Project.svg",
    "agent_service": f"{_AZ}/ai + machine learning/038470523-icon-service-Foundry-Agent-Service.svg",
    "models": f"{_AZ}/ai + machine learning/038470614-icon-service-Foundry-Models.svg",
    "vnet": f"{_AZ}/networking/10061-icon-service-Virtual-Networks.svg",
    "subnet": f"{_AZ}/networking/02742-icon-service-Subnet.svg",
    "nat": f"{_AZ}/networking/10310-icon-service-NAT.svg",
    "pip": f"{_AZ}/networking/10069-icon-service-Public-IP-Addresses.svg",
    "pe": f"{_AZ}/other/02579-icon-service-Private-Endpoints.svg",
    "nsg": f"{_AZ}/networking/10067-icon-service-Network-Security-Groups.svg",
    "dns_zone": f"{_AZ}/networking/10064-icon-service-DNS-Zones.svg",
    "bastion": f"{_AZ}/networking/02422-icon-service-Bastions.svg",
    "vm": f"{_AZ}/compute/10021-icon-service-Virtual-Machine.svg",
    "keyvault": f"{_AZ}/security/10245-icon-service-Key-Vaults.svg",
    "managed_id": f"{_AZ}/identity/10227-icon-service-Managed-Identities.svg",
    "entra": f"{_MV}/Entra ID.png",
    "user": f"{_AZ}/identity/10230-icon-service-Users.svg",
    "rbac": f"{_AZ}/intune/10340-icon-service-Entra-Identity-Roles-and-Administrators.svg",
    "appi": f"{_AZ}/monitor/00012-icon-service-Application-Insights.svg",
    "law": f"{_AZ}/monitor/00009-icon-service-Log-Analytics-Workspaces.svg",
    "monitor": f"{_AZ}/management + governance/00001-icon-service-Monitor.svg",
    "budget": f"{_AZ}/general/10793-icon-service-Cost-Budgets.svg",
    "subscription": f"{_AZ}/general/10002-icon-service-Subscriptions.svg",
    "rg": f"{_AZ}/general/10007-icon-service-Resource-Groups.svg",
    "portal": f"{_AZ}/general/10820-icon-service-Management-Portal.svg",
    "browser": f"{_AZ}/general/10783-icon-service-Browser.svg",
    "workflow": f"{_AZ}/general/10852-icon-service-Workflow.svg",
    "pc": f"{_AZ}/intune/10332-icon-service-Devices.svg",
    "snowflake": f"{_MV}/Snowflake.png",
    "snowflake_db": f"{_MV}/Snowflake Database.png",
    "python": "techicons_png-512/Python.png",
    "markdown": "techicons_png-512/Markdown.png",
    "powershell": "techicons_png-512/Powershell.png",
    "bash": "techicons_png-512/Bash.png",
}

FONT = "fontFamily=Hiragino Sans;"

CONTAINER_STYLES: dict[str, str] = {
    "azure": "strokeColor=#0078D4;strokeWidth=2;fillColor=#FFFFFF;",
    "rg": "strokeColor=#767676;dashed=1;fillColor=none;",
    "vnet": "strokeColor=#0078D4;strokeWidth=2;fillColor=#EAF3FB;",
    "subnet": "strokeColor=#5C9BD5;dashed=1;fillColor=#FFFFFF;",
    "foundry": "strokeColor=#8661C5;strokeWidth=2;fillColor=#F4EFFB;",
    "snowflake": "strokeColor=#29B5E8;strokeWidth=2;fillColor=#EAF8FD;",
    "external": "strokeColor=#999999;fillColor=#F5F5F5;",
    "group": "strokeColor=#BBBBBB;dashed=1;fillColor=none;",
}

EDGE_STYLES: dict[str, str] = {
    "private": "strokeColor=#0078D4;strokeWidth=2;",
    "public": "strokeColor=#D83B01;strokeWidth=2;dashed=1;",
    "mgmt": "strokeColor=#767676;strokeWidth=1.5;dashed=1;dashPattern=8 4;",
    "trace": "strokeColor=#8661C5;strokeWidth=1.5;dashed=1;dashPattern=2 3;",
    "flow": "strokeColor=#333333;strokeWidth=1.5;",
    "link": "strokeColor=#999999;strokeWidth=1;endArrow=none;dashed=1;",
}

BOX_STYLES: dict[str, str] = {
    "step": "rounded=1;arcSize=12;strokeColor=#5C9BD5;fillColor=#FFFFFF;",
    "decision": "rhombus;strokeColor=#C19C00;fillColor=#FFF9E5;",
    "terminal": "rounded=1;arcSize=50;strokeColor=#333333;fillColor=#F2F2F2;",
    "error": "rounded=1;arcSize=12;strokeColor=#D13438;fillColor=#FDE7E9;",
    "note": "shape=note;size=12;strokeColor=#C8C6C4;fillColor=#FFFDE7;align=left;spacingLeft=6;",
    "info": "rounded=0;strokeColor=#C8C6C4;fillColor=#FFFFFF;align=left;spacingLeft=6;",
    "role": "rounded=1;arcSize=20;strokeColor=#107C10;fillColor=#EAF6EA;",
    "secret": "rounded=1;arcSize=20;strokeColor=#C19C00;fillColor=#FFF9E5;",
    "home": "rounded=1;arcSize=12;strokeColor=#767676;fillColor=#F5F5F5;",
    "jump": "rounded=1;arcSize=12;strokeColor=#0078D4;fillColor=#EAF3FB;",
    "sf": "rounded=1;arcSize=12;strokeColor=#29B5E8;fillColor=#EAF8FD;",
}

_icon_cache: dict[str, str] = {}


def _data_uri(key: str) -> str:
    """アイコンを draw.io の style に埋め込める data URI にする（style の区切りと衝突する ;base64 は付けない）。"""
    if key not in _icon_cache:
        path = ICON_ROOT / ICONS[key]
        mime = "image/svg+xml" if path.suffix == ".svg" else "image/png"
        _icon_cache[key] = f"data:{mime},{base64.b64encode(path.read_bytes()).decode()}"
    return _icon_cache[key]


class Diagram:
    """座標はすべてページ上の絶対座標で指定する。parent を渡すと親基準の相対座標に変換して入れ子にする。"""

    def __init__(self, name: str, width: int = 1600, height: int = 1000) -> None:
        self.name, self.width, self.height = name, width, height
        self._cells: list[str] = []
        self._abs: dict[str, tuple[float, float]] = {"1": (0, 0)}
        self._ids: set[str] = set()

    def _add(self, cid: str, xml: str) -> None:
        if cid in self._ids:
            raise ValueError(f"duplicate id: {cid}")
        self._ids.add(cid)
        self._cells.append(xml)

    def _geom(self, cid: str, x: float, y: float, w: float, h: float, parent: str) -> str:
        if parent not in self._abs:
            raise ValueError(f"unknown parent: {parent}")
        px, py = self._abs[parent]
        self._abs[cid] = (x, y)
        return f'<mxGeometry x="{x - px}" y="{y - py}" width="{w}" height="{h}" as="geometry"/>'

    def _vertex(self, cid: str, label: str, style: str, x: float, y: float, w: float, h: float, parent: str) -> None:
        geom = self._geom(cid, x, y, w, h, parent)
        self._add(cid, f'<mxCell id="{cid}" value="{escape(label)}" style="{style}" vertex="1" parent="{parent}">{geom}</mxCell>')

    def container(self, cid: str, label: str, x: float, y: float, w: float, h: float,
                  kind: str = "group", icon: str | None = None, parent: str = "1") -> None:
        """枠（リージョン・VNet・サブネットなど）。icon を渡すと左上にアイコンを置く。"""
        spacing = "spacingLeft=34;" if icon else "spacingLeft=8;"
        style = (f"rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;verticalAlign=top;align=left;"
                 f"spacingTop=4;{spacing}fontStyle=1;fontSize=13;{FONT}{CONTAINER_STYLES[kind]}")
        self._vertex(cid, label, style, x, y, w, h, parent)
        if icon:
            self.icon(f"{cid}__icon", icon, "", x + 6, y + 4, 24, parent=cid)

    def icon(self, cid: str, key: str, label: str, x: float, y: float, size: float = 48,
             parent: str = "1", font_size: int = 11) -> None:
        """アイコン（ラベルはアイコンの下）。改行は \\n。"""
        style = (f"shape=image;html=1;verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=none;"
                 f"imageAspect=1;aspect=fixed;fontSize={font_size};{FONT}image={_data_uri(key)};")
        self._vertex(cid, label.replace("\n", "<br>"), style, x, y, size, size, parent)

    def box(self, cid: str, label: str, x: float, y: float, w: float, h: float,
            kind: str = "step", parent: str = "1", font_size: int = 12, bold: bool = False) -> None:
        """テキストの箱（処理ステップ、注記、ロールなど）。改行は \\n。"""
        style = (f"whiteSpace=wrap;html=1;fontSize={font_size};{FONT}{'fontStyle=1;' if bold else ''}"
                 f"{BOX_STYLES[kind]}")
        self._vertex(cid, label.replace("\n", "<br>"), style, x, y, w, h, parent)

    def text(self, cid: str, label: str, x: float, y: float, w: float, h: float,
             font_size: int = 12, bold: bool = False, align: str = "left", parent: str = "1",
             color: str = "#333333") -> None:
        """枠なしの文字（タイトル・補足）。"""
        style = (f"text;html=1;whiteSpace=wrap;verticalAlign=middle;align={align};fontSize={font_size};"
                 f"fontColor={color};{FONT}{'fontStyle=1;' if bold else ''}")
        self._vertex(cid, label.replace("\n", "<br>"), style, x, y, w, h, parent)

    def badge(self, cid: str, number: int | str, x: float, y: float, parent: str = "1") -> None:
        """手順番号の丸印（直径 22）。"""
        style = (f"ellipse;html=1;fillColor=#D83B01;strokeColor=none;fontColor=#FFFFFF;fontStyle=1;"
                 f"fontSize=11;{FONT}")
        self._vertex(cid, str(number), style, x, y, 22, 22, parent)

    def edge(self, cid: str, src: str, tgt: str, label: str = "", kind: str = "flow",
             points: list[tuple[float, float]] | None = None, exit: tuple[float, float] | None = None,
             entry: tuple[float, float] | None = None, straight: bool = False) -> None:
        """矢印。points は絶対座標の折れ点、exit／entry は 0〜1 の接続位置。"""
        route = "" if straight else "edgeStyle=orthogonalEdgeStyle;"
        style = (f"{route}rounded=1;html=1;endArrow=block;endFill=1;fontSize=11;{FONT}"
                 f"labelBackgroundColor=#FFFFFF;{EDGE_STYLES[kind]}")
        if exit:
            style += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        pts = ""
        if points:
            pts = "<Array as=\"points\">" + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
        geom = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        self._add(cid, f'<mxCell id="{cid}" value="{escape(label).replace(chr(10), "&lt;br&gt;")}" style="{style}" '
                       f'edge="1" parent="1" source="{src}" target="{tgt}">{geom}</mxCell>')

    def legend(self, x: float, y: float, items: list[tuple[str, str]], title: str = "凡例") -> None:
        """凡例。items は (EDGE_STYLES のキー, 説明) の並び。"""
        h = 30 + 24 * len(items)
        self.container("legend", title, x, y, 260, h, kind="external")
        for i, (kind, desc) in enumerate(items):
            ly = y + 32 + 24 * i
            geom = (f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x + 10}" y="{ly}" as="sourcePoint"/>'
                    f'<mxPoint x="{x + 60}" y="{ly}" as="targetPoint"/></mxGeometry>')
            self._add(f"legend_e{i}", f'<mxCell id="legend_e{i}" value="" style="html=1;endArrow=block;endFill=1;'
                                      f'{EDGE_STYLES[kind]}" edge="1" parent="1">{geom}</mxCell>')
            self.text(f"legend_d{i}", desc, x + 70, ly - 10, 185, 20, font_size=11, parent="legend")

    def to_xml(self) -> str:
        body = "".join(self._cells)
        return (f'<mxfile host="drawio" compressed="false"><diagram id="{self.name}" name="{escape(self.name)}">'
                f'<mxGraphModel dx="{self.width}" dy="{self.height}" grid="1" gridSize="10" guides="1" tooltips="1" '
                f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" '
                f'pageHeight="{self.height}" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                f"{body}</root></mxGraphModel></diagram></mxfile>\n")

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_xml(), encoding="utf-8")
