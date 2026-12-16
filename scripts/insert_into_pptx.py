#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把一张思维导图 PNG 插进已有的 .pptx：新增一页，等比居中，不动原有页面。

    python insert_into_pptx.py --deck 目标.pptx --image out/demo.png --out 新.pptx
    ... [--title "标题"] [--kicker "EDITORIAL"] [--margin 0.6] [--index 3]
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

FONT = "微软雅黑"
INK = RGBColor(0x1A, 0x1C, 0x1F)
MUTED = RGBColor(0x8A, 0x8F, 0x96)
PAPER = RGBColor(0xFB, 0xFB, 0xF9)


def _blank_layout(prs):
    """找空白版式；找不到就退回第一个版式并清空占位符。"""
    for layout in prs.slide_layouts:
        if layout.name.lower().strip() in ("blank", "空白"):
            return layout
    return prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]


def _text(slide, x, y, w, h, s, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = s
    f = r.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    return box


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="把导图 PNG 插入已有 PPTX")
    ap.add_argument("--deck", required=True, help="目标 .pptx")
    ap.add_argument("--image", required=True, help="导图 PNG / JPG")
    ap.add_argument("--out", default="", help="输出 .pptx，默认 <deck>_with-map.pptx")
    ap.add_argument("--title", default="", help="页眉标题（可选）")
    ap.add_argument("--kicker", default="", help="标题上方小字（可选）")
    ap.add_argument("--margin", type=float, default=0.55, help="四边留白，单位英寸，默认 0.55")
    ap.add_argument("--index", type=int, default=0, help="插入位置（0=末尾），默认末尾")
    args = ap.parse_args(argv)

    for p in (args.deck, args.image):
        if not os.path.exists(p):
            print(f"找不到文件：{p}", file=sys.stderr)
            return 2

    prs = Presentation(args.deck)
    sw, sh = prs.slide_width, prs.slide_height
    m = Inches(args.margin)
    header_h = Inches(0) if not (args.title or args.kicker) else Inches(0.95)

    with Image.open(args.image) as im:
        iw, ih = im.size

    top = m + header_h
    avail_w, avail_h = sw - 2 * m, sh - top - m
    scale = min(avail_w / iw, avail_h / ih)
    w, h = int(iw * scale), int(ih * scale)
    x = int((sw - w) / 2)
    y = int(top + (avail_h - h) / 2)

    slide = prs.slides.add_slide(_blank_layout(prs))
    # 版式自带占位符时清掉，避免出现"单击此处添加标题"
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)

    if args.title or args.kicker:
        if args.kicker:
            _text(slide, m, m, Inches(6), Inches(0.24), args.kicker, 8.6, MUTED, True)
        if args.title:
            _text(slide, m, m + Inches(0.26), sw - 2 * m, Inches(0.52), args.title, 20, INK, True)

    slide.shapes.add_picture(args.image, Emu(x), Emu(y), Emu(w), Emu(h))

    if args.index and 0 < args.index <= len(prs.slides):
        lst = prs.slides._sldIdLst
        ids = list(lst)
        el = ids[-1]
        lst.remove(el)
        lst.insert(args.index - 1, el)

    out = args.out or os.path.splitext(args.deck)[0] + "_with-map.pptx"
    prs.save(out)
    print(f"已插入并保存：{out}（共 {len(prs.slides._sldIdLst)} 页，新页在末尾）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
