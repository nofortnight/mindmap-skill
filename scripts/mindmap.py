# -*- coding: utf-8 -*-
"""mindmap.py — 从大纲生成可交付的思维导图（SVG / PNG / PPTX / 交互 HTML）。

零第三方依赖（除 Pillow 与 python-pptx，安装见 requirements.txt）。
一次布局，四路输出，全部共用同一套几何数据，保证看图与进 PPT 完全一致。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:  # pragma: no cover
    Image = None

PT_EMU = 12700

# ---------------------------------------------------------------- 主题

THEMES: Dict[str, dict] = {
    "paper": {
        "label": "纸白 · 默认",
        "bg": "#FCFAF6", "ink": "#241F1B", "muted": "#8B8078",
        "root_fill": "#2A2229", "root_text": "#FFFFFF",
        "l1_text": "#FFFFFF", "node_text": "#2A2320",
        "child_fill_t": 0.78, "child_fill_base": "white",
        "child_border_t": 0.28, "dark": False, "shadow": 30,
        "branch": ["#D9483B", "#DE8A24", "#2F8F7B", "#3B6FC0", "#8C5BB0", "#C2457F"],
    },
    "ocean": {
        "label": "海雾 · 冷调",
        "bg": "#F4F9FC", "ink": "#132A38", "muted": "#6A8394",
        "root_fill": "#123B52", "root_text": "#FFFFFF",
        "l1_text": "#FFFFFF", "node_text": "#1B3546",
        "child_fill_t": 0.78, "child_fill_base": "white",
        "child_border_t": 0.28, "dark": False, "shadow": 30,
        "branch": ["#1D6F94", "#2F74C0", "#12857E", "#4A5FB5", "#0E8FA8", "#7B5BB0"],
    },
    "forest": {
        "label": "苔原 · 自然",
        "bg": "#F8FAF2", "ink": "#23301C", "muted": "#6E7A5F",
        "root_fill": "#2B3D1C", "root_text": "#FFFFFF",
        "l1_text": "#FFFFFF", "node_text": "#2A3620",
        "child_fill_t": 0.78, "child_fill_base": "white",
        "child_border_t": 0.28, "dark": False, "shadow": 30,
        "branch": ["#4E7A24", "#1C8A6A", "#A8741B", "#2F7D46", "#8A5326", "#2E7A8C"],
    },
    "sunset": {
        "label": "暖沙 · 柔和",
        "bg": "#FFF8F1", "ink": "#33231B", "muted": "#8F7A6A",
        "root_fill": "#5B2A1E", "root_text": "#FFF6EC",
        "l1_text": "#FFF6EC", "node_text": "#3A2A20",
        "child_fill_t": 0.78, "child_fill_base": "white",
        "child_border_t": 0.28, "dark": False, "shadow": 30,
        "branch": ["#D0663C", "#C9871F", "#C24A6B", "#A85A2A", "#9E4C9E", "#1F8A78"],
    },
    "ink": {
        "label": "墨 · 单色学术",
        "bg": "#FFFFFF", "ink": "#141414", "muted": "#787878",
        "root_fill": "#141414", "root_text": "#FFFFFF",
        "l1_text": "#FFFFFF", "node_text": "#1F1F1F",
        "child_fill_t": 0.95, "child_fill_base": "white",
        "child_border_t": 0.62, "dark": False, "shadow": 22,
        "branch": ["#2B2B2B", "#4A4A4A", "#1A1A1A", "#616161", "#383838", "#525252"],
    },
    "graphite": {
        "label": "石墨 · 深色",
        "bg": "#12151C", "ink": "#EDF1F7", "muted": "#93A0B2",
        "root_fill": "#242B37", "root_text": "#F4F7FB",
        "l1_text": "#0C1017", "node_text": "#E4EAF3",
        "child_fill_t": 0.945, "child_fill_base": "bg",
        "child_border_t": 0.50, "dark": True, "shadow": 46, "root_border": "#3A4353",
        "branch": ["#F2766A", "#F2B544", "#4FD1B5", "#6AA9F2", "#C08CF2", "#F27FB4"],
    },
}
for _t in THEMES.values():
    _t.setdefault("shadow_color", "#000000")


def _rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(rgb: Sequence[float]) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    """a 向 b 混合，t=0 得 a，t=1 得 b。"""
    ca, cb = _rgb(a), _rgb(b)
    return _hex([ca[i] + (cb[i] - ca[i]) * t for i in range(3)])


def tint(c: str, amount: float) -> str:
    return mix(c, "#FFFFFF", amount)


def shade(c: str, amount: float) -> str:
    return mix(c, "#000000", amount)


def branch_color(theme: dict, idx: int) -> str:
    pal = theme["branch"]
    return pal[idx % len(pal)]


# ---------------------------------------------------------------- 文本

_FONT_CACHE: Dict[Tuple[str, int], Any] = {}


def _font_candidates() -> Tuple[str, str]:
    win = [("C:/Windows/Fonts/HarmonyOS_Sans_SC_Regular.ttf",
            "C:/Windows/Fonts/HarmonyOS_Sans_SC_Bold.ttf"),
           ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyhbd.ttc"),
           ("C:/Windows/Fonts/Deng.ttf", "C:/Windows/Fonts/Dengb.ttf"),
           ("C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/simhei.ttf")]
    mac = [("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/PingFang.ttc")]
    lin = [("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")]
    for reg, bold in win + mac + lin:
        if os.path.exists(reg):
            return reg, (bold if os.path.exists(bold) else reg)
    return "", ""


FONT_REG, FONT_BOLD = _font_candidates()
FONT_FAMILY = ('"HarmonyOS Sans SC", "Microsoft YaHei", "PingFang SC", '
               '"Noto Sans CJK SC", system-ui, sans-serif')
PPT_FONT = "HarmonyOS Sans SC"


def _pil_font(size_px: int, bold: bool):
    key = (FONT_BOLD if bold else FONT_REG, size_px)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = key[0] or "DejaVuSans.ttf"
    try:
        f = ImageFont.truetype(path, size_px)
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


_TOKEN = re.compile(r"[\u3000-\u9fff\uff00-\uffef]|[A-Za-z0-9_\-\.\@/\+\#%°]+|\s+|.", re.S)


def text_width(text: str, size: float, bold: bool = False) -> float:
    """以 pt 为单位返回文本宽度（4 倍尺寸测量再折算；含 4.5% 安全余量，
    因为 PowerPoint 的雅黑实排略宽于 Pillow 的度量）。"""
    safety = 1.045
    if Image is None or not FONT_REG:
        return len(text) * size * 0.95 * safety
    f = _pil_font(max(4, int(round(size * 4))), bold)
    try:
        return f.getlength(text) / 4.0 * safety
    except Exception:
        return len(text) * size * 0.95 * safety


def wrap_text(text: str, size: float, bold: bool, max_w: float) -> List[str]:
    """按中英文混排规则折行：中文逐字，英文按词。"""
    text = " ".join(str(text).split())
    if not text:
        return [""]
    lines: List[str] = []
    cur = ""
    for tok in _TOKEN.findall(text):
        if tok.isspace():
            tok = " " if cur and not cur.endswith(" ") else ""
            if not tok:
                continue
        cand = cur + tok
        if cur and text_width(cand, size, bold) > max_w:
            lines.append(cur.rstrip())
            cur = "" if tok == " " else tok
        else:
            cur = cand
    if cur.strip():
        lines.append(cur.rstrip())
    # 避免最后一行只剩一个孤字（"…显著" / "性" 这种），允许轻微超宽回并
    if len(lines) > 1 and len(lines[-1].strip()) == 1:
        last = lines[-1].strip()
        sep = "" if ord(last[0]) > 127 else " "
        merged = lines[-2] + sep + last
        if text_width(merged, size, bold) <= max_w * 1.14:
            lines[-2] = merged
            lines.pop()
    return lines or [""]


# ---------------------------------------------------------------- 结构

@dataclass
class Node:
    text: str
    children: List["Node"] = field(default_factory=list)
    depth: int = 0
    branch: int = 0
    # 几何（单位 pt，绝对坐标在布局后确定）
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    fs: float = 0.0
    lines: List[str] = field(default_factory=list)
    bold: bool = False

    def cx(self) -> float:
        return self.x + self.w / 2.0

    def cy(self) -> float:
        return self.y + self.h / 2.0


SIZES = {0: 23.5, 1: 17.0, 2: 12.5, 3: 11.5}
MAXW = {0: 228.0, 1: 152.0, 2: 134.0, 3: 126.0}
MINW = {0: 132.0, 1: 92.0, 2: 66.0, 3: 58.0}
GAP_X = 34.0
GAP_Y = 14.0
_GAP_Y = GAP_Y            # 运行期可调（扁长的图会把行距撑开，填满画布）
GAP_Y_ORG = 30.0
GAP_X_ORG = 20.0
_TL_GAP = 34.0      # 时间轴布局的列间距（自适应时会撑开填满画布）

# 连线宽度：(根部宽, 末端宽)，按深度取；TAPER_EXP 越大，粗的地方只留在根部附近
EDGE_W = {0: (2.0, 2.0), 1: (1.7, 1.7), 2: (1.5, 1.5)}
EDGE_MIX = {0: 0.10, 1: 0.25, 2: 0.42}
CONNECTOR = "elbow"      # elbow=正交折线, curve=贝塞尔, straight=直线
ELBOW_R = 4.0
TAPER_EXP = 1.0

# 视觉风格：与 theme（配色）正交的一套"形状语法"。
# 风格决定节点形状/描边/投影/色条、连线走法与粗细；主题只决定配色。
STYLES: Dict[str, dict] = {
    "pill": dict(
        label="胶囊 · 编辑排版（默认）",
        radius={0: 17.0, 1: 999.0, 2: 11.0, 3: 9.0},
        fill="theme", border_w=1.1, bar=0.0, shadow=True,
        conn="elbow", conn_r=4.0,
        conn_w={0: (2.0, 2.0), 1: (1.7, 1.7), 2: (1.5, 1.5)},
        conn_mix={0: 0.10, 1: 0.25, 2: 0.42}),
    "card": dict(
        label="卡片 · 左侧色条",
        radius={0: 14.0, 1: 11.0, 2: 9.0, 3: 9.0},
        fill="card", border_w=1.0, bar=4.6, shadow=True,
        conn="elbow", conn_r=5.0,
        conn_w={0: (1.8, 1.8), 1: (1.5, 1.5), 2: (1.3, 1.3)},
        conn_mix={0: 0.08, 1: 0.22, 2: 0.40}),
    "block": dict(
        label="色块 · 瑞士直角",
        radius={0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0},
        fill="solid", border_w=2.0, bar=0.0, shadow=False,
        conn="elbow", conn_r=0.0,
        conn_w={0: (2.8, 2.8), 1: (2.4, 2.4), 2: (2.0, 2.0)},
        conn_mix={0: 0.04, 1: 0.10, 2: 0.22}),
    "outline": dict(
        label="线框 · 论文插图",
        radius={0: 9.0, 1: 999.0, 2: 7.0, 3: 7.0},
        fill="clear", border_w=1.3, bar=0.0, shadow=False,
        conn="straight", conn_r=0.0,
        conn_w={0: (1.1, 1.1), 1: (1.0, 1.0), 2: (0.9, 0.9)},
        conn_mix={0: 0.00, 1: 0.10, 2: 0.22}),
    "mono": dict(
        label="单色 · 黑白印刷",
        radius={0: 12.0, 1: 999.0, 2: 9.0, 3: 9.0},
        fill="mono", border_w=1.0, bar=5.0, bar_h=0.76, shadow=False,
        conn="elbow", conn_r=4.0,
        conn_w={0: (1.7, 1.7), 1: (1.5, 1.5), 2: (1.3, 1.3)},
        conn_mix={0: 0.82, 1: 0.85, 2: 0.88}),
}

STYLE = "pill"


def style_of(name: Optional[str] = None) -> dict:
    return STYLES.get(name or STYLE) or STYLES["pill"]


def apply_style(name: Optional[str] = None) -> dict:
    """把风格的连线参数写进全局，供 build_edges / ribbon 使用。"""
    global CONNECTOR, ELBOW_R, EDGE_W, EDGE_MIX, STYLE
    s = style_of(name)
    STYLE = name or STYLE
    CONNECTOR = s["conn"]
    ELBOW_R = s["conn_r"]
    EDGE_W = s["conn_w"]
    EDGE_MIX = s["conn_mix"]
    return s
_GAP_Y_ORG = GAP_Y_ORG      # 运行期可调（扁平组织结构图会拉开层距）


def _level(depth: int) -> int:
    return min(depth, 3)


def measure(n: Node) -> None:
    lv = _level(n.depth)
    n.fs = SIZES[lv]
    n.bold = n.depth <= 1
    n.lines = wrap_text(n.text, n.fs, n.bold, MAXW[lv])
    pad_x = {0: 30.0, 1: 22.0, 2: 15.0, 3: 14.0}[lv]
    pad_y = {0: 17.0, 1: 12.0, 2: 9.5, 3: 9.0}[lv]
    tw = max((text_width(t, n.fs, n.bold) for t in n.lines), default=0.0)
    th = len(n.lines) * n.fs * 1.30
    n.w = max(MINW[lv], tw + 2 * pad_x)
    n.h = max(n.fs * 2.35, th + 2 * pad_y)
    for c in n.children:
        measure(c)


def walk(n: Node):
    yield n
    for c in n.children:
        yield from walk(c)


# ---------------------------------------------------------------- 布局

def _sub_h(n: Node) -> float:
    if not n.children:
        return n.h
    total = sum(_sub_h(c) for c in n.children) + _GAP_Y * (len(n.children) - 1)
    return max(n.h, total)


def _place_right(n: Node, left: float, top: float) -> None:
    n.x = left
    n.y = top + (_sub_h(n) - n.h) / 2.0
    cur = top
    for c in n.children:
        _place_right(c, left + n.w + GAP_X, cur)
        cur += _sub_h(c) + _GAP_Y


def _place_left(n: Node, right: float, top: float) -> None:
    n.x = right - n.w
    n.y = top + (_sub_h(n) - n.h) / 2.0
    cur = top
    for c in n.children:
        _place_left(c, n.x - GAP_X, cur)
        cur += _sub_h(c) + _GAP_Y


def _sub_w(n: Node) -> float:
    if not n.children:
        return n.w
    total = sum(_sub_w(c) for c in n.children) + GAP_X_ORG * (len(n.children) - 1)
    return max(n.w, total)


def _place_down(n: Node, center_x: float, top: float) -> None:
    n.x = center_x - n.w / 2.0
    n.y = top
    if not n.children:
        return
    total = sum(_sub_w(c) for c in n.children) + GAP_X_ORG * (len(n.children) - 1)
    cur = center_x - total / 2.0
    for c in n.children:
        _place_down(c, cur + _sub_w(c) / 2.0, top + n.h + _GAP_Y_ORG)
        cur += _sub_w(c) + GAP_X_ORG


def _col_w(n: Node) -> float:
    """时间轴布局里一列的宽度：子树里最宽的那个节点。"""
    w = n.w
    for c in n.children:
        w = max(w, _col_w(c))
    return w


def _sub_h_v(n: Node) -> float:
    """竖着摞起来的高度（时间轴：同一列里父在上，子依次往下）。"""
    if not n.children:
        return n.h
    gap = _GAP_Y_ORG * 0.55
    return (n.h + gap + sum(_sub_h_v(c) for c in n.children)
            + gap * (len(n.children) - 1))


def _place_v(n: Node, center_x: float, top: float) -> None:
    n.x = center_x - n.w / 2.0
    n.y = top
    gap = _GAP_Y_ORG * 0.55
    cur = top + n.h + gap
    for c in n.children:
        _place_v(c, center_x, cur)
        cur += _sub_h_v(c) + gap


def layout(root: Node, kind: str = "two-sided") -> Tuple[float, float, float, float]:
    """返回 (minx, miny, maxx, maxy)。"""
    if kind == "org":
        _place_down(root, 0.0, 0.0)
    elif kind == "timeline":
        # 时间轴 / 栏目式：一级排成一行，各自的分支竖着摞在下面
        cols = root.children
        gapx = _TL_GAP
        widths = [max(_col_w(c) + 14.0, 92.0) for c in cols]
        total = sum(widths) + gapx * max(0, len(cols) - 1)
        root.x = max(0.0, (total - root.w) / 2.0)
        root.y = 0.0
        x = 0.0
        for c, cw in zip(cols, widths):
            _place_v(c, x + cw / 2.0, root.h + 40.0)
            x += cw + gapx
    elif kind == "tree":
        root.x, root.y = 0.0, 0.0
        cur = 0.0
        for c in root.children:
            _place_right(c, root.w + GAP_X * 2.0, cur)
            cur += _sub_h(c) + _GAP_Y
        total = cur - _GAP_Y if cur else 0.0
        root.y = max(0.0, (total - root.h) / 2.0)
    else:  # two-sided
        root.x, root.y = 0.0, 0.0
        kids = root.children
        if len(kids) <= 1:
            cur = 0.0
            for c in kids:
                _place_right(c, root.w + GAP_X * 2.0, cur)
                cur += _sub_h(c) + _GAP_Y
            total = cur - _GAP_Y if cur else 0.0
            root.y = max(0.0, (total - root.h) / 2.0)
        else:
            hs = [_sub_h(c) for c in kids]
            total_all = sum(hs) + _GAP_Y * (len(kids) - 1)
            half = total_all / 2.0
            acc, split = 0.0, len(kids)
            for i, h in enumerate(hs):
                acc += h + (_GAP_Y if i else 0.0)
                if acc >= half:
                    split = i + 1
                    break
            right, left = kids[:split], kids[split:]
            for side, group in ((1, right), (-1, left)):
                if not group:
                    continue
                gh = sum(_sub_h(c) for c in group) + _GAP_Y * (len(group) - 1)
                cur = (total_all - gh) / 2.0
                for c in group:
                    if side > 0:
                        _place_right(c, root.w + GAP_X * 2.0, cur)
                    else:
                        _place_left(c, -GAP_X * 1.25, cur)
                    cur += _sub_h(c) + _GAP_Y
            root.y = (total_all - root.h) / 2.0

    xs = [n.x for n in walk(root)] + [n.x + n.w for n in walk(root)]
    ys = [n.y for n in walk(root)] + [n.y + n.h for n in walk(root)]
    return min(xs), min(ys), max(xs), max(ys)


def fit(root: Node, box: Tuple[float, float, float, float],
        margin: float) -> Tuple[float, float, float, float]:
    """平移使内容贴合画布并返回画布尺寸。"""
    minx, miny, maxx, maxy = box
    dx, dy = margin - minx, margin - miny
    for n in walk(root):
        n.x += dx
        n.y += dy
    return maxx - minx + 2 * margin, maxy - miny + 2 * margin


@dataclass
class Edge:
    p0: Tuple[float, float]
    p3: Tuple[float, float]
    c1: Tuple[float, float]
    c2: Tuple[float, float]
    color: str
    w0: float = 8.0
    w1: float = 2.0
    pts: object = None


def bezier_point(e: Edge, t: float) -> Tuple[float, float]:
    u = 1 - t
    return (
        (u ** 3) * e.p0[0] + 3 * u * u * t * e.c1[0] + 3 * u * t * t * e.c2[0] + (t ** 3) * e.p3[0],
        (u ** 3) * e.p0[1] + 3 * u * u * t * e.c1[1] + 3 * u * t * t * e.c2[1] + (t ** 3) * e.p3[1],
    )


def ribbon(e: Edge, steps: int = 34) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """把一条中心线贝塞尔展开成左右两侧轮廓点（宽度从 w0 锥形收到 w1）。

    画成填充多边形而不是描边，才有 XMind 那种"树枝由粗到细"的手感。
    """
    left, right = [], []
    pts = e.pts if e.pts else [bezier_point(e, i / steps) for i in range(steps + 1)]
    for i, (x, y) in enumerate(pts):
        t = i / max(1, len(pts) - 1)
        half = (e.w1 + (e.w0 - e.w1) * (1 - t) ** TAPER_EXP) / 2.0
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == len(pts) - 1:
            tx, ty = x - pts[-2][0], y - pts[-2][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = (tx * tx + ty * ty) ** 0.5 or 1.0
        nx, ny = -ty / L, tx / L
        left.append((x + nx * half, y + ny * half))
        right.append((x - nx * half, y - ny * half))
    return left, right


def _round_polyline(corners, r, seg=9):
    out = [corners[0]]
    for i in range(1, len(corners) - 1):
        p, c, q = corners[i - 1], corners[i], corners[i + 1]
        v1 = (p[0] - c[0], p[1] - c[1])
        v2 = (q[0] - c[0], q[1] - c[1])
        l1 = math.hypot(*v1) or 1.0
        l2 = math.hypot(*v2) or 1.0
        rr = min(r, l1 / 2.0, l2 / 2.0)
        a = (c[0] + v1[0] / l1 * rr, c[1] + v1[1] / l1 * rr)
        b = (c[0] + v2[0] / l2 * rr, c[1] + v2[1] / l2 * rr)
        out.append(a)
        for k in range(1, seg):
            t = k / seg
            u = 1.0 - t
            out.append((u * u * a[0] + 2 * u * t * c[0] + t * t * b[0],
                        u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]))
        out.append(b)
    out.append(corners[-1])
    return out


def elbow_pts(p0, p3, vertical=False, bus_off=None):
    """正交折线：横平竖直，转角小圆角。"""
    x0, y0 = p0
    x3, y3 = p3
    # 偏移太小时折线会变成一个小 S 形疙瘩，不如直接斜过去（斜角 < 8° 看不出来）
    if abs(x3 - x0) < 2.0 or abs(y3 - y0) < 2.0:
        return [p0, p3]
    if bus_off is not None:
        # 树图：同一父节点的所有孩子共用一根竖杆，避免各走各的线互相穿插。
        bx = x0 + bus_off
        corners = [(x0, y0), (bx, y0), (bx, y3), (x3, y3)]
    elif not vertical and abs(x3 - x0) >= abs(y3 - y0):
        mx = (x0 + x3) / 2.0
        corners = [(x0, y0), (mx, y0), (mx, y3), (x3, y3)]
    else:
        # 竖直走向：横杆贴着父节点底边（半截被节点盖住），再在子节点中心线上直落。
        # 兄弟的横杆正好拼成一条母线，每个孩子只有一个直角，不会出现小 S 疙瘩。
        corners = [(x0, y0), (x3, y0), (x3, y3)]
    return _round_polyline(corners, ELBOW_R)


def build_edges(root: Node, theme: dict, kind: str) -> List[Edge]:
    edges: List[Edge] = []
    for parent in walk(root):
        n_kids = len(parent.children)
        for i, child in enumerate(parent.children):
            if kind in ("org", "timeline"):
                p0 = (parent.cx(), parent.y + parent.h)
                p3 = (child.cx(), child.y)
                dy = p3[1] - p0[1]
                c1 = (p0[0], p0[1] + dy * 0.55)
                c2 = (p3[0], p3[1] - dy * 0.55)
            else:
                rightward = child.x >= parent.cx()
                # 第一层子节点从父节点边缘的不同高度出发，避免所有连线
                # 在同一个点上叠成一束；深层仍从中心出发，保持干净。
                if parent.depth == 0 and n_kids > 1:
                    span = parent.h * 0.34
                    k = i - (n_kids - 1) / 2.0
                    k /= max(1e-6, (n_kids - 1) / 2.0)
                    p0_y = parent.cy() + k * span
                else:
                    p0_y = parent.cy()
                if rightward:
                    # 胶囊形状的圆角处，正对边缘的切线会让树枝切口露在形外；
                    # 一二层直接从中心长出来，切口被形状盖住（XMind 也是这么画的）。
                    p0 = (parent.cx() if parent.depth <= 1 else parent.x + parent.w, p0_y)
                    p3 = (child.x, child.cy())
                else:
                    p0 = (parent.cx() if parent.depth <= 1 else parent.x, p0_y)
                    p3 = (child.x + child.w, child.cy())
                if CONNECTOR == "elbow":
                    # 折线没有"藏在形状里"的问题，从节点边缘正中出发即可，
                    # 而且全部从同一高度出发，才不会各走各的台阶。
                    p0 = ((parent.x + parent.w) if rightward else parent.x, parent.cy())
                dx = p3[0] - p0[0]
                dy = p3[1] - p0[1]
                if abs(dy) > 1.6 * abs(dx):
                    # 连线几乎竖直时（单侧布局的入口分支），用斜向 S 形，
                    # 否则所有曲线会贴着父节点排成一束"竖条"。
                    c1 = (p0[0] + dx * 0.12, p0[1] + dy * 0.42)
                    c2 = (p3[0] - dx * 0.12, p3[1] - dy * 0.42)
                else:
                    c1 = (p0[0] + dx * 0.52, p0[1])
                    c2 = (p3[0] - dx * 0.52, p3[1])
            bc = branch_color(theme, parent.branch if parent.depth else child.branch)
            color = mix(bc, theme["ink"] if not theme["dark"] else theme["bg"],
                        EDGE_MIX[min(parent.depth, 2)])
            w0, w1 = EDGE_W[min(parent.depth, 2)]
            if theme["dark"]:
                color = mix(color, theme["bg"], 0.10)
            if CONNECTOR == "elbow":
                pts = elbow_pts(p0, p3, kind in ("org", "timeline"),
                                GAP_X * 0.5 if kind == "tree" else None)
            elif CONNECTOR == "straight":
                pts = [p0, p3]
            else:
                pts = None
            edges.append(Edge(p0, p3, c1, c2, color, w0, w1, pts))
    return edges


def _lum(c: str) -> float:
    r, g, b = _rgb(c)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def _on(fill: str) -> str:
    """按底色亮度选字色：浅底用墨，深底用白，任何风格下都有对比。"""
    return "#FFFFFF" if _lum(fill) < 0.56 else "#16181D"


def node_style(n: Node, theme: dict) -> dict:
    lv = _level(n.depth)
    bc = branch_color(theme, n.branch)
    s = style_of()
    mode = s["fill"]
    base = "#FFFFFF" if theme["child_fill_base"] == "white" else theme["bg"]
    shadow = bool(s["shadow"])
    bw = s["border_w"]
    bar = None

    if lv == 0:
        st = {"fill": theme["root_fill"], "text": theme["root_text"],
              "border": theme.get("root_border"), "radius": s["radius"][0],
              "bold": True, "shadow": shadow, "border_w": bw}
    elif mode == "theme":
        if lv == 1:
            st = {"fill": bc, "text": theme["l1_text"], "border": None,
                  "radius": s["radius"][1], "bold": True}
        else:
            # 二级比三级多一分颜色：三级是叶子，二级是子干，视觉重量要拉开
            ft = theme["child_fill_t"] - (0.20 if lv == 2 else 0.0)
            bt = max(0.0, theme["child_border_t"] - (0.08 if lv == 2 else 0.0))
            st = {"fill": mix(bc, base, ft), "text": theme["node_text"],
                  "border": mix(bc, theme["bg"], bt),
                  "radius": s["radius"][2 if lv == 2 else 3], "bold": False}
        st.update(shadow=shadow, border_w=bw)
    elif mode == "card":
        # 浅底卡片 + 左侧色条：色只用来标记归属，不铺满整块
        if lv == 1:
            fill = mix(bc, base, 0.74)
            st = {"fill": fill, "text": _on(fill),
                  "border": mix(bc, theme["bg"], 0.55),
                  "radius": s["radius"][1], "bold": True}
        else:
            fill = base if lv >= 3 else mix(bc, base, 0.93)
            st = {"fill": fill, "text": _on(fill),
                  "border": mix(theme["ink"], theme["bg"], 0.86),
                  "radius": s["radius"][2 if lv == 2 else 3], "bold": False}
        bar = bc
        st.update(shadow=shadow, border_w=bw)
    elif mode == "solid":
        # 色块：一级整块分支色，叶子是白底 + 2pt 同色边（印刷风）
        if lv == 1:
            st = {"fill": bc, "text": _on(bc), "border": None,
                  "radius": s["radius"][1], "bold": True}
        else:
            # 叶子是纯白块 + 同色粗边，像印刷海报上的方框
            fill = base
            st = {"fill": fill, "text": _on(fill), "border": bc,
                  "radius": s["radius"][2 if lv == 2 else 3], "bold": lv == 2}
        st.update(shadow=shadow, border_w=bw)
    elif mode == "clear":
        # 线框：只有描边和字，没有色块
        st = {"fill": theme["bg"], "text": theme["ink"],
              "border": bc, "radius": s["radius"][lv], "bold": lv <= 1,
              "shadow": shadow, "border_w": bw}
    else:  # mono
        fill = mix(theme["ink"], theme["bg"], 0.945)
        st = {"fill": fill, "text": theme["ink"],
              "border": mix(theme["ink"], theme["bg"], 0.80),
              "radius": s["radius"][lv], "bold": lv <= 1,
              "shadow": shadow, "border_w": bw}
        bar = bc

    st["bar"] = bar
    st["bar_w"] = (s["bar"] if bar else 0.0) * (1.0 if lv <= 1 else 0.76)
    if bar:
        bh = min(n.h - 6.0, max(9.0, n.h * s.get("bar_h", 0.46)))
        st["bar_box"] = (n.x + 5.4, n.y + (n.h - bh) / 2.0, st["bar_w"], bh)
    else:
        st["bar_box"] = None
    # 单行居中；多行左对齐（避免窄节点里参差）
    st["align"] = "center" if (len(n.lines) <= 1 or lv <= 1) else "left"
    longest = max((text_width(t, n.fs, n.bold) for t in n.lines), default=0.0)
    st["padx"] = max(0.0, (n.w - longest) / 2.0)
    if bar:
        st["padx"] += st["bar_w"] * 0.55
    return st


def _svg_bar(n: Node, st: dict) -> str:
    bx, by, bw, bh = st["bar_box"]
    return (f'<rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" '
            f'rx="{bw / 2:.2f}" fill="{st["bar"]}"/>')


# ---------------------------------------------------------------- 解析

def _clean(s: str) -> str:
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)      # [text](url)
    s = re.sub(r"(\*\*|__)(.*?)\1", r"\2", s)           # 粗体
    s = re.sub(r"(\*|_)(.*?)\1", r"\2", s)              # 斜体
    s = re.sub(r"`([^`]*)`", r"\1", s)                  # 行内代码
    s = re.sub(r"^\s*[-*+]\s+\[[ xX]\]\s*", "", s)      # 任务列表
    return s.strip()


def parse_markdown(text: str) -> Node:
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines = lines[i + 1:]
                break

    root: Optional[Node] = None
    stack: List[Tuple[int, Node]] = []   # (depth, node)
    heading_depth = 0

    for raw in lines:
        if not raw.strip():
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", raw)
        if m:
            d = len(m.group(1)) - 1
            heading_depth = len(m.group(1)) - 1
            node = Node(_clean(m.group(2)), depth=d)
            while stack and stack[-1][0] >= d:
                stack.pop()
            if stack:
                stack[-1][1].children.append(node)
            elif root is None:
                root = node
            else:
                root.children.append(node)
            stack.append((d, node))
            continue

        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", raw)
        if m:
            indent = len(m.group(1).replace("\t", "  "))
            d = heading_depth + 1 + indent // 2
            node = Node(_clean(m.group(3)), depth=d)
            while stack and stack[-1][0] >= d:
                stack.pop()
            if stack:
                stack[-1][1].children.append(node)
            elif root is None:
                root = node
            else:
                root.children.append(node)
            stack.append((d, node))
            continue

        # 普通段落：挂到当前节点下作为注记
        txt = _clean(raw)
        if not txt:
            continue
        d = (stack[-1][0] + 1) if stack else 0
        node = Node(txt, depth=d)
        if stack:
            stack[-1][1].children.append(node)
        elif root is None:
            root = node
        else:
            root.children.append(node)
        stack.append((d, node))

    if root is None:
        root = Node("空", depth=0)
    return normalize(root)


def parse_indent(text: str) -> Node:
    rows: List[Tuple[int, Node]] = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        sp = len(raw) - len(raw.lstrip(" \t"))
        depth = sp // 2 if "\t" not in raw[:1] else sp
        rows.append((depth, Node(_clean(raw.strip()), depth=0)))
    if not rows:
        return Node("空", depth=0)
    root = rows[0][1]
    stack = [(rows[0][0], root)]
    for depth, node in rows[1:]:
        while len(stack) > 1 and stack[-1][0] >= depth:
            stack.pop()
        stack[-1][1].children.append(node)
        stack.append((depth, node))
    return normalize(root)


def _from_obj(obj, depth: int = 0) -> Node:
    if isinstance(obj, str):
        return Node(obj, depth=depth)
    if isinstance(obj, dict):
        text = obj.get("text") or obj.get("title") or obj.get("name") or ""
        kids = obj.get("children") or []
        n = Node(str(text), depth=depth)
        n.children = [_from_obj(k, depth + 1) for k in kids]
        return n
    if isinstance(obj, (list, tuple)):
        raise ValueError("list at top level")
    return Node(str(obj), depth=depth)


def parse_json(text: str) -> Node:
    obj = json.loads(text)
    if isinstance(obj, dict) and "text" not in obj and "children" not in obj:
        # {根: {子: ...}} 形式
        def conv(d, depth=0):
            out = []
            for k, v in d.items():
                n = Node(str(k), depth=depth)
                if isinstance(v, dict):
                    n.children = conv(v, depth + 1)
                elif isinstance(v, list):
                    n.children = [_from_obj(x, depth + 1) for x in v]
                out.append(n)
            return out
        kids = conv(obj, 0)
        if len(kids) == 1:
            return normalize(kids[0])
        root = Node(os.path.basename(os.getcwd()), depth=-1)
        root.children = kids
        return normalize(root)
    return normalize(_from_obj(obj))


def normalize(root: Node) -> Node:
    """重算深度与分支序号。"""
    def rec(n: Node, depth: int, branch: int) -> None:
        n.depth = depth
        n.branch = branch
        for i, c in enumerate(n.children):
            rec(c, depth + 1, i if depth == 0 else branch)
    rec(root, 0, 0)
    return root


def to_markdown(n: Node, depth: int = 0) -> str:
    out = []
    if depth == 0:
        out.append("# " + n.text)
        for c in n.children:
            out.append(to_markdown(c, 1))
    elif depth == 1:
        out.append("## " + n.text)
        for c in n.children:
            out.append(to_markdown(c, 2))
    else:
        out.append("  " * (depth - 2) + "- " + n.text)
        if not n.children:
            out.append("")
        for c in n.children:
            out.append(to_markdown(c, depth + 1))
    return "\n".join(out)


# ---------------------------------------------------------------- SVG

def _svg_text(n: Node, st: dict) -> str:
    lh = n.fs * 1.30
    total = len(n.lines) * lh
    cy = n.y + n.h / 2.0
    top = cy - total / 2.0 + lh / 2.0
    left_mode = st.get("align") == "left"
    x = n.x + st.get("padx", 0.0) if left_mode else n.cx()
    anchor = "start" if left_mode else "middle"
    parts = []
    for i, line in enumerate(n.lines):
        y = top + i * lh
        esc = (line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" '
            f'dominant-baseline="central" font-size="{n.fs:.2f}" '
            f'font-weight="{"700" if st["bold"] else "400"}" fill="{st["text"]}">{esc}</text>')
    return "\n".join(parts)


def render_svg(root: Node, edges: List[Edge], theme: dict, W: float, H: float,
               header: dict) -> str:
    op = min(0.55, theme.get("shadow", 30) / 255.0 * 1.9)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="0 0 {W:.2f} {H:.2f}" font-family=\'{FONT_FAMILY}\'>',
           '<defs><filter id="nsh" x="-25%" y="-30%" width="150%" height="180%">'
           f'<feDropShadow dx="0" dy="2.2" stdDeviation="3.0" flood-color="#000000" '
           f'flood-opacity="{op:.3f}"/></filter></defs>',
           f'<rect width="{W:.2f}" height="{H:.2f}" fill="{theme["bg"]}"/>']

    ctr = header.get("align") == "center"
    hx = W / 2 if ctr else header.get("x", 56.0)
    anchor = ' text-anchor="middle"' if ctr else ""
    if header.get("kicker"):
        out.append(f'<text x="{hx:.2f}" y="{header["kicker_y"]:.2f}" '
                   f'font-size="9.0" letter-spacing="2.6" fill="{theme["muted"]}" '
                   f'font-weight="700"{anchor}>{header["kicker"]}</text>')
    if header.get("title"):
        out.append(f'<text x="{hx:.2f}" y="{header["title_y"]:.2f}" '
                   f'font-size="26" font-weight="700" fill="{theme["ink"]}"'
                   f'{anchor} dominant-baseline="hanging">{header["title"]}</text>')
    if header.get("note"):
        out.append(f'<text x="{W - header["x"]:.2f}" y="{header["title_y"] + 8:.2f}" '
                   f'font-size="9.6" fill="{theme["muted"]}" text-anchor="end" '
                   f'dominant-baseline="hanging">{header["note"]}</text>')

    if header.get("rule_y"):
        out.append(f'<line x1="{header["x"]:.2f}" y1="{header["rule_y"]:.2f}" '
                   f'x2="{W - header["x"]:.2f}" y2="{header["rule_y"]:.2f}" '
                   f'stroke="{header["rule"]}" stroke-width="0.9"/>')

    # 树枝：填充的锥形多边形（由粗到细），不是描边

    for e in edges:
        left, right = ribbon(e)
        pts = left + right[::-1]
        d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"
        out.append(f'<path d="{d}" fill="{e.color}"/>')

    for n in walk(root):
        st = node_style(n, theme)
        rx = min(st["radius"], n.h / 2.0)
        bw = st.get("border_w", 1.1)
        border = (f' stroke="{st["border"]}" stroke-width="{bw:.2f}"' if st["border"] else "")
        filt = ' filter="url(#nsh)"' if (st["shadow"] and op > 0.01) else ""
        out.append(f'<rect x="{n.x:.2f}" y="{n.y:.2f}" width="{n.w:.2f}" '
                   f'height="{n.h:.2f}" rx="{rx:.2f}" fill="{st["fill"]}"{border}{filt}/>')
        if st.get("bar"):
            out.append(_svg_bar(n, st))
        out.append(_svg_text(n, st))

    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- PNG

def _bezier_points(e: Edge, steps: int = 26) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = (u ** 3) * e.p0[0] + 3 * u * u * t * e.c1[0] + 3 * u * t * t * e.c2[0] + (t ** 3) * e.p3[0]
        y = (u ** 3) * e.p0[1] + 3 * u * u * t * e.c1[1] + 3 * u * t * t * e.c2[1] + (t ** 3) * e.p3[1]
        pts.append((x, y))
    return pts


def render_png(root: Node, edges: List[Edge], theme: dict, W: float, H: float,
               header: dict, scale: float = 2.0, ss: int = 2) -> "Image.Image":
    from PIL import ImageFilter

    S = scale * ss                     # 超采样倍数：先放大画，再缩回去，边缘才有抗锯齿
    size = (int(W * S), int(H * S))
    img = Image.new("RGB", size, theme["bg"])

    # 阴影：一次性画进蒙版再模糊，比逐个节点模糊快得多
    alpha = theme.get("shadow", 30)
    if alpha:
        mask = Image.new("L", size, 0)
        md = ImageDraw.Draw(mask)
        for n in walk(root):
            st = node_style(n, theme)
            if not st["shadow"]:
                continue
            rx = min(st["radius"], n.h / 2.0)
            box = [n.x * S, (n.y + 3.0) * S, (n.x + n.w) * S, (n.y + n.h + 3.0) * S]
            md.rounded_rectangle(box, radius=rx * S, fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(4.2 * S))
        mask = mask.point(lambda v: int(v * alpha / 255.0))
        img.paste(theme["shadow_color"], (0, 0), mask)

    d = ImageDraw.Draw(img)

    ctr = header.get("align") == "center"
    if header.get("rule_y"):
        ry = header["rule_y"] * S
        d.rectangle([header["x"] * S, ry, (W - header["x"]) * S, ry + max(1.0, 0.9 * S)],
                    fill=header["rule"])

    if header.get("kicker"):
        f = _pil_font(int(9.0 * S), True)
        d.text(((W / 2 if ctr else header["x"]) * S, header["kicker_y"] * S), header["kicker"],
               font=f, fill=theme["muted"], anchor="ms" if ctr else "ls")
    if header.get("title"):
        f = _pil_font(int(26 * S), True)
        d.text(((W / 2 if ctr else header["x"]) * S, (header["title_y"] + 13) * S),
               header["title"], font=f, fill=theme["ink"], anchor="mm" if ctr else "lm")
    if header.get("note"):
        f = _pil_font(int(9.6 * S), False)
        d.text(((W - header["x"]) * S, (header["title_y"] + 15) * S), header["note"],
               font=f, fill=theme["muted"], anchor="rm")

    for e in edges:
        left, right = ribbon(e)
        poly = [(x * S, y * S) for x, y in left + right[::-1]]
        d.polygon(poly, fill=e.color)

    for n in walk(root):
        st = node_style(n, theme)
        rx = min(st["radius"], n.h / 2.0)
        box = [n.x * S, n.y * S, (n.x + n.w) * S, (n.y + n.h) * S]
        bw = st.get("border_w", 1.1)
        d.rounded_rectangle(box, radius=rx * S, fill=st["fill"],
                            outline=st["border"], width=max(1, int(round(bw * S))) if st["border"] else 0)
        if st.get("bar"):
            bx, by, bw2, bh2 = st["bar_box"]
            d.rounded_rectangle([bx * S, by * S, (bx + bw2) * S, (by + bh2) * S],
                                radius=bw2 * S / 2.0, fill=st["bar"])
        lh = n.fs * 1.30 * S
        total = len(n.lines) * lh
        top = (n.y + n.h / 2.0) * S - total / 2.0 + lh / 2.0
        f = _pil_font(max(4, int(round(n.fs * S))), st["bold"])
        if st.get("align") == "left":
            for i, line in enumerate(n.lines):
                d.text(((n.x + st.get("padx", 0.0)) * S, top + i * lh), line,
                       font=f, fill=st["text"], anchor="lm")
        else:
            for i, line in enumerate(n.lines):
                d.text((n.cx() * S, top + i * lh), line, font=f, fill=st["text"], anchor="mm")
    return img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)


# ---------------------------------------------------------------- PPTX

def _add_ribbon(slide, e: Edge, sc: float, T) -> None:
    """把树枝画成填充的锥形多边形（原生自由形状，可在 PowerPoint 里改色）。"""
    from lxml import etree
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.oxml.ns import qn
    from pptx.util import Emu

    A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
    left, right = ribbon(e)
    pts = [T(p) for p in (left + right[::-1])]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = min(xs), min(ys)
    w = max(max(xs) - x0, 0.6)
    h = max(max(ys) - y0, 0.6)
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                 Emu(int(x0 * PT_EMU)), Emu(int(y0 * PT_EMU)),
                                 Emu(int(w * PT_EMU)), Emu(int(h * PT_EMU)))
    box.shadow.inherit = False
    box.line.fill.background()
    box.fill.solid()
    box.fill.fore_color.rgb = _to_rgb(e.color)

    def loc(p):
        return (max(0, int((p[0] - x0) * PT_EMU)), max(0, int((p[1] - y0) * PT_EMU)))

    W, H = max(1, int(w * PT_EMU)), max(1, int(h * PT_EMU))
    (ax, ay) = loc(pts[0])
    segs = "".join(
        f'<a:lnTo><a:pt x="{loc(p)[0]}" y="{loc(p)[1]}"/></a:lnTo>' for p in pts[1:])
    xml = (
        f'<a:custGeom xmlns:a="{A_NS}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
        f'<a:rect l="0" t="0" r="r" b="b"/><a:pathLst>'
        f'<a:path w="{W}" h="{H}">'
        f'<a:moveTo><a:pt x="{ax}" y="{ay}"/></a:moveTo>{segs}<a:close/>'
        f'</a:path></a:pathLst></a:custGeom>')
    sp_pr = box._element.spPr
    old = sp_pr.find(qn("a:prstGeom"))
    if old is not None:
        old.getparent().replace(old, etree.fromstring(xml))
    return box


def _soft_shadow(shape, alpha: int) -> None:
    """给形状加一层很淡的投影（PowerPoint 原生 outerShdw 效果）。"""
    from lxml import etree
    from pptx.oxml.ns import qn
    A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
    sp_pr = shape._element.spPr
    eff = sp_pr.find(qn("a:effectLst"))
    if eff is None:
        eff = etree.SubElement(sp_pr, qn("a:effectLst"))
    for ch in list(eff):
        eff.remove(ch)
    xml = (
        f'<a:outerShdw xmlns:a="{A_NS}" blurRad="38100" dist="27940" '
        f'dir="5400000" algn="ctr" rotWithShape="0">'
        f'<a:srgbClr val="000000"><a:alpha val="{int(alpha) * 1000}"/></a:srgbClr>'
        f'</a:outerShdw>')
    eff.append(etree.fromstring(xml))


def _to_rgb(hex_color: str):
    from pptx.dml.color import RGBColor
    r, g, b = _rgb(hex_color)
    return RGBColor(r, g, b)


def _add_node(slide, n: Node, st: dict, padx: float = 0.0, shade: float = 0.0):
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Emu, Pt

    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                 Emu(int(n.x * PT_EMU)), Emu(int(n.y * PT_EMU)),
                                 Emu(int(n.w * PT_EMU)), Emu(int(n.h * PT_EMU)))
    box.shadow.inherit = False
    box.adjustments[0] = min(0.5, st["radius"] / max(1.0, min(n.w, n.h)))
    box.fill.solid()
    box.fill.fore_color.rgb = _to_rgb(st["fill"])
    if st["border"]:
        box.line.color.rgb = _to_rgb(st["border"])
        box.line.width = Pt(st.get("border_w", 0.9))
    else:
        box.line.fill.background()
    if shade:
        _soft_shadow(box, shade)

    if st.get("bar"):
        from pptx.enum.shapes import MSO_SHAPE as _MS
        bx, by, bw2, bh2 = st["bar_box"]
        bs = slide.shapes.add_shape(
            _MS.ROUNDED_RECTANGLE,
            Emu(int(bx * PT_EMU)), Emu(int(by * PT_EMU)),
            Emu(int(bw2 * PT_EMU)), Emu(int(max(1.0, bh2) * PT_EMU)))
        bs.shadow.inherit = False
        bs.line.fill.background()
        bs.adjustments[0] = 0.5
        bs.fill.solid()
        bs.fill.fore_color.rgb = _to_rgb(st["bar"])

    tf = box.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    if st.get("align") == "left":
        tf.margin_left = Emu(int(padx * PT_EMU))
        align = PP_ALIGN.LEFT
    else:
        tf.margin_left = Emu(0)
        align = PP_ALIGN.CENTER
    for i, line in enumerate(n.lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line
        run.font.size = Pt(n.fs)
        run.font.bold = st["bold"]
        run.font.name = PPT_FONT
        run.font.color.rgb = _to_rgb(st["text"])
    return box


def render_pptx(root: Node, edges: List[Edge], theme: dict, header: dict, path: str,
                slide_w: float = 960.0, slide_h: float = 540.0,
                scale: float = 1.0, offset=(0.0, 0.0)):
    from pptx import Presentation
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Emu, Pt

    prs = Presentation()
    prs.slide_width = Emu(int(slide_w * PT_EMU))
    prs.slide_height = Emu(int(slide_h * PT_EMU))
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = _to_rgb(theme["bg"])

    ox, oy = offset
    sc = scale

    def T(p):
        return (p[0] * sc + ox, p[1] * sc + oy)

    for e in edges:
        _add_ribbon(slide, e, sc, T)

    for n in walk(root):
        st = node_style(n, theme)
        # 克隆一份用于缩放
        sn = Node(n.text, [], n.depth, n.branch)
        sn.lines, sn.fs, sn.bold = n.lines, n.fs * sc, st["bold"]
        x, y = T((n.x, n.y))
        sn.x, sn.y = x, y
        sn.w, sn.h = n.w * sc, n.h * sc
        _add_node(slide, sn, st, padx=st.get("padx", 0.0) * sc,
                  shade=(theme.get("shadow", 30) * 0.8) if st["shadow"] else 0)

    ctr = header.get("align") == "center"
    if header.get("kicker"):
        if ctr:
            _text(slide, 0, header["kicker_y"] - 9, slide_w, 15,
                  header["kicker"], 9.0, theme["muted"], True, align=PP_ALIGN.CENTER)
        else:
            _text(slide, header["x"], header["kicker_y"] - 9, 420, 15,
                  header["kicker"], 9.0, theme["muted"], True)
    if header.get("title"):
        if ctr:
            _text(slide, 0, header["title_y"], slide_w, 40,
                  header["title"], 26, theme["ink"], True, align=PP_ALIGN.CENTER)
        else:
            _text(slide, header["x"], header["title_y"], 680, 40,
                  header["title"], 26, theme["ink"], True)
    if header.get("rule_y"):
        from pptx.enum.shapes import MSO_SHAPE
        rl = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Emu(int(header["x"] * PT_EMU)), Emu(int(header["rule_y"] * PT_EMU)),
            Emu(int((slide_w - 2 * header["x"]) * PT_EMU)), Emu(int(0.9 * PT_EMU)))
        rl.shadow.inherit = False
        rl.line.fill.background()
        rl.fill.solid()
        rl.fill.fore_color.rgb = _to_rgb(header["rule"])
    if header.get("note"):
        _text(slide, slide_w - header["x"] - 380, header["title_y"] + 6, 380, 20,
              header["note"], 9.6, theme["muted"], False, align=PP_ALIGN.RIGHT)

    prs.save(path)
    return path


PR_ALIGN_L = None


def _text(slide, x, y, w, h, text, size, color, bold, align=None):
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Emu, Pt
    tb = slide.shapes.add_textbox(Emu(int(x * PT_EMU)), Emu(int(y * PT_EMU)),
                                  Emu(int(w * PT_EMU)), Emu(int(h * PT_EMU)))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]
    p.alignment = align or PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = PPT_FONT
    r.font.color.rgb = _to_rgb(color)
    return tb


# ---------------------------------------------------------------- HTML

HTML_TMPL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>@TITLE@</title>
<style>
  html,body{margin:0;height:100%;background:@BG@;overflow:hidden}
  #stage{position:absolute;left:0;top:0;transform-origin:0 0;cursor:grab}
  #stage.drag{cursor:grabbing}
  #stage svg{display:block}
  #hud{position:fixed;right:14px;bottom:12px;display:flex;gap:4px;align-items:center;
    background:rgba(255,255,255,.84);border:1px solid rgba(0,0,0,.08);border-radius:10px;
    padding:5px 7px;color:#5B6270;font:12px/1.4 -apple-system,"Segoe UI",system-ui,sans-serif;
    user-select:none;box-shadow:0 2px 10px rgba(0,0,0,.06)}
  #hud button{font:inherit;border:0;background:transparent;color:#1B1D22;cursor:pointer;
    padding:2px 7px;border-radius:6px}
  #hud button:hover{background:rgba(0,0,0,.06)}
  #pct{min-width:42px;text-align:center;font-variant-numeric:tabular-nums}
</style></head>
<body>
<div id="stage" data-w="@W@" data-h="@H@">@SVG@</div>
<div id="hud"><button id="zo">−</button><span id="pct">100%</span><button id="zi">+</button>
<button id="rs">适应</button></div>
<script>
(function(){
  var st=document.getElementById('stage'),pct=document.getElementById('pct');
  var W=+st.dataset.w,H=+st.dataset.h,k=1,tx=0,ty=0;
  function paint(){st.style.transform='translate('+tx+'px,'+ty+'px) scale('+k+')';
    pct.textContent=Math.round(k*100)+'%';}
  function fit(){k=Math.min(innerWidth/(W*1.06),innerHeight/(H*1.06));
    tx=(innerWidth-W*k)/2;ty=(innerHeight-H*k)/2;paint();}
  function zoomAt(mx,my,f){var nk=Math.min(6,Math.max(.15,k*f));
    tx=mx-(mx-tx)*(nk/k);ty=my-(my-ty)*(nk/k);k=nk;paint();}
  st.addEventListener('wheel',function(e){e.preventDefault();
    var r=st.getBoundingClientRect();
    zoomAt(e.clientX-r.left,e.clientY-r.top,Math.exp(-e.deltaY*0.0016));},{passive:false});
  var down=false,lx=0,ly=0;
  st.addEventListener('pointerdown',function(e){down=true;lx=e.clientX;ly=e.clientY;
    st.classList.add('drag');st.setPointerCapture(e.pointerId);});
  st.addEventListener('pointermove',function(e){if(!down)return;
    tx+=e.clientX-lx;ty+=e.clientY-ly;lx=e.clientX;ly=e.clientY;paint();});
  st.addEventListener('pointerup',function(e){down=false;st.classList.remove('drag');});
  st.addEventListener('dblclick',function(){fit();});
  document.getElementById('zi').onclick=function(){zoomAt(innerWidth/2,innerHeight/2,1.25);};
  document.getElementById('zo').onclick=function(){zoomAt(innerWidth/2,innerHeight/2,0.8);};
  document.getElementById('rs').onclick=fit;
  addEventListener('resize',fit);
  fit();
})();
</script></body></html>
"""


