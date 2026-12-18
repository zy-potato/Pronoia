#!/usr/bin/env python3
"""Writes docs/figures/topo-tor.drawio and topo-ro51.drawio (hand-positioned draw.io XML)."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1])
RAIL = ["#1f78b4", "#33a02c", "#e31a1c", "#ff7f00", "#6a3d9a", "#b15928", "#a6761d", "#e7298a"]


class D:
    def __init__(self):
        self.cells, self.n = [], 2

    def id(self):
        self.n += 1
        return f"c{self.n}"

    def box(self, x, y, w, h, label, fill="#ffffff", stroke="#333333", font=11, extra=""):
        i = self.id()
        self.cells.append(f'<mxCell id="{i}" value="{escape(label, {chr(34): "&quot;"})}" style="rounded=1;whiteSpace=wrap;html=1;'
                          f'fillColor={fill};strokeColor={stroke};fontSize={font};arcSize=12;{extra}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    def text(self, x, y, w, h, label, font=11, align="left", extra=""):
        i = self.id()
        self.cells.append(f'<mxCell id="{i}" value="{escape(label, {chr(34): "&quot;"})}" style="text;html=1;whiteSpace=wrap;'
                          f'align={align};verticalAlign=middle;fontSize={font};{extra}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    def line(self, a, b, color="#9e9e9e", width=0.6, extra=""):
        i = self.id()
        self.cells.append(f'<mxCell id="{i}" style="endArrow=none;html=1;strokeColor={color};strokeWidth={width};'
                          f'exitX=0.5;exitY=1;entryX=0.5;entryY=0;{extra}" edge="1" parent="1" source="{a}" target="{b}">'
                          f'<mxGeometry relative="1" as="geometry"/></mxCell>')

    def write(self, path):
        path.write_text('<mxfile><diagram name="Page-1"><mxGraphModel adaptiveColors="auto" background="#ffffff"><root>'
                        '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) +
                        '</root></mxGraphModel></diagram></mxfile>\n')
        print("wrote", path)


def spines(d, y, label):
    ids = []
    for s in range(16):
        ids.append(d.box(60 + s * 78, y, 66, 30, f"{label}{s}", fill="#e8eaf6", font=10))
    return ids


def tor():
    d = D()
    d.text(40, 0, 1300, 30, "<b>T-ToR_128g</b>（Meta AI Zone 式，每机架一台 ToR，非 rail 优化）：16 台服务器 × 8 GPU，"
           "8 台 ToR，16 台 spine，上下行 1:1", font=13)
    sp = spines(d, 50, "spine ")
    tors, xs = [], []
    for t in range(8):
        x = 60 + t * 156
        xs.append(x)
        tors.append(d.box(x + 8, 200, 140, 34, f"ToR {t}（机架 {t}）", fill="#fff3e0", font=11))
    for a in tors:
        for b in sp:
            d.line(b, a)
    for t in range(8):
        for k in range(2):
            srv = 2 * t + k
            x = xs[t] + k * 76
            s = d.box(x, 300, 72, 92, f"服务器 {srv}<br>GPU {8 * srv}–{8 * srv + 7}<br>8 张网卡<br>NVSwitch",
                      fill="#f1f8e9", font=9)
            for _ in range(1):
                d.line(tors[t], s, color="#555555", width=1.2)
    d.text(1310, 50, 230, 30, "16 台 spine：每台接 8 台 ToR", font=10)
    d.text(1310, 130, 230, 60, "ToR ↔ spine：每台 ToR 16 条上行，<br>各接一台 spine（全连接，128 条）", font=10)
    d.text(1310, 196, 230, 56, "每台 ToR 下行 16：<br>2 台服务器的 16 张网卡<br>（图中一条线 = 8 条 400G 链路）", font=10)
    d.text(1310, 300, 230, 92, "服务器内 8 块 GPU 经 NVSwitch<br>互连（2.88 Tb/s，25 ns），<br>不经网卡", font=10)
    d.box(60, 420, 1240, 92,
          "<b>链路</b>：网卡与交换机端口 400 Gb/s，每条链路传播时延 1 µs。"
          "<b>路径与基础 RTT</b>：机架内（同一 ToR）GPU → ToR → GPU，1 台交换机，4.17 µs；"
          "跨机架 GPU → ToR → spine → ToR → GPU，<b>16 条等价路径（ECMP 按五元组哈希，SEED 改变哈希）</b>，8.32 µs。<br>"
          "<b>用途</b>：RC2 主拓扑（任何跨机架流量都有 ECMP 冲突）；RC1 的跨机架 Incast（TR-M 的 All-to-All、TR-μ N = 16/32/64）。",
          fill="#fafafa", stroke="#bdbdbd", font=11, extra="align=left;spacingLeft=10;")
    d.write(OUT / "topo-tor.drawio")


def ro51():
    d = D()
    d.text(40, 0, 1300, 30, "<b>T-RO51_128g</b>（NVIDIA Spectrum-X / 阿里 HPN 式 rail 优化、单 segment）：16 台服务器 × 8 GPU，"
           "8 台 ASW（每 rail 一台），16 台 PSW，上下行 1:1", font=13)
    sp = spines(d, 50, "PSW ")
    asw = [d.box(60 + r * 156 + 8, 200, 140, 34, f"ASW {r}（rail {r}）", fill="#fff3e0", stroke=RAIL[r], font=11,
                 extra="strokeWidth=2;") for r in range(8)]
    for a in asw:
        for b in sp:
            d.line(b, a)
    shown = [0, 1, 2, None, 15]
    for j, srv in enumerate(shown):
        x = 100 + j * 250
        if srv is None:
            d.text(x, 330, 200, 40, "… 服务器 3–14 相同 …", font=12, align="center")
            continue
        d.box(x - 10, 300, 210, 110, "", fill="#f1f8e9", font=9)
        d.text(x - 6, 372, 202, 36, f"服务器 {srv}：GPU {8 * srv}–{8 * srv + 7}，NVSwitch 互连", font=9, align="center")
        for r in range(8):
            g = d.box(x + r * 24 + 2, 330, 20, 30, f"{r}", fill="#ffffff", stroke=RAIL[r], font=8, extra="strokeWidth=2;")
            d.line(asw[r], g, color=RAIL[r], width=0.9)
    d.text(1310, 50, 230, 30, "16 台 PSW（spine）：每台接 8 台 ASW", font=10)
    d.text(1310, 130, 230, 60, "ASW ↔ PSW：每台 ASW 16 条上行，<br>各接一台 PSW（全连接，128 条）", font=10)
    d.text(1310, 200, 230, 60, "ASW r 下行 16：<br>每台服务器的第 r 张网卡<br>（GPU 8s + r）", font=10)
    d.text(1310, 300, 230, 92, "方块 = 网卡（编号 = rail），<br>颜色与所接 ASW 相同；<br>服务器内经 NVSwitch（2.88 Tb/s）", font=10)
    d.box(60, 440, 1240, 92,
          "<b>链路</b>：400 Gb/s，每条 1 µs。<b>路径与基础 RTT</b>：同 rail（GPU i → GPU j，i ≡ j mod 8）只经 1 台 ASW，"
          "<b>没有 ECMP</b>，4.17 µs；跨 rail 经 ASW → PSW → ASW，16 条等价路径，8.32 µs（真实栈因 PXN 通常避开；"
          "DeepEP 低时延模式会出现）。<br>"
          "<b>用途</b>：RC1、RC3、推理、训推混合的主拓扑；TR-M 的 DeepEP All-to-All 走同 rail 并按节点去重，在这里没有 Incast；"
          "RC2 只用跨 rail 流量。",
          fill="#fafafa", stroke="#bdbdbd", font=11, extra="align=left;spacingLeft=10;")
    d.write(OUT / "topo-ro51.drawio")


tor()
ro51()
