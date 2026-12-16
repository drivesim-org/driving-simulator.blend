#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Склейка пары рендеров BEFORE | AFTER (960x540 -> 1920x540) с чёткими заголовками."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont


def stitch(before_png, after_png, out_png, before_title, after_title, tris, pivots_str):
    img_b = Image.open(before_png).convert("RGBA")
    img_a = Image.open(after_png).convert("RGBA")
    w, h = img_b.size
    canvas = Image.new("RGBA", (w * 2, h), (16, 18, 22, 255))
    canvas.paste(img_b, (0, 0))
    canvas.paste(img_a, (w, 0))

    overlay = Image.new("RGBA", (w * 2, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bar_h = 44
    draw.rectangle([(0, 0), (w - 2, bar_h)], fill=(18, 20, 26, 210))
    draw.rectangle([(w + 2, 0), (w * 2, bar_h)], fill=(14, 28, 22, 215))
    draw.rectangle([(w - 2, 0), (w + 2, h)], fill=(232, 236, 242, 240))
    draw.rectangle([(0, bar_h - 3), (w - 2, bar_h)], fill=(215, 78, 66, 245))
    draw.rectangle([(w + 2, bar_h - 3), (w * 2, bar_h)], fill=(54, 198, 128, 245))

    spec_text = f"{int(tris):,} tris  |  Pivots: {pivots_str}"
    draw.rectangle([(w + 12, h - 30), (w * 2 - 12, h - 8)], fill=(12, 16, 22, 195))

    font_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    f_title = ImageFont.truetype(font_bold, 16)
    f_small = ImageFont.truetype(font_reg, 12)

    draw.text((14, 12), f"BEFORE  —  {before_title}", fill=(246, 232, 228, 255), font=f_title)
    draw.text((w + 14, 12), f"AFTER  —  {after_title}", fill=(228, 252, 238, 255), font=f_title)
    draw.text((w + 20, h - 25), spec_text, fill=(210, 226, 220, 250), font=f_small)

    final_img = Image.alpha_composite(canvas, overlay).convert("RGB")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    final_img.save(out_png, "PNG")


if __name__ == "__main__":
    stitch(*sys.argv[1:8])