def render_html(svg: str, theme: dict, title: str, W: float, H: float) -> str:
    """自包含交互视图：内嵌同一份 SVG，滚轮缩放、拖动平移、双击复位（离线可用）。"""
    return (HTML_TMPL.replace("@TITLE@", title or "mindmap")
            .replace("@BG@", theme["bg"])
            .replace("@W@", f"{W:.0f}").replace("@H@", f"{H:.0f}")
            .replace("@SVG@", svg))


# ---------------------------------------------------------------- CLI

def autofit(root: Node, kind: str, canvas: str, has_hdr: bool, margin: float = 38.0):
    """撑开层距，让图形的长宽比贴近画布（组织结构图撑竖向层距，双侧图撑行距）。"""
    global _GAP_Y, _GAP_Y_ORG, _TL_GAP
    if canvas not in ("slide", "a4"):
        return layout(root, kind)
    CW, CH = (960.0, 540.0) if canvas == "slide" else (842.0, 595.0)
    inner_w = CW - 2 * margin
    inner_h = CH - (122.0 if has_hdr else margin) - margin
    target = inner_h / inner_w

    def aspect():
        b = layout(root, kind)
        ww, hh = b[2] - b[0], b[3] - b[1]
        return hh / max(ww, 1e-6), b

    if kind == "timeline":
        # 时间轴是竖向长条：把列间距撑开铺满画布宽度，而不是三列缩在中间
        best_g = _TL_GAP
        for g in (34.0, 48.0, 64.0, 84.0, 108.0, 136.0, 170.0, 210.0, 260.0):
            _TL_GAP = g
            a, _ = aspect()
            if a >= target * 0.98:
                best_g = g
            else:
                break
        _TL_GAP = best_g
        return layout(root, kind)
    if kind == "org":
        best_g, best_box = GAP_Y_ORG, None
        for g in (GAP_Y_ORG, 34.0, 44.0, 56.0, 70.0, 86.0, 104.0, 124.0):
            _GAP_Y_ORG = g
            a, b = aspect()
            ww, hh = b[2] - b[0], b[3] - b[1]
            if hh * inner_w <= ww * inner_h * 1.02:
                best_g, best_box = g, b
            else:
                break
        _GAP_Y_ORG = best_g
        return layout(root, kind)
    best_g, best_box = GAP_Y, None
    for g in (GAP_Y, 17.0, 20.0, 26.0, 34.0, 44.0, 56.0):
        _GAP_Y = g
        a, b = aspect()
        if a <= target * 1.03:
            best_g, best_box = g, b
        else:
            break
    _GAP_Y = best_g
    return layout(root, kind)


