#!/usr/bin/env python3
"""
Generate crisp 2048x1024 baseline PNG signage & clock atlas (w78_sign_atlas.png)
for Wave 78: Meinhard-Jestaedt (1561 Schloss & Ev. Kirche), Niedenstein-Metze (1000 Burgfried-Kirche),
Frielendorf-Obergrenzebach (Schwalm-Knuell), and Bad Hersfeld-Sorga (B 62 Solztal).
ZERO Cyrillic, strictly PNG.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300/textures"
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
    f1 = get_font(52 if (x1 - x0) > 800 else 36, bold=True)
    f2 = get_font(32 if (x1 - x0) > 800 else 24, bold=False)
    draw_centered(draw, (x0 + 20, y0 + 22, x1 - 20, y0 + int(h * 0.58)), title, f1, fg_title)
    draw_centered(draw, (x0 + 20, y0 + int(h * 0.56), x1 - 20, y1 - 22), sub, f2, fg_sub)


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

    # Row 1: schloss_jestaedt, kirche_jestaedt, clock_black
    draw_plaque(draw, (4, 4, 1016, 240), (244, 240, 230), (146, 46, 36),
                "SCHLOSS JESTAEDT * 1561", "HERREN VON BOYNEBURG * WERRATAL", (44, 30, 24), (138, 42, 32))
    draw_plaque(draw, (1040, 4, 1680, 240), (48, 36, 32), (222, 188, 96),
                "EV. KIRCHE JESTAEDT", "1588 * TURM 1889", (252, 246, 232), (226, 198, 118))
    draw_clock(draw, (1704, 4, 2040, 340), (20, 24, 28), (226, 192, 92), (236, 206, 108), (226, 192, 92))

    # Row 2: metze_kir, obergrenze_kir, clock_white
    draw_plaque(draw, (4, 264, 1016, 500), (36, 44, 50), (222, 188, 96),
                "WEHRKIRCHE METZE * UM 1000", "NIEDENSTEIN * CHATTENGAU", (252, 248, 234), (226, 198, 118))
    draw_plaque(draw, (1040, 264, 1680, 500), (62, 34, 32), (224, 190, 96),
                "EV. KIRCHE", "OBERGRENZEBACH * SCHWALM", (252, 246, 232), (226, 198, 118))
    draw_clock(draw, (1704, 364, 2040, 700), (242, 242, 236), (34, 38, 44), (24, 28, 34), (28, 32, 38))

    # Row 3: b62_sorga, sorga_kir
    x0, y0, x1, y1 = 4, 524, 1016, 760
    draw.rectangle([x0, y0, x1, y1], fill=(246, 204, 34), outline=(22, 22, 22), width=10)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(22, 22, 22), width=4)
    draw.rectangle([x0 + 38, y0 + 44, x0 + 216, y0 + 132], fill=(246, 204, 34), outline=(20, 20, 20), width=7)
    draw_centered(draw, (x0 + 38, y0 + 44, x0 + 216, y0 + 132), "B 62", get_font(54, True), (18, 18, 18))
    draw_centered(draw, (x0 + 230, y0 + 36, x1 - 30, y0 + 140), "Bad Hersfeld - Sorga", get_font(56, True), (18, 18, 18))
    draw_centered(draw, (x0 + 30, y0 + 148, x1 - 30, y1 - 24), "Bad Hersfeld <-- Solztal --> Philippsthal", get_font(34, True), (24, 24, 24))

    draw_plaque(draw, (1040, 524, 1680, 760), (42, 48, 44), (220, 186, 94),
                "EV. KIRCHE SORGA", "BAD HERSFELD * SOLZTAL", (252, 248, 236), (226, 198, 118))

    # Row 4: chattengau_knuell
    draw_plaque(draw, (4, 784, 1016, 1016), (244, 242, 234), (168, 34, 38),
                "FRIELENDORF - OBERGRENZEBACH", "ROTKAEPPCHENLAND * KNUELLGEBIRGE", (34, 32, 30), (156, 30, 34))

    out_path = os.path.join(OUT_DIR, "w78_sign_atlas.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"[W78-TEX] Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
