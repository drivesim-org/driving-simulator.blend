#!/usr/bin/env python3
"""Сшивка рендеров BEFORE | AFTER (960x540 x2 -> 1920x540) с подписями и технической плашкой через PIL."""

import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def stitch(vid: str, before_path: str, after_path: str, out_path: str, title: str, tris: int, pivots: list):
    im_b = Image.open(before_path).convert("RGBA")
    im_a = Image.open(after_path).convert("RGBA")
    W, H = im_b.size
    canvas = Image.new("RGBA", (W * 2, H), (16, 18, 22, 255))
    canvas.paste(im_b, (0, 0))
    canvas.paste(im_a, (W, 0))

    overlay = Image.new("RGBA", (W * 2, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # Полупрозрачная верхняя полоса заголовка
    bar_h = 44
    d.rectangle((0, 0, W - 1, bar_h), fill=(18, 20, 26, 205))
    d.rectangle((W + 1, 0, W * 2, bar_h), fill=(12, 34, 62, 215))
    d.rectangle((W - 2, 0, W + 2, H), fill=(210, 216, 226, 235))

    fnt_title = _load_font(19, bold=True)
    fnt_badge = _load_font(14, bold=False)

    d.text((16, 11), f"BEFORE — {vid} (Original Asset)", fill=(238, 222, 210, 255), font=fnt_title)
    d.text((W + 16, 11), f"AFTER — {title}", fill=(240, 248, 255, 255), font=fnt_title)

    stalk_pivs = [p for p in pivots if p.startswith("Stalk_")]
    badge_txt = f"{tris} tris  |  SteeringWheel_Pivot + {', '.join(stalk_pivs)}"
    bb = d.textbbox((0, 0), badge_txt, font=fnt_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    bx0 = W * 2 - bw - 24
    by0 = H - bh - 18
    d.rounded_rectangle((bx0 - 10, by0 - 5, W * 2 - 12, H - 8), radius=6, fill=(10, 14, 22, 200))
    d.text((bx0, by0), badge_txt, fill=(195, 225, 255, 255), font=fnt_badge)

    final = Image.alpha_composite(canvas, overlay).convert("RGB")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final.save(out_path, optimize=True)


if __name__ == "__main__":
    payload = json.loads(sys.argv[1])
    stitch(
        vid=payload["vid"],
        before_path=payload["before"],
        after_path=payload["after"],
        out_path=payload["out"],
        title=payload["title"],
        tris=payload["tris"],
        pivots=payload["pivots"],
    )