def main(argv: Optional[Sequence[str]] = None) -> int:
    global _GAP_Y_ORG
    ap = argparse.ArgumentParser(
        prog="mindmap.py",
        description="从大纲生成思维导图：SVG / PNG / PPTX / 交互 HTML（共用同一套布局）")
    ap.add_argument("input", nargs="?", help="输入文件：.md / .json / .txt（缩进大纲）")
    ap.add_argument("-o", "--out", default="mindmap", help="输出前缀，默认 mindmap")
    ap.add_argument("--layout", default="two-sided",
                    choices=["two-sided", "tree", "org", "timeline"],
                    help="布局：双侧/单侧树/组织结构/时间轴")
    ap.add_argument("--theme", default="paper", help="主题名，--list-themes 查看")
    ap.add_argument("--style", default="pill", help="视觉风格，--list-styles 查看")
    ap.add_argument("--formats", default="svg,png,pptx", help="要产出的格式，逗号分隔")
    ap.add_argument("--title", default="", help="页眉标题")
    ap.add_argument("--kicker", default="", help="标题上方的小字标签")
    ap.add_argument("--note", default="", help="右上角说明文字")
    ap.add_argument("--header", default="left", choices=["left", "center"],
                    help="页眉对齐：left 左对齐 / center 居中（双侧图居中更稳）")
    ap.add_argument("--canvas", default="slide",
                    choices=["slide", "auto", "a4"], help="画布：16:9 幻灯片 / 自适应 / A4 横")
    ap.add_argument("--scale", type=float, default=1.0, help="整体缩放（1=原始尺寸）")
    ap.add_argument("--list-themes", action="store_true", help="列出主题后退出")
    ap.add_argument("--list-styles", action="store_true", help="列出视觉风格后退出")
    ap.add_argument("--stats", action="store_true", help="打印节点统计")
    args = ap.parse_args(argv)

    if args.list_themes:
        for k, v in THEMES.items():
            print(f"{k:10s} {v['label']}")
        return 0

    if args.list_styles:
        for k, v in STYLES.items():
            print(f"{k:9s} {v['label']}")
        return 0

    if not args.input:
        ap.error("缺少输入文件（或用 --list-themes 查看主题）")

    if not os.path.exists(args.input):
        print(f"找不到输入文件：{args.input}", file=sys.stderr)
        return 2
    with open(args.input, encoding="utf-8") as f:
        raw = f.read()

    ext = os.path.splitext(args.input)[1].lower()
    if ext in (".json",):
        root = parse_json(raw)
    elif ext in (".txt", ".yaml", ".yml", ".outline"):
        root = parse_indent(raw)
    else:
        root = parse_markdown(raw)

    theme = THEMES.get(args.theme) or THEMES["paper"]
    apply_style(args.style)
    measure(root)
    box = layout(root, args.layout)

    margin = 38.0

    # 图的形状和画布形状往往不匹配（双侧图又宽又扁）：把层距撑开到刚好填满画布，
    # 既不缩成中间一条，也不会因为过大被整体缩小。
    box = autofit(root, args.layout, args.canvas, bool(args.title or args.kicker or args.note), margin)
    margin = 38.0

    header = {}
    avail = None
    if args.title or args.kicker or args.note:
        header = {"kicker": args.kicker, "title": args.title, "note": args.note,
                  "x": margin, "kicker_y": 44.0, "title_y": 58.0,
                  "rule_y": 104.0, "rule": mix(theme["ink"], theme["bg"], 0.80),
                  "align": args.header}

    # 画布尺寸
    if args.canvas == "slide":
        CW, CH = 960.0, 540.0
        top = 122.0 if header else margin
        w = box[2] - box[0]
        h = box[3] - box[1]
        inner_w, inner_h = CW - 2 * margin, CH - top - margin
        cap = 1.0 if args.layout in ("org", "timeline") else 1.15
        s = min(inner_w / max(w, 1), inner_h / max(h, 1), cap) * args.scale
        W, H = CW, CH
        # 平移到画布内
        dx = margin + (inner_w - w * s) / 2.0 - box[0] * s
        dy = top + (inner_h - h * s) / 2.0 - box[1] * s
        for n in walk(root):
            n.x = n.x * s + dx
            n.y = n.y * s + dy
            n.w *= s
            n.h *= s
            n.fs *= s
        edges = build_edges(root, theme, args.layout)
    else:
        if args.canvas == "a4":
            W_pt, H_pt = 842.0, 595.0
        else:
            W_pt = H_pt = None
        w = box[2] - box[0]
        h = box[3] - box[1]
        if W_pt:
            top = 122.0 if header else margin
            inner_w, inner_h = W_pt - 2 * margin, H_pt - top - margin
            s = min(inner_w / max(w, 1), inner_h / max(h, 1)) * args.scale
            W, H = W_pt, H_pt
            dx = margin + (inner_w - w * s) / 2.0 - box[0] * s
            dy = top + (inner_h - h * s) / 2.0 - box[1] * s
            for n in walk(root):
                n.x = n.x * s + dx
                n.y = n.y * s + dy
                n.w *= s
                n.h *= s
                n.fs *= s
        else:
            W = w * args.scale + 2 * margin
            H = h * args.scale + 2 * margin + (60 if header else 0)
            for n in walk(root):
                n.x = (n.x - box[0]) * args.scale + margin
                n.y = (n.y - box[1]) * args.scale + margin + (60 if header else 0)
                n.w *= args.scale
                n.h *= args.scale
                n.fs *= args.scale
        edges = build_edges(root, theme, args.layout)


    formats = [f.strip().lower() for f in args.formats.split(",") if f.strip()]
    made = []
    base = args.out
    d = os.path.dirname(os.path.abspath(base))
    if d:
        os.makedirs(d, exist_ok=True)

    svg_txt = render_svg(root, edges, theme, W, H, header)
    if "svg" in formats:
        p = base + ".svg"
        with open(p, "w", encoding="utf-8") as f:
            f.write(svg_txt)
        made.append(p)

    if "png" in formats:
        p = base + ".png"
        img = render_png(root, edges, theme, W, H, header,
                         scale=max(2.0, 2200.0 / max(W, 1)))
        img.save(p)
        made.append(p)

    if "pptx" in formats:
        p = base + ".pptx"
        if args.canvas == "slide":
            render_pptx(root, edges, theme, header, p, slide_w=W, slide_h=H, scale=1.0)
        else:
            # 非幻灯片画布：居中放进 16:9，保持比例
            SW, SH = 960.0, 540.0
            s = min((SW - 2 * margin) / max(W, 1), (SH - 2 * margin) / max(H, 1), 1.0)
            render_pptx(root, edges, theme, header, p, slide_w=SW, slide_h=SH,
                        scale=s, offset=((SW - W * s) / 2.0, (SH - H * s) / 2.0))
        made.append(p)

    if "html" in formats:
        p = base + ".html"
        with open(p, "w", encoding="utf-8") as f:
            f.write(render_html(svg_txt, theme,
                                args.title or os.path.basename(base), W, H))
        made.append(p)

    nodes = list(walk(root))
    depth = max(n.depth for n in nodes)
    if args.stats or True:
        print(f"节点 {len(nodes)} 个 · 最深 {depth} 层 · 画布 {W:.0f}×{H:.0f} pt")
    for p in made:
        print("  →", p)

    if len(nodes) > 60:
        print("提示：节点超过 60 个，建议拆分或减少层级。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
