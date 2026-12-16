#!/usr/bin/env python3
"""
Generate crisp 2048x1024 baseline PNG signage & clock atlas (w72_sign_atlas.png)
for Wave 72: Lichtenfels-Sachsenberg, Frankenberg-Viermuenden (10th-c. Petrikirche),
Frankenau-Altenlotheim (Nationalpark Kellerwald), and Koerle-Empfershausen (1772 Ev. Kirche).
ZERO Cyrillic, strictly PNG.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave72_v300/textures"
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

    # Row 1: sachsenberg_kir, sachsenberg_rat, clock_black
    draw_plaque(draw, (4, 4, 1016, 240), (34, 42, 52), (222, 188, 94),
                "STADTKIRCHE SACHSENBERG", "LICHTENFELS * WALDECK * 1266", (250, 246, 232), (226, 198, 116))
    draw_plaque(draw, (1040, 4, 1680, 240), (242, 244, 248), (44, 72, 128),
                "RATHAUS SACHSENBERG", "ALTSTADT * 1585 / 1892", (24, 48, 102), (56, 74, 102))
    draw_clock(draw, (1704, 4, 2040, 340), (20, 24, 28), (226, 192, 92), (236, 206, 108), (226, 192, 92))

    # Row 2: petrikirche_vier, herrenhaus_vier, clock_white
    draw_plaque(draw, (4, 264, 1016, 500), (62, 36, 28), (224, 188, 96),
                "PETRIKIRCHE VIERMUENDEN", "ROMANIK 10. JH. * FACHWERK 1770", (252, 246, 232), (228, 198, 118))
    draw_plaque(draw, (1040, 264, 1680, 500), (244, 240, 230), (118, 42, 34),
                "HERRENHAUS VIERMUENDEN", "LANDGRAEFLICHES GUT * EDER", (44, 32, 26), (118, 42, 34))
    draw_clock(draw, (1704, 364, 2040, 700), (242, 242, 236), (34, 38, 44), (24, 28, 34), (28, 32, 38))

    # Row 3: altenlotheim_kir, empfers_kir
    draw_plaque(draw, (4, 524, 1016, 760), (28, 56, 38), (218, 188, 96),
                "EV. KIRCHE ALTENLOTHEIM", "TURM 1756 * NATIONALPARK KELLERWALD", (250, 248, 236), (222, 198, 120))
    draw_plaque(draw, (1040, 524, 1680, 760), (46, 38, 34), (216, 184, 96),
                "EV. KIRCHE 1772", "EMPFERSHAUSEN * KOERLE", (252, 246, 234), (224, 196, 118))

    # Row 4: kellerwald_sign
    draw_plaque(draw, (4, 784, 1016, 1016), (26, 86, 48), (240, 242, 234),
                "NATIONALPARK KELLERWALD-EDERSEE", "FRANKENAU - ALTENLOTHEIM * WELTNATURERBE", (252, 252, 246), (214, 236, 206))

    out_path = os.path.join(OUT_DIR, "w72_sign_atlas.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"[W72-TEX] Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
