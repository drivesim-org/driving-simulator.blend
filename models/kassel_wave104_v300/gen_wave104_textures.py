#!/usr/bin/env python3
"""
Generate crisp 2048x1024 baseline PNG signage & clock atlas (w104_sign_atlas.png)
for Wave 104: Niestetal-Heiligenrode, Voehl-Schmittlotheim, Lichtenfels-Neukirchen, Hessisch Lichtenau-Reichenbach.
ZERO Cyrillic, strictly PNG.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave104_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def get_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, font=font, fill=fill)


def draw_plaque(draw, box, bg, border, title, sub, fg_title, fg_sub):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=bg, outline=border, width=8)
    draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], outline=border, width=3)
    h = y1 - y0
    f1 = get_font(26 if ((x1 - x0) < 700 and len(title) > 20) else (33 if len(title) > 23 else (44 if (x1 - x0) > 800 else 32)), bold=True)
    f2 = get_font(25 if (x1 - x0) > 800 else 20, bold=False)
    draw_centered(draw, (x0 + 22, y0 + 22, x1 - 22, y0 + int(h * 0.58)), title, f1, fg_title)
    draw_centered(draw, (x0 + 22, y0 + int(h * 0.56), x1 - 22, y1 - 22), sub, f2, fg_sub)


def draw_road_sign(draw, box, badge, title, sub):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=(246, 204, 34), outline=(22, 22, 22), width=10)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(22, 22, 22), width=4)
    bw = 210 if len(badge) <= 5 else 255
    draw.rectangle([x0 + 36, y0 + 42, x0 + 36 + bw, y0 + 132], fill=(246, 204, 34), outline=(20, 20, 20), width=7)
    draw_centered(draw, (x0 + 36, y0 + 42, x0 + 36 + bw, y0 + 132), badge, get_font(44, True), (18, 18, 18))
    draw_centered(draw, (x0 + 50 + bw, y0 + 36, x1 - 28, y0 + 138), title, get_font(42, True), (18, 18, 18))
    draw_centered(draw, (x0 + 28, y0 + 146, x1 - 28, y1 - 24), sub, get_font(28, True), (24, 24, 24))


def draw_clock(draw, box, bg, ring, hand, numerals_color):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=bg)
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    r = min(x1 - x0, y1 - y0) * 0.44
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=ring, width=10)
    draw.ellipse([cx - r * 0.88, cy - r * 0.88, cx + r * 0.88, cy + r * 0.88], outline=ring, width=3)
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        r0 = r * (0.72 if k % 3 == 0 else 0.78)
        r1 = r * 0.87
        w = 7 if k % 3 == 0 else 4
        draw.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                   cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)], fill=numerals_color, width=w)
    for deg, lr, w in [(-150, 0.54, 11), (-30, 0.74, 7)]:
        ang = math.radians(deg)
        draw.line([cx, cy, cx + r * lr * math.cos(ang), cy + r * lr * math.sin(ang)], fill=hand, width=w)
    draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=ring)


def main():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (28, 32, 36))
    draw = ImageDraw.Draw(img)

    # Row 1: heil_kir, schm_tor, clock_black
    draw_plaque(draw, (4, 4, 1016, 240), (54, 40, 34), (226, 192, 96),
                "EV. KIRCHE HEILIGENRODE", "NIESTETAL * KAUFUNGER WALD * SEIT 1123", (252, 248, 234), (228, 200, 120))
    draw_plaque(draw, (1040, 4, 1680, 240), (24, 62, 42), (228, 196, 98),
                "NATIONALPARK-TOR SCHMITTLOTHEIM", "VOEHL * KELLERWALD - EDERSEE", (252, 248, 234), (226, 206, 126))
    draw_clock(draw, (1704, 4, 2040, 340), (20, 24, 28), (226, 192, 92), (236, 206, 108), (226, 192, 92))

    # Row 2: neuk_kir, reich_kl, clock_white
    draw_plaque(draw, (4, 264, 1016, 500), (46, 44, 42), (224, 190, 96),
                "EV. KIRCHE NEUKIRCHEN * 1864", "LICHTENFELS * RUNDBOGENSTIL * 31.4 m", (252, 248, 234), (226, 198, 118))
    draw_plaque(draw, (1040, 264, 1680, 500), (62, 36, 30), (228, 194, 98),
                "KLOSTERKIRCHE REICHENBACH", "DEUTSCHER ORDEN * ANNO 1207", (252, 248, 234), (230, 202, 122))
    draw_clock(draw, (1704, 364, 2040, 700), (242, 242, 236), (34, 38, 44), (24, 28, 34), (28, 32, 38))

    # Row 3: sign_heiligenrode, sign_schmittlotheim
    draw_road_sign(draw, (4, 524, 1016, 760), "L 3237", "Niestetal - Heiligenrode", "Kassel / A 7 <-- Niestetal --> Kaufunger Wald")
    draw_plaque(draw, (1040, 524, 1680, 760), (246, 204, 34), (22, 22, 22),
                "B 252 * SCHMITTLOTHEIM", "KELLERWALD - EDERSEE", (18, 18, 18), (28, 28, 28))

    # Row 4: sign_neukirchen, sign_reichenbach
    draw_plaque(draw, (4, 784, 1016, 1016), (244, 242, 234), (36, 98, 52),
                "LICHTENFELS - NEUKIRCHEN", "SACHSENBERG <-- WALDECKER LAND --> FRANKENBERG", (24, 30, 24), (32, 92, 48))
    draw_plaque(draw, (1040, 784, 2040, 1016), (244, 242, 234), (168, 34, 38),
                "HESS. LICHTENAU - REICHENBACH", "B 7 * KLOSTERKIRCHE 1207 * BURG REICHENBACH", (34, 30, 28), (156, 30, 34))

    out_path = os.path.join(OUT_DIR, "w104_sign_atlas.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"[W104-TEX] Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
